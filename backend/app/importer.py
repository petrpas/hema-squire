"""External table import: file intake and LLM parsing into canonical records.

Raw rows are source records; the LLM parse of a row is a cached decision keyed
by the row's content fingerprint (spec: reruns reuse stored decisions, only
undecided rows invoke the LLM). Uploads accumulate: a row the tournament
already holds is recognised by its fingerprint at intake and not taken in
again, so decisions, corrections and numbers targeting it survive, and what a
tournament imported is the union of every file it was given rather than the
latest one.

The FastAPI dependency `get_import_parser` is the swap point between the real
pydantic-ai parser and test fakes.
"""

import csv
import hashlib
import io
import json
from collections.abc import Callable, Iterable
from typing import TYPE_CHECKING, Literal, Protocol

from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import rownumbers
from app.llm import get_model, llm_configured
from app.models import (
    ExtraCategory,
    ImportBatch,
    ImportDecision,
    ImportedRow,
    Tournament,
)

if TYPE_CHECKING:
    from pydantic_ai.models import Model

# an offered discipline as handed to the parser: (slug, name) — the name is
# where a tier, a bracket, or a weapon the taxonomy does not know lives, so it
# is what the model actually matches on (design discipline-identity D7)
OfferedDiscipline = tuple[str, str]

# an item the tournament lends, by the name the sheet shows it under. Free of
# the weapon taxonomy on purpose: an organizer lends whatever they own, and a
# buckler or a mask is no weapon (models.ExtraCategory.RENTAL)
OfferedRental = str

PARSE_BATCH_SIZE = 20


class UnsupportedFormatError(ValueError):
    pass


class UnknownSheetError(ValueError):
    """A sheet asked for by name that the workbook does not hold."""


def _table_rows(header: Iterable, rows: Iterable[Iterable]) -> list[dict[str, str]]:
    """Header-keyed rows of strings, from any table reader's cells.

    The header defines the columns and every row aligns to it: a cell the row
    does not reach reads empty, and cells past the last column are dropped. Real
    exports are ragged — a bank writes a preamble line, a message field carries
    an unquoted separator — and neither shape may leave the dict, because every
    caller downstream (`row_fingerprint` above all, which sorts the keys) needs
    string keys and string values. A ragged row used to arrive here with its
    overflow under `csv.DictReader`'s `restkey`, which is `None`, and sorting
    that against the real column names raised TypeError mid-import.

    A column the header does not name is not a column, and is dropped with it:
    nothing downstream can refer to it, openpyxl invents one whenever a stray
    cell sits past the header row, and keeping them all under one empty key
    silently collapses two such columns into one.

    A blank line is not a row: it would reach the parser and come back as
    whatever the model invents for a record with nothing in it.
    """
    named = [
        (i, str(cell).strip())
        for i, cell in enumerate(header)
        if cell is not None and str(cell).strip()
    ]
    out = []
    for row in rows:
        cells = ["" if cell is None else str(cell) for cell in row]
        if not any(cell.strip() for cell in cells):
            continue
        out.append({key: cells[i] if i < len(cells) else "" for i, key in named})
    return out


# what a table might be separated by, in the order a tie is broken
DELIMITERS = ",;\t|"


def sniff_delimiter(sample: str) -> str:
    """The delimiter a line is separated by: the one that finds most columns.

    A registration form exports with commas; a Czech or otherwise European bank
    exports with semicolons, because there a comma is the decimal point. Read
    with the wrong one, a semicolon file is a single column whose one value is
    the whole line — and every embedded decimal comma cuts it short, so
    `1214,03` ends the row at `1214` and everything after it, the payer's name
    included, is lost. That is not a crash and nothing downstream can tell it
    from a bank that really does write one column.

    A header names its columns, so the delimiter that splits it into the most
    of them is the one the file was written with.
    """
    return max(DELIMITERS, key=lambda d: len(next(csv.reader([sample], delimiter=d), [])))


def workbook_sheets(filename: str, data: bytes) -> tuple[list[str], str | None]:
    """The sheets of an uploaded XLSX in workbook order, and the one it opens
    on — the one `read_table` reads when none is named. A CSV has neither."""
    if not filename.lower().endswith(".xlsx"):
        return [], None
    import openpyxl

    workbook = openpyxl.load_workbook(io.BytesIO(data), read_only=True)
    opened = workbook.active
    return list(workbook.sheetnames), None if opened is None else opened.title


def read_table(filename: str, data: bytes, sheet: str | None = None) -> list[dict[str, str]]:
    """Read an uploaded CSV or XLSX into a list of header-keyed row dicts.

    An XLSX is read from `sheet` when one is named, else from the sheet the
    workbook opens on. A CSV has no sheets, so a name given with one is ignored."""
    name = filename.lower()
    if name.endswith(".csv"):
        text = data.decode("utf-8-sig")
        first = next((line for line in text.splitlines() if line.strip()), "")
        reader = csv.reader(io.StringIO(text), delimiter=sniff_delimiter(first))
        header = next(reader, None)
        return [] if header is None else _table_rows(header, reader)
    if name.endswith(".xlsx"):
        import openpyxl

        workbook = openpyxl.load_workbook(io.BytesIO(data), read_only=True)
        if sheet is not None and sheet not in workbook.sheetnames:
            raise UnknownSheetError(sheet)
        worksheet = workbook.active if sheet is None else workbook[sheet]
        if worksheet is None:  # a workbook carrying no sheet at all
            return []
        rows_iter = worksheet.iter_rows(values_only=True)
        header = next(rows_iter, None)
        return [] if header is None else _table_rows(header, rows_iter)
    raise UnsupportedFormatError(filename)


def row_fingerprint(raw: dict[str, str]) -> str:
    canonical = json.dumps(raw, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(canonical.encode()).hexdigest()[:16]


class ParsedFencer(BaseModel):
    """The canonical fencer record an imported row parses into (v1-proven shape)."""

    registration_time: str = Field(description="ISO format, e.g. 2026-03-14T15:32:52")
    name: str = Field(description="Full name, first name first.")
    reg_name: str | None = Field(
        default=None,
        description="Original name from the form when a canonical name was applied.",
    )
    nationality: str = Field(default="", description="Abbreviation, e.g. CZ, DE.")
    email: str | None = None
    club: str | None = None
    hr_id: int | None = Field(
        default=None, description="Plain integer, or null for any non-numeric content."
    )
    disciplines: list[str] = Field(
        default=[], description="Slugs chosen from the tournament's offered disciplines."
    )
    borrow: list[str] = Field(
        default=[], description="Names chosen from the tournament's offered rentals."
    )
    after_party: Literal["Yes", "No", "Oth"] | None = None
    aftersparring: Literal["Yes", "No", "Oth"] | None = None
    accommodation: str | None = None
    notes: str | None = Field(
        default=None, description="Anything from the form that fits no other field."
    )
    problems: str | None = Field(
        default=None, description="Parsing doubts, listed for organizer review."
    )

    @field_validator("disciplines", "borrow")
    @classmethod
    def _entered_once(cls, values: list[str]) -> list[str]:
        """Both fields are sets: a fencer enters a discipline once and borrows
        one of an item. A source row repeats itself easily — it names the
        weapon it lends per discipline — and the repeat means nothing here."""
        return list(dict.fromkeys(values))


class ImportParser(Protocol):
    """One batch per call. The loop over batches belongs to the caller, which
    is what lets each batch's decisions and the progress they represent commit
    together (design D4) — and what a concurrent parse would replace without
    touching the parser."""

    def parse_batch(
        self,
        rows: list[dict[str, str]],
        disciplines: list[OfferedDiscipline],
        rentals: list[OfferedRental],
    ) -> list[ParsedFencer]: ...


_SYSTEM_PROMPT = """\
You are a data-cleaning assistant for a HEMA (Historical European Martial Arts) tournament.
You receive a batch of records from a registration table and must output a clean,
structured fencer record for each. Return exactly one record per input row, in order.

Disciplines offered by this tournament (slug — name): {disciplines}
Items this tournament lends, by name: {rentals}

Rules:
1. hr_id: a plain integer as-is; empty or any non-numeric text ("N/A", "Don't have") -> null.
2. disciplines: choose the slug of the matching offered discipline. Match on the name,
   which is where a tier, a bracket, or a weapon not in the usual HEMA taxonomy is named.
   Only use slugs from the offered list, nothing else, and each slug at most once.
3. If a row's content could match more than one offered discipline and does not say which
   (for example it names only a weapon that the tournament splits into several brackets),
   do not guess: leave that discipline out of the row and note the ambiguity in problems.
4. Content that fits no field goes to notes. Parsing doubts go to problems.
5. after_party / aftersparring: map local phrasing to Yes/No/Oth; null if the column is absent.
6. accommodation: copy free text; null if absent or empty.
7. borrow: the lent items the row asks for, named exactly as the offered list names
   them. One of each is lent, so name an item once however often the row repeats it —
   a row entered in two disciplines commonly asks for the same weapon in each. An item
   asked for that this tournament does not lend goes to problems, not to borrow.
"""


class _ParsedBatch(BaseModel):
    fencers: list[ParsedFencer]


class LLMImportParser:
    """pydantic-ai parser over Anthropic; the only LLM call site on this path.

    One call, one batch. Batching is the caller's, so a batch's decisions are
    stored the moment they arrive rather than after the whole file (design D4).
    """

    def __init__(self, model: Model):
        self._model = model

    def parse_batch(
        self,
        rows: list[dict[str, str]],
        disciplines: list[OfferedDiscipline],
        rentals: list[OfferedRental],
    ) -> list[ParsedFencer]:
        from pydantic_ai import Agent

        offered = ", ".join(f"{slug} — {name}" for slug, name in disciplines)
        lent = ", ".join(rentals) if rentals else "nothing — leave borrow empty"
        agent = Agent(
            model=self._model,
            output_type=_ParsedBatch,
            system_prompt=_SYSTEM_PROMPT.format(disciplines=offered, rentals=lent),
            retries=3,
        )
        result = agent.run_sync(
            f"Parse the following {len(rows)} registration rows in order:\n\n"
            f"```json\n{json.dumps(rows, ensure_ascii=False)}\n```\n\n"
            f"Return exactly {len(rows)} records in the same order."
        )
        return list(result.output.fencers)


def get_import_parser() -> ImportParser | None:
    if not llm_configured():
        return None
    return LLMImportParser(get_model())


def latest_batch(session: Session, tournament: Tournament) -> ImportBatch | None:
    """The newest upload — which is not the tournament's rows. Uploads
    accumulate; `imported_rows` is what a reader of the table wants. This
    describes the upload itself, for the status the console states about it."""
    return session.scalars(
        select(ImportBatch)
        .where(ImportBatch.tournament_id == tournament.id)
        .order_by(ImportBatch.id.desc())
        .limit(1)
    ).first()


def get_decision(
    session: Session, tournament: Tournament, kind: str, key: str
) -> ImportDecision | None:
    return session.scalars(
        select(ImportDecision).where(
            ImportDecision.tournament_id == tournament.id,
            ImportDecision.kind == kind,
            ImportDecision.key == key,
        )
    ).first()


def store_decision(
    session: Session,
    tournament: Tournament,
    kind: str,
    key: str,
    payload: dict,
    source: str = "llm",
) -> ImportDecision:
    decision = get_decision(session, tournament, kind, key)
    if decision is None:
        decision = ImportDecision(tournament_id=tournament.id, kind=kind, key=key, source=source)
        session.add(decision)
    decision.payload = payload
    decision.source = source
    return decision


def held_keys(session: Session, tournament: Tournament) -> set[str]:
    """Every row key the tournament has already imported, from any upload."""
    return set(
        session.scalars(select(ImportedRow.key).where(ImportedRow.tournament_id == tournament.id))
    )


def intake(
    session: Session,
    tournament: Tournament,
    filename: str,
    data: bytes,
    uploaded_by: int,
) -> tuple[ImportBatch, list[ImportedRow], int]:
    """File intake: persist the batch with its provenance, the rows it brings
    that the tournament does not already hold, and their numbers, then commit.

    Uploads accumulate rather than replace (spec table-import, Intake takes in
    only rows new to the tournament). A row whose content the tournament has
    already imported is recognised by its key and skipped: it keeps the parse,
    the corrections and the number it has, and no second source row is made for
    it. Returns the count of those alongside the rows actually taken in.

    This half runs inside the request, so a browser that abandons the upload
    response still leaves a complete batch behind (spec table-import, Batch
    survives an abandoned upload response). Only the parsing that follows is
    background work.
    """
    raw_rows = read_table(filename, data)
    batch = ImportBatch(
        tournament_id=tournament.id,
        filename=filename,
        uploaded_by=uploaded_by,
        # what the file contained, not what was new: an upload that brought
        # nothing still happened, and this is provenance about the upload
        row_count=len(raw_rows),
    )
    session.add(batch)
    session.flush()

    held = held_keys(session, tournament)
    seen: dict[str, int] = {}
    imported: list[ImportedRow] = []
    skipped = 0
    for number, raw in enumerate(raw_rows, start=1):
        fingerprint = row_fingerprint(raw)
        # identical duplicate rows get distinct keys; dedup decides their fate.
        # Counting within the file is enough for the union: the keys a file
        # yields are deterministic, so a file carrying a row more often than the
        # tournament holds it produces exactly the further keys that are new
        occurrence = seen.get(fingerprint, 0)
        seen[fingerprint] = occurrence + 1
        key = fingerprint if occurrence == 0 else f"{fingerprint}-{occurrence + 1}"
        if key in held:
            skipped += 1
            continue
        row = ImportedRow(
            batch_id=batch.id,
            tournament_id=tournament.id,
            row_number=number,
            key=key,
            raw=raw,
        )
        session.add(row)
        imported.append(row)

    # in file order, and only for keys not already numbered: a re-upload of an
    # unchanged row keeps its fingerprint, so it keeps its number
    rownumbers.allocate(session, tournament, [f"imp:{row.key}" for row in imported])
    session.commit()
    return batch, imported, skipped


def imported_rows(session: Session, tournament: Tournament) -> list[ImportedRow]:
    """Every row the tournament has imported, in arrival order.

    The unit the parse works on. Rows belong to the tournament rather than to
    the upload that carried them, so an upload that brings nothing new still
    finds the rows an earlier run left undecided — which is what makes a
    re-upload resume an interrupted parse (spec table-import, Partial parse
    survives an interruption).
    """
    return list(
        session.scalars(
            select(ImportedRow)
            .where(ImportedRow.tournament_id == tournament.id)
            .order_by(ImportedRow.id)
        )
    )


def undecided_rows(
    session: Session, tournament: Tournament, imported: list[ImportedRow]
) -> list[ImportedRow]:
    """The rows this run will actually parse. A row with a stored decision is
    reused, not work, and is not counted towards an operation's total (spec
    console-operations, Reused rows are not work)."""
    return [row for row in imported if get_decision(session, tournament, "parse", row.key) is None]


def batches[Row](rows: list[Row], size: int = PARSE_BATCH_SIZE) -> list[list[Row]]:
    """Chunk a list for one model call. Generic over the row: the registration
    import hands it `ImportedRow`, the statement import hands it raw dicts, and
    the slicing is the same work either way."""
    return [rows[start : start + size] for start in range(0, len(rows), size)]


def import_outcome(
    session: Session,
    tournament: Tournament,
    batch: ImportBatch,
    *,
    rows: int,
    parsed: int,
    reused: int,
    unparsed: int = 0,
    detail: str | None = None,
    skipped: int = 0,
) -> dict:
    """What the console reports about a run — the shape the endpoint used to
    return synchronously, now stored on the operation.

    `skipped` counts the file's rows the tournament already held, which are
    neither parsed nor reused, having never become rows of this batch. Without
    it a hundred-row upload reporting four rows reads as a failure (spec
    table-import, Intake takes in only rows new to the tournament).

    The problems are the tournament's, not the upload's: every imported row
    whose parse reported one, so the count reads as the review queue it is
    rather than shrinking to nothing on an upload that brought no new rows.
    A problem names its row by the fixed fencer number, which is the number the
    organizer can find the row by — the line it arrived on names a file.
    """
    numbers = rownumbers.numbers_for(session, tournament)
    problems = []
    for row in imported_rows(session, tournament):
        decision = get_decision(session, tournament, "parse", row.key)
        if decision and decision.payload.get("problems"):
            problems.append(
                {
                    "row": numbers.get(f"imp:{row.key}"),
                    "problems": decision.payload["problems"],
                }
            )
    outcome = {
        "batch_id": batch.id,
        "rows": rows,
        "skipped": skipped,
        "parsed": parsed,
        "reused": reused,
        "unparsed": unparsed,
        "problems": problems,
    }
    if detail is not None:
        outcome["detail"] = detail
    return outcome


def parse_undecided(
    session: Session,
    tournament: Tournament,
    parser: ImportParser,
    batch: ImportBatch,
    undecided: list[ImportedRow],
    progress: Callable[[Session, int], None] | None = None,
    brought: int = 0,
    reused: int = 0,
    skipped: int = 0,
) -> dict:
    """Parse the undecided rows, one batch at a time, storing as it goes.

    Each batch's decisions and the progress they represent are committed
    together, so a run that stops partway leaves what it had parsed standing and
    a rerun does only the remainder (spec table-import, Partial parse survives
    an interruption). `progress` is what commits — the caller passes the one
    that also raises the operation's count.

    The loop lives here rather than inside the parser so that making it
    concurrent later touches this function and nothing else (design D6).
    """
    commit = progress or (lambda session, _units: session.commit())
    offered = [(d.slug, d.name) for d in tournament.disciplines]
    lent = [item.name for item in tournament.extra_items if item.category == ExtraCategory.RENTAL]
    parsed_count = 0
    for group in batches(undecided):
        records = parser.parse_batch([row.raw for row in group], offered, lent)
        for row, record in zip(group, records, strict=True):
            store_decision(session, tournament, "parse", row.key, record.model_dump())
        parsed_count += len(group)
        commit(session, len(group))

    return import_outcome(
        session,
        tournament,
        batch,
        rows=brought,
        parsed=parsed_count,
        reused=reused,
        skipped=skipped,
    )

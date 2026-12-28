"""Board's API: the organizer's results board and the public results (design add-board)."""

import base64
import json
from datetime import UTC, datetime
from typing import Annotated, Any, NamedTuple

from fastapi import APIRouter, Depends, Form, HTTPException, Response, UploadFile
from sqlalchemy import select

from app import importer, typstprint
from app.auth import require_console_access
from app.board import (
    columns,
    fencingtime,
    printout,
    resultscsv,
    resultsfile,
    sources,
    standing,
    store,
)
from app.board.schemas import (
    BoardOut,
    ColumnOut,
    DisciplineBoardOut,
    DroppedOut,
    EntryOut,
    FencingTimeEventOut,
    FencingTimePreviewOut,
    FencingTimeRowOut,
    JournalEntryOut,
    OrderIn,
    OrphanOut,
    PersonFieldIn,
    PersonOut,
    PreviewOut,
    ReplacingOut,
    ResultDisciplineOut,
    ResultEntryOut,
    ResultsFileOut,
    ResultsImageOut,
    ResultsImagesOut,
    ResultsOut,
    ResultsPrintIn,
    SourceOut,
)
from app.fieldtypes import RowId
from app.hr_index import HRIndex, country_code, get_hr_index
from app.i18n import catalog
from app.models import (
    BoardPublication,
    BoardSource,
    Discipline,
    DisciplineKind,
    Fencer,
    Rule,
    RuleJournalEntry,
    Tournament,
)
from app.routers.tournaments import (
    FencerDep,
    OptionalFencerDep,
    SessionDep,
    TournamentDep,
    require_public_or_console,
)

router = APIRouter(prefix="/api/tournaments/{slug}", tags=["board"])

HRIndexDep = Annotated[HRIndex, Depends(get_hr_index)]

# a standing is a few hundred rows; anything past this is not one
MAX_UPLOAD = 5 * 1024 * 1024


def _board_access(session, tournament: Tournament, fencer: Fencer) -> None:
    """Board is the console's: its team only. An event without disciplines has
    no Board (spec board-console)."""
    require_console_access(session, tournament, fencer)
    if not tournament.disciplines:
        raise HTTPException(status_code=404, detail="no_board")


def _source_out(source: BoardSource) -> SourceOut:
    return SourceOut(
        id=source.id,
        kind=source.kind,
        label=source.label,
        rows=len(source.rows),
        loaded_by=source.loader.display_name,
        loaded_at=source.loaded_at,
        superseded_at=source.superseded_at,
    )


def _entry_out(entry: standing.Entry) -> EntryOut:
    return EntryOut(
        key=entry.key,
        place=entry.place,
        shares=entry.shares,
        name=entry.name,
        source_name=entry.source_name,
        club=entry.club,
        nationality=entry.nationality,
        hr_id=entry.hr_id,
        members=entry.members,
        added_by=entry.added_by,
    )


@router.get("/board", response_model=BoardOut)
def board(tournament: TournamentDep, session: SessionDep, fencer: FencerDep) -> BoardOut:
    _board_access(session, tournament, fencer)
    replayed = store.load(session, tournament)
    history = store.all_sources(session, tournament)
    published = store.published_ids(session, tournament)
    disciplines = []
    for discipline in tournament.disciplines:
        mine = [s for s in history if s.discipline_id == discipline.id]
        current = next((s for s in mine if s.superseded_at is None), None)
        played = replayed.standings[discipline.slug]
        disciplines.append(
            DisciplineBoardOut(
                slug=discipline.slug,
                name=discipline.name,
                team=discipline.kind is DisciplineKind.TEAM,
                source=_source_out(current) if current is not None else None,
                published=discipline.id in published,
                placed=[_entry_out(e) for e in played.placed],
                unplaced=[_entry_out(e) for e in played.unplaced],
                order_rules=played.order_rules,
            )
        )
    person_rules: dict[str, dict[str, int]] = {}
    for rule in store.board_rules(session, tournament):
        if rule.kind == standing.PERSON_FIELD:
            person_rules.setdefault(rule.target, {})[str(rule.payload.get("field"))] = rule.id
    return BoardOut(
        disciplines=disciplines,
        persons=[
            PersonOut(
                key=p.key,
                team=p.team,
                source_names=p.source_names,
                disciplines=p.disciplines,
                values=p.values,
                corrected=p.corrected,
                rules=person_rules.get(p.key, {}),
            )
            for p in replayed.persons
        ],
        orphaned=[
            OrphanOut(
                rule_id=rule.id,
                key=rule.target,
                field=str(rule.payload.get("field")),
                value=rule.payload.get("value"),
            )
            for rule in replayed.orphaned
        ],
    )


def _discipline(tournament: Tournament, slug: str) -> Discipline:
    return store.discipline_by_slug(tournament, slug)


@router.get("/board/{discipline}/replacing", response_model=ReplacingOut)
def replacing(
    discipline: str, tournament: TournamentDep, session: SessionDep, fencer: FencerDep
) -> ReplacingOut:
    _board_access(session, tournament, fencer)
    return ReplacingOut(
        **sources.replacing(session, tournament, _discipline(tournament, discipline))
    )


@router.post("/board/{discipline}/roster", status_code=201)
def take_roster(
    discipline: str, tournament: TournamentDep, session: SessionDep, fencer: FencerDep
) -> dict[str, int]:
    _board_access(session, tournament, fencer)
    target = _discipline(tournament, discipline)
    rows = sources.take_roster(session, tournament, target)
    if not rows:
        raise HTTPException(status_code=409, detail="roster_empty")
    source = sources.load(session, tournament, target, fencer, sources.OFFICE, "", rows)
    return {"source": source.id, "rows": len(rows)}


class _Table(NamedTuple):
    rows: list[dict[str, str]]
    # the workbook's sheets, and the one the rows were read from; a CSV has none
    sheets: list[str]
    sheet: str | None


async def _bytes(file: UploadFile) -> bytes:
    data = await file.read(MAX_UPLOAD + 1)
    if len(data) > MAX_UPLOAD:
        raise HTTPException(status_code=413, detail="file_too_large")
    return data


async def _read(file: UploadFile, sheet: str | None) -> _Table:
    """The table's rows, from `sheet` of a workbook when one is named, else
    from the sheet the workbook opens on."""
    data = await _bytes(file)
    filename = file.filename or "upload.csv"
    try:
        sheets, opened = importer.workbook_sheets(filename, data)
        rows = importer.read_table(filename, data, sheet)
    except importer.UnsupportedFormatError:
        raise HTTPException(status_code=422, detail="unsupported_format") from None
    except importer.UnknownSheetError:
        raise HTTPException(status_code=422, detail="unknown_sheet") from None
    except UnicodeDecodeError, ValueError, KeyError, OSError:
        raise HTTPException(status_code=422, detail="unreadable_file") from None
    if not rows:
        raise HTTPException(status_code=422, detail="empty_table")
    return _Table(rows, sheets, sheet if sheets and sheet is not None else opened)


@router.post("/board/preview", response_model=PreviewOut)
async def preview(
    file: UploadFile,
    tournament: TournamentDep,
    session: SessionDep,
    fencer: FencerDep,
    sheet: Annotated[str | None, Form(max_length=200)] = None,
) -> PreviewOut:
    """The table's columns under their proposed roles, from the sheet asked
    for or the one the workbook opens on, and the workbook's sheets to choose
    among. Stores nothing."""
    _board_access(session, tournament, fencer)
    table = await _read(file, sheet)
    return PreviewOut(
        columns=[
            ColumnOut(header=c.header, role=c.role, samples=c.samples)
            for c in columns.guess(table.rows)
        ],
        rows=len(table.rows),
        sheets=table.sheets,
        sheet=table.sheet,
    )


@router.post("/board/{discipline}/table", status_code=201)
async def load_table(
    discipline: str,
    file: UploadFile,
    roles: Annotated[str, Form(max_length=10_000)],
    tournament: TournamentDep,
    session: SessionDep,
    fencer: FencerDep,
    surname_first: Annotated[bool, Form()] = False,
    sheet: Annotated[str | None, Form(max_length=200)] = None,
) -> dict[str, int]:
    """The table as the discipline's source, under the roles the organizer
    confirmed in the preview."""
    _board_access(session, tournament, fencer)
    target = _discipline(tournament, discipline)
    try:
        confirmed = json.loads(roles)
    except json.JSONDecodeError:
        raise HTTPException(status_code=422, detail="unknown_role") from None
    if not isinstance(confirmed, dict):
        raise HTTPException(status_code=422, detail="unknown_role")
    table = await _read(file, sheet)
    loaded = columns.rows_for(
        table.rows,
        {str(header): role for header, role in confirmed.items()},
        surname_first,
        target.kind is DisciplineKind.TEAM,
    )
    if not loaded:
        raise HTTPException(status_code=422, detail="empty_table")
    source = sources.load(
        session,
        tournament,
        target,
        fencer,
        sources.TABLE,
        _label(file.filename or "upload", table),
        loaded,
        {"roles": confirmed, "surname_first": surname_first, "sheet": table.sheet},
    )
    return {"source": source.id, "rows": len(loaded)}


def _label(filename: str, table: _Table) -> str:
    """A table source's name: its file, and the sheet it came from where the
    workbook had more than one to choose among."""
    if len(table.sheets) > 1 and table.sheet is not None:
        return f"{filename} · {table.sheet}"
    return filename


async def _events(file: UploadFile) -> list[fencingtime.Event]:
    """The Fencing Time file's events, refused where none can be loaded."""
    try:
        events = fencingtime.read(await _bytes(file))
    except fencingtime.NotFencingTimeError:
        raise HTTPException(status_code=422, detail="not_fencing_time") from None
    except fencingtime.IncompleteFileError as incomplete:
        raise HTTPException(
            status_code=422,
            detail={"code": "fencing_time_incomplete", "missing": incomplete.missing},
        ) from None
    if all(event.reason is not None for event in events):
        raise HTTPException(status_code=422, detail="no_event_to_load")
    return events


@router.post("/board/fencing-time/preview", response_model=FencingTimePreviewOut)
async def preview_fencing_time(
    file: UploadFile, tournament: TournamentDep, session: SessionDep, fencer: FencerDep
) -> FencingTimePreviewOut:
    """The file's events, each with its first rows or the reason it cannot be
    loaded. Stores nothing."""
    _board_access(session, tournament, fencer)
    return FencingTimePreviewOut(
        events=[
            FencingTimeEventOut(
                guid=event.guid,
                name=event.name,
                weapon=event.weapon,
                gender=event.gender,
                start=event.start,
                fencers=event.fencers,
                reason=event.reason,
                samples=[
                    FencingTimeRowOut(
                        place=row["place"],
                        name=row["name"],
                        club=row["club"],
                        nationality=row["nationality"],
                    )
                    for row in event.rows[:5]
                ],
            )
            for event in await _events(file)
        ]
    )


@router.post("/board/{discipline}/fencing-time", status_code=201)
async def load_fencing_time(
    discipline: str,
    file: UploadFile,
    event: Annotated[str, Form(max_length=100)],
    tournament: TournamentDep,
    session: SessionDep,
    fencer: FencerDep,
) -> dict[str, int]:
    """One event of the file as the discipline's source. The event is named by
    its guid, so a file other than the one previewed is refused rather than
    read wrongly (design add-ftx4-board-source D4)."""
    _board_access(session, tournament, fencer)
    target = _discipline(tournament, discipline)
    if target.kind is DisciplineKind.TEAM:
        raise HTTPException(status_code=422, detail="fencing_time_team_discipline")
    chosen = next((e for e in await _events(file) if e.guid == event), None)
    if chosen is None:
        raise HTTPException(status_code=422, detail="unknown_event")
    if chosen.reason is not None:
        raise HTTPException(status_code=422, detail=f"event_{chosen.reason}")
    source = sources.load(
        session,
        tournament,
        target,
        fencer,
        sources.FENCING_TIME,
        f"{file.filename or 'upload'} · {chosen.title}",
        chosen.rows,
        {"event": chosen.guid, "name": chosen.name},
    )
    return {"source": source.id, "rows": len(chosen.rows)}


@router.post("/board/{discipline}/order", status_code=201)
def order(
    discipline: str,
    data: OrderIn,
    tournament: TournamentDep,
    session: SessionDep,
    fencer: FencerDep,
) -> dict[str, int]:
    """One hand ordering of the standing (spec board-standing, The organizer
    orders by hand)."""
    _board_access(session, tournament, fencer)
    target = _discipline(tournament, discipline)
    team = target.kind is DisciplineKind.TEAM
    played = store.load(session, tournament).standings[target.slug]
    present = {e.key: e for e in (*played.placed, *played.unplaced)}
    payload: dict[str, Any] = {"op": data.op}
    if data.op == "add":
        name = " ".join((data.name or "").split())
        if not name:
            raise HTTPException(status_code=422, detail="name_required")
        key = standing.person_key(name, team)
        if key in present:
            raise HTTPException(status_code=409, detail="already_listed")
        payload |= {
            "name": name,
            "club": (data.club or "").strip() or None,
            "nationality": (data.nationality or "").strip() or None,
            "hr_id": data.hr_id,
        }
    else:
        key = data.key or ""
        if key not in present:
            raise HTTPException(status_code=404, detail="entry_not_found")
        placed_keys = [e.key for e in played.placed]
        if data.op == "place":
            payload["position"] = data.position or len(placed_keys) + 1
        elif data.op == "share":
            if key not in placed_keys:
                raise HTTPException(status_code=422, detail="not_placed")
            if data.on and placed_keys.index(key) == 0:
                raise HTTPException(status_code=422, detail="first_cannot_share")
            payload["on"] = bool(data.on)
        elif key not in placed_keys:  # unplace
            raise HTTPException(status_code=422, detail="not_placed")
    rule = store.create_rule(
        session,
        tournament,
        fencer,
        standing.ORDER,
        standing.order_target(target.slug, key),
        payload,
    )
    session.commit()
    return {"rule": rule.id}


@router.post("/board/{discipline}/drop-order", response_model=DroppedOut)
def drop_order(
    discipline: str, tournament: TournamentDep, session: SessionDep, fencer: FencerDep
) -> DroppedOut:
    """Every ordering rule of the discipline deleted at once: the undo for a
    bad afternoon of picking (design add-board D10)."""
    _board_access(session, tournament, fencer)
    dropped = store.drop_order(
        session, tournament, _discipline(tournament, discipline).slug, fencer
    )
    session.commit()
    return DroppedOut(dropped=dropped)


@router.post("/board/persons", status_code=201)
def correct_person(
    data: PersonFieldIn,
    tournament: TournamentDep,
    session: SessionDep,
    fencer: FencerDep,
    index: HRIndexDep,
) -> dict[str, int]:
    """A correction of one person, in every discipline and past every new
    source (spec board-standing, Person corrections apply everywhere)."""
    _board_access(session, tournament, fencer)
    key = data.key
    known = {p.key for p in store.load(session, tournament).persons}
    if key not in known:
        raise HTTPException(status_code=404, detail="person_not_found")
    payload: dict[str, Any] = {"field": data.field}
    if data.field == "hr_id":
        if data.value is None or data.value == "":
            payload["value"] = None
        else:
            try:
                hr_id = int(data.value)
            except ValueError:
                raise HTTPException(status_code=422, detail="hr_id_invalid") from None
            profile = index.get(hr_id)
            if profile is None:
                raise HTTPException(status_code=422, detail="hr_id_unknown")
            payload |= {"value": hr_id, "hr_name": profile.name}
    else:
        text = " ".join(str(data.value or "").split())
        if len(text) > 200:
            raise HTTPException(status_code=422, detail="too_long")
        if data.field == "name" and not text:
            raise HTTPException(status_code=422, detail="name_required")
        payload["value"] = text or None
    rule = store.create_rule(session, tournament, fencer, standing.PERSON_FIELD, key, payload)
    session.commit()
    return {"rule": rule.id}


@router.delete("/board/rules/{rule_id}", status_code=204)
def delete_rule(
    rule_id: RowId, tournament: TournamentDep, session: SessionDep, fencer: FencerDep
) -> None:
    _board_access(session, tournament, fencer)
    store.delete_rule(session, store.get_rule(session, tournament, rule_id), fencer)
    session.commit()


@router.get("/board/journal", response_model=list[JournalEntryOut])
def journal(
    tournament: TournamentDep, session: SessionDep, fencer: FencerDep
) -> list[JournalEntryOut]:
    """Board's rule journal, newest first."""
    _board_access(session, tournament, fencer)
    entries = session.execute(
        select(RuleJournalEntry, Fencer.display_name)
        .join(Rule, Rule.id == RuleJournalEntry.rule_id)
        .join(Fencer, Fencer.id == RuleJournalEntry.actor_id)
        .where(RuleJournalEntry.tournament_id == tournament.id, Rule.phase == "board")
        .order_by(RuleJournalEntry.id.desc())
    ).all()
    return [
        JournalEntryOut(
            rule_id=entry.rule_id,
            action=entry.action,
            actor=actor,
            at=entry.created_at,
            kind=str(entry.content.get("kind")),
            target=str(entry.content.get("target")),
            payload=dict(entry.content.get("payload") or {}),
        )
        for entry, actor in entries
    ]


@router.post("/board/{discipline}/publish", status_code=201)
def publish(
    discipline: str, tournament: TournamentDep, session: SessionDep, fencer: FencerDep
) -> None:
    _board_access(session, tournament, fencer)
    target = _discipline(tournament, discipline)
    if store.live_publication(session, tournament, target.id):
        return
    if not store.load(session, tournament).standings[target.slug].placed:
        raise HTTPException(status_code=409, detail="nothing_placed")
    session.add(
        BoardPublication(
            tournament_id=tournament.id, discipline_id=target.id, published_by=fencer.id
        )
    )
    session.commit()


@router.post("/board/{discipline}/withdraw", status_code=204)
def withdraw(
    discipline: str, tournament: TournamentDep, session: SessionDep, fencer: FencerDep
) -> None:
    _board_access(session, tournament, fencer)
    target = _discipline(tournament, discipline)
    now = datetime.now(UTC)
    for publication in store.live_publication(session, tournament, target.id):
        publication.withdrawn_at = now
        publication.withdrawn_by = fencer.id
    session.commit()


# the printout's columns, in the template's order (spec results-print)
_PRINT_HEADERS = ("no", "fencer", "nat", "club")


def _printout(
    session,
    tournament: Tournament,
    fencer: Fencer,
    discipline: str,
    english: bool,
    fmt: printout.PrintFormat,
) -> tuple[Discipline, list[bytes]]:
    """The discipline's placed rows typeset to `fmt`, headed in the console's
    language or in English (spec results-print). Rows come from the replayed
    standing, never from the client (design D1)."""
    _board_access(session, tournament, fencer)
    target = _discipline(tournament, discipline)
    placed = store.load(session, tournament).standings[target.slug].placed
    if not placed:
        raise HTTPException(status_code=409, detail="nothing_placed")
    locale = "en" if english else fencer.language
    team = target.kind is DisciplineKind.TEAM
    files = printout.render(
        (
            tournament.display_name,
            catalog.translate("board.print.results", locale),
            target.name or target.slug,
        ),
        [catalog.translate(f"board.print.{key}", locale) for key in _PRINT_HEADERS],
        [printout.team_row(entry) if team else printout.result_row(entry) for entry in placed],
        fmt,
        typstprint.face_for(tournament),
        team,
    )
    return target, files


@router.post("/board/{discipline}/results.pdf")
def results_pdf(
    discipline: str,
    body: ResultsPrintIn,
    tournament: TournamentDep,
    session: SessionDep,
    fencer: FencerDep,
) -> Response:
    """The standing as one A4 PDF, 35 rows to a page."""
    target, files = _printout(session, tournament, fencer, discipline, body.english, "pdf")
    filename = f"{tournament.slug}-{target.slug}-results.pdf"
    return Response(
        content=files[0],
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post("/board/{discipline}/results.png", response_model=ResultsImagesOut)
def results_png(
    discipline: str,
    body: ResultsPrintIn,
    tournament: TournamentDep,
    session: SessionDep,
    fencer: FencerDep,
) -> ResultsImagesOut:
    """The standing as PNG images of at most 50 rows, split evenly, in one
    answer so one press downloads them all (design D7). A single image keeps
    the plain name; several are numbered in standing order."""
    target, files = _printout(session, tournament, fencer, discipline, body.english, "png")
    stem = f"{tournament.slug}-{target.slug}-results"
    return ResultsImagesOut(
        files=[
            ResultsImageOut(
                filename=f"{stem}.png" if len(files) == 1 else f"{stem}-{index}.png",
                data=base64.b64encode(image).decode("ascii"),
            )
            for index, image in enumerate(files, start=1)
        ]
    )


def _results_file(session, tournament: Tournament, fencer: Fencer) -> ResultsFileOut:
    """Every discipline with a placed row, published or not, for the two files
    that cover the whole tournament (spec results-data-export)."""
    _board_access(session, tournament, fencer)
    document = resultsfile.gather(
        tournament, store.load(session, tournament), store.published_ids(session, tournament)
    )
    if not document.disciplines:
        raise HTTPException(status_code=409, detail="nothing_placed")
    return document


@router.post("/board/results.xlsx")
def results_xlsx(
    body: ResultsPrintIn, tournament: TournamentDep, session: SessionDep, fencer: FencerDep
) -> Response:
    """The standings as one workbook, a sheet per discipline, headed in the
    console's language or in English."""
    document = _results_file(session, tournament, fencer)
    return Response(
        content=resultsfile.workbook(document, "en" if body.english else fencer.language),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{tournament.slug}-results.xlsx"'},
    )


@router.get("/board/results.json", response_model=ResultsFileOut)
def results_json(
    tournament: TournamentDep, session: SessionDep, fencer: FencerDep, response: Response
) -> ResultsFileOut:
    """The standings as one document for programs, the same in every language."""
    document = _results_file(session, tournament, fencer)
    response.headers["Content-Disposition"] = (
        f'attachment; filename="{tournament.slug}-results.json"'
    )
    return document


@router.get("/results", response_model=ResultsOut)
def results(
    tournament: TournamentDep, session: SessionDep, fencer: OptionalFencerDep
) -> ResultsOut:
    """The published standings, placed rows only, nothing about registrations
    or payments (spec board-publication)."""
    require_public_or_console(session, tournament, fencer)
    return public_results(session, tournament)


@router.get("/results.csv")
def results_csv(
    tournament: TournamentDep, session: SessionDep, fencer: OptionalFencerDep
) -> Response:
    """The published standings as one CSV, under the same gate and from the
    same rows as `/results`; nothing published answers the header alone
    (spec board-publication, design add-results-csv D3, D9, D10)."""
    require_public_or_console(session, tournament, fencer)
    return Response(
        content=resultscsv.results_csv(tournament, public_results(session, tournament)),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{tournament.slug}-results.csv"'},
    )


def public_results(session, tournament: Tournament) -> ResultsOut:
    published = store.published_ids(session, tournament)
    if not published:
        return ResultsOut(disciplines=[])
    replayed = store.load(session, tournament)
    out: list[ResultDisciplineOut] = []
    for discipline in tournament.disciplines:
        if discipline.id not in published:
            continue
        placed = replayed.standings[discipline.slug].placed
        out.append(
            ResultDisciplineOut(
                slug=discipline.slug,
                name=discipline.name,
                team=discipline.kind is DisciplineKind.TEAM,
                standing=[
                    ResultEntryOut(
                        place=entry.place or 0,
                        name=entry.name,
                        club=entry.club,
                        nationality=entry.nationality,
                        country=country_code(entry.nationality),
                        hr_id=entry.hr_id,
                        members=[
                            {**member, "country": country_code(member.get("nationality"))}
                            for member in entry.members
                        ]
                        if entry.members is not None
                        else None,
                    )
                    for entry in placed
                ],
            )
        )
    return ResultsOut(disciplines=out)

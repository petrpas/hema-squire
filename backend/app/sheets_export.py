"""Google Sheets export: one worksheet per export table, with preserve/refresh
semantics.

The merge is a pure function over the existing worksheet grid and the current
roster; the SheetsClient protocol only reads and writes whole worksheets, so
the semantics live here and run identically against the in-memory test fake
and the gspread client. Per the spec: the # position and HRating/HRank always
refresh, every other cell is written only when blank (downstream manual work
wins), and deleted rows appear in no worksheet.

A column has an **identity** and a **label**. The label is rendered through
`app.i18n`, so a Czech organizer's spreadsheet reads Czech and an English
export reads English; the identity is what the merge addresses old cells by,
matching every label that column has ever carried in any locale. Without that
split, switching the export's language would read as every column being
dropped and a new one arriving — and every cell downstream staff corrected by
hand would be overwritten by a tick.
"""

import unicodedata
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Protocol

from app import exportrevenue, exportsummary, exporttables
from app.i18n import catalog
from app.models import ExtraCategory, Tournament
from app.rules import Row

FENCERS_SHEET = "Fencers"
SUMMARY_SHEET = "Summary"
# written only when the organizer ticks Include finances (design
# export-revenue D11)
REVENUE_SHEET = "Revenue"

# Worksheet names are addresses, not prose: the merge finds an existing sheet
# by its name, so renaming one with the export's language would orphan the
# organizer's own numbering. They stay put in every locale.
CATEGORY_SHEETS = {
    ExtraCategory.RENTAL: "Rentals",
    ExtraCategory.MERCH: "Merch",
    ExtraCategory.OTHER_ITEM: "Other items",
    ExtraCategory.SEMINAR: "Seminars",
    ExtraCategory.AFTERPARTY: "Afterparty",
    ExtraCategory.OTHER_ACTION: "Other programme",
}


@dataclass(frozen=True)
class Column:
    """One column of one export table.

    `refreshed` marks one that is written afresh every time rather than only
    when blank — the rating, which is what the tournament currently holds and
    never a cell to be preserved. `numeric` one whose cells go to the
    spreadsheet as numbers, so they stand right-aligned and sort by magnitude
    rather than as text.
    """

    id: str
    refreshed: bool = False
    numeric: bool = False

    @property
    def key(self) -> str:
        return f"export.column.{self.id}"


POSITION = Column("position", refreshed=True, numeric=True)
# a team discipline's worksheet only: the team a fighter's row belongs to,
# refreshed because it identifies the row and is the console's to state
TEAM = Column("team", refreshed=True)
NAME = Column("name")
NATIONALITY = Column("nat")
CLUB = Column("club")
HR_ID = Column("hr_id", numeric=True)
DISCIPLINES = Column("disciplines")
RATING = Column("rating", refreshed=True, numeric=True)
RANK = Column("rank", refreshed=True, numeric=True)
ITEMS = Column("items")
PAID = Column("paid")
# the summary's second count; its tables are headed by what they count, so
# the first column has no column of its own
UNPAID = Column("unpaid")
# the revenue's columns after its name; the count goes out as two numbers
PRICE = Column("price")
COUNT_PAID = Column("count_paid")
COUNT_ALL = Column("count_all")
TO_PAY = Column("to_pay")

FENCERS_COLUMNS = [POSITION, NAME, NATIONALITY, CLUB, HR_ID, DISCIPLINES, PAID]
DISCIPLINE_COLUMNS = [POSITION, NAME, NATIONALITY, CLUB, HR_ID, RATING, RANK, PAID]
# flat: one row per fighter, the team's number (as the position), name and paid
# on every row (spec data-export, A team discipline's worksheet is flat)
TEAM_DISCIPLINE_COLUMNS = [POSITION, TEAM, NAME, NATIONALITY, CLUB, HR_ID, RATING, RANK, PAID]
CATEGORY_COLUMNS = [POSITION, NAME, NATIONALITY, CLUB, ITEMS, PAID]


def header_for(columns: list[Column], locale: str) -> list[str]:
    return [catalog.translate(column.key, locale) for column in columns]


def _labels(column: Column) -> set[str]:
    """Every label this column carries, in every locale Squire speaks.

    An existing grid was written in one of them — or in the v1 format, whose
    headers are the English ones — and the merge has to recognise its own
    column whichever it was.
    """
    return {catalog.translate(column.key, locale) for locale in catalog.available()}


def _fold(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", (text or "").strip().lower())
    return "".join(c for c in decomposed if not unicodedata.combining(c))


def _identity(name: str, hr_id: str) -> str:
    return f"hr:{hr_id}" if hr_id else f"name:{_fold(name)}"


def _team_identity(team: str, name: str, hr_id: str) -> str:
    """A team worksheet's row: its team with its fighter, so a fighter named
    on two teams is two rows. A team whose roster names nobody is its one
    empty row (design team-export-layouts D4)."""
    fighter = _identity(name, hr_id) if (name or hr_id) else "empty"
    return f"team:{_fold(team)}|{fighter}"


def _yes_no(value: bool, locale: str) -> str:
    return catalog.translate("export.yes" if value else "export.no", locale)


def _without_paid(
    roster: list[tuple[str, dict[str, str]]],
) -> list[tuple[str, dict[str, str]]]:
    """The roster of a table of free things: the column stays, so the sheet's
    shape does not hang on a price, and its cells are empty (spec data-export,
    Export scope)."""
    return [(key, {**values, PAID.id: ""}) for key, values in roster]


def _without_written_no(existing: list[list[str]] | None) -> list[list[str]] | None:
    """A free table's grid with the "no" an earlier export wrote in its Paid
    column emptied, in whatever language it was written. The merge keeps any
    cell that is not blank, so it would otherwise stand for good; anything
    else in the column is staff's (design print-item-lists D9)."""
    if not existing:
        return existing
    header, *rows = existing
    labels = _labels(PAID)
    index = next((i for i, label in enumerate(header) if label in labels), None)
    if index is None:
        return existing
    noes = {_yes_no(False, locale) for locale in catalog.available()}
    return [
        header,
        *(
            [*row[:index], "", *row[index + 1 :]]
            if index < len(row) and str(row[index]).strip() in noes
            else row
            for row in rows
        ),
    ]


def _common_values(row: Row, locale: str) -> dict[str, str]:
    return {
        NAME.id: row.get("name") or "",
        NATIONALITY.id: row.get("nationality") or "",
        CLUB.id: row.get("club") or "",
        HR_ID.id: str(row["hr_id"]) if row.get("hr_id") is not None else "",
        PAID.id: _yes_no(bool(row.get("paid")), locale),
    }


def _fencer_values(row: Row, locale: str) -> dict[str, str]:
    return {
        **_common_values(row, locale),
        DISCIPLINES.id: ", ".join(row.get("disciplines") or []),
    }


def _discipline_values(row: Row, slug: str, locale: str) -> dict[str, str]:
    """A seeding row. The rating is read off the replayed row, so an
    organizer's correction is what the sheet carries and a re-export never
    restores a stale fetched value over a typed one.

    A team discipline's worksheet carries the same columns, because it is the
    same table: a team row states its name and its paid cell and leaves the
    fighter columns blank, and its fighters state everything but paid (spec
    export-tables, Each tab states its own columns and order).
    """
    rating = (row.get("ratings") or {}).get(slug)
    rank = (row.get("ranks") or {}).get(slug)
    return {
        **_common_values(row, locale),
        RATING.id: "" if rating is None else str(rating),
        RANK.id: "" if rank is None else str(rank),
    }


def _team_values(row: Row, slug: str, locale: str) -> dict[str, str]:
    """A row of a team discipline's flat worksheet: one fighter with the
    team's number, name and paid, or a team with no fighter yet.

    A fighter holds no registration, so the paid is the team's, entered once
    and stated on every one of its rows. The fencer who entered the team and
    its member count are the console's and are not written (spec data-export,
    A team discipline's worksheet is flat).
    """
    cells = row["_team_cells"]
    values = {column.id: "" for column in TEAM_DISCIPLINE_COLUMNS}
    if row.get("name"):
        values.update(_discipline_values(row, slug, locale))
    values[POSITION.id] = str(cells["number"])
    values[TEAM.id] = cells["name"]
    values[PAID.id] = _yes_no(cells["paid"], locale)
    return values


def _item_label(selection: dict) -> str:
    label = selection.get("name") or ""
    if selection.get("option"):
        label = f"{label} ({selection['option']})"
    qty = selection.get("qty") or 1
    return f"{label} x{qty}" if qty > 1 else label


def _category_values(row: Row, category: str, locale: str) -> dict[str, str]:
    selections = (row.get("extras") or {}).get(category) or []
    return {
        **_common_values(row, locale),
        ITEMS.id: ", ".join(_item_label(selection) for selection in selections),
    }


Cell = str | int | float


class SheetsClient(Protocol):
    def read(self, worksheet: str) -> list[list[str]] | None: ...

    def write(self, worksheet: str, grid: list[list[Cell]]) -> None: ...


def _number(text: str) -> Cell:
    """The number a cell states, or the text itself where it states none — a
    blank rating, or a cell downstream staff wrote a word into."""
    try:
        return int(text)
    except ValueError:
        pass
    try:
        return float(text)
    except ValueError:
        return text


def typed_grid(grid: list[list[str]], columns: list[Column]) -> list[list[Cell]]:
    """The merged grid as it is written: numeric columns' cells as numbers.

    The merge works in text, as the spreadsheet reads back; only the write
    types them. A number sent as a number is stored as one whatever locale the
    spreadsheet is set to, where text parsed by the spreadsheet would read
    1250.5 as a date in a Czech one.
    """
    numeric = {index for index, column in enumerate(columns) if column.numeric}
    header, *rows = grid
    return [
        list(header),
        *(
            [_number(value) if index in numeric else value for index, value in enumerate(row)]
            for row in rows
        ),
    ]


def _fencer_identity(cells: dict[str, str]) -> str:
    return _identity(cells.get(NAME.id, ""), cells.get(HR_ID.id, ""))


def _team_row_identity(cells: dict[str, str]) -> str:
    return _team_identity(cells.get(TEAM.id, ""), cells.get(NAME.id, ""), cells.get(HR_ID.id, ""))


def merge_grid(
    existing: list[list[str]] | None,
    columns: list[Column],
    roster: list[tuple[str, dict[str, str]]],
    locale: str,
    identity: Callable[[dict[str, str]], str] = _fencer_identity,
    refreshed: frozenset[str] | None = None,
    renumber: bool = True,
) -> list[list[str]]:
    """Merge the roster into the existing grid.

    `roster` is (identity, column values by column id) in export order.
    Existing rows keep their order and their non-blank cells; rows whose
    identity left the roster are dropped; new roster entries append at the
    bottom.

    A column of the existing grid is found by any label it has ever carried, so
    a grid written in the v1 format — or in another language — keeps its
    contents where the column remains, and loses them only where the column
    itself is gone.

    The position column numbers the merged grid's rows 1..n top to bottom,
    rewritten every time. It numbers the sheet as it stands, not the console's
    order: the merge keeps old rows where they are, so after a re-export the
    two can differ, and a column that skipped numbers down the sheet would
    serve nobody reading it.

    `identity` reads a row's identity from its cells by column id — the same
    function the roster's identities were made with. `refreshed` names the
    columns written afresh on this worksheet, where it differs from the
    columns' own flags; `renumber` is off where the position is a value of the
    export's rather than the sheet's numbering (a team worksheet's team
    number, design team-export-layouts D4).
    """
    fresh = refreshed if refreshed is not None else frozenset(c.id for c in columns if c.refreshed)
    header = header_for(columns, locale)
    old_header = existing[0] if existing else header
    old_rows = existing[1:] if existing else []

    positions: dict[str, int] = {}
    for column in columns:
        labels = _labels(column)
        for index, label in enumerate(old_header):
            if label in labels:
                positions[column.id] = index
                break

    def cell(row: list[str], column: Column) -> str:
        position = positions.get(column.id)
        if position is None or position >= len(row):
            return ""
        return str(row[position])

    values_by_identity = {
        key: values if not renumber else {**values, POSITION.id: ""} for key, values in roster
    }
    merged: list[list[str]] = [header]
    seen: set[str] = set()
    for old_row in old_rows:
        key = identity({column.id: cell(old_row, column) for column in columns})
        values = values_by_identity.get(key)
        if values is None or key in seen:
            continue  # withdrawn, deleted, or duplicate — gone from the export
        seen.add(key)
        merged.append(
            [
                values[column.id]
                if column.id in fresh or not cell(old_row, column).strip()
                else cell(old_row, column)
                for column in columns
            ]
        )
    for key, _ in roster:
        if key in seen:
            continue
        values = values_by_identity[key]
        merged.append([values[column.id] for column in columns])
    if renumber and POSITION in columns:
        index = columns.index(POSITION)
        for number, row in enumerate(merged[1:], start=1):
            row[index] = str(number)
    return merged


def _team_grid(existing: list[list[str]] | None) -> list[list[str]] | None:
    """A team worksheet as the merge may read it. One still in the shape that
    listed team rows with their fighters beneath — recognised by carrying no
    team column in any language — has no row that can be told by its team, so
    it is written whole, once (spec data-export, Repeat-export preservation
    semantics)."""
    if not existing:
        return existing
    labels = _labels(TEAM)
    if any(label in labels for label in existing[0]):
        return existing
    return None


def _roster(rows: list[Row], values: Callable[[Row], dict[str, str]]):
    return [
        (_identity(row.get("name") or "", str(row.get("hr_id") or "")), values(row))
        for row in rows
        if row.get("name")
    ]


def summary_label(line: exportsummary.SummaryLine, locale: str) -> str:
    """A summary line's item cell: `LSM (fronta)`, `Triko – XL`, `Triko –
    neuvedeno`. The names are the organizer's and stay as written; only the
    words Squire adds follow the export's language."""
    if line.kind == exportsummary.QUEUE:
        return catalog.translate("export.summary.queue", locale, name=line.name)
    if line.missing:
        option = catalog.translate("export.summary.missing", locale)
        return catalog.translate("export.summary.option", locale, name=line.name, option=option)
    if line.option is not None:
        return catalog.translate(
            "export.summary.option", locale, name=line.name, option=line.option
        )
    return line.name


@dataclass(frozen=True)
class FiguresBlock:
    """One table of the Summary or the Revenue: its header row, None where it
    has none, and its lines."""

    header: list[Cell] | None
    lines: list[list[Cell]]


def _figures_grid(blocks: Sequence[FiguresBlock], width: int) -> list[list[Cell]]:
    """The blocks as one worksheet, a blank row between two."""
    grid: list[list[Cell]] = []
    for block in blocks:
        if grid:
            grid.append([""] * width)
        if block.header is not None:
            grid.append(block.header)
        grid += block.lines
    return grid


def summary_blocks(tournament: Tournament, rows: list[Row], locale: str) -> list[FiguresBlock]:
    """The Summary's tables: one per group the console shows, each headed by
    what it counts and the two count columns."""
    counts: list[Cell] = [*header_for([PAID, UNPAID], locale)]
    lines = exportsummary.summary_lines(tournament, rows)
    return [
        FiguresBlock(
            [summary_group_title(category, locale), *counts],
            [[summary_label(line, locale), line.paid, line.unpaid] for line in group],
        )
        for category, group in exportsummary.summary_groups(lines)
    ]


def summary_grid(tournament: Tournament, rows: list[Row], locale: str) -> list[list[Cell]]:
    """The Summary worksheet, whole: one table per group the console shows,
    each headed by what it counts and the two count columns, a blank row
    between two. It is not merged with what the sheet held: its lines have no
    identity a cell could be kept by, and a count preserved from the last
    export would be a stale one (spec data-export, Repeat-export preservation
    semantics)."""
    return _figures_grid(summary_blocks(tournament, rows, locale), 3)


def summary_group_title(category: str, locale: str) -> str:
    """The head of one summary table: the disciplines, or the category."""
    if not category:
        return catalog.translate("export.summary.disciplines", locale)
    return catalog.translate(f"export.category.{category}", locale)


def _whole(cents: int) -> Cell:
    """An amount in cents as the number a spreadsheet sums: whole units where
    there are no cents."""
    return cents // 100 if cents % 100 == 0 else cents / 100


def revenue_block_title(key: str, locale: str) -> str:
    """The head of one revenue table: the entry fees, or the category."""
    if key == exportrevenue.ENTRY:
        return catalog.translate("export.revenue.entry", locale)
    return catalog.translate(f"export.category.{key}", locale)


def revenue_label(line: exportrevenue.RevenueLine, block: str, locale: str) -> str:
    """A revenue line's name cell. The organizer's names stay as written; the
    words Squire adds follow the export's language."""
    if line.kind == exportrevenue.TOTAL:
        name = revenue_block_title(block, locale)
        return catalog.translate("export.revenue.total", locale, name=name)
    if line.kind == exportrevenue.GRAND_TOTAL:
        return catalog.translate("export.revenue.grand_total", locale)
    if line.kind == exportrevenue.DISCOUNT:
        return catalog.translate("export.revenue.discount", locale, name=line.name)
    if line.kind == exportrevenue.FEE:
        return revenue_block_title(block, locale)
    return line.name


def reconciliation_label(line: exportrevenue.ReconciliationLine, locale: str) -> str:
    label = catalog.translate(f"export.revenue.{line.kind}", locale, count=line.count)
    if line.lane == "eur":
        return catalog.translate("export.revenue.eur", locale, label=label)
    return label


def _price_cell(line: exportrevenue.RevenueLine) -> Cell:
    """The price as a number, but a percentage as text: `-10 %` read as a
    number would be a tenth of a crown."""
    if line.price is None:
        return ""
    if line.percent:
        return f"{line.price} %"
    return line.price


def revenue_blocks(revenue: exportrevenue.Revenue, locale: str) -> list[FiguresBlock]:
    """The Revenue's tables: one per priced block, the count as two numeric
    cells, the grand total on its own, then the reconciliation."""
    columns: list[Cell] = [*header_for([PRICE, COUNT_PAID, COUNT_ALL, PAID, TO_PAY], locale)]
    blocks = [
        FiguresBlock(
            [revenue_block_title(block.key, locale), *columns],
            [
                [
                    revenue_label(line, block.key, locale),
                    _price_cell(line),
                    line.paid_count,
                    line.count,
                    line.paid,
                    line.to_pay,
                ]
                for line in block.lines
            ],
        )
        for block in revenue.blocks
    ]
    total = revenue.total
    blocks.append(
        FiguresBlock(
            None,
            [
                [
                    revenue_label(total, "", locale),
                    "",
                    total.paid_count,
                    total.count,
                    total.paid,
                    total.to_pay,
                ]
            ],
        )
    )
    blocks.append(
        FiguresBlock(
            [
                catalog.translate("export.revenue.reconciliation", locale),
                catalog.translate("export.column.amount", locale),
            ],
            [
                [
                    reconciliation_label(line, locale),
                    _whole(line.amount_cents) if line.amount_cents is not None else line.count or 0,
                ]
                for line in revenue.reconciliation
            ],
        )
    )
    return blocks


def revenue_grid(revenue: exportrevenue.Revenue, locale: str) -> list[list[Cell]]:
    """The Revenue worksheet, whole: its tables with a blank row between two.
    Written whole every time, as the Summary is (spec data-export,
    Repeat-export preservation semantics)."""
    return _figures_grid(revenue_blocks(revenue, locale), 6)


def export_to_sheets(
    tournament: Tournament,
    rows: list[Row],
    client: SheetsClient,
    locale: str,
    revenue: exportrevenue.Revenue | None = None,
    teams: Sequence[exporttables.TeamEntry] = (),
) -> dict:
    """One worksheet per export table, each carrying its table's columns and
    its table's order (spec data-export, Google Sheets export mirrors the
    export tables).

    Which tables there are is `exporttables`' answer, not this module's: the
    console's band and the spreadsheet are the same set of tables, and a
    tournament selling nothing in a category has neither a tab nor a
    worksheet.

    The one exception is the revenue, which goes only where the organizer
    ticked Include finances for this export and so handed it in. Without it, a
    Revenue worksheet an earlier export left is neither written nor cleared:
    the owner chose to leave it standing (design export-revenue D11).
    """
    written: list[str] = []
    fencers = 0
    for tab in exporttables.tabs(tournament):
        if tab.kind == exporttables.SUMMARY:
            client.write(SUMMARY_SHEET, summary_grid(tournament, rows, locale))
            written.append(SUMMARY_SHEET)
            continue
        if tab.kind == exporttables.REVENUE:
            if revenue is not None:
                client.write(REVENUE_SHEET, revenue_grid(revenue, locale))
                written.append(REVENUE_SHEET)
            continue
        table = exporttables.table_rows(rows, tab, teams)
        if tab.kind == exporttables.FENCERS:
            name, columns = FENCERS_SHEET, FENCERS_COLUMNS
            roster = _roster(table, lambda row: _fencer_values(row, locale))
            fencers = len(roster)
        elif tab.kind == exporttables.DISCIPLINE and tab.teams:
            name, columns = tab.key, TEAM_DISCIPLINE_COLUMNS
            flat = exporttables.team_fighter_rows(table)
            roster = [
                (_team_row_identity(values), values)
                for values in (_team_values(row, tab.key, locale) for row in flat)
            ]
            if tab.free:
                roster = _without_paid(roster)
            merged = merge_grid(
                _team_grid(client.read(name)),
                columns,
                roster,
                locale,
                identity=_team_row_identity,
                refreshed=frozenset({POSITION.id, TEAM.id, RATING.id, RANK.id, PAID.id}),
                renumber=False,
            )
            client.write(name, typed_grid(merged, columns))
            written.append(name)
            continue
        elif tab.kind == exporttables.DISCIPLINE:
            name, columns = tab.key, DISCIPLINE_COLUMNS
            roster = _roster(table, lambda row, slug=tab.key: _discipline_values(row, slug, locale))
        else:
            name, columns = CATEGORY_SHEETS[ExtraCategory(tab.key)], CATEGORY_COLUMNS
            roster = _roster(
                table, lambda row, category=tab.key: _category_values(row, category, locale)
            )
        existing = client.read(name)
        if tab.free:
            roster, existing = _without_paid(roster), _without_written_no(existing)
        merged = merge_grid(existing, columns, roster, locale)
        client.write(name, typed_grid(merged, columns))
        written.append(name)
    return {"worksheets": written, "fencers": fencers}


class GspreadSheetsClient:
    """Real Google Sheets access via a service account."""

    def __init__(self, credentials_path: str, spreadsheet_url: str):
        import gspread

        gc = gspread.service_account(filename=credentials_path)
        self._spreadsheet = gc.open_by_url(spreadsheet_url)

    def read(self, worksheet: str) -> list[list[str]] | None:
        import gspread

        try:
            return self._spreadsheet.worksheet(worksheet).get_all_values()
        except gspread.exceptions.WorksheetNotFound:
            return None

    def write(self, worksheet: str, grid: list[list[Cell]]) -> None:
        import gspread

        try:
            sheet = self._spreadsheet.worksheet(worksheet)
        except gspread.exceptions.WorksheetNotFound:
            sheet = self._spreadsheet.add_worksheet(
                title=worksheet, rows=max(200, len(grid) + 10), cols=len(grid[0]) + 3
            )
        sheet.clear()
        sheet.update(grid, "A1")


# A per-tournament client, or None where the tournament names no output sheet.
type SheetsClientFactory = Callable[[Tournament], GspreadSheetsClient | None]


def get_sheets_client_factory() -> SheetsClientFactory | None:
    """FastAPI dependency returning a per-tournament client factory, or None
    when Google credentials are not configured."""
    from app.config import settings

    if not settings.google_credentials_path:
        return None

    def factory(tournament: Tournament) -> GspreadSheetsClient | None:
        if not tournament.output_sheet_url:
            return None
        return GspreadSheetsClient(settings.google_credentials_path, tournament.output_sheet_url)

    return factory


# Keyed on the credentials path, because the file does not change under a
# running server and the address is read on a request path. The path itself is
# the key rather than a bare flag, so a test that points the setting at another
# file is answered from that file and not from the first one read.
_SERVICE_ACCOUNTS: dict[str, str | None] = {}


def _client_email(credentials_path: str) -> str | None:
    """The address a service-account credentials file acts as, or None where
    the file is missing, unreadable, or not one.

    A file that cannot be read is not an error here: it is the same state as no
    credentials at all, which the console already has something to say about.
    Raising instead would turn a deployment that was never configured into a
    500 on a read the organizer cannot act on.
    """
    if credentials_path in _SERVICE_ACCOUNTS:
        return _SERVICE_ACCOUNTS[credentials_path]
    import json
    from pathlib import Path

    email: str | None = None
    try:
        loaded = json.loads(Path(credentials_path).read_text(encoding="utf-8"))
    except OSError, ValueError:
        loaded = None
    if isinstance(loaded, dict):
        found = loaded.get("client_email")
        if isinstance(found, str) and found:
            email = found
    _SERVICE_ACCOUNTS[credentials_path] = email
    return email


def service_account_email() -> str | None:
    """The address the Sheets export writes as, for the console to state.

    An organizer has to share their spreadsheet with this address for writing:
    the service account is its own identity, and the organizer's own access to
    the document grants it nothing. It is read from the credentials the export
    actually uses rather than configured a second time, so that the address the
    console states and the address that opens the spreadsheet cannot disagree.
    """
    from app.config import settings

    if not settings.google_credentials_path:
        return None
    return _client_email(settings.google_credentials_path)

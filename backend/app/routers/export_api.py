from collections.abc import Callable, Sequence
from typing import Annotated

from fastapi import APIRouter, Body, Depends, HTTPException, Response

from app import (
    export_json,
    exportrevenue,
    exportsummary,
    exporttables,
    fencingtime_export,
    hr_sync,
    qualification,
    rosterprint,
    rules,
    sheet,
    sheets_export,
    typstprint,
)
from app.auth import require_console_access, require_published, require_role
from app.i18n import catalog
from app.models import DisciplineCriterion, ExtraItem, Role, Tournament
from app.routers.tournaments import FencerDep, SessionDep, TournamentDep
from app.schemas import (
    CriterionOut,
    ExportBandTabOut,
    ExportPrintIn,
    ExportPrintTableIn,
    ExportReconciliationLineOut,
    ExportRevenueBlockOut,
    ExportRevenueLineOut,
    ExportRevenueOut,
    ExportRosterIn,
    ExportSheetConfigOut,
    ExportSummaryLineOut,
    ExportSummaryOut,
    ExportTableOut,
    FencingTimeEventOut,
    FencingTimeExportIn,
)

router = APIRouter(prefix="/api/tournaments", tags=["export"])

SheetsFactoryDep = Annotated[
    sheets_export.SheetsClientFactory | None,
    Depends(sheets_export.get_sheets_client_factory),
]


@router.get("/{slug}/export/json")
def export_tournament(tournament: TournamentDep, session: SessionDep, fencer: FencerDep):
    require_console_access(session, tournament, fencer)
    require_published(tournament)
    return export_json.export_tournament(session, tournament)


@router.get("/{slug}/export/tables", response_model=list[ExportBandTabOut])
def export_tabs(
    tournament: TournamentDep, session: SessionDep, fencer: FencerDep
) -> list[ExportBandTabOut]:
    """The band of tables this tournament exports: the fencer list, its
    individual disciplines, and the extra-item categories it offers something
    in. Derived from the tournament, so a category it sells nothing in is
    absent rather than empty.

    Each tab carries how many it lists, counted over the replayed rows by the
    same narrowing its table applies."""
    require_console_access(session, tournament, fencer)
    require_published(tournament)
    base = sheet.base_rows(session, tournament)
    replayed, _ = rules.replay(
        base, rules.active_rules(session, tournament), sheet.rating_lookup(session, tournament)
    )
    rows = list(replayed.values())
    teams = exporttables.team_entries(session, tournament)
    band: list[ExportBandTabOut] = []
    for tab in exporttables.tabs(tournament):
        count, queued = exporttables.tab_counts(rows, tab, teams)
        band.append(ExportBandTabOut(**tab.__dict__, count=count, queued=queued))
    return band


@router.get("/{slug}/export/table", response_model=ExportTableOut)
def export_table(
    tournament: TournamentDep,
    session: SessionDep,
    fencer: FencerDep,
    # the fencer table is the band's first tab, and what an address naming no
    # table means
    kind: str = exporttables.FENCERS,
    key: str = "",
):
    """One table of the band: the replayed fencer table narrowed to the tab and
    in the tab's order.

    Each row keeps `disciplines` and `substitute_for`, so a discipline tab
    draws its capacity line — seated above, queued below — without a second
    query."""
    require_console_access(session, tournament, fencer)
    require_published(tournament)
    tab = exporttables.find_tab(tournament, kind, key)
    # the summary and the revenue are tabs but not fencer tables; their lines
    # are read at `/export/summary` and `/export/revenue`
    if tab is None or tab.kind in (exporttables.SUMMARY, exporttables.REVENUE):
        raise HTTPException(status_code=404, detail="unknown_export_table")
    base = sheet.base_rows(session, tournament)
    replayed, _ = rules.replay(
        base, rules.active_rules(session, tournament), sheet.rating_lookup(session, tournament)
    )
    rows = exporttables.table_rows(
        list(replayed.values()), tab, exporttables.team_entries(session, tournament)
    )
    if tab.kind != exporttables.DISCIPLINE:
        return ExportTableOut(**tab.__dict__, rows=rows)
    # counted over the tab's fighters as listed, unfiltered — the switch is the
    # reader's and never reaches a count — and once per profile, so a fighter
    # on two teams is one fighter waiting
    bound = {
        hr_id
        for row in rows
        if row.get("_team") is None and (hr_id := row.get("hr_id")) is not None
    }
    coverage = hr_sync.snapshot_coverage(session, tournament)
    discipline = next(d for d in exporttables.band_disciplines(tournament) if d.slug == tab.key)
    code = discipline.taxonomy_code
    keyword = hr_sync.category_keyword(tournament, code)
    conditions = qualification.in_force(tournament, discipline)
    failing, accepted = _judge(
        rows,
        discipline.slug,
        conditions,
        lambda hr_id: coverage.asked_for(hr_id, code, keyword),
    )
    return ExportTableOut(
        **tab.__dict__,
        rows=rows,
        ratings_fetched_at=coverage.taken_at,
        ratings_missing=coverage.missing(bound, code, keyword),
        qualification=[CriterionOut.model_validate(c) for c in conditions],
        qualification_failing=failing,
        qualification_accepted=accepted,
    )


def _judge(
    rows: list[dict],
    slug: str,
    conditions: Sequence[DisciplineCriterion],
    asked: Callable[[int], bool],
) -> tuple[int, int]:
    """Attach to each row of a discipline tab its judgement against the
    discipline's HEMA Ratings conditions, and count the rows that fail and are
    not accepted, and those accepted (spec qualification-check).

    Only where such a condition is in force: free text is never judged, and a
    team discipline never carries a measurable condition. The counts are over
    the rows as listed — seated and queued, unfiltered by the reader's switch.
    The judgement stays on this answer alone: the clipboard, the spreadsheet
    and the print read their own fields (design check-qualification-criteria
    D1)."""
    if not any(c.kind in qualification.RATINGS_KINDS for c in conditions):
        return 0, 0
    failing = accepted = 0
    for row in rows:
        if row.get("_team") is not None:
            continue
        hr_id = row.get("hr_id")
        judgement = qualification.qualify(row, slug, conditions, hr_id is not None and asked(hr_id))
        failed = list(judgement.failed) if isinstance(judgement, qualification.Fails) else []
        is_accepted = bool(failed) and slug in (row.get("qualification_accepted") or [])
        row["qualification"] = {
            "state": (
                "waiting"
                if isinstance(judgement, qualification.Waiting)
                else "fails"
                if failed
                else "meets"
            ),
            "failed": failed,
            "accepted": is_accepted,
        }
        if is_accepted:
            accepted += 1
        elif failed:
            failing += 1
    return failing, accepted


@router.get("/{slug}/export/summary", response_model=ExportSummaryOut)
def export_summary(
    tournament: TournamentDep, session: SessionDep, fencer: FencerDep
) -> ExportSummaryOut:
    """The Summary tab: how many of each discipline and item the tournament
    offers, paid and unpaid, counted over the replayed rows."""
    require_console_access(session, tournament, fencer)
    require_published(tournament)
    base = sheet.base_rows(session, tournament)
    replayed, _ = rules.replay(
        base, rules.active_rules(session, tournament), sheet.rating_lookup(session, tournament)
    )
    lines = exportsummary.summary_lines(tournament, list(replayed.values()))
    return ExportSummaryOut(lines=[ExportSummaryLineOut(**line.__dict__) for line in lines])


@router.get("/{slug}/export/revenue", response_model=ExportRevenueOut)
def export_revenue(
    tournament: TournamentDep, session: SessionDep, fencer: FencerDep
) -> ExportRevenueOut:
    """The Revenue tab: what each discipline, item and discount has brought
    in and has still to bring, priced over the replayed rows, and the paid
    figure reconciled with the payment journal. It only reads."""
    require_console_access(session, tournament, fencer)
    require_published(tournament)
    base = sheet.base_rows(session, tournament)
    replayed, _ = rules.replay(
        base, rules.active_rules(session, tournament), sheet.rating_lookup(session, tournament)
    )
    revenue = exportrevenue.revenue(
        tournament,
        list(replayed.values()),
        exportrevenue.tournament_registrations(session, tournament),
    )
    return ExportRevenueOut(
        local_currency=tournament.local_currency,
        blocks=[
            ExportRevenueBlockOut(
                key=block.key,
                lines=[ExportRevenueLineOut(**line.__dict__) for line in block.lines],
            )
            for block in revenue.blocks
        ],
        total=ExportRevenueLineOut(**revenue.total.__dict__),
        reconciliation=[
            ExportReconciliationLineOut(**line.__dict__) for line in revenue.reconciliation
        ],
    )


# each printed list's columns, in the order a row states them (spec
# roster-print). A client always sends the full width; what a list has no use
# for is left out here (design print-item-lists D2)
_DISCIPLINE_PRINT = ("position", "name", "nat", "club", "hr_id", "rank", "paid")
_TEAM_PRINT = ("position", "team", "name", "nat", "club", "hr_id", "rank", "paid")
_FENCERS_PRINT = ("position", "name", "nat", "club", "hr_id", "disciplines", "paid")
_CATEGORY_PRINT = ("position", "name", "nat", "club", "items", "paid")
# the answer column stands where a category's items do
_SEMINAR_PRINT = ("position", "name", "nat", "club", "answer", "paid")
_ROSTER_MEDIA = {"pdf": "application/pdf", "png": "image/png"}


def _printed_list(
    tournament: Tournament,
    tab: exporttables.Tab,
    item_id: int | None,
    sent: ExportRosterIn | ExportPrintTableIn,
    locale: str,
) -> rosterprint.PrintedList:
    """One list as it is typeset: the rows as sent, under the title and the
    headings the tab, or the seminar, has in `locale`."""
    seminar: ExtraItem | None = None
    if tab.lists:
        if item_id is None:
            raise HTTPException(status_code=422, detail="roster_item")
        listed = next((entry for entry in tab.lists if entry.item_id == item_id), None)
        seminar = next((item for item in tournament.extra_items if item.id == item_id), None)
        if listed is None or seminar is None:
            raise HTTPException(status_code=404, detail="unknown_export_table")
        columns, name, free = _SEMINAR_PRINT, listed.name, listed.free
    elif item_id is not None:
        raise HTTPException(status_code=422, detail="roster_item")
    elif tab.kind == exporttables.FENCERS:
        columns, free = _FENCERS_PRINT, tab.free
        name = catalog.translate("export.tab.fencers", locale)
    elif tab.kind == exporttables.CATEGORY:
        columns, free = _CATEGORY_PRINT, tab.free
        name = catalog.translate(f"export.category.{tab.key}", locale)
    else:
        columns, name, free = _TEAM_PRINT if tab.teams else _DISCIPLINE_PRINT, tab.label, tab.free
    # a stale client sending the other kind's width would misprint every
    # column after the first; refuse it rather than typeset it
    if any(len(row) != len(columns) for row in sent.rows):
        raise HTTPException(status_code=422, detail="roster_width")

    def heading(column: str) -> str:
        if column == "answer":
            if seminar is not None and seminar.option_label:
                return seminar.option_label
            return catalog.translate("export.roster.quantity", locale)
        # only a discipline's list calls the people on it fencers
        if column == "name" and tab.kind != exporttables.DISCIPLINE:
            column = "person"
        return catalog.translate(f"export.roster.{column}", locale)

    dropped = {"paid"} if free else set()
    if seminar is not None and not seminar.takes_option and seminar.max_qty <= 1:
        dropped.add("answer")
    return rosterprint.PrintedList(
        title=f"{tournament.display_name} — {name}",
        columns=list(columns),
        headers=[heading(column) for column in columns],
        rows=sent.rows,
        # with no capacity line the rule falls under the last row, as
        # hema-agent drew it where no limit was set
        last_in=sent.line_after if sent.line_after is not None else len(sent.rows),
        kind="team" if tab.teams else "list",
        team_starts=sent.team_starts if tab.teams else [],
    ).without(dropped)


def _printed_figures(title: str, blocks: list[sheets_export.FiguresBlock]):
    return rosterprint.PrintedFigures(
        title=title,
        blocks=[
            rosterprint.PrintedBlock(
                header=None if block.header is None else [str(cell) for cell in block.header],
                rows=[[str(cell) for cell in line] for line in block.lines],
            )
            for block in blocks
        ],
    )


@router.post("/{slug}/export/roster.{fmt}")
def export_roster(
    tournament: TournamentDep,
    session: SessionDep,
    fencer: FencerDep,
    fmt: rosterprint.RosterFormat,
    body: ExportRosterIn,
) -> Response:
    """A discipline tab, an item category tab or one seminar typeset to PDF or
    PNG.

    The rows are the ones the tab displays, sent as the copy sends them, so
    the order, the switch and a corrected rating stay facts of the tab alone
    (design roster-print D1). The server checks only that the table is one of
    this tournament's, which names the title, and states the headers in the
    console's language or in English."""
    require_console_access(session, tournament, fencer)
    require_published(tournament)
    if body.category is not None:
        kind, key = exporttables.CATEGORY, body.category.value
    else:
        kind, key = exporttables.DISCIPLINE, body.discipline or ""
    tab = exporttables.find_tab(tournament, kind, key)
    if tab is None:
        raise HTTPException(status_code=404, detail="unknown_export_table")
    locale = "en" if body.english else fencer.language
    printed = _printed_list(tournament, tab, body.item, body, locale)
    content = rosterprint.render([printed], fmt, typstprint.face_for(tournament))
    filename = f"{tournament.slug}-{tab.key}.{fmt}"
    return Response(
        content=content,
        media_type=_ROSTER_MEDIA[fmt],
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post("/{slug}/export/tables.pdf")
def export_tables_pdf(
    tournament: TournamentDep,
    session: SessionDep,
    fencer: FencerDep,
    body: ExportPrintIn,
) -> Response:
    """Several export tables as one PDF, each from a new page (spec
    roster-print, Every table prints as one PDF).

    The lists' rows are the console's, as a single roster's are. The summary
    and the revenue have no state of the reader's, so they are composed here,
    from what their worksheets are written from. Whatever order the lists
    arrive in, they are printed in the band's."""
    require_console_access(session, tournament, fencer)
    require_published(tournament)
    locale = "en" if body.english else fencer.language
    band = exporttables.tabs(tournament)
    placed: dict[tuple[int, int], rosterprint.PrintedList] = {}
    for sent in body.tables:
        index = next(
            (i for i, tab in enumerate(band) if (tab.kind, tab.key) == (sent.kind, sent.key)), None
        )
        if index is None:
            raise HTTPException(status_code=404, detail="unknown_export_table")
        printed = _printed_list(tournament, band[index], sent.item, sent, locale)
        items = [entry.item_id for entry in band[index].lists]
        place = (index, items.index(sent.item) if sent.item is not None else 0)
        if place in placed:
            raise HTTPException(status_code=422, detail="repeated_export_table")
        placed[place] = printed
    tables: list[rosterprint.PrintedList | rosterprint.PrintedFigures] = [
        placed[place] for place in sorted(placed)
    ]
    if body.summary or body.finances:
        replayed, _ = rules.replay(
            sheet.base_rows(session, tournament),
            rules.active_rules(session, tournament),
            sheet.rating_lookup(session, tournament),
        )
        rows = list(replayed.values())
        if body.summary:
            name = catalog.translate("export.tab.summary", locale)
            tables.append(
                _printed_figures(
                    f"{tournament.display_name} — {name}",
                    sheets_export.summary_blocks(tournament, rows, locale),
                )
            )
        if body.finances:
            revenue = exportrevenue.revenue(
                tournament, rows, exportrevenue.tournament_registrations(session, tournament)
            )
            name = catalog.translate("export.tab.revenue", locale)
            tables.append(
                _printed_figures(
                    f"{tournament.display_name} — {name} ({tournament.local_currency.value})",
                    sheets_export.revenue_blocks(revenue, locale),
                )
            )
    content = rosterprint.render(tables, "pdf", typstprint.face_for(tournament))
    return Response(
        content=content,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{tournament.slug}-export.pdf"'},
    )


@router.get("/{slug}/export/fencing-time", response_model=list[FencingTimeEventOut])
def fencing_time_events(
    tournament: TournamentDep, session: SessionDep, fencer: FencerDep
) -> list[FencingTimeEventOut]:
    """The disciplines a Fencing Time file can hold, each with the weapon
    offered for it."""
    require_console_access(session, tournament, fencer)
    require_published(tournament)
    return [
        FencingTimeEventOut(
            slug=discipline.slug,
            name=discipline.name or discipline.slug,
            weapon=fencingtime_export.default_weapon(discipline),
        )
        for discipline in exporttables.individual_disciplines(tournament)
    ]


@router.post("/{slug}/export/fencing-time")
def export_fencing_time(
    tournament: TournamentDep,
    session: SessionDep,
    fencer: FencerDep,
    body: FencingTimeExportIn,
) -> Response:
    """The tournament's individual disciplines as one Fencing Time file, under
    the tabs' active-only switch (spec fencing-time-export). A discipline the
    body states no weapon for takes the one offered."""
    require_console_access(session, tournament, fencer)
    require_published(tournament)
    replayed, _ = rules.replay(
        sheet.base_rows(session, tournament),
        rules.active_rules(session, tournament),
        sheet.rating_lookup(session, tournament),
    )
    try:
        content = fencingtime_export.export(
            tournament, list(replayed.values()), body.active, body.weapons
        )
    except fencingtime_export.NobodyToExportError:
        raise HTTPException(status_code=409, detail="nobody_to_export") from None
    return Response(
        content=content,
        media_type="application/octet-stream",
        headers={"Content-Disposition": f'attachment; filename="{tournament.slug}.ftx4"'},
    )


@router.get("/{slug}/export/sheet-config", response_model=ExportSheetConfigOut)
def export_sheet_config(
    tournament: TournamentDep, session: SessionDep, fencer: FencerDep
) -> ExportSheetConfigOut:
    """What the Export rail must know before a first export can succeed:
    whether this server holds Google credentials, the address they act as, and
    where this tournament currently writes.

    Not gated on publication, unlike the export itself. Naming the destination
    is preparation, and an organizer does it while the tournament is still a
    draft; refusing the read until publication would put the procedure out of
    reach exactly when it is being followed.

    The address is operational, not secret — it opens nothing without the
    private key — but it is stated only to an account with console access, as
    every other read of this tournament's console is."""
    require_console_access(session, tournament, fencer)
    email = sheets_export.service_account_email()
    return ExportSheetConfigOut(
        configured=email is not None,
        service_account=email,
        output_sheet_url=tournament.output_sheet_url,
    )


@router.post("/{slug}/export/sheet")
def export_sheet(
    tournament: TournamentDep,
    session: SessionDep,
    fencer: FencerDep,
    factory: SheetsFactoryDep,
    english: bool = False,
    finances: bool = False,
):
    """Write the export tables to the organizer's spreadsheet.

    `english` is the tick the console offers an organizer whose own language is
    not English: it governs what leaves — the headers and the yes/no values —
    and nothing on screen. `finances` is the Include finances tick: only with
    it does the Revenue worksheet carry money to a workbook shared with staff,
    and without it a Revenue worksheet an earlier export left is not touched
    (design export-revenue D11)."""
    require_console_access(session, tournament, fencer)
    require_published(tournament)
    if factory is None:
        raise HTTPException(status_code=503, detail="sheets_not_configured")
    client = factory(tournament)
    if client is None:
        raise HTTPException(status_code=422, detail="output_sheet_url_not_set")
    base = sheet.base_rows(session, tournament)
    rows, _ = rules.replay(
        base, rules.active_rules(session, tournament), sheet.rating_lookup(session, tournament)
    )
    locale = "en" if english else fencer.language
    revenue = (
        exportrevenue.revenue(
            tournament,
            list(rows.values()),
            exportrevenue.tournament_registrations(session, tournament),
        )
        if finances
        else None
    )
    return sheets_export.export_to_sheets(
        tournament,
        list(rows.values()),
        client,
        locale,
        revenue,
        exporttables.team_entries(session, tournament),
    )


@router.post("/restore", status_code=201)
def restore_tournament(session: SessionDep, fencer: FencerDep, data: Annotated[dict, Body()]):
    """Recreate a tournament from a canonical JSON export; the caller becomes
    its organizer. Admin only: a restore rejoins existing accounts by address,
    which is recovery work, not an organizer's."""
    require_role(fencer, Role.ADMIN)
    tournament = export_json.restore_tournament(session, data, fencer)
    return {"slug": tournament.slug}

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
from app.models import DisciplineCriterion, DisciplineKind, Role
from app.routers.tournaments import FencerDep, SessionDep, TournamentDep
from app.schemas import (
    CriterionOut,
    ExportBandTabOut,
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


# the roster's columns, in the template's order (spec roster-print)
_ROSTER_HEADERS = ("position", "name", "nat", "club", "hr_id", "rank", "paid")
_TEAM_ROSTER_HEADERS = ("position", "team", "name", "nat", "club", "hr_id", "rank", "paid")
_ROSTER_MEDIA = {"pdf": "application/pdf", "png": "image/png"}


@router.post("/{slug}/export/roster.{fmt}")
def export_roster(
    tournament: TournamentDep,
    session: SessionDep,
    fencer: FencerDep,
    fmt: rosterprint.RosterFormat,
    body: ExportRosterIn,
) -> Response:
    """A discipline tab's roster typeset to PDF or PNG.

    The rows are the ones the tab displays, sent as the copy sends them, so
    the order, the switch and a corrected rating stay facts of the tab alone
    (design roster-print D1). The server checks only that the discipline is one
    of this tournament's — a team discipline included, whose tab typesets the
    teams and their fighters exactly as it shows them — which names the title,
    and states the headers in the console's language or in English."""
    require_console_access(session, tournament, fencer)
    require_published(tournament)
    discipline = next(
        (d for d in exporttables.band_disciplines(tournament) if d.slug == body.discipline),
        None,
    )
    if discipline is None:
        raise HTTPException(status_code=404, detail="unknown_export_table")
    is_team = discipline.kind is DisciplineKind.TEAM
    keys = _TEAM_ROSTER_HEADERS if is_team else _ROSTER_HEADERS
    # a stale client sending the other kind's width would misprint every
    # column after the first; refuse it rather than typeset it
    if any(len(row) != len(keys) for row in body.rows):
        raise HTTPException(status_code=422, detail="roster_width")
    locale = "en" if body.english else fencer.language
    headers = [catalog.translate(f"export.roster.{key}", locale) for key in keys]
    # with no capacity line the rule falls under the last row, as hema-agent
    # drew it where no limit was set
    last_in = body.line_after if body.line_after is not None else len(body.rows)
    content = rosterprint.render(
        f"{tournament.display_name} — {discipline.name or discipline.slug}",
        headers,
        body.rows,
        last_in,
        fmt,
        typstprint.face_for(tournament),
        template="team" if is_team else "discipline",
        team_starts=body.team_starts if is_team else None,
    )
    filename = f"{tournament.slug}-{discipline.slug}.{fmt}"
    return Response(
        content=content,
        media_type=_ROSTER_MEDIA[fmt],
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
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

"""The floor's HTTP surface (specs floor-roster, floor-setup, floor-console).

Every endpoint stands behind the console gate. Reads stay open on a draft;
writes are refused there, as every write of a tournament's data is
(`require_published`). A discipline-less event has no floor and answers 404.
"""

import hashlib
from dataclasses import asdict
from datetime import UTC, datetime

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel

from app.auth import require_console_access, require_published
from app.errors import FieldValidationError
from app.floor import checkin, officiating, people, planning, progress, setup, steps
from app.floor.adapters.office import (
    FencerDep,
    SessionDep,
    TournamentDep,
    has_floor,
    setup_facts,
)
from app.floor.datasheet import roster
from app.floor.engine.model import Result
from app.floor.models import FloorPin
from app.floor.roster import FloorDiscipline
from app.floor.schemas import (
    AskIn,
    ChooseIn,
    CloseImpactOut,
    DayIO,
    DeskOut,
    EntryKeyIn,
    FloorPersonRefOut,
    FloorPlanStateOut,
    FloorRosterOut,
    FloorSetupDisciplineOut,
    FloorSetupOut,
    FloorSummaryOut,
    FormatIn,
    LineupIn,
    LocalPersonIn,
    LocalPersonOut,
    OfficialIn,
    ParamsIO,
    PersonKeyIn,
    PinIn,
    PinOut,
    PisteIn,
    PreferencesIO,
    ReopenPreviewOut,
    RowId,
    ScopeIO,
    SkeletonIn,
    SkeletonOut,
    TodayOut,
    VariantsOut,
)

router = APIRouter(prefix="/api/tournaments", tags=["floor"])

TABS = ("setup", "data", "plan", "today", "checkin", "pools", "bracket", "results")


def _floor(tournament: TournamentDep) -> None:
    """After the console gate, which every handler calls itself so the tenant
    sweep (`tests/test_tenant_isolation.py`) finds it."""
    if not has_floor(tournament):
        raise HTTPException(status_code=404, detail="floor_not_found")


@router.get("/{slug}/floor/roster", response_model=FloorRosterOut)
def floor_roster(
    tournament: TournamentDep, session: SessionDep, fencer: FencerDep
) -> FloorRosterOut:
    """The tournament's seated entrants as the floor reads them: behind the
    gate `GET /export/tables` stands behind."""
    require_console_access(session, tournament, fencer)
    require_published(tournament)
    return FloorRosterOut.model_validate(asdict(roster(session, tournament)))


@router.get("/{slug}/floor/setup", response_model=FloorSetupOut)
def floor_setup(tournament: TournamentDep, session: SessionDep, fencer: FencerDep) -> FloorSetupOut:
    """Every Setup section with its defaults, and who an official may be
    linked to."""
    require_console_access(session, tournament, fencer)
    _floor(tournament)
    facts = setup_facts(tournament)
    persons = roster(session, tournament).persons
    names = {person.key: person.name for person in persons}
    return FloorSetupOut(
        disciplines=[
            FloorSetupDisciplineOut(
                id=d.id,
                slug=d.slug,
                name=d.name,
                kind=d.kind,
                weapon=d.weapon,
                team_min=d.team_min,
            )
            for d in facts.disciplines
        ],
        persons=[
            FloorPersonRefOut(key=p.key, name=p.name)
            for p in sorted(persons, key=lambda p: p.name.casefold())
        ],
        scope=setup.read_scope(session, facts.id),
        days=setup.read_days(session, facts),
        pistes=setup.read_pistes(session, facts.id),
        formats=setup.read_formats(session, facts),
        officials=setup.read_officials(session, facts.id, names),
        params=setup.read_params(session, facts.id),
        preferences=setup.read_preferences(session, facts.id),
    )


def _writable(tournament: TournamentDep) -> setup.Tournament:
    _floor(tournament)
    require_published(tournament)
    return setup_facts(tournament)


@router.put("/{slug}/floor/setup/scope", status_code=204)
def save_scope(
    scope: ScopeIO, tournament: TournamentDep, session: SessionDep, fencer: FencerDep
) -> None:
    require_console_access(session, tournament, fencer)
    setup.save_scope(session, _writable(tournament).id, scope)
    session.commit()


@router.put("/{slug}/floor/setup/days", status_code=204)
def save_days(
    days: list[DayIO], tournament: TournamentDep, session: SessionDep, fencer: FencerDep
) -> None:
    require_console_access(session, tournament, fencer)
    setup.save_days(session, _writable(tournament), days)
    session.commit()


@router.put("/{slug}/floor/setup/pistes", status_code=204)
def save_pistes(
    pistes: list[PisteIn], tournament: TournamentDep, session: SessionDep, fencer: FencerDep
) -> None:
    require_console_access(session, tournament, fencer)
    setup.save_pistes(session, _writable(tournament), pistes)
    session.commit()


@router.put("/{slug}/floor/setup/formats", status_code=204)
def save_formats(
    formats: list[FormatIn], tournament: TournamentDep, session: SessionDep, fencer: FencerDep
) -> None:
    require_console_access(session, tournament, fencer)
    setup.save_formats(session, _writable(tournament), formats)
    session.commit()


@router.put("/{slug}/floor/setup/officials", status_code=204)
def save_officials(
    officials: list[OfficialIn], tournament: TournamentDep, session: SessionDep, fencer: FencerDep
) -> None:
    require_console_access(session, tournament, fencer)
    facts = _writable(tournament)
    names = {person.key: person.name for person in roster(session, tournament).persons}
    setup.save_officials(session, facts, officials, names)
    session.commit()


@router.put("/{slug}/floor/setup/params", status_code=204)
def save_params(
    params: ParamsIO, tournament: TournamentDep, session: SessionDep, fencer: FencerDep
) -> None:
    require_console_access(session, tournament, fencer)
    setup.save_params(session, _writable(tournament).id, params)
    session.commit()


@router.put("/{slug}/floor/setup/preferences", status_code=204)
def save_preferences(
    preferences: PreferencesIO, tournament: TournamentDep, session: SessionDep, fencer: FencerDep
) -> None:
    """The plan's preferences, edited on the `plan` tab (spec floor-plan)."""
    require_console_access(session, tournament, fencer)
    setup.save_preferences(session, _writable(tournament).id, preferences)
    session.commit()


@router.get("/{slug}/floor/summary", response_model=FloorSummaryOut)
def floor_summary(
    tournament: TournamentDep, session: SessionDep, fencer: FencerDep
) -> FloorSummaryOut:
    """The band's badges and the default tab's input (design D6). Each later
    floor change adds its tab's waiting conditions here."""
    require_console_access(session, tournament, fencer)
    _floor(tournament)
    missing = setup.setup_missing(session, setup_facts(tournament))
    badges: dict[str, bool] = dict.fromkeys(TABS, False)
    # what the skeleton leaves open is the Plan tab's (design add-plan-workbench D4)
    badges["setup"] = any(not setup.is_skeleton_code(code) for code in missing)
    published = planning.published(session, tournament.id) is not None
    # a working version waits to be published
    badges["plan"] = (
        any(setup.is_skeleton_code(code) for code in missing)
        or planning.working(session, tournament.id) is not None
        or officiating.unfilled(session, tournament.id) > 0
    )
    badges["checkin"] = bool(checkin.waiting(session, setup_facts(tournament), datetime.now(UTC)))
    return FloorSummaryOut(
        plan_published=published,
        badges=badges,
        setup_missing=missing,
        plan_schedule=setup.read_scope(session, tournament.id).plan_schedule,
    )


# ------------------------------------------------------------ the plan
# (spec floor-plan)


def _context(session: SessionDep, tournament: TournamentDep) -> planning.Context:
    try:
        return planning.build(session, setup_facts(tournament), roster(session, tournament))
    except planning.SkeletonIncomplete as missing:
        raise HTTPException(
            status_code=409, detail={"reason": "skeleton_incomplete", "missing": missing.missing}
        ) from None
    except planning.SetupIncomplete as missing:
        raise HTTPException(
            status_code=409, detail={"reason": "setup_incomplete", "missing": missing.missing}
        ) from None


def _pin_out(row: FloorPin) -> PinOut:
    return PinOut.model_validate(
        {"id": row.id, "kind": row.kind, "target": row.target, "value": row.value, "gate": row.gate}
    )


@router.get("/{slug}/floor/plan", response_model=FloorPlanStateOut)
def floor_plan(
    tournament: TournamentDep, session: SessionDep, fencer: FencerDep
) -> FloorPlanStateOut:
    """The working and published versions, their difference, the pins, what
    stands in the way of publishing, and sensitivity."""
    require_console_access(session, tournament, fencer)
    _floor(tournament)
    facts = setup_facts(tournament)
    pins = [_pin_out(row) for row in planning.pins(session, facts.id)]
    try:
        context = planning.build(session, facts, roster(session, tournament))
    except planning.SkeletonIncomplete as missing:
        # the Plan tab still shows the skeleton, with these named beside its rows
        return FloorPlanStateOut(
            working=None,
            published=None,
            history=[],
            diff=[],
            pins=pins,
            obstacles=[],
            sensitivity=None,
            setup_missing=[],
            skeleton_missing=missing.missing,
        )
    except planning.SetupIncomplete as missing:
        return FloorPlanStateOut(
            working=None,
            published=None,
            history=[],
            diff=[],
            pins=pins,
            obstacles=[],
            sensitivity=None,
            setup_missing=missing.missing,
        )
    work = planning.working(session, facts.id)
    return FloorPlanStateOut.model_validate(
        {
            "working": planning.stored_json(session, context, work),
            "published": planning.stored_json(
                session, context, planning.published(session, facts.id)
            ),
            "history": [p.version for p in planning.history(session, facts.id)],
            "diff": [
                {"activity": c.activity, "kind": c.kind, "before": c.before, "after": c.after}
                for c in planning.diff(session, context, facts.id)
            ],
            "pins": pins,
            "obstacles": planning.obstacles(session, facts, work) if work is not None else [],
            "sensitivity": planning.sensitivity_json(
                context, planning.sensitivity_of(session, context, facts.id)
            ),
            "setup_missing": [],
        }
    )


def _variants_out(context: planning.Context, result: Result) -> VariantsOut:
    return VariantsOut.model_validate(
        {
            "variants": [planning.variant_json(context, v) for v in result.variants],
            "infeasible": planning.infeasible_json(context, result),
            "capped": list(result.capped),
            "empty": list(context.empty),
        }
    )


@router.get("/{slug}/floor/plan/skeleton", response_model=SkeletonOut)
def floor_plan_skeleton(
    tournament: TournamentDep, session: SessionDep, fencer: FencerDep
) -> SkeletonOut:
    """Every day's skeleton, the default offered where a day has none (spec
    floor-day-skeleton; design add-plan-workbench D1)."""
    require_console_access(session, tournament, fencer)
    _floor(tournament)
    facts = setup_facts(tournament)

    def headcount() -> int:
        # who fences the day offered with every discipline's items: counted
        # only where no day has a stored skeleton
        everyone = roster(session, tournament)
        return len(people.fencing_persons(session, tournament.id, everyone, facts.disciplines))

    return setup.read_skeleton(session, facts, headcount)


@router.put("/{slug}/floor/plan/skeleton", status_code=204)
def floor_plan_save_skeleton(
    draft: SkeletonIn, tournament: TournamentDep, session: SessionDep, fencer: FencerDep
) -> None:
    """Kostra's draft, the skeleton with the hand-set k pins (design
    move-pins-to-skeleton D1)."""
    require_console_access(session, tournament, fencer)
    setup.save_draft(session, _writable(tournament), draft, fencer.id)
    session.commit()


@router.post("/{slug}/floor/plan/variants", response_model=VariantsOut)
def floor_plan_variants(
    tournament: TournamentDep,
    session: SessionDep,
    fencer: FencerDep,
    data: AskIn | None = None,
) -> VariantsOut:
    """The planner's variants for the tournament as it stands. With a
    skeleton, it is saved first: a refused save answers 422 and nothing is
    stored or planned (design add-plan-workbench D2). No variant is
    stored."""
    require_console_access(session, tournament, fencer)
    _floor(tournament)
    if data is not None and data.skeleton is not None:
        setup.save_draft(session, _writable(tournament), data.skeleton, fencer.id)
        # saved even where planning then refuses: an incomplete skeleton is
        # stored, and named beside its rows (409 skeleton_incomplete)
        session.commit()
    context = _context(session, tournament)
    return _variants_out(context, planning.run(context))


@router.post("/{slug}/floor/plan/choose", status_code=204)
def floor_plan_choose(
    data: ChooseIn, tournament: TournamentDep, session: SessionDep, fencer: FencerDep
) -> None:
    """The chosen variant becomes the working version. The planner is run
    again, which gives the same variants for the same state."""
    require_console_access(session, tournament, fencer)
    _writable(tournament)
    context = _context(session, tournament)
    chosen = next((v for v in planning.run(context).variants if v.key == data.key), None)
    if chosen is None:
        raise HTTPException(status_code=409, detail="variant_gone")
    planning.store(session, tournament.id, context, chosen, fencer.id, datetime.now(UTC))
    session.commit()


@router.post("/{slug}/floor/plan/publish", status_code=204)
def floor_plan_publish(tournament: TournamentDep, session: SessionDep, fencer: FencerDep) -> None:
    """The working version becomes the published one, the previous published
    kept as history. Refused while an obstacle stands."""
    require_console_access(session, tournament, fencer)
    facts = _writable(tournament)
    work = planning.working(session, facts.id)
    if work is None:
        raise HTTPException(status_code=409, detail="no_working_plan")
    found = planning.obstacles(session, facts, work)
    if found:
        raise HTTPException(status_code=409, detail={"reason": "obstacles", "obstacles": found})
    planning.publish(session, facts.id)
    # a new published version: officials are assigned to its blocks
    officiating.run(session, facts, roster(session, tournament), datetime.now(UTC))
    session.commit()


@router.post("/{slug}/floor/plan/replan", response_model=VariantsOut)
def floor_plan_replan(
    tournament: TournamentDep, session: SessionDep, fencer: FencerDep
) -> VariantsOut:
    """A new working version from the state of the day: what has started stays
    where it stands, reserve pistes come in. Never published by itself."""
    require_console_access(session, tournament, fencer)
    facts = _writable(tournament)
    now = datetime.now(UTC)
    try:
        context = planning.build(session, facts, roster(session, tournament), replan_at=now)
    except planning.SetupIncomplete as missing:
        raise HTTPException(
            status_code=409, detail={"reason": "setup_incomplete", "missing": missing.missing}
        ) from None
    result = planning.run(context)
    if result.variants:
        planning.store(session, facts.id, context, result.variants[0], fencer.id, now)
        session.commit()
    return _variants_out(context, result)


@router.post("/{slug}/floor/plan/pins", response_model=PinOut, status_code=201)
def floor_plan_pin(
    data: PinIn, tournament: TournamentDep, session: SessionDep, fencer: FencerDep
) -> PinOut:
    require_console_access(session, tournament, fencer)
    facts = _writable(tournament)
    errors = planning.pin_errors(session, facts, data.kind, data.target, data.value)
    if errors:
        raise FieldValidationError(errors)
    row = FloorPin(
        tournament_id=facts.id,
        kind=data.kind,
        target=data.target,
        value=data.value,
        gate=None,
        created_at=datetime.now(UTC),
        created_by=fencer.id,
    )
    session.add(row)
    session.commit()
    return _pin_out(row)


@router.delete("/{slug}/floor/plan/pins/{pin_id}", status_code=204)
def floor_plan_unpin(
    pin_id: RowId, tournament: TournamentDep, session: SessionDep, fencer: FencerDep
) -> None:
    """A gate's pin is not removed here: reopening its gate removes it."""
    require_console_access(session, tournament, fencer)
    facts = _writable(tournament)
    row = session.get(FloorPin, pin_id)
    if row is None or row.tournament_id != facts.id:
        raise HTTPException(status_code=404, detail="pin_not_found")
    if row.gate is not None:
        raise HTTPException(status_code=409, detail="pin_from_gate")
    session.delete(row)
    session.commit()


# ------------------------------------------------------------ check-in and today
# (specs floor-checkin, floor-today)


def _cached(request: Request, model: BaseModel) -> Response:
    """The answer with an `ETag`; an unchanged one costs a 304 (design
    add-floor-checkin D6)."""
    body = model.model_dump_json()
    tag = '"' + hashlib.sha256(body.encode()).hexdigest()[:32] + '"'
    # no-cache: a browser revalidates on every poll instead of serving its copy
    headers = {"ETag": tag, "Cache-Control": "no-cache"}
    if request.headers.get("if-none-match") == tag:
        return Response(status_code=304, headers=headers)
    return Response(content=body, media_type="application/json", headers=headers)


def _refused(error: checkin.Refused) -> HTTPException:
    if error.detail is not None:
        return HTTPException(status_code=409, detail={"reason": error.code, "items": error.detail})
    return HTTPException(status_code=409, detail=error.code)


def _discipline(tournament: TournamentDep, discipline_id: int) -> FloorDiscipline:
    found = next((d for d in setup_facts(tournament).disciplines if d.id == discipline_id), None)
    if found is None:
        raise HTTPException(status_code=404, detail="discipline_not_found")
    return found


@router.get("/{slug}/floor/checkin", response_model=DeskOut)
def floor_checkin(
    request: Request, tournament: TournamentDep, session: SessionDep, fencer: FencerDep
) -> Response:
    require_console_access(session, tournament, fencer)
    _floor(tournament)
    desk = checkin.desk(session, tournament.id, roster(session, tournament))
    return _cached(request, DeskOut.model_validate(desk))


@router.post("/{slug}/floor/checkin/arrivals", status_code=204)
def floor_arrive(
    data: PersonKeyIn, tournament: TournamentDep, session: SessionDep, fencer: FencerDep
) -> None:
    require_console_access(session, tournament, fencer)
    facts = _writable(tournament)
    known = people.persons(session, facts.id, roster(session, tournament))
    if data.person_key not in known:
        raise HTTPException(status_code=404, detail="person_not_found")
    checkin.arrive(session, facts.id, data.person_key, fencer.id, datetime.now(UTC))
    session.commit()


@router.delete("/{slug}/floor/checkin/arrivals/{person_key}", status_code=204)
def floor_leave(
    person_key: str, tournament: TournamentDep, session: SessionDep, fencer: FencerDep
) -> None:
    require_console_access(session, tournament, fencer)
    checkin.leave(session, _writable(tournament).id, person_key)
    session.commit()


@router.post("/{slug}/floor/checkin/withdrawals", status_code=204)
def floor_withdraw(
    data: EntryKeyIn, tournament: TournamentDep, session: SessionDep, fencer: FencerDep
) -> None:
    require_console_access(session, tournament, fencer)
    facts = _writable(tournament)
    try:
        checkin.withdraw(
            session,
            facts.id,
            roster(session, tournament),
            data.entry_key,
            fencer.id,
            datetime.now(UTC),
        )
    except checkin.Refused as error:
        raise _refused(error) from None
    session.commit()


@router.delete("/{slug}/floor/checkin/withdrawals/{entry_key}", status_code=204)
def floor_undo_withdrawal(
    entry_key: str, tournament: TournamentDep, session: SessionDep, fencer: FencerDep
) -> None:
    require_console_access(session, tournament, fencer)
    facts = _writable(tournament)
    try:
        checkin.undo_withdrawal(session, facts.id, roster(session, tournament), entry_key)
    except checkin.Refused as error:
        raise _refused(error) from None
    session.commit()


@router.put("/{slug}/floor/checkin/lineups/{team_key}", status_code=204)
def floor_lineup(
    team_key: str,
    data: LineupIn,
    tournament: TournamentDep,
    session: SessionDep,
    fencer: FencerDep,
) -> None:
    require_console_access(session, tournament, fencer)
    facts = _writable(tournament)
    errors = checkin.lineup_errors(
        session, facts.id, roster(session, tournament), team_key, data.person_keys
    )
    if errors:
        raise FieldValidationError(errors)
    checkin.set_lineup(session, facts.id, team_key, data.person_keys)
    session.commit()


@router.post("/{slug}/floor/checkin/locals", response_model=LocalPersonOut, status_code=201)
def floor_local_person(
    data: LocalPersonIn, tournament: TournamentDep, session: SessionDep, fencer: FencerDep
) -> LocalPersonOut:
    """A person who exists only on the floor, such as a substitute named at
    the desk. Never written to the office."""
    require_console_access(session, tournament, fencer)
    facts = _writable(tournament)
    key = checkin.add_local(
        session, facts.id, data.name, data.club or None, data.nationality or None
    )
    session.commit()
    return LocalPersonOut(key=key)


@router.get("/{slug}/floor/checkin/{discipline_id}/close", response_model=CloseImpactOut)
def floor_close_impact(
    discipline_id: RowId, tournament: TournamentDep, session: SessionDep, fencer: FencerDep
) -> CloseImpactOut:
    require_console_access(session, tournament, fencer)
    _floor(tournament)
    discipline = _discipline(tournament, discipline_id)
    found = checkin.impact(
        session, setup_facts(tournament), roster(session, tournament), discipline
    )
    return CloseImpactOut.model_validate(found)


@router.post("/{slug}/floor/checkin/{discipline_id}/close", status_code=204)
def floor_close(
    discipline_id: RowId, tournament: TournamentDep, session: SessionDep, fencer: FencerDep
) -> None:
    require_console_access(session, tournament, fencer)
    facts = _writable(tournament)
    discipline = _discipline(tournament, discipline_id)
    try:
        checkin.close(
            session, facts.id, roster(session, tournament), discipline, fencer.id, datetime.now(UTC)
        )
    except checkin.Refused as error:
        raise _refused(error) from None
    session.commit()


@router.get("/{slug}/floor/checkin/{discipline_id}/reopen", response_model=ReopenPreviewOut)
def floor_reopen_preview(
    discipline_id: RowId, tournament: TournamentDep, session: SessionDep, fencer: FencerDep
) -> ReopenPreviewOut:
    require_console_access(session, tournament, fencer)
    _floor(tournament)
    _discipline(tournament, discipline_id)
    return ReopenPreviewOut.model_validate(
        checkin.reopen_preview(session, tournament.id, discipline_id)
    )


@router.post("/{slug}/floor/checkin/{discipline_id}/reopen", status_code=204)
def floor_reopen(
    discipline_id: RowId, tournament: TournamentDep, session: SessionDep, fencer: FencerDep
) -> None:
    require_console_access(session, tournament, fencer)
    facts = _writable(tournament)
    _discipline(tournament, discipline_id)
    try:
        checkin.reopen(session, facts.id, discipline_id)
    except checkin.Refused as error:
        raise _refused(error) from None
    session.commit()


def _waiting(session: SessionDep, tournament: TournamentDep) -> list[dict[str, object]]:
    """Everything that waits on the organizer, from every tab's badge
    conditions, each with where it is resolved."""
    facts = setup_facts(tournament)
    slugs = {d.id: d.slug for d in facts.disciplines}
    out: list[dict[str, object]] = []
    for code in setup.setup_missing(session, facts):
        _, _, target = code.partition(":")
        out.append(
            {
                "tab": "plan" if setup.is_skeleton_code(code) else "setup",
                "discipline": slugs.get(int(target)) if target.isdigit() else None,
                "code": code.split(":")[0],
            }
        )
    if planning.working(session, facts.id) is not None:
        out.append({"tab": "plan", "discipline": None, "code": "publish"})
    if officiating.unfilled(session, facts.id) > 0:
        out.append({"tab": "plan", "discipline": None, "code": "unfilled"})
    for discipline_id in checkin.waiting(session, facts, datetime.now(UTC)):
        out.append(
            {"tab": "checkin", "discipline": slugs.get(discipline_id), "code": "checkin_open"}
        )
    return out


@router.get("/{slug}/floor/today", response_model=TodayOut)
def floor_today(
    request: Request, tournament: TournamentDep, session: SessionDep, fencer: FencerDep
) -> Response:
    """Discipline × step, the slip, and what waits (spec floor-today)."""
    require_console_access(session, tournament, fencer)
    _floor(tournament)
    facts = setup_facts(tournament)
    formats = {f.discipline_id: f for f in setup.read_formats(session, facts)}
    rows = []
    for d in facts.disciplines:
        source = formats[d.id].takes_pools_from if d.id in formats else None
        states = steps.states(session, facts.id, d.id)
        if source is not None:
            # no pools of its own (spec floor-pools, A discipline that takes over)
            states["pools"] = "taken_over"
        rows.append(
            {
                "discipline_id": d.id,
                "slug": d.slug,
                "name": d.name,
                "steps": states,
                "slip": progress.slip(session, facts.id, d.id),
                "takes_pools_from": source,
            }
        )
    return _cached(
        request, TodayOut.model_validate({"rows": rows, "waiting": _waiting(session, tournament)})
    )

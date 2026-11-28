"""Floor Setup: scope, days, pistes, formats, officials, parameters and the
plan's preferences (spec floor-setup; design add-floor-console D3, design
rework-floor-setup D2–D7).

Each section is read with its defaults and saved whole, after every field of
it is checked: a save is refused with field-level errors, never partially
stored. Disciplines and persons come from the roster port, so nothing here
reads an office table.

What scope hides stays stored. `effective` is the one view every reader
(badges, planner, officials) takes, with what scope hides left out.
"""

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, time

from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from app.errors import FieldValidationError
from app.floor import skeleton
from app.floor.models import (
    FloorAssignment,
    FloorDay,
    FloorFormat,
    FloorLanePiste,
    FloorOfficial,
    FloorOfficialDay,
    FloorOfficialDiscipline,
    FloorPin,
    FloorPiste,
    FloorSettings,
)
from app.floor.roster import FloorDiscipline
from app.floor.schemas import (
    DayIO,
    DaysOut,
    FormatIn,
    FormatOut,
    OfficialIn,
    OfficialOut,
    ParamsIO,
    PisteIn,
    PisteOut,
    PreferencesIO,
    ScopeIO,
    ServesIO,
    SkeletonDayIO,
    SkeletonDayOut,
    SkeletonIn,
    SkeletonOut,
)

DEFAULT_START = "09:00"
DEFAULT_END = "19:00"


@dataclass(frozen=True)
class Tournament:
    """What Setup needs to know of the tournament, from the roster port."""

    id: int
    date: date
    disciplines: tuple[FloorDiscipline, ...]
    # the IANA zone its wall-clock times are read in
    timezone: str = "Europe/Prague"


def _clock(value: time) -> str:
    return value.strftime("%H:%M")


def _time(clock: str) -> time:
    return time.fromisoformat(clock)


def _settings(session: Session, tid: int) -> FloorSettings:
    return session.get(FloorSettings, tid) or FloorSettings(
        tournament_id=tid,
        params={},
        plan_schedule=True,
        multi_day=False,
        plan_officials=False,
        fencing_referees=False,
    )


# ------------------------------------------------------------ scope


def read_scope(session: Session, tid: int) -> ScopeIO:
    row = session.get(FloorSettings, tid)
    if row is None:
        return ScopeIO()
    return ScopeIO(
        plan_schedule=row.plan_schedule,
        multi_day=row.multi_day,
        plan_officials=row.plan_officials,
        fencing_referees=row.fencing_referees,
    )


def save_scope(session: Session, tid: int, scope: ScopeIO) -> None:
    """Officials and several days need the schedule; one day is refused while
    several are stated (spec floor-setup, Scope decides what is planned)."""
    errors: list[dict] = []
    if scope.plan_officials and not scope.plan_schedule:
        errors.append({"field": "plan_officials", "code": "needs_schedule"})
    if scope.multi_day and not scope.plan_schedule:
        errors.append({"field": "multi_day", "code": "needs_schedule"})
    if scope.fencing_referees and not scope.plan_officials:
        errors.append({"field": "fencing_referees", "code": "needs_officials"})
    if not scope.multi_day and len(_stored_days(session, tid)) > 1:
        errors.append({"field": "multi_day", "code": "several_days"})
    if errors:
        raise FieldValidationError(errors)
    row = _settings(session, tid)
    row.plan_schedule = scope.plan_schedule
    row.multi_day = scope.multi_day
    row.plan_officials = scope.plan_officials
    row.fencing_referees = scope.fencing_referees
    session.add(row)
    session.flush()


# ------------------------------------------------------------ days


def _stored_days(session: Session, tid: int) -> list[FloorDay]:
    return list(
        session.scalars(
            select(FloorDay).where(FloorDay.tournament_id == tid).order_by(FloorDay.date)
        )
    )


def _sources(session: Session, tid: int) -> dict[int, int | None]:
    return dict(
        session.execute(
            select(FloorFormat.discipline_id, FloorFormat.takes_pools_from).where(
                FloorFormat.tournament_id == tid
            )
        )
        .tuples()
        .all()
    )


def _piste_ids(session: Session, tid: int) -> list[int]:
    return list(
        session.scalars(
            select(FloorPiste.id)
            .where(FloorPiste.tournament_id == tid)
            .order_by(FloorPiste.ordinal)
        )
    )


def _default_day(tournament: Tournament) -> DayIO:
    """The day offered before any is stored (spec floor-setup, The default)."""
    return DayIO(date=tournament.date, start=DEFAULT_START, end=DEFAULT_END)


def days_of(session: Session, tournament: Tournament) -> dict[int, frozenset[int]]:
    """Discipline id → the day ids it is held on: those whose skeleton lists
    one of its items (spec floor-day-skeleton)."""
    days = _stored_days(session, tournament.id)
    return skeleton.held(skeleton.read(session, [day.id for day in days]))


def read_days(session: Session, tournament: Tournament) -> DaysOut:
    """The frame only: date, start, end. The skeleton is the Plan tab's."""
    stored = _stored_days(session, tournament.id)
    if not stored:
        return DaysOut(stored=False, days=[_default_day(tournament)])
    return DaysOut(
        stored=True,
        days=[DayIO(date=day.date, start=_clock(day.start), end=_clock(day.end)) for day in stored],
    )


def _day_errors(
    session: Session, tournament: Tournament, days: Sequence[DayIO], multi_day: bool
) -> list[dict]:
    errors: list[dict] = []
    if not days:
        errors.append({"field": "days", "code": "required"})
    if len(days) > 1 and not multi_day:
        errors.append({"field": "days", "code": "single_day"})
    stored = {day.date: day.id for day in _stored_days(session, tournament.id)}
    kept = skeleton.read(session, [stored[d.date] for d in days if d.date in stored])
    seen: set[date] = set()
    for i, day in enumerate(days):
        if day.date in seen:
            errors.append({"field": f"{i}.date", "code": "duplicate"})
        seen.add(day.date)
        if day.start >= day.end:
            errors.append({"field": f"{i}.end", "code": "end_not_after_start"})
            continue
        # a kept day's new frame must still hold its segments' windows
        # (spec floor-setup, What is refused)
        start, end = _time(day.start), _time(day.end)
        for segment in kept.get(stored.get(day.date, -1), ()):
            if segment.window is None:
                continue
            if segment.window[0] < start:
                errors.append(
                    {"field": f"{i}.start", "code": "window_outside_day", "segment": segment.name}
                )
            if segment.window[1] > end:
                errors.append(
                    {"field": f"{i}.end", "code": "window_outside_day", "segment": segment.name}
                )
    return errors


def save_days(session: Session, tournament: Tournament, days: Sequence[DayIO]) -> None:
    """Replace the days' frames. A day kept by its date keeps its id, so the
    officials available on it and its skeleton stay; a day dropped takes its
    officials' availability and its segments along."""
    multi_day = read_scope(session, tournament.id).multi_day
    errors = _day_errors(session, tournament, days, multi_day)
    if errors:
        raise FieldValidationError(errors)
    _write_days(session, tournament, days)


def _write_days(session: Session, tournament: Tournament, days: Sequence[DayIO]) -> None:
    stored = {day.date: day for day in _stored_days(session, tournament.id)}
    wanted = {day.date: day for day in days}
    for gone in stored.keys() - wanted.keys():
        row = stored[gone]
        session.execute(delete(FloorOfficialDay).where(FloorOfficialDay.day_id == row.id))
        session.delete(row)
    session.flush()
    for when, day in wanted.items():
        row = stored.get(when) or FloorDay(tournament_id=tournament.id, date=when)
        row.start = _time(day.start)
        row.end = _time(day.end)
        session.add(row)
    session.flush()


# ------------------------------------------------------------ the skeleton
# (spec floor-day-skeleton; edited on the Plan tab, design add-plan-workbench D1)


def read_skeleton(
    session: Session, tournament: Tournament, headcount: Callable[[], int] = lambda: 0
) -> SkeletonOut:
    """Every day's skeleton, the default offered to a day without one (design
    add-plan-workbench D3). Items are ticked in a default only where no day
    has a stored segment, and then on the first day only. Before any day is
    stored, the offered day stands in."""
    stored = _stored_days(session, tournament.id)
    frames = (
        [(day.date, _clock(day.start), _clock(day.end), day.id) for day in stored]
        if stored
        else [(tournament.date, DEFAULT_START, DEFAULT_END, None)]
    )
    segments = skeleton.read(session, [day.id for day in stored])
    any_stored = any(segments.values())
    sources = _sources(session, tournament.id)
    disciplines = [(d.id, sources.get(d.id)) for d in tournament.disciplines]
    pistes = _piste_ids(session, tournament.id)
    out: list[SkeletonDayOut] = []
    for index, (when, start, end, day_id) in enumerate(frames):
        own = segments.get(day_id, ()) if day_id is not None else ()
        # only the day whose items are ticked has anyone to count
        ticked = not any_stored and index == 0
        out.append(
            SkeletonDayOut(
                date=when,
                start=start,
                end=end,
                stored=bool(own),
                segments=[skeleton.to_io(s) for s in own]
                if own
                else skeleton.default_day(
                    pistes,
                    disciplines,
                    with_items=ticked,
                    day_start=start,
                    day_end=end,
                    headcount=headcount() if ticked else 0,
                ),
            )
        )
    return SkeletonOut(stored=any_stored, days=out, k=_hand_k(session, tournament.id))


def _hand_k_pins(session: Session, tid: int) -> list[FloorPin]:
    return list(
        session.scalars(
            select(FloorPin).where(
                FloorPin.tournament_id == tid, FloorPin.kind == "k", FloorPin.gate.is_(None)
            )
        )
    )


def _hand_k(session: Session, tid: int) -> dict[int, int]:
    """The k pins the organizer set, by discipline id. A pin whose value is
    not a whole number is not one the draft can hold, and is left out."""
    out: dict[int, int] = {}
    for pin in _hand_k_pins(session, tid):
        k = pin.value.get("k")
        if pin.target.isdigit() and isinstance(k, int):
            out[int(pin.target)] = k
    return out


def save_draft(session: Session, tournament: Tournament, draft: SkeletonIn, by: int) -> None:
    """Kostra's draft: every day's skeleton and the hand-set k pins, stored
    together or refused together with every error at its field (spec
    floor-plan, Decisions are pinned and unpinned; design move-pins-to-skeleton
    D2). Pins a gate added are never touched."""
    known = {d.id for d in tournament.disciplines}
    errors: list[dict] = []
    for discipline, k in draft.k.items():
        if discipline not in known:
            errors.append({"field": f"k.{discipline}", "code": "unknown_discipline"})
        elif k < 1:
            errors.append({"field": f"k.{discipline}", "code": "invalid"})
    # refused together: nothing of the skeleton is written while a k is wrong
    save_skeleton(session, tournament, draft.days, also=errors)
    for pin in _hand_k_pins(session, tournament.id):
        session.delete(pin)
    session.flush()
    now = datetime.now(UTC)
    for discipline, k in sorted(draft.k.items()):
        session.add(
            FloorPin(
                tournament_id=tournament.id,
                kind="k",
                target=str(discipline),
                value={"k": k},
                gate=None,
                created_at=now,
                created_by=by,
            )
        )
    session.flush()


def save_skeleton(
    session: Session,
    tournament: Tournament,
    days: Sequence[SkeletonDayIO],
    *,
    also: Sequence[dict] = (),
) -> None:
    """Save the skeletons of the days named, each a day that exists; refused
    with field-level errors, never partially stored. A day not named keeps its
    skeleton. Before any day is stored, the offered day is stored first.
    `also` are errors found beside the days, refusing the save with them."""
    known = _day_ids(session, tournament)
    frames = {day.date: day for day in _stored_days(session, tournament.id)}
    pistes = set(_piste_ids(session, tournament.id))
    sources = _sources(session, tournament.id)
    takes = {d.id: sources.get(d.id) for d in tournament.disciplines}
    stored = skeleton.stored_segments(session, tournament.id)
    errors: list[dict] = []
    seen: set[date] = set()
    for i, day in enumerate(days):
        frame = frames.get(day.date)
        if frame is None:
            errors.append({"field": f"{i}.date", "code": "unknown_day"})
            continue
        if day.date in seen:
            errors.append({"field": f"{i}.date", "code": "duplicate"})
        seen.add(day.date)
        own = {sid for sid, row in stored.items() if row.day_id == known[day.date]}
        errors += skeleton.errors(
            str(i), _clock(frame.start), _clock(frame.end), day.segments, pistes, takes, own
        )
    errors += also
    if errors:
        raise FieldValidationError(errors)
    named = {known[day.date] for day in days}
    kept = {s.id for day in days for s in day.segments if s.id is not None}
    for sid in [sid for sid, row in stored.items() if row.day_id in named and sid not in kept]:
        session.delete(stored.pop(sid))
    session.flush()
    for day in days:
        skeleton.write(session, frames[day.date], day.segments, stored)
    session.flush()


def _day_ids(session: Session, tournament: Tournament) -> dict[date, int]:
    """The stored days by date. A section naming days before any day was saved
    names the offered default, so it is stored first."""
    stored = _stored_days(session, tournament.id)
    if not stored:
        _write_days(session, tournament, [_default_day(tournament)])
        stored = _stored_days(session, tournament.id)
    return {day.date: day.id for day in stored}


def _unknown_days(field: str, wanted: Sequence[date], known: dict[date, int]) -> list[dict]:
    return [
        {"field": f"{field}.{j}", "code": "unknown_day"}
        for j, when in enumerate(wanted)
        if when not in known
    ]


# ------------------------------------------------------------ serving


def _serves_errors(field: str, serves: Sequence[ServesIO], known: set[int]) -> list[dict]:
    errors: list[dict] = []
    seen: set[int] = set()
    for j, served in enumerate(serves):
        if served.discipline_id not in known:
            errors.append({"field": f"{field}.{j}", "code": "unknown_discipline"})
        elif served.discipline_id in seen:
            errors.append({"field": f"{field}.{j}", "code": "duplicate"})
        seen.add(served.discipline_id)
    return errors


def _serves_of(session: Session, ids: list[int]) -> dict[int, list[ServesIO]]:
    """The disciplines each official serves."""
    owner = FloorOfficialDiscipline.official_id
    model = FloorOfficialDiscipline
    out: dict[int, list[ServesIO]] = {}
    for owner_id, discipline_id, reserve, main, finals in session.execute(
        select(owner, model.discipline_id, model.reserve, model.main, model.finals)
        .where(owner.in_(ids))
        .order_by(owner, model.discipline_id)
    ).tuples():
        out.setdefault(owner_id, []).append(
            ServesIO(discipline_id=discipline_id, reserve=reserve, main=main, finals=finals)
        )
    return out


# ------------------------------------------------------------ pistes


def read_pistes(session: Session, tid: int) -> list[PisteOut]:
    """The pistes in order, as the organizer set them. Where a piste is used
    is the Plan tab's to show (spec floor-setup, Pistes and their
    availability: Setup shows nothing the plan derives)."""
    pistes = session.scalars(
        select(FloorPiste).where(FloorPiste.tournament_id == tid).order_by(FloorPiste.ordinal)
    ).all()
    return [PisteOut(id=p.id, name=p.name, finals=p.finals) for p in pistes]


def _owned(session: Session, model: type[FloorPiste] | type[FloorOfficial], tid: int) -> dict:
    return {row.id: row for row in session.scalars(select(model).where(model.tournament_id == tid))}


def save_pistes(session: Session, tournament: Tournament, pistes: Sequence[PisteIn]) -> None:
    """Replace the pistes, in the order given. A piste a segment lists is not
    removed (spec floor-setup, Pistes and their availability)."""
    stored: dict[int, FloorPiste] = _owned(session, FloorPiste, tournament.id)
    errors: list[dict] = []
    names: set[str] = set()
    for i, piste in enumerate(pistes):
        folded = piste.name.casefold()
        if folded in names:
            errors.append({"field": f"{i}.name", "code": "duplicate"})
        names.add(folded)
        if piste.id is not None and piste.id not in stored:
            errors.append({"field": f"{i}.id", "code": "not_found"})
    kept = {p.id for p in pistes if p.id is not None}
    gone = [row.id for pid, row in stored.items() if pid not in kept]
    uses = skeleton.piste_uses(session, tournament.id)
    for piste_id in gone:
        if piste_id in uses:
            errors.append(
                {
                    "field": "pistes",
                    "code": "in_use",
                    "piste": stored[piste_id].name,
                    "segments": sorted({segment for _, segment, _, _ in uses[piste_id]}),
                }
            )
    if errors:
        raise FieldValidationError(errors)

    if gone:
        session.execute(delete(FloorLanePiste).where(FloorLanePiste.piste_id.in_(gone)))
        session.execute(delete(FloorPiste).where(FloorPiste.id.in_(gone)))
    # names are unique per tournament: park the kept ones first, so a swap of
    # two names does not trip the constraint half way
    for row in stored.values():
        if row.id in kept:
            row.name = f"\x00{row.id}"
    session.flush()
    for ordinal, piste in enumerate(pistes, start=1):
        row = stored[piste.id] if piste.id is not None else FloorPiste(tournament_id=tournament.id)
        row.name = piste.name
        row.ordinal = ordinal
        row.finals = piste.finals
        session.add(row)
    session.flush()


# ------------------------------------------------------------ formats


def _default_format(discipline: FloorDiscipline) -> FormatIn:
    team = discipline.kind == "team"
    return FormatIn(
        discipline_id=discipline.id,
        pool_min=5,
        pool_max=7,
        advance=None,
        third_place=True,
        referees_pool=1,
        referees_elim=1,
        slot_pool_bout=4,
        slot_elim_bout=7,
        pause_between_pools=10,
        slot_team_match=25 if team else None,
        # starting values (owner decision 2026-11-17); a team's are stated
        points_pool=5,
        points_elim=None if team else 7,
        points_final=None if team else 7,
    )


def same_weapon(a: FloorDiscipline, b: FloorDiscipline) -> bool:
    return a.weapon.strip().casefold() == b.weapon.strip().casefold()


def _take_over_code(
    target: FloorDiscipline,
    source_id: int | None,
    by_id: Mapping[int, FloorDiscipline],
    sources: Mapping[int, int | None],
) -> str | None:
    """Why a take-over cannot stand, or None (spec floor-setup, A discipline
    may take over another discipline's pool results)."""
    if source_id is None:
        return None
    source = by_id.get(source_id)
    if source is None:
        return "unknown_discipline"
    if source.id == target.id:
        return "self"
    if not same_weapon(target, source):
        return "other_weapon"
    if sources.get(source.id) is not None:
        return "source_takes_over"
    return None


def read_formats(session: Session, tournament: Tournament) -> list[FormatOut]:
    stored = {
        row.discipline_id: row
        for row in session.scalars(
            select(FloorFormat).where(FloorFormat.tournament_id == tournament.id)
        )
    }
    by_id = {d.id: d for d in tournament.disciplines}
    sources = {d: row.takes_pools_from for d, row in stored.items()}
    out: list[FormatOut] = []
    for discipline in tournament.disciplines:
        row = stored.get(discipline.id)
        if row is None:
            fmt = _default_format(discipline)
            out.append(FormatOut(**fmt.model_dump(), stored=False, missing=["format"]))
            continue
        broken = _take_over_code(discipline, row.takes_pools_from, by_id, sources)
        out.append(
            FormatOut(
                discipline_id=discipline.id,
                pool_min=row.pool_min,
                pool_max=row.pool_max,
                advance=row.advance,
                third_place=row.third_place,
                referees_pool=row.referees_pool,
                referees_elim=row.referees_elim,
                slot_pool_bout=row.slot_pool_bout,
                slot_elim_bout=row.slot_elim_bout,
                pause_between_pools=row.pause_between_pools,
                slot_team_match=row.slot_team_match,
                points_pool=row.points_pool,
                points_elim=row.points_elim,
                points_final=row.points_final,
                points_team_bout=row.points_team_bout,
                points_team_final=row.points_team_final,
                takes_pools_from=row.takes_pools_from,
                stored=True,
                missing=["take_over"] if broken is not None else [],
            )
        )
    return out


def save_formats(session: Session, tournament: Tournament, formats: Sequence[FormatIn]) -> None:
    """Store the formats given; disciplines not named keep theirs."""
    by_id = {d.id: d for d in tournament.disciplines}
    sources = _sources(session, tournament.id)
    sources.update({f.discipline_id: f.takes_pools_from for f in formats})
    errors: list[dict] = []
    seen: set[int] = set()
    for i, fmt in enumerate(formats):
        discipline = by_id.get(fmt.discipline_id)
        if discipline is None:
            errors.append({"field": f"{i}.discipline_id", "code": "unknown_discipline"})
            continue
        if fmt.discipline_id in seen:
            errors.append({"field": f"{i}.discipline_id", "code": "duplicate"})
        seen.add(fmt.discipline_id)
        if fmt.pool_min > fmt.pool_max:
            errors.append(
                {"field": f"{i}.pool_min", "code": "above_max", "params": {"max": fmt.pool_max}}
            )
        team = discipline.kind == "team"
        if team and fmt.slot_team_match is None:
            errors.append({"field": f"{i}.slot_team_match", "code": "required"})
        for name in ("points_elim", "points_final"):
            if team and getattr(fmt, name) is not None:
                errors.append({"field": f"{i}.{name}", "code": "team_discipline"})
        for name in ("points_team_bout", "points_team_final"):
            if not team and getattr(fmt, name) is not None:
                errors.append({"field": f"{i}.{name}", "code": "individual_discipline"})
        code = _take_over_code(discipline, fmt.takes_pools_from, by_id, sources)
        if code is None and fmt.takes_pools_from is not None:
            # someone else takes over from this one: a chain, refused here too
            if any(src == discipline.id for t, src in sources.items() if t != discipline.id):
                code = "source_takes_over"
        if code is not None:
            errors.append({"field": f"{i}.takes_pools_from", "code": code})
    # a target listed before its source is the skeleton's to name incomplete
    # (spec floor-setup, A discipline may take over, Order in the skeleton)
    if errors:
        raise FieldValidationError(errors)

    stored = {
        row.discipline_id: row
        for row in session.scalars(
            select(FloorFormat).where(FloorFormat.tournament_id == tournament.id)
        )
    }
    for fmt in formats:
        row = stored.get(fmt.discipline_id) or FloorFormat(
            tournament_id=tournament.id, discipline_id=fmt.discipline_id
        )
        team = by_id[fmt.discipline_id].kind == "team"
        row.pool_min = fmt.pool_min
        row.pool_max = fmt.pool_max
        row.advance = fmt.advance
        row.third_place = fmt.third_place
        row.referees_pool = fmt.referees_pool
        row.referees_elim = fmt.referees_elim
        row.slot_pool_bout = fmt.slot_pool_bout
        row.slot_elim_bout = fmt.slot_elim_bout
        row.pause_between_pools = fmt.pause_between_pools
        row.slot_team_match = fmt.slot_team_match if team else None
        row.points_pool = fmt.points_pool
        row.points_elim = None if team else fmt.points_elim
        row.points_final = None if team else fmt.points_final
        row.points_team_bout = fmt.points_team_bout if team else None
        row.points_team_final = fmt.points_team_final if team else None
        row.takes_pools_from = fmt.takes_pools_from
        session.add(row)
    session.flush()


def team_total(points_per_bout: int, team_min: int | None) -> int:
    """A team match's total: points per bout times k² bouts, k the minimum
    team size (owner decision 2026-11-17)."""
    k = team_min or 3
    return points_per_bout * k * k


# ------------------------------------------------------------ officials


def read_officials(session: Session, tid: int, persons: Mapping[str, str]) -> list[OfficialOut]:
    """`persons` maps a roster key to the person's name. A link that resolves
    reads the person's current name; a lost one keeps the stored name."""
    officials = session.scalars(
        select(FloorOfficial)
        .where(FloorOfficial.tournament_id == tid)
        .order_by(FloorOfficial.ordinal)
    ).all()
    days = dict(
        session.execute(select(FloorDay.id, FloorDay.date).where(FloorDay.tournament_id == tid))
        .tuples()
        .all()
    )
    ids = [o.id for o in officials]
    available: dict[int, list[date]] = {}
    for official_id, day_id in session.execute(
        select(FloorOfficialDay.official_id, FloorOfficialDay.day_id).where(
            FloorOfficialDay.official_id.in_(ids)
        )
    ).tuples():
        available.setdefault(official_id, []).append(days[day_id])
    serves = _serves_of(session, ids)
    out: list[OfficialOut] = []
    for o in officials:
        linked = persons.get(o.person_key) if o.person_key is not None else None
        out.append(
            OfficialOut(
                id=o.id,
                name=linked if linked is not None else o.name,
                person_key=o.person_key,
                serves=serves.get(o.id, []),
                days=sorted(available.get(o.id, [])),
                link_lost=o.person_key is not None and linked is None,
            )
        )
    return out


def save_officials(
    session: Session,
    tournament: Tournament,
    officials: Sequence[OfficialIn],
    persons: Mapping[str, str],
) -> None:
    """Replace the officials, in the order given. A link may only be made to a
    person on the roster, and names the official by that person's name; one
    already stored is kept even once its person has left, and stated as lost
    rather than dropped."""
    known_days = _day_ids(session, tournament)
    stored: dict[int, FloorOfficial] = _owned(session, FloorOfficial, tournament.id)
    disciplines = {d.id for d in tournament.disciplines}
    errors: list[dict] = []
    names: list[str] = []
    for i, official in enumerate(officials):
        previous = stored.get(official.id) if official.id is not None else None
        if official.id is not None and previous is None:
            errors.append({"field": f"{i}.id", "code": "not_found"})
        key = official.person_key
        kept_link = previous is not None and previous.person_key == key
        if key is not None and key not in persons and not kept_link:
            errors.append({"field": f"{i}.person_key", "code": "unknown_person"})
        name = persons.get(key, "") if key is not None else ""
        if not name and key is not None and previous is not None and kept_link:
            name = previous.name
        name = name or official.name
        if not name:
            errors.append({"field": f"{i}.name", "code": "required"})
        names.append(name)
        errors += _serves_errors(f"{i}.serves", official.serves, disciplines)
        errors += [
            {"field": f"{i}.serves.{j}", "code": "finals_reserve"}
            for j, served in enumerate(official.serves)
            if served.finals and served.reserve
        ]
        errors += [
            {"field": f"{i}.serves.{j}", "code": "finals_main"}
            for j, served in enumerate(official.serves)
            if served.finals and not served.main
        ]
        errors += _unknown_days(f"{i}.days", official.days, known_days)
    if errors:
        raise FieldValidationError(errors)

    kept = {o.id for o in officials if o.id is not None}
    gone = [oid for oid in stored if oid not in kept]
    if gone:
        # a removed official's places become unfilled, to be run again
        session.execute(
            update(FloorAssignment)
            .where(FloorAssignment.official_id.in_(gone))
            .values(official_id=None, pinned=False)
        )
        session.execute(delete(FloorOfficialDay).where(FloorOfficialDay.official_id.in_(gone)))
        session.execute(
            delete(FloorOfficialDiscipline).where(FloorOfficialDiscipline.official_id.in_(gone))
        )
        session.execute(delete(FloorOfficial).where(FloorOfficial.id.in_(gone)))
    for ordinal, (official, name) in enumerate(zip(officials, names, strict=True), start=1):
        row = (
            stored[official.id]
            if official.id is not None
            else FloorOfficial(tournament_id=tournament.id)
        )
        row.name = name
        row.person_key = official.person_key
        row.ordinal = ordinal
        session.add(row)
        session.flush()
        session.execute(delete(FloorOfficialDay).where(FloorOfficialDay.official_id == row.id))
        session.execute(
            delete(FloorOfficialDiscipline).where(FloorOfficialDiscipline.official_id == row.id)
        )
        for when in set(official.days):
            session.add(FloorOfficialDay(official_id=row.id, day_id=known_days[when]))
        for served in official.serves:
            session.add(
                FloorOfficialDiscipline(
                    official_id=row.id,
                    discipline_id=served.discipline_id,
                    reserve=served.reserve,
                    main=served.main,
                    finals=served.finals,
                )
            )
    session.flush()


# ------------------------------------------------------------ parameters and preferences


def _known(model: type[ParamsIO] | type[PreferencesIO], stored: Mapping[str, object]) -> dict:
    return {k: v for k, v in stored.items() if k in model.model_fields}


def read_params(session: Session, tid: int) -> ParamsIO:
    """The stored document over the defaults. A key the code no longer knows
    is ignored on read; a save refuses one."""
    return ParamsIO.model_validate(_known(ParamsIO, _settings(session, tid).params or {}))


def read_preferences(session: Session, tid: int) -> PreferencesIO:
    return PreferencesIO.model_validate(_known(PreferencesIO, _settings(session, tid).params or {}))


def _merge(session: Session, tid: int, values: dict[str, object]) -> None:
    """Each section writes its own keys only (design rework-floor-setup D7)."""
    row = _settings(session, tid)
    row.params = {**(row.params or {}), **values}
    session.add(row)
    session.flush()


def save_params(session: Session, tid: int, params: ParamsIO) -> None:
    _merge(session, tid, params.model_dump())


def save_preferences(session: Session, tid: int, preferences: PreferencesIO) -> None:
    _merge(session, tid, preferences.model_dump())


# ------------------------------------------------------------ the effective view


@dataclass(frozen=True)
class ServedBy:
    """Who serves a discipline: owner ids, regular and reserve."""

    regular: frozenset[int] = frozenset()
    reserve: frozenset[int] = frozenset()


@dataclass(frozen=True)
class OfficialView:
    """An official as the floor reads them. `person_key` is the "Šermuje jako"
    link only with "Šermující rozhodčí" on; with it off, no official fences
    and none has a club (design refresh-floor-setup D3). `main` is the
    disciplines where they may hold the main place."""

    id: int
    name: str
    person_key: str | None
    ordinal: int
    main: frozenset[int]


@dataclass(frozen=True)
class Effective:
    """Setup as the floor reads it, with what scope hides left out."""

    scope: ScopeIO
    days: tuple[FloorDay, ...]
    formats: Mapping[int, FloorFormat]
    # day id → its segments in order
    segments: Mapping[int, tuple[skeleton.SegmentView, ...]] = field(default_factory=dict)
    # discipline id → the day ids it is held on
    held: Mapping[int, frozenset[int]] = field(default_factory=dict)
    # official id → (row, regular disciplines, reserve disciplines, day ids)
    officials: tuple[tuple[OfficialView, frozenset[int], frozenset[int], frozenset[int]], ...] = (
        field(default_factory=tuple)
    )
    # official id → the disciplines they are the finals referee of
    finals: Mapping[int, frozenset[int]] = field(default_factory=dict)
    # referees rotate in pools: the parameter, read only with "Plánovat
    # rozhodčí" on (spec floor-setup, Rotation is shown with the officials)
    rotate: bool = False


def _split(serves: Sequence[ServesIO]) -> tuple[frozenset[int], frozenset[int]]:
    return (
        frozenset(s.discipline_id for s in serves if not s.reserve),
        frozenset(s.discipline_id for s in serves if s.reserve),
    )


def effective(session: Session, tournament: Tournament) -> Effective:
    tid = tournament.id
    scope = read_scope(session, tid)
    days = tuple(_stored_days(session, tid))
    formats = {
        row.discipline_id: row
        for row in session.scalars(select(FloorFormat).where(FloorFormat.tournament_id == tid))
    }
    if not scope.plan_schedule:
        return Effective(scope=scope, days=(), formats=formats)
    segments = skeleton.read(session, [day.id for day in days])
    officials = []
    finals: dict[int, frozenset[int]] = {}
    if scope.plan_officials:
        rows = list(
            session.scalars(
                select(FloorOfficial)
                .where(FloorOfficial.tournament_id == tid)
                .order_by(FloorOfficial.ordinal)
            )
        )
        serves = _serves_of(session, [o.id for o in rows])
        days_of: dict[int, set[int]] = {}
        for official_id, day_id in session.execute(
            select(FloorOfficialDay.official_id, FloorOfficialDay.day_id).where(
                FloorOfficialDay.official_id.in_([o.id for o in rows])
            )
        ).tuples():
            days_of.setdefault(official_id, set()).add(day_id)
        every_day = frozenset(day.id for day in days)
        for row in rows:
            finals[row.id] = frozenset(
                s.discipline_id for s in serves.get(row.id, []) if s.finals and not s.reserve
            )
            regular, reserve = _split(serves.get(row.id, []))
            available = frozenset(days_of.get(row.id, set())) if scope.multi_day else every_day
            view = OfficialView(
                id=row.id,
                name=row.name,
                person_key=row.person_key if scope.fencing_referees else None,
                ordinal=row.ordinal,
                main=frozenset(s.discipline_id for s in serves.get(row.id, []) if s.main),
            )
            officials.append((view, regular, reserve, available))
    return Effective(
        scope=scope,
        days=days,
        formats=formats,
        segments=segments,
        held=skeleton.held(segments),
        officials=tuple(officials),
        finals=finals,
        rotate=scope.plan_officials and read_params(session, tid).rotate_referees,
    )


# ------------------------------------------------------------ waiting


# the codes the day skeleton leaves incomplete: they badge `plan`, not `setup`
# (design add-plan-workbench D4)
SKELETON_CODES = ("item", "order", "pistes")


def is_skeleton_code(code: str) -> bool:
    return code.split(":")[0] in SKELETON_CODES


def setup_missing(session: Session, tournament: Tournament) -> list[str]:
    """What floor Setup names incomplete (spec floor-console, A badge means
    something here is waiting for you), by what scope shows: each discipline
    without a format or with a broken take-over; with the schedule, no day
    stated, and what the skeleton leaves open (spec floor-day-skeleton). The
    last are the Plan tab's to name; `is_skeleton_code` tells them apart."""
    missing: list[str] = []
    seen = effective(session, tournament)
    if seen.scope.plan_schedule:
        if not seen.days:
            missing.append("days")
        else:
            takes = {d: row.takes_pools_from for d, row in seen.formats.items()}
            missing += skeleton.missing(
                [(i, seen.segments.get(day.id, ())) for i, day in enumerate(seen.days)],
                [d.id for d in tournament.disciplines],
                takes,
            )
    for fmt in read_formats(session, tournament):
        missing += [f"{what}:{fmt.discipline_id}" for what in fmt.missing]
    return missing

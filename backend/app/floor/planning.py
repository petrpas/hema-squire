"""The plan service (spec floor-plan; design add-floor-planner D6, D7).

Builds the engine's `Problem` from floor Setup and the roster port, runs the
engine, and stores what the organizer chooses as versions. The engine knows
minutes and day indexes; this module is where they become dates and instants
in the tournament's zone.
"""

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.floor import fencing, people, progress, setup, skeleton
from app.floor.engine import officials as seating
from app.floor.engine import structure
from app.floor.engine.model import (
    Activity,
    Choice,
    Day,
    DisciplineFacts,
    Exclusion,
    Format,
    KPin,
    Lane,
    Params,
    Pin,
    Piste,
    PlacePin,
    Plan,
    PlannedSeat,
    Problem,
    Referee,
    Result,
    Segment,
    SegmentPlan,
    Stage,
)
from app.floor.engine.sensitivity import Sensitivity, sensitivity
from app.floor.engine.structure import pool_sizes
from app.floor.engine.variants import evaluate, shortages
from app.floor.engine.variants import plan as run_planner
from app.floor.models import (
    FloorAssignment,
    FloorDay,
    FloorDraw,
    FloorFormat,
    FloorPin,
    FloorPiste,
    FloorPlan,
    FloorPlanActivity,
    FloorPlanSeat,
    FloorPlanSegment,
    FloorPool,
    FloorPoolMember,
)
from app.floor.roster import Roster
from app.floor.setup import Tournament, read_params, read_preferences


class SetupIncomplete(Exception):
    """The planner refuses a tournament floor Setup names incomplete."""

    def __init__(self, missing: list[str]) -> None:
        self.missing = missing
        super().__init__(", ".join(missing))


class SkeletonIncomplete(SetupIncomplete):
    """Setup is complete but the day skeleton is not: the engine is never run
    on it, and the Plan tab names each code beside its row (design
    add-plan-workbench D2)."""


@dataclass(frozen=True)
class Context:
    """What the service needs to turn engine output back into the world."""

    problem: Problem
    dates: tuple[date, ...]
    zone: ZoneInfo
    # disciplines left out because nobody is entered yet
    empty: tuple[int, ...]
    # segment id → (name, lane names of a split segment)
    segments: Mapping[int, tuple[str, tuple[str, ...]]] = field(default_factory=dict)
    # official id → name
    officials: Mapping[int, str] = field(default_factory=dict)

    def index_of(self, when: date) -> int | None:
        return self.dates.index(when) if when in self.dates else None

    def instant(self, day: int, minutes: int) -> datetime:
        local = datetime.combine(self.dates[day], time()) + timedelta(minutes=minutes)
        return local.replace(tzinfo=self.zone).astimezone(UTC)

    def local(self, instant: datetime) -> tuple[date, int]:
        # SQLite hands an aware column back naive, in UTC as it was stored
        aware = instant if instant.tzinfo is not None else instant.replace(tzinfo=UTC)
        moment = aware.astimezone(self.zone)
        return moment.date(), moment.hour * 60 + moment.minute


def _minutes(value: time) -> int:
    return value.hour * 60 + value.minute


def clock_minutes(clock: str) -> int:
    hours, mins = clock.split(":")
    return int(hours) * 60 + int(mins)


def _counts(
    session: Session, tid: int, tournament: Tournament, roster: Roster
) -> tuple[dict[str, int], dict[str, int], dict[str, set[str]], dict[str, int]]:
    """Per discipline slug: pool participants, bracket entrants, who, and a
    team discipline's largest lineup.
    Read through `people.entrants`: the roster before a discipline's
    check-in closes, its snapshot after (spec floor-planner, Which N)."""
    n_pool: dict[str, int] = {}
    n_bracket: dict[str, int] = {}
    who: dict[str, set[str]] = {}
    largest: dict[str, int] = {}
    for discipline in tournament.disciplines:
        found = people.entrants(session, tid, roster, discipline)
        if discipline.kind == "team":
            members = [key for team in found for key in team.members]
            n_pool[discipline.slug] = len(members)
            largest[discipline.slug] = max((len(team.members) for team in found), default=0)
            who[discipline.slug] = set(members)
        else:
            n_pool[discipline.slug] = len(found)
            who[discipline.slug] = {e.key for e in found}
        n_bracket[discipline.slug] = len(found)
    return n_pool, n_bracket, who, largest


def offered_counts(
    session: Session, tournament: Tournament, roster: Roster
) -> dict[int, tuple[int, ...]]:
    """Per discipline with entrants and pools of its own, the pool counts the
    planner considers: what "Počet skupin" offers (spec floor-planner, Pool
    structure follows the format and the hard rule)."""
    n_pool, _, _, largest = _counts(session, tournament.id, tournament, roster)
    formats = setup.effective(session, tournament).formats
    out: dict[int, tuple[int, ...]] = {}
    for discipline in tournament.disciplines:
        row = formats.get(discipline.id)
        n = n_pool[discipline.slug]
        if row is not None and row.takes_pools_from is None and n > 0:
            out[discipline.id] = structure.offered_counts(
                n, row.pool_min, row.pool_max, largest.get(discipline.slug, 0)
            )
    return out


def _format(row: FloorFormat, officials: bool) -> Format:
    return Format(
        pool_min=row.pool_min,
        pool_max=row.pool_max,
        advance=row.advance,
        third_place=row.third_place,
        slot_pool_bout=row.slot_pool_bout,
        slot_elim_bout=row.slot_elim_bout,
        pause=row.pause_between_pools,
        slot_team_match=row.slot_team_match,
        referees=(row.referees_pool, row.referees_elim) if officials else (0, 0),
    )


def _pins(session: Session, tid: int, ctx_dates: Sequence[date]) -> tuple[Pin, ...]:
    out: list[Pin] = []
    # an announced draw's pool count comes first: it holds over one set by hand
    for row in sorted(pins(session, tid), key=lambda row: row.kind != "pools"):
        value = row.value
        if row.kind == "pools":
            out.append(KPin(discipline=int(row.target), k=int(str(value["pools"]))))
        elif row.kind == "k":
            out.append(KPin(discipline=int(row.target), k=int(str(value["k"]))))
        elif row.kind == "place":
            when = date.fromisoformat(str(value["day"]))
            if when in ctx_dates:
                out.append(
                    PlacePin(
                        activity=row.target,
                        piste=int(str(value["piste"])),
                        day=list(ctx_dates).index(when),
                        start=clock_minutes(str(value["start"])),
                    )
                )
    return tuple(out)


def pins(session: Session, tid: int) -> list[FloorPin]:
    return list(
        session.scalars(select(FloorPin).where(FloorPin.tournament_id == tid).order_by(FloorPin.id))
    )


def build(
    session: Session,
    tournament: Tournament,
    roster: Roster,
    *,
    replan_at: datetime | None = None,
) -> Context:
    """The engine's `Problem` for this tournament as it stands, from Setup's
    effective view. Re-planning freezes what has started."""
    tid = tournament.id
    zone = ZoneInfo(tournament.timezone)
    missing = setup.setup_missing(session, tournament)
    own = [code for code in missing if not setup.is_skeleton_code(code)]
    if own:
        raise SetupIncomplete(own)
    if missing:
        raise SkeletonIncomplete(missing)
    seen = setup.effective(session, tournament)
    plans_schedule = seen.scope.plan_schedule
    formats = seen.formats
    day_rows = list(seen.days)

    dates = tuple(day.date for day in day_rows)
    index = {day.id: i for i, day in enumerate(day_rows)}
    days = tuple(
        Day(
            index=i,
            start=_minutes(day.start),
            end=_minutes(day.end),
            segments=tuple(_segment(s) for s in seen.segments.get(day.id, ())),
        )
        for i, day in enumerate(day_rows)
    )
    segment_names = {
        s.id: (s.name, tuple(lane.name or "" for lane in s.lanes) if len(s.lanes) > 1 else ())
        for found in seen.segments.values()
        for s in found
    }
    pistes = tuple(
        Piste(id=p.id, ordinal=p.ordinal, finals=p.finals)
        for p in session.scalars(
            select(FloorPiste).where(FloorPiste.tournament_id == tid).order_by(FloorPiste.ordinal)
        )
    )

    n_pool, n_bracket, who, largest = _counts(session, tid, tournament, roster)
    facts: list[DisciplineFacts] = []
    empty: list[int] = []
    for discipline in tournament.disciplines:
        row = formats[discipline.id]
        if n_bracket.get(discipline.slug, 0) == 0:
            empty.append(discipline.id)
            continue
        facts.append(
            DisciplineFacts(
                id=discipline.id,
                key=discipline.slug,
                kind=discipline.kind,
                n_pool=n_pool[discipline.slug],
                n_bracket=n_bracket[discipline.slug],
                format=_format(row, seen.scope.plan_officials),
                takes_from=row.takes_pools_from,
                largest_team=largest.get(discipline.slug, 0),
            )
        )
    slug_of = {d.id: d.slug for d in tournament.disciplines}
    shared: list[tuple[int, int, int]] = []
    for i, a in enumerate(facts):
        for b in facts[i + 1 :]:
            both = len(who.get(slug_of[a.id], set()) & who.get(slug_of[b.id], set()))
            if both:
                shared.append((min(a.id, b.id), max(a.id, b.id), both))

    referees: list[Referee] = []
    names: dict[int, str] = {}
    if seen.scope.plan_officials:
        planned = {d.id for d in facts}
        persons = [o.person_key for o, _, _, _ in seen.officials if o.person_key]
        fenced = fencing.of(
            session,
            tid,
            roster,
            [d for d in tournament.disciplines if d.id in planned],
            persons,
        )
        for official, serves, backs, available in seen.officials:
            names[official.id] = official.name
            state = fenced.get(official.person_key or "", fencing.Fencing())
            referees.append(
                Referee(
                    id=official.id,
                    ordinal=official.ordinal,
                    days=frozenset(index[d] for d in available if d in index),
                    serves=frozenset(serves) & planned,
                    reserve=frozenset(backs - serves) & planned,
                    main=official.main & planned,
                    fences=state.fences,
                    pool=tuple(sorted(state.pool.items())),
                    out=state.out,
                    finals=seen.finals.get(official.id, frozenset()) & frozenset(serves) & planned,
                )
            )

    stored = read_params(session, tid)
    preferences = read_preferences(session, tid)
    params = Params(
        prefer_larger_pools=preferences.pool_size == "larger",
        min_rest=stored.min_rest_minutes,
        slack=stored.slack_percent,
        rotate=seen.rotate,
    )

    frozen: tuple[Activity, ...] = ()
    frozen_starts: tuple[tuple[int, int], ...] = ()
    frozen_seats: tuple[PlannedSeat, ...] = ()
    standing: tuple[tuple[str, int], ...] = ()
    held: list[Pin] = []
    context = Context(
        problem=Problem(days=(), pistes=(), disciplines=()), dates=dates, zone=zone, empty=()
    )
    if replan_at is not None:
        started = progress.started(session, tid, replan_at)
        current = published(session, tid)
        placed = _activities(session, current, context)
        frozen = tuple(a for a in placed if a.id in started)
        # the rest stays on its piste where that costs nothing (design
        # keep-referees-on-their-piste D6)
        standing = tuple((a.id, a.piste) for a in placed if a.id not in started)
        # who sits on what has started stays seated there (design
        # add-referee-planning D2)
        if referees and current is not None:
            frozen_seats = _sitting(session, current, placed, frozen, seen)
        # a segment holding an activity that has started keeps its start
        # (spec floor-plan, Re-planning is asked for and never automatic;
        # design add-day-skeleton D6)
        frozen_starts = tuple(
            (segment.id, segment.start)
            for segment in _segment_spans(session, current, context)
            if any(a.day == segment.day and segment.start <= a.start < segment.end for a in frozen)
        )
        # a discipline that has started keeps the pool count it started with
        moving = {a.discipline for a in frozen}
        for entry in current.variant if current is not None else []:
            discipline = int(str(entry["discipline_id"]))
            if discipline in moving:
                held.append(KPin(discipline=discipline, k=int(str(entry["k"]))))

    problem = Problem(
        days=days,
        pistes=pistes,
        disciplines=tuple(facts),
        shared=tuple(shared),
        officials=tuple(referees),
        frozen_seats=frozen_seats,
        pins=_pins(session, tid, dates) + tuple(held),
        params=params,
        frozen=frozen,
        frozen_starts=frozen_starts,
        standing=standing,
        schedule=plans_schedule,
    )
    return Context(
        problem=problem,
        dates=dates,
        zone=zone,
        empty=tuple(empty),
        segments=segment_names,
        officials=names,
    )


def _segment(view: skeleton.SegmentView) -> Segment:
    return Segment(
        id=view.id,
        lanes=tuple(
            Lane(pistes=lane.regular, reserve=lane.reserve, items=lane.items)
            for lane in view.lanes
            if lane.items
        ),
        fixed=view.fixed,
        min=view.min or 0,
        max=view.max,
        window=(_minutes(view.window[0]), _minutes(view.window[1])) if view.window else None,
    )


@dataclass(frozen=True)
class _Span:
    id: int
    day: int
    start: int
    end: int


def _segment_spans(session: Session, plan: FloorPlan | None, context: Context) -> list[_Span]:
    """A stored version's segments, back in engine minutes and day indexes."""
    if plan is None:
        return []
    out: list[_Span] = []
    for row in session.scalars(select(FloorPlanSegment).where(FloorPlanSegment.plan_id == plan.id)):
        if row.segment_id is None:
            continue
        when, start = context.local(row.starts_at)
        _, end = context.local(row.ends_at)
        day = context.index_of(when)
        if day is not None:
            out.append(_Span(row.segment_id, day, start, end))
    return out


def planned_of(session: Session, plan: FloorPlan) -> dict[str, tuple[int | None, ...]]:
    """A version's planned seats, activity id → officials by place."""
    out: dict[str, list[int | None]] = {}
    for row in session.scalars(
        select(FloorPlanSeat).where(FloorPlanSeat.plan_id == plan.id).order_by(FloorPlanSeat.slot)
    ):
        places = out.setdefault(row.activity_id, [])
        places.extend([None] * (row.slot + 1 - len(places)))
        places[row.slot] = row.official_id
    return {k: tuple(v) for k, v in out.items()}


def _sitting(
    session: Session,
    plan: FloorPlan,
    activities: Sequence[Activity],
    frozen: Sequence[Activity],
    seen: setup.Effective,
) -> tuple[PlannedSeat, ...]:
    """Who sits on the activities that have started, as the assignment holds
    them, block by block."""
    started = {a.id for a in frozen}
    need: dict[tuple[int, Stage], int] = {}
    for d, f in seen.formats.items():
        need[(d, "pool")] = f.referees_pool
        need[(d, "elim")] = f.referees_elim
    pause = {d: f.pause_between_pools for d, f in seen.formats.items()}
    planned = planned_of(session, plan)
    members = {
        b.key: b.activities
        for b in seating.blocks(activities, pause, need, planned or None, rotate=seen.rotate)
    }
    out: list[PlannedSeat] = []
    for row in session.scalars(
        select(FloorAssignment).where(
            FloorAssignment.plan_id == plan.id, FloorAssignment.official_id.is_not(None)
        )
    ):
        if row.official_id is None:
            continue
        for activity in members.get(row.block_key, ()):
            if activity in started:
                out.append(PlannedSeat(activity, row.slot, row.official_id))
    return tuple(out)


# ------------------------------------------------------------ versions


def working(session: Session, tid: int) -> FloorPlan | None:
    return _status(session, tid, "working")


def published(session: Session, tid: int) -> FloorPlan | None:
    return _status(session, tid, "published")


def _status(session: Session, tid: int, status: str) -> FloorPlan | None:
    return session.scalar(
        select(FloorPlan).where(FloorPlan.tournament_id == tid, FloorPlan.status == status)
    )


def history(session: Session, tid: int) -> list[FloorPlan]:
    return list(
        session.scalars(
            select(FloorPlan)
            .where(FloorPlan.tournament_id == tid, FloorPlan.status == "history")
            .order_by(FloorPlan.version.desc())
        )
    )


def _activities(session: Session, plan: FloorPlan | None, context: Context) -> list[Activity]:
    if plan is None:
        return []
    out: list[Activity] = []
    rows = session.scalars(
        select(FloorPlanActivity).where(FloorPlanActivity.plan_id == plan.id)
    ).all()
    for row in rows:
        # a pool of a plan made without a schedule has no placement
        if row.piste_id is None or row.starts_at is None or row.ends_at is None:
            continue
        when, start = context.local(row.starts_at)
        _, end = context.local(row.ends_at)
        day = context.index_of(when)
        if day is None:
            continue
        out.append(
            Activity(
                id=row.activity_id,
                discipline=row.discipline_id,
                kind="pool" if row.kind == "pool" else "bout",
                ordinal=row.ordinal,
                round=row.round,
                piste=row.piste_id,
                day=day,
                start=start,
                end=end,
                final=row.final,
                size=row.size,
                segment=row.segment_id,
                lane=row.lane,
            )
        )
    return out


def activities_of(session: Session, plan: FloorPlan, context: Context) -> list[Activity]:
    """A stored version's activities, back in engine minutes and day indexes."""
    return _activities(session, plan, context)


def store(
    session: Session, tid: int, context: Context, chosen: Plan, author: int | None, now: datetime
) -> FloorPlan:
    """The chosen variant becomes the working version, replacing any."""
    previous = working(session, tid)
    if previous is not None:
        session.execute(delete(FloorPlanActivity).where(FloorPlanActivity.plan_id == previous.id))
        session.execute(delete(FloorPlanSeat).where(FloorPlanSeat.plan_id == previous.id))
        session.execute(delete(FloorPlanSegment).where(FloorPlanSegment.plan_id == previous.id))
        session.delete(previous)
        session.flush()
    version = (
        session.scalar(select(func.max(FloorPlan.version)).where(FloorPlan.tournament_id == tid))
        or 0
    ) + 1
    row = FloorPlan(
        tournament_id=tid,
        version=version,
        status="working",
        variant=choices_json(context, chosen),
        metrics=metrics_json(context, chosen),
        exclusions=[
            {
                "a": e.a,
                "b": e.b,
                "parallel_waves": list(e.parallel_waves),
                "shared": e.shared,
                "free_places": e.free_places,
            }
            for e in chosen.exclusions
        ],
        collisions=[
            {"a": c.a, "round_a": c.round_a, "b": c.b, "round_b": c.round_b}
            for c in chosen.collisions
        ],
        created_at=now,
        created_by=author,
    )
    session.add(row)
    session.flush()
    if not context.problem.schedule:
        _store_unplaced(session, row, context, chosen)
    for activity in chosen.activities:
        session.add(
            FloorPlanActivity(
                plan_id=row.id,
                activity_id=activity.id,
                discipline_id=activity.discipline,
                kind=activity.kind,
                ordinal=activity.ordinal,
                round=activity.round,
                piste_id=activity.piste,
                starts_at=context.instant(activity.day, activity.start),
                ends_at=context.instant(activity.day, activity.end),
                final=activity.final,
                size=activity.size,
                segment_id=activity.segment,
                lane=activity.lane,
            )
        )
    for seat in chosen.seats:
        if seat.official in context.officials:
            session.add(
                FloorPlanSeat(
                    plan_id=row.id,
                    activity_id=seat.activity,
                    slot=seat.slot,
                    official_id=seat.official,
                    reserve=seat.reserve,
                )
            )
    for planned in chosen.metrics.segments:
        name, lanes = context.segments.get(planned.segment, ("", ()))
        session.add(
            FloorPlanSegment(
                plan_id=row.id,
                segment_id=planned.segment,
                name=name,
                lanes=list(lanes),
                has_items=planned.has_items,
                starts_at=context.instant(planned.day, planned.start),
                ends_at=context.instant(planned.day, planned.end),
                content_ends_at=context.instant(planned.day, planned.content_end),
                shortfall=planned.shortfall,
                surplus=planned.surplus,
                idle_before=planned.idle_before,
                bound=planned.bound,
            )
        )
    session.flush()
    return row


def _store_unplaced(session: Session, row: FloorPlan, context: Context, chosen: Plan) -> None:
    """A plan without a schedule stores its pools with no piste and no time
    (design rework-floor-setup D9)."""
    facts = {d.id: d for d in context.problem.disciplines}
    for choice in chosen.choices:
        discipline = facts[choice.discipline]
        if choice.k <= 0:
            continue
        for number, size in enumerate(pool_sizes(discipline.n_pool, choice.k), start=1):
            session.add(
                FloorPlanActivity(
                    plan_id=row.id,
                    activity_id=f"{discipline.key}:pool:{number}",
                    discipline_id=discipline.id,
                    kind="pool",
                    ordinal=number,
                    round=0,
                    piste_id=None,
                    starts_at=None,
                    ends_at=None,
                    final=False,
                    size=size,
                )
            )


def _day_label(context: Context, day: int) -> str | None:
    return context.dates[day].isoformat() if context.problem.schedule and context.dates else None


def clock(minutes: int) -> str:
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def metrics_json(context: Context, chosen: Plan) -> dict[str, object]:
    m = chosen.metrics
    return {
        "last_end": {context.dates[day].isoformat(): clock(end) for day, end in m.last_end},
        "exclusion_load": m.exclusion_load,
        "collisions": m.collisions,
        "shortage": m.shortage,
        "average_pool": m.average_pool,
        "reserve_used": list(m.reserve_used),
        "segments": [segment_json(context, s) for s in m.segments],
        "deviation": m.deviation,
        "reserve_segments": [
            {"piste_id": piste, "segment_id": segment} for piste, segment in m.reserve_segments
        ],
        # the referees each day offers, which the plan was staffed from (spec
        # floor-plan, Referees that are not there are shown unasked)
        "referees": [
            {
                "day": context.dates[r.day].isoformat(),
                "available": r.regular + r.reserve,
                "main": r.main,
            }
            for r in m.staff
        ],
        # the seats by name (spec floor-planner, What the variant carries)
        "reserve_places": m.reserve_places,
        "reserve_calls": [
            {
                "official_id": official,
                "name": context.officials.get(official, ""),
                "discipline_id": discipline,
                "day": context.dates[day].isoformat(),
                "start": clock(start),
                "end": clock(end),
            }
            for official, discipline, day, start, end in m.reserve_calls
        ],
        "seated": [
            {
                "segment_id": segment,
                "official_id": official,
                "name": context.officials.get(official, ""),
                "minutes": minutes,
                "reserve": any(
                    c[0] == official
                    and any(
                        s.segment == segment and s.day == c[2] and s.start <= c[3] < s.end
                        for s in m.segments
                    )
                    for c in m.reserve_calls
                ),
            }
            for segment, official, minutes in m.seated
        ],
        "max_load": m.max_load,
        "fence_waves": [
            {
                "official_id": w.official,
                "name": context.officials.get(w.official, ""),
                "discipline_id": w.discipline,
                "wave": w.wave,
            }
            for w in chosen.fence_waves
        ],
        "fence_shortage": [
            {
                "official_id": official,
                "name": context.officials.get(official, ""),
                "discipline_id": discipline,
            }
            for official, discipline in m.fence_shortage
        ],
        # finals placed off a finals piste, and each finals referee's rest
        # (spec floor-plan, The finals referees' rest and the finals pistes)
        "finals_off": [
            {
                "discipline_id": discipline,
                "segment_id": segment,
                "segment": context.segments.get(segment, ("", ()))[0],
            }
            for discipline, segment in m.finals_off
        ],
        "finals_rest": [
            {
                "official_id": official,
                "name": context.officials.get(official, ""),
                "discipline_id": discipline,
                "minutes": minutes,
                "pause": pause,
            }
            for official, discipline, minutes, pause in m.finals_rest
        ],
        "handovers": [
            {
                "piste_id": h.piste,
                "activity_id": h.activity,
                "slot": h.slot,
                "official_id": h.official,
                "relief_id": h.relief,
            }
            for h in chosen.handovers
        ],
    }


def segment_json(context: Context, s: SegmentPlan) -> dict[str, object]:
    name, lanes = context.segments.get(s.segment, ("", ()))
    return {
        "segment_id": s.segment,
        "name": name,
        "lanes": list(lanes),
        "has_items": s.has_items,
        "day": context.dates[s.day].isoformat(),
        "start": clock(s.start),
        "end": clock(s.end),
        "content_end": clock(s.content_end),
        "shortfall": s.shortfall,
        "surplus": s.surplus,
        "idle_before": s.idle_before,
        "bound": s.bound,
    }


def _exclusions(plan: FloorPlan) -> list[Exclusion]:
    """The stored version's exclusion sets, as the engine reads them."""
    out: list[Exclusion] = []
    for entry in plan.exclusions:
        listed = entry["parallel_waves"]
        out.append(
            Exclusion(
                a=int(str(entry["a"])),
                b=int(str(entry["b"])),
                parallel_waves=tuple(int(str(w)) for w in listed)
                if isinstance(listed, list)
                else (),
                shared=int(str(entry["shared"])),
                free_places=int(str(entry["free_places"])),
            )
        )
    return out


def obstacles(session: Session, tournament: Tournament, plan: FloorPlan) -> list[str]:
    """What stands in the way of publishing (spec floor-plan, Publishing is a
    gate with its obstacles listed)."""
    found: list[str] = []
    formats = {
        row.discipline_id: row
        for row in session.scalars(
            select(FloorFormat).where(FloorFormat.tournament_id == tournament.id)
        )
    }
    for discipline in tournament.disciplines:
        if discipline.id not in formats:
            found.append(f"format:{discipline.id}")
    # what the skeleton leaves open: an item listed nowhere or out of order
    found += [
        code for code in setup.setup_missing(session, tournament) if setup.is_skeleton_code(code)
    ]
    found += [f"shortage:{a}:{b}" for a, b, _ in shortages(_exclusions(plan))]
    return found


def publish(session: Session, tid: int) -> FloorPlan:
    plan = working(session, tid)
    if plan is None:
        raise LookupError("no working version")
    previous = published(session, tid)
    if previous is not None:
        previous.status = "history"
        session.flush()
    plan.status = "published"
    _discard_unannounced_draws(session, tid)
    session.flush()
    return plan


def _discard_unannounced_draws(session: Session, tid: int) -> None:
    """A draw not yet announced was made against the plan just replaced, its
    pool count and waves included; it goes, and the next draw reads the new
    plan (spec floor-draw). An announced draw is pinned and stays."""
    draws = session.scalars(
        select(FloorDraw.id).where(FloorDraw.tournament_id == tid, FloorDraw.announced_at.is_(None))
    ).all()
    if not draws:
        return
    pools = select(FloorPool.id).where(FloorPool.draw_id.in_(draws))
    # an unannounced draw has no bouts: they are made when it is announced
    session.execute(delete(FloorPoolMember).where(FloorPoolMember.pool_id.in_(pools)))
    session.execute(delete(FloorPool).where(FloorPool.draw_id.in_(draws)))
    session.execute(delete(FloorDraw).where(FloorDraw.id.in_(draws)))


@dataclass(frozen=True)
class Change:
    activity: str
    kind: str  # moved | added | removed
    before: tuple[int, str, str] | None  # piste, date, "HH:MM"
    after: tuple[int, str, str] | None


def diff(session: Session, context: Context, tid: int) -> list[Change]:
    """The working version against the published one, by activity id."""
    work, pub = working(session, tid), published(session, tid)
    if work is None or pub is None:
        return []
    old = {a.id: a for a in _activities(session, pub, context)}
    new = {a.id: a for a in _activities(session, work, context)}

    def where(a: Activity) -> tuple[int, str, str]:
        return (a.piste, context.dates[a.day].isoformat(), clock(a.start))

    out: list[Change] = []
    for key in sorted(old.keys() | new.keys()):
        before, after = old.get(key), new.get(key)
        if before is None and after is not None:
            out.append(Change(key, "added", None, where(after)))
        elif after is None and before is not None:
            out.append(Change(key, "removed", where(before), None))
        elif before is not None and after is not None and where(before) != where(after):
            out.append(Change(key, "moved", where(before), where(after)))
    return out


def run(context: Context) -> Result:
    return run_planner(context.problem)


def sensitivity_of(session: Session, context: Context, tid: int) -> Sensitivity | None:
    """Sensitivity of the working version, scheduled again from its choices."""
    plan = working(session, tid) or published(session, tid)
    if plan is None or not context.problem.schedule:
        return None
    choices: list[Choice] = []
    for entry in plan.variant:
        discipline = int(str(entry["discipline_id"]))
        if not any(d.id == discipline for d in context.problem.disciplines):
            return None
        choices.append(Choice(discipline=discipline, k=int(str(entry["k"]))))
    chosen = evaluate(context.problem, choices)
    return None if chosen is None else sensitivity(context.problem, chosen)


# ------------------------------------------------------------ answers


def choices_json(context: Context, chosen: Plan) -> list[dict[str, object]]:
    sizes = {d.id: d.n_pool for d in context.problem.disciplines}
    return [
        {
            "discipline_id": c.discipline,
            "k": c.k,
            "sizes": list(pool_sizes(sizes[c.discipline], c.k)) if c.k > 0 else [],
        }
        for c in chosen.choices
    ]


def activity_json(context: Context, a: Activity) -> dict[str, object]:
    return {
        "id": a.id,
        "discipline_id": a.discipline,
        "kind": a.kind,
        "ordinal": a.ordinal,
        "round": a.round,
        "piste_id": a.piste,
        "day": context.dates[a.day].isoformat(),
        "start": clock(a.start),
        "end": clock(a.end),
        "final": a.final,
        "size": a.size,
        "segment_id": a.segment,
        "lane": a.lane,
    }


def spread_json(found: structure.Together) -> dict[str, int]:
    return {"pools": found.pools, "largest": found.largest, "most": found.most}


def spread_of(context: Context, choices: Iterable[tuple[int, int]]) -> list[dict[str, int]]:
    """The team disciplines a variant gives too few pools to keep teammates
    apart, computed and never stored (spec floor-plan, A variant that cannot
    keep teammates apart says so; design draw-teams-apart D7)."""
    facts = {d.id: d for d in context.problem.disciplines}
    out: list[dict[str, int]] = []
    for discipline, k in choices:
        found = (
            structure.together(k, facts[discipline].largest_team) if discipline in facts else None
        )
        if found is not None:
            out.append({"discipline_id": discipline, **spread_json(found)})
    return out


def variant_json(context: Context, chosen: Plan) -> dict[str, object]:
    return {
        "key": chosen.key,
        "choices": choices_json(context, chosen),
        "metrics": metrics_json(context, chosen)
        | {"spread": spread_of(context, ((c.discipline, c.k) for c in chosen.choices))},
        "exclusions": [
            {
                "a": e.a,
                "b": e.b,
                "parallel_waves": list(e.parallel_waves),
                "shared": e.shared,
                "free_places": e.free_places,
            }
            for e in chosen.exclusions
        ],
        "collisions": [
            {"a": c.a, "round_a": c.round_a, "b": c.b, "round_b": c.round_b}
            for c in chosen.collisions
        ],
        "activities": [activity_json(context, a) for a in chosen.activities],
    }


def stored_json(session: Session, context: Context, plan: FloorPlan | None) -> dict | None:
    if plan is None:
        return None
    return {
        "version": plan.version,
        "status": plan.status,
        "created_at": plan.created_at,
        "choices": plan.variant,
        "metrics": plan.metrics
        | {
            "spread": spread_of(
                context,
                ((int(str(c["discipline_id"])), int(str(c["k"]))) for c in plan.variant),
            )
        },
        "exclusions": plan.exclusions,
        "collisions": plan.collisions,
        "activities": [
            activity_json(context, a)
            for a in sorted(
                _activities(session, plan, context), key=lambda a: (a.day, a.start, a.piste)
            )
        ],
    }


def infeasible_json(context: Context, result: Result) -> dict[str, object] | None:
    found = result.infeasible
    if found is None:
        return None
    subject: object = found.subject
    fixed: int | None = None
    if found.reason == "pin" and found.subject.isdigit():
        index = int(found.subject)
        pin = context.problem.pins[index] if index < len(context.problem.pins) else None
        subject = _pin_label(context, pin)
    elif found.reason == "overrun" and ":" in found.subject:
        day, segment = (int(part) for part in found.subject.split(":"))
        subject = {
            "date": context.dates[day].isoformat() if day < len(context.dates) else None,
            "segment": context.segments.get(segment, ("", ()))[0],
        }
        if found.detail == "fixed":
            fixed = next(
                (s.fixed for d in context.problem.days for s in d.segments if s.id == segment), None
            )
    short = found.short
    return {
        "reason": found.reason,
        "subject": subject,
        "minutes": found.minutes,
        "detail": found.detail,
        "fixed": fixed,
        # whom the plan lacked, for what, from when
        "short": None
        if short is None
        else {
            "discipline_id": short.discipline,
            "date": context.dates[short.day].isoformat()
            if short.day < len(context.dates)
            else None,
            "at": clock(short.minute),
            "main": short.main,
        },
    }


def _pin_label(context: Context, pin: Pin | None) -> dict[str, object]:
    if isinstance(pin, KPin):
        return {"kind": "k", "target": str(pin.discipline), "k": pin.k}
    if isinstance(pin, PlacePin):
        return {"kind": "place", "target": pin.activity}
    return {"kind": "unknown", "target": ""}


def sensitivity_json(context: Context, found: Sensitivity | None) -> dict[str, object] | None:
    if found is None:
        return None
    return {
        "thresholds": [
            {"discipline_id": t.discipline, "below": t.below, "above": t.above}
            for t in found.thresholds
        ],
        "days": [
            {
                "day": context.dates[e.day].isoformat(),
                "one_fewer": e.one_fewer,
                "one_more": e.one_more,
                "two_more": e.two_more,
                "limit": e.limit,
            }
            for e in found.days
        ],
        "critical": [segment_json(context, s) for s in found.critical],
    }


def pin_errors(
    session: Session, tournament: Tournament, kind: str, target: str, value: dict[str, object]
) -> list[dict]:
    """What is wrong with a pin before it is stored, field by field."""
    errors: list[dict] = []
    disciplines = {str(d.id) for d in tournament.disciplines}
    dates = {
        d.isoformat()
        for d in session.scalars(
            select(FloorDay.date).where(FloorDay.tournament_id == tournament.id)
        )
    }
    if kind == "k" and target not in disciplines:
        errors.append({"field": "target", "code": "unknown_discipline"})
    if kind == "place" and str(value.get("day")) not in dates:
        errors.append({"field": "value.day", "code": "unknown_day"})
    if kind == "k" and not (isinstance(value.get("k"), int) and int(str(value["k"])) >= 1):
        errors.append({"field": "value.k", "code": "invalid"})
    if kind == "place":
        pistes = {
            p
            for p in session.scalars(
                select(FloorPiste.id).where(FloorPiste.tournament_id == tournament.id)
            )
        }
        if value.get("piste") not in pistes:
            errors.append({"field": "value.piste", "code": "unknown_piste"})
        start = value.get("start")
        if not (isinstance(start, str) and len(start) == 5 and start[2] == ":"):
            errors.append({"field": "value.start", "code": "invalid"})
    existing = [
        p
        for p in pins(session, tournament.id)
        if p.kind == kind and p.target == target and kind in ("k", "place")
    ]
    if existing:
        errors.append({"field": "target", "code": "duplicate"})
    return errors

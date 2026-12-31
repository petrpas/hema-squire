"""The planner's model (spec floor-planner, floor-day-skeleton; design
add-floor-planner D1, design add-day-skeleton D1).

Frozen dataclasses only. Times are whole minutes since midnight of a day, and
days are referred to by index: the service converts to and from wall-clock
time in the tournament's zone, so the engine knows no date and no timezone.
"""

from dataclasses import dataclass, field
from typing import Literal

Kind = Literal["individual", "team"]
ActivityKind = Literal["pool", "bout"]
# an activity's stage, which sets its referees per bout
Stage = Literal["pool", "elim"]
# a discipline's three items, which segments list (spec floor-day-skeleton)
Item = Literal["pools", "elim", "finals"]
# what bounds a segment's end, or what it overran
Bound = Literal["fixed", "max", "window", "day_end", "min", "order"]


@dataclass(frozen=True)
class Lane:
    """A lane of a segment: its pistes and the items it may hold. An
    undivided segment has exactly one lane."""

    pistes: tuple[int, ...]
    reserve: tuple[int, ...] = ()
    items: frozenset[tuple[int, Item]] = frozenset()


@dataclass(frozen=True)
class Segment:
    """One segment of a day's skeleton. A segment without lanes is a ceremony
    or a break. `window` is (earliest start, latest end), minutes from the
    day's midnight; the whole segment lies inside it."""

    id: int
    lanes: tuple[Lane, ...] = ()
    fixed: int | None = None
    min: int = 0
    max: int | None = None
    window: tuple[int, int] | None = None

    @property
    def lower(self) -> int:
        return self.fixed if self.fixed is not None else self.min

    @property
    def cap(self) -> int | None:
        return self.fixed if self.fixed is not None else self.max


@dataclass(frozen=True)
class Day:
    index: int
    start: int
    end: int
    segments: tuple[Segment, ...] = ()


@dataclass(frozen=True)
class Piste:
    """A piste. Which disciplines use it, and when, is its segments' to say."""

    id: int
    ordinal: int
    # finals go only on a finals piste of their lane (spec floor-planner,
    # Finals go on finals pistes)
    finals: bool = False


@dataclass(frozen=True)
class Format:
    pool_min: int
    pool_max: int
    # None is "all"
    advance: int | None
    third_place: bool
    slot_pool_bout: int
    slot_elim_bout: int
    # the pause a piste keeps after each pool
    pause: int = 10
    slot_team_match: int | None = None
    # referees per bout: (pools, elimination)
    referees: tuple[int, int] = (1, 1)

    def referees_for(self, stage: Stage) -> int:
        return self.referees[0] if stage == "pool" else self.referees[1]


@dataclass(frozen=True)
class DisciplineFacts:
    id: int
    # what activity ids are spelled with: the slug
    key: str
    kind: Kind
    # pool participants: entrants, or a team discipline's members
    n_pool: int
    # who enters the bracket's count: entrants, or a team discipline's teams
    n_bracket: int
    format: Format
    # the discipline whose pools it takes over; it then has no pools
    takes_from: int | None = None
    # the members of its largest lineup; 0 for an individual discipline
    largest_team: int = 0


@dataclass(frozen=True)
class Params:
    prefer_larger_pools: bool = True
    min_rest: int = 10
    # "Rezerva úseku": slack planned into each segment with items, percent
    slack: int = 10
    # "Střídat rozhodčí ve skupinách": every pool is a block of its own,
    # staffed by the officials free the longest (design add-referee-rotation)
    rotate: bool = False


@dataclass(frozen=True)
class Referee:
    """An official as the planner seats them (spec floor-planner, The planner
    reads a problem; design add-referee-planning D1)."""

    id: int
    # their order in Setup: the last tie-break
    ordinal: int
    days: frozenset[int]
    # disciplines served as regular
    serves: frozenset[int] = frozenset()
    # disciplines served only as reserve
    reserve: frozenset[int] = frozenset()
    # disciplines where they may hold the main place ("hlavní" or "finálový")
    main: frozenset[int] = frozenset()
    # disciplines they fence in
    fences: frozenset[int] = frozenset()
    # (discipline, pool activity id) they were drawn into, once its draw is announced
    pool: tuple[tuple[int, str], ...] = ()
    # disciplines whose elimination they are out of
    out: frozenset[int] = frozenset()
    # disciplines they are the finals referee of; also in `serves`
    finals: frozenset[int] = frozenset()

    def qualified(self, discipline: int) -> bool:
        return discipline in self.serves or discipline in self.reserve

    def backs(self, discipline: int) -> bool:
        """Serves the discipline only as reserve."""
        return discipline in self.reserve and discipline not in self.serves

    def leads(self, discipline: int) -> bool:
        """May hold the discipline's main place."""
        return discipline in self.main and self.qualified(discipline)


@dataclass(frozen=True)
class Referees:
    """Referees available on a day: those serving a discipline as regular,
    those serving only as reserve, and the main referees among all. Derived
    from the named officials, for the figures only."""

    day: int
    regular: int
    reserve: int = 0
    main: int = 0


def day_counts(officials: tuple[Referee, ...], days: tuple[Day, ...]) -> tuple[Referees, ...]:
    out: list[Referees] = []
    for day in days:
        here = [r for r in officials if day.index in r.days]
        regular = sum(1 for r in here if r.serves)
        reserve = sum(1 for r in here if not r.serves and r.reserve)
        main = sum(1 for r in here if any(r.leads(d) for d in r.main))
        out.append(Referees(day=day.index, regular=regular, reserve=reserve, main=main))
    return tuple(out)


@dataclass(frozen=True)
class PlannedSeat:
    """An official on a place of an activity's block; slot 0 is the main place."""

    activity: str
    slot: int
    official: int
    reserve: bool = False


@dataclass(frozen=True)
class Handover:
    """A fencing official relieved on a pool block from `activity` to the
    block's end, so they can fence (design add-referee-planning D4)."""

    piste: int
    activity: str
    slot: int
    official: int
    relief: int


@dataclass(frozen=True)
class FenceWave:
    """The pool wave an official fences in; the draw honours it."""

    official: int
    discipline: int
    wave: int


@dataclass(frozen=True)
class Short:
    """A placement refused for want of a referee: the first one met in the
    segment that then could not be planned, or in the nearest one before it."""

    discipline: int
    day: int
    minute: int
    # True where the main place was the one no one could take
    main: bool


@dataclass(frozen=True)
class KPin:
    discipline: int
    k: int


@dataclass(frozen=True)
class PlacePin:
    activity: str
    piste: int
    day: int
    start: int


Pin = KPin | PlacePin


@dataclass(frozen=True)
class Activity:
    # deterministic: "LS:pool:3", "LS:r2:1", "LS:third"
    id: str
    discipline: int
    kind: ActivityKind
    # pool number, or bout number within its round, from 1
    ordinal: int
    # 0 for a pool; elimination rounds count from 1, the final's is the last
    round: int
    piste: int
    day: int
    start: int
    end: int
    final: bool = False
    # pools only: participants in it
    size: int = 0
    # the segment it is placed in, and the index of the lane within it whose
    # pistes hold it; None for an activity not placed by the schedule
    segment: int | None = None
    lane: int | None = None


@dataclass(frozen=True)
class Problem:
    days: tuple[Day, ...]
    pistes: tuple[Piste, ...]
    disciplines: tuple[DisciplineFacts, ...]
    # (discipline a, discipline b, persons in both), a < b
    shared: tuple[tuple[int, int, int], ...] = ()
    # the officials by name; empty means officials are not counted
    officials: tuple[Referee, ...] = ()
    # who sits on the activities that have started
    frozen_seats: tuple[PlannedSeat, ...] = ()
    pins: tuple[Pin, ...] = ()
    params: Params = field(default_factory=Params)
    # activities that have started, kept where they stand
    frozen: tuple[Activity, ...] = ()
    # (segment id, start) of segments that have started, kept at their start
    frozen_starts: tuple[tuple[int, int], ...] = ()
    # on a re-plan, (activity id, piste) as published, kept where it costs
    # nothing (spec floor-planner, A referee stays on their piste where it
    # costs nothing); empty for a plan made anew
    standing: tuple[tuple[str, int], ...] = ()
    # False plans the pool structure only (spec floor-planner, Without a
    # schedule the planner plans pool structure only)
    schedule: bool = True


@dataclass(frozen=True)
class Choice:
    """One discipline's free decision in a variant, its k. A discipline that
    takes over has k = 0."""

    discipline: int
    k: int


@dataclass(frozen=True)
class Exclusion:
    """Discipline `a`'s pool waves that run alongside discipline `b`: the
    `shared` persons of the pair must be drawn into `a`'s other waves."""

    a: int
    b: int
    parallel_waves: tuple[int, ...]
    shared: int
    # places in a's other waves; short where fewer than `shared`
    free_places: int


@dataclass(frozen=True)
class Collision:
    """Two elimination rounds of disciplines sharing persons that overlap."""

    a: int
    round_a: int
    b: int
    round_b: int


@dataclass(frozen=True)
class SegmentPlan:
    """How one segment came out: its planned span, where its content ends,
    its slack against the target, and what bounds it (spec floor-planner,
    Each segment is planned with its slack)."""

    day: int
    segment: int
    start: int
    end: int
    content_end: int
    shortfall: int = 0
    surplus: int = 0
    idle_before: int = 0
    bound: Bound | None = None
    has_items: bool = True


@dataclass(frozen=True)
class Metrics:
    # (day, last end) for every day of the problem; an empty day ends at its start
    last_end: tuple[tuple[int, int], ...]
    exclusion_load: int
    collisions: int
    shortage: int
    average_pool: float
    # reserve pistes the variant uses, by id
    reserve_used: tuple[int, ...] = ()
    segments: tuple[SegmentPlan, ...] = ()
    # twice the shortfalls plus the surpluses, minutes
    deviation: int = 0
    # (piste, segment) for each reserve piste used
    reserve_segments: tuple[tuple[int, int], ...] = ()
    # places filled by a reserve referee: a dominance axis
    reserve_places: int = 0
    # (official, discipline, day, start, end) of each reserve called, per block
    reserve_calls: tuple[tuple[int, int, int, int, int], ...] = ()
    # (segment, official, minutes seated in it)
    seated: tuple[tuple[int, int, int], ...] = ()
    # the highest share of a segment's span one official is seated, percent
    max_load: int = 0
    # per day: referees available, reserve only, main
    staff: tuple[Referees, ...] = ()
    # (official, discipline) a fence wave could not be found for
    fence_shortage: tuple[tuple[int, int], ...] = ()
    # (discipline, segment) whose finals the lane places off a finals piste
    finals_off: tuple[tuple[int, int], ...] = ()
    # (official, discipline, minutes seated before its final, pause before it or
    # None) for each finals referee
    finals_rest: tuple[tuple[int, int, int, int | None], ...] = ()


@dataclass(frozen=True)
class Plan:
    choices: tuple[Choice, ...]
    activities: tuple[Activity, ...]
    metrics: Metrics
    exclusions: tuple[Exclusion, ...]
    collisions: tuple[Collision, ...]
    seats: tuple[PlannedSeat, ...] = ()
    handovers: tuple[Handover, ...] = ()
    fence_waves: tuple[FenceWave, ...] = ()

    @property
    def key(self) -> str:
        return ";".join(f"{c.discipline}:{c.k}" for c in self.choices)


@dataclass(frozen=True)
class Infeasible:
    """Why no variant exists, in one of four kinds that are never merged:
    a discipline whose structure cannot fit its format, a pin or a hard rule
    without which a variant would exist, or a segment too short by `minutes`
    (`detail` names the bound it overran)."""

    reason: Literal["structure", "pin", "rule", "overrun"]
    # a discipline id, a pin's index in `Problem.pins`, a rule name, or
    # "{day}:{segment id}" for an overrun
    subject: str
    minutes: int = 0
    detail: str = ""
    # the place no referee could fill, where a variant would exist with
    # officials not counted
    short: Short | None = None


@dataclass(frozen=True)
class Result:
    variants: tuple[Plan, ...]
    infeasible: Infeasible | None = None
    # disciplines whose k the enumeration cap fixed, in the order it fixed them
    capped: tuple[int, ...] = ()

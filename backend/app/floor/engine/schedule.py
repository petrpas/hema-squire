"""Filling a day's skeleton (spec floor-planner, Activities are scheduled
within days, pistes, precedence and referees; Each segment is planned with its slack;
design add-day-skeleton D2–D4).

Each day's segments are filled in order. Into a segment go, first, the
activities whose item has its deadline there, then those listed there and
later, but only in the time the segment already has. Within a pass,
activities are taken in priority order and each is put at the earliest start
any eligible piste allows, lowest piste ordinal first. The segment is then
planned at its content plus slack, held within its bounds. A segment whose
content does not fit is tried again with its reserve pistes open; failing
that, the variant overruns, naming the segment and the bound.

With officials planned, every placement is staffed by name as it is made: a
start whose places no available, qualified official can take is refused like
a start with the piste busy (design add-referee-planning D2).
"""

import math
from collections.abc import Iterable, Mapping, Sequence, Set
from dataclasses import dataclass, field, replace
from typing import NamedTuple

from app.floor.engine import officials
from app.floor.engine.model import (
    Activity,
    Bound,
    Choice,
    Day,
    DisciplineFacts,
    FenceWave,
    Handover,
    Item,
    PlacePin,
    PlannedSeat,
    Problem,
    Referee,
    Segment,
    SegmentPlan,
    Short,
    Stage,
)
from app.floor.engine.numbering import keeps_fencers_free, renumbered
from app.floor.engine.structure import advancing, bracket, pool_bouts, pool_sizes

# the rules a caller may lift to explain an empty result
RULES = ("rest", "officials")

# a minute past any day, for "no window"
_OPEN = 48 * 60


@dataclass(frozen=True)
class Template:
    """An activity before it is placed."""

    id: str
    discipline: int
    kind: str
    ordinal: int
    round: int
    duration: int
    final: bool
    size: int
    # longest chain of durations from this activity to its discipline's end
    tail: int

    @property
    def item(self) -> Item:
        if self.kind == "pool":
            return "pools"
        return "finals" if self.final else "elim"


def round_gap(rest: int, final: bool) -> int:
    """The least time before a later elimination round starts after the one
    before it: the full minimum rest before the finals, half of it, rounded
    up to a whole minute, before any other round (spec floor-planner, Rest;
    owner decision 2026-11-28)."""
    return rest if final else (rest + 1) // 2


def _gaps_ahead(rounds: int, index: int, rest: int) -> int:
    """The gaps still to come after round `index` of `rounds`."""
    return sum(round_gap(rest, final=later == rounds) for later in range(index + 1, rounds + 1))


def _sizes(discipline: DisciplineFacts, k: int, started: Sequence[Activity]) -> list[int]:
    """The pools' sizes by number. A started pool keeps its own, and the rest
    share the sizes left, the larger first."""
    sizes = list(pool_sizes(discipline.n_pool, k))
    own = {a.ordinal: a.size for a in started if a.ordinal <= k}
    left = list(sizes)
    for size in own.values():
        if size not in left:
            # the count of entrants has changed since: nothing to share out
            return sizes
        left.remove(size)
    rest = iter(left)
    return [own[n] if n in own else next(rest) for n in range(1, k + 1)]


def templates(
    discipline: DisciplineFacts, k: int, rest: int = 0, started: Sequence[Activity] = ()
) -> list[Template]:
    """A discipline's pools and elimination bouts for k pools. A discipline
    that takes over has no pools (k = 0). Tails count the gaps between
    rounds (design tune-floor-timing D3)."""
    fmt = discipline.format
    key = discipline.key
    out: list[Template] = []
    team = discipline.kind == "team"
    bout = (fmt.slot_team_match or fmt.slot_elim_bout) if team else fmt.slot_elim_bout
    shape = bracket(advancing(discipline.n_bracket, None if team else fmt.advance))
    rounds = len(shape.rounds)
    elimination = rounds * bout + _gaps_ahead(rounds, 1, rest)
    sizes = _sizes(discipline, k, started) if k > 0 and discipline.takes_from is None else ()
    for number, size in enumerate(sizes, start=1):
        duration = pool_bouts(size) * fmt.slot_pool_bout
        out.append(
            Template(
                id=f"{key}:pool:{number}",
                discipline=discipline.id,
                kind="pool",
                ordinal=number,
                round=0,
                duration=duration,
                final=False,
                size=size,
                tail=duration + fmt.pause + elimination,
            )
        )
    for index, bouts in enumerate(shape.rounds, start=1):
        last = index == rounds
        for number in range(1, bouts + 1):
            out.append(
                Template(
                    id=f"{key}:r{index}:{number}",
                    discipline=discipline.id,
                    kind="bout",
                    ordinal=number,
                    round=index,
                    duration=bout,
                    final=last,
                    size=0,
                    tail=(rounds - index + 1) * bout + _gaps_ahead(rounds, index, rest),
                )
            )
        if last and fmt.third_place and shape.size >= 4:
            out.append(
                Template(
                    id=f"{key}:third",
                    discipline=discipline.id,
                    kind="bout",
                    ordinal=2,
                    round=index,
                    duration=bout,
                    final=True,
                    size=0,
                    tail=bout,
                )
            )
    return out


@dataclass(frozen=True)
class Overrun:
    """Why a variant cannot be planned: the segment named, by how much, and
    the bound it overran."""

    day: int
    segment: int
    minutes: int
    bound: Bound
    # the referee's place refused on the way here, whether or not it caused the
    # overrun: only `variants._explain` decides what is told
    short: Short | None = None


@dataclass(frozen=True)
class Outcome:
    activities: tuple[Activity, ...]
    overrun: Overrun | None = None
    # the index in `Problem.pins` of a placement pin that cannot hold
    broken_pin: int | None = None
    # a discipline whose one piste needs more referees than its day has
    understaffed: int | None = None
    segments: tuple[SegmentPlan, ...] = ()
    # (piste, segment) for every reserve piste used
    reserve_used: tuple[tuple[int, int], ...] = ()
    seats: tuple[PlannedSeat, ...] = ()
    handovers: tuple[Handover, ...] = ()
    fence_waves: tuple[FenceWave, ...] = ()
    fence_shortage: tuple[tuple[int, int], ...] = ()
    finals_off: tuple[tuple[int, int], ...] = ()


def _overlaps(a_start: int, a_end: int, b_start: int, b_end: int) -> bool:
    return a_start < b_end and b_start < a_end


def stage_of(activity_kind: str) -> Stage:
    return "pool" if activity_kind == "pool" else "elim"


def needs(problem: Problem) -> dict[tuple[int, Stage], int]:
    """Referees one running piste needs, by discipline and stage."""
    out: dict[tuple[int, Stage], int] = {}
    for d in problem.disciplines:
        out[(d.id, "pool")] = d.format.referees_for("pool")
        out[(d.id, "elim")] = d.format.referees_for("elim")
    return out


# ------------------------------------------------------------ bounds


@dataclass(frozen=True)
class Limit:
    """The latest a segment may end, and what sets it: its own window, a
    later segment's window, or the day's end."""

    end: int
    bound: Bound
    # the segment whose window or position sets it
    by: int


def latest_ends(day: Day) -> list[Limit]:
    """A backward pass over the day's segments (design add-day-skeleton D2):
    each segment's latest end that lets every later segment keep its window,
    at their lower bounds, and the day end by its end."""
    out: list[Limit] = []
    following: Limit | None = None
    after: Segment | None = None
    for segment in reversed(day.segments):
        if following is None or after is None:
            limit = Limit(day.end, "day_end", segment.id)
        else:
            limit = Limit(following.end - after.lower, following.bound, following.by)
        if segment.window is not None and segment.window[1] < limit.end:
            limit = Limit(segment.window[1], "window", segment.id)
        out.append(limit)
        following, after = limit, segment
    out.reverse()
    return out


def skeleton_overrun(problem: Problem) -> Overrun | None:
    """A skeleton that no content could fit: its lower bounds alone miss a
    window or the day's end. Named before any variant is tried."""
    for day in problem.days:
        limits = latest_ends(day)
        clock = day.start
        for segment, limit in zip(day.segments, limits, strict=True):
            if segment.window is not None:
                clock = max(clock, segment.window[0])
            end = clock + segment.lower
            if end > limit.end:
                return Overrun(day.index, limit.by, end - limit.end, limit.bound)
            clock = end
    return None


# ------------------------------------------------------------ placement state


# a referee's place on an activity: (day, start, end), the gap before it in
# its block included
_Span = tuple[int, int, int]


class _State(NamedTuple):
    """A placement's state to go back to: counts of what only grows, copies
    of the rest."""

    placed: int
    busy: dict[tuple[int, int], list[tuple[int, int]]]
    seats: dict[str, tuple[int, ...]]
    held: dict[int, dict[str, _Span]]
    minutes: dict[int, int]
    handovers: int
    fence_waves: int
    fence_shortage: int


@dataclass
class _Floor:
    """The state of a placement in progress, officials' seats included
    (design add-referee-planning D2)."""

    problem: Problem
    need: Mapping[tuple[int, Stage], int]
    capped: bool
    pause: Mapping[int, int] = field(default_factory=dict)
    placed: list[Activity] = field(default_factory=list)
    # a piste's busy spans, per day
    busy: dict[tuple[int, int], list[tuple[int, int]]] = field(default_factory=dict)
    # activity id -> its officials by place, the main place first
    seats: dict[str, tuple[int, ...]] = field(default_factory=dict)
    # official -> activity id -> the span they hold it
    held: dict[int, dict[str, _Span]] = field(default_factory=dict)
    # official -> minutes seated so far, every day counted
    minutes: dict[int, int] = field(default_factory=dict)
    handovers: list[Handover] = field(default_factory=list)
    fence_waves: list[FenceWave] = field(default_factory=list)
    # of each fence wave, in the same order: its official and its pools' times
    fence_spans: list[tuple[int, list[_Span]]] = field(default_factory=list)
    fence_shortage: list[tuple[int, int]] = field(default_factory=list)
    # the earliest placement refused for want of a referee in this segment
    short: Short | None = None
    # (discipline, segment) whose finals a lane holds no finals piste for
    finals_off: set[tuple[int, int]] = field(default_factory=set)
    index: dict[str, Activity] = field(default_factory=dict)
    bouts: dict[int, list[Activity]] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.refs = sorted(self.problem.officials, key=lambda r: (r.ordinal, r.id))
        # every pool its own block, staffed by those free the longest
        self.rotate = self.problem.params.rotate
        self.standing = dict(self.problem.standing)
        # who an activity keeps off: a discipline's bouts its fencers not yet
        # out, a drawn pool its fencers
        self.fence_bout: dict[int, list[Referee]] = {}
        self.fence_pool: dict[str, list[Referee]] = {}
        for r in self.refs:
            for d in r.fences - r.out:
                self.fence_bout.setdefault(d, []).append(r)
            for _, pool in r.pool:
                self.fence_pool.setdefault(pool, []).append(r)

    def snapshot(self) -> _State:
        return _State(
            len(self.placed),
            {k: list(v) for k, v in self.busy.items()},
            dict(self.seats),
            {k: dict(v) for k, v in self.held.items()},
            dict(self.minutes),
            len(self.handovers),
            len(self.fence_waves),
            len(self.fence_shortage),
        )

    def restore(self, state: _State) -> None:
        del self.placed[state.placed :]
        self.busy = state.busy
        self.seats = state.seats
        self.held = state.held
        self.minutes = state.minutes
        del self.handovers[state.handovers :]
        del self.fence_waves[state.fence_waves :]
        del self.fence_spans[state.fence_waves :]
        del self.fence_shortage[state.fence_shortage :]
        self.index = {a.id: a for a in self.placed}
        self.bouts = {}
        for a in self.placed:
            if a.kind == "bout":
                self.bouts.setdefault(a.discipline, []).append(a)

    # -------------------------------------------------- officials

    def _free(self, official: int, day: int, start: int, end: int) -> bool:
        return not any(
            d == day and _overlaps(s, e, start, end)
            for d, s, e in self.held.get(official, {}).values()
        )

    def _fresh(self, official: int, day: int, start: int) -> int:
        """Minutes since the official's last seat that day ended, at `start`;
        one not yet seated that day counts as free the longest (design
        add-referee-rotation D1). Read from the seats held, so a trial
        placement's restore takes it back too."""
        ends = [e for d, _, e in self.held.get(official, {}).values() if d == day and e <= start]
        return start - max(ends) if ends else _OPEN

    def _fencing(self, r: Referee, day: int, start: int, end: int) -> bool:
        """Whether the official fences at some moment of the span: in their
        drawn pool, in the wave chosen for them before the draw, or in an
        elimination they are not out of."""
        for official, spans in self.fence_spans:
            if official == r.id and any(
                d == day and _overlaps(s, e, start, end) for d, s, e in spans
            ):
                return True
        for _, pool in r.pool:
            a = self.index.get(pool)
            if a is not None and a.day == day and _overlaps(a.start, a.end, start, end):
                return True
        for d in r.fences - r.out:
            for a in self.bouts.get(d, ()):
                if a.day == day and _overlaps(a.start, a.end, start, end):
                    return True
        return False

    def _neighbours(
        self, piste: int, template: Template, day: int, start: int
    ) -> tuple[Activity | None, Activity | None]:
        """The activities of its block on either side, if it joins one."""
        end = start + template.duration
        stage = stage_of(template.kind)
        pause = self.pause.get(template.discipline, 0)
        before: Activity | None = None
        after: Activity | None = None
        for a in self.placed:
            if (
                a.piste != piste
                or a.day != day
                or a.discipline != template.discipline
                or stage_of(a.kind) != stage
                or a.final != template.final
            ):
                continue
            if a.end <= start and start - a.end <= pause and (before is None or a.end > before.end):
                before = a
            joins_after = a.start >= end and a.start - end <= pause
            if joins_after and (after is None or a.start < after.start):
                after = a
        return before, after

    def staff(
        self, piste: int, template: Template, day: int, start: int
    ) -> tuple[tuple[int, ...], _Span] | None:
        """The officials who would sit on the activity placed here, and the
        span they would hold; None where its places cannot all be filled."""
        end = start + template.duration
        fencers = (
            self.fence_bout.get(template.discipline, [])
            if template.kind != "pool"
            else self.fence_pool.get(template.id, [])
        )
        # the activity cannot run while a fencer in it referees elsewhere
        if self.capped and any(not self._free(r.id, day, start, end) for r in fencers):
            return None
        fence = {r.id for r in fencers}
        need = self.need.get((template.discipline, stage_of(template.kind)), 0)
        if not self.capped or need == 0:
            return (), (day, start, end)
        # with rotation a pool joins no block: it is staffed anew
        rotating = self.rotate and template.kind == "pool"
        before, after = (None, None) if rotating else self._neighbours(piste, template, day, start)
        span = (day, before.end if before else start, after.start if after else end)
        if before is not None and after is not None:
            if self.seats.get(before.id) != self.seats.get(after.id):
                return None
        joined = before or after
        by_id = {r.id: r for r in self.refs}
        if joined is not None:
            kept = self.seats.get(joined.id, ())
            for official in kept:
                r = by_id.get(official)
                if (
                    r is None
                    or official in fence
                    or not self._free(official, *span)
                    or self._fencing(r, day, start, end)
                ):
                    return None
            return kept, span
        chosen: list[int] = []
        for slot in range(need):
            found = [
                r
                for r in self.refs
                if day in r.days
                and r.qualified(template.discipline)
                and r.id not in chosen
                and r.id not in fence
                and (slot > 0 or r.leads(template.discipline))
                and self._free(r.id, day, start, end)
                and not self._fencing(r, day, start, end)
            ]
            if not found:
                if self.short is None or start < self.short.minute:
                    self.short = Short(template.discipline, day, start, slot == 0)
                return None
            best = min(
                found,
                key=lambda r: officials.order(
                    r.backs(template.discipline),
                    r.leads(template.discipline),
                    slot,
                    self.minutes.get(r.id, 0),
                    r.ordinal,
                    elsewhere=template.final and template.discipline not in r.finals,
                    spared=bool(r.finals),
                    fresh=self._fresh(r.id, day, start) if rotating else 0,
                ),
            )
            chosen.append(best.id)
        return tuple(chosen), span

    def _seat(self, official: int, activity: str, span: _Span) -> None:
        self.held.setdefault(official, {})[activity] = span
        self.minutes[official] = self.minutes.get(official, 0) + span[2] - span[1]

    def _unseat(self, official: int, activity: str) -> None:
        span = self.held.get(official, {}).pop(activity, None)
        if span is not None:
            self.minutes[official] = self.minutes.get(official, 0) - (span[2] - span[1])

    def handover(self, discipline: int) -> None:
        """Once a discipline's pools are all placed: each official who fences
        it, its draw not yet made, fences its last wave where they can be
        relieved of every place over it, else the latest earlier wave; none
        where no wave allows it (spec floor-planner, Referees who fence)."""
        pools = [a for a in self.placed if a.discipline == discipline and a.kind == "pool"]
        if not pools or not self.capped:
            return
        wave_of = waves(pools, discipline)
        top = max(wave_of.values())
        drawn = {r.id for r in self.refs if any(d == discipline for d, _ in r.pool)}
        fencing = [r for r in self.refs if discipline in r.fences and r.id not in drawn]
        relievers = [r for r in self.refs if r not in fencing]
        for r in fencing:
            for wave in range(top, 0, -1):
                spans = [(a.day, a.start, a.end) for a in pools if wave_of[a.id] == wave]
                state = self.snapshot()
                if self._relieve(r, discipline, spans, relievers):
                    self.fence_waves.append(FenceWave(r.id, discipline, wave))
                    self.fence_spans.append((r.id, spans))
                    break
                self.restore(state)
            else:
                self.fence_shortage.append((r.id, discipline))

    def _relieve(
        self,
        r: Referee,
        discipline: int,
        spans: list[tuple[int, int, int]],
        relievers: list[Referee],
    ) -> bool:
        if self.rotate:
            return self._relieve_pools(r, spans, relievers)
        over = [
            self.index[activity]
            for activity, (day, start, end) in self.held.get(r.id, {}).items()
            if activity in self.index
            and any(d == day and _overlaps(s, e, start, end) for d, s, e in spans)
        ]
        if any(a.discipline != discipline or a.kind != "pool" for a in over):
            return False
        # per piste, from the first place over the wave to the block's end
        for piste in sorted({a.piste for a in over}):
            first = min((a for a in over if a.piste == piste), key=lambda a: a.start)
            slot = self.seats[first.id].index(r.id)
            run = sorted(
                (
                    a
                    for a in self.placed
                    if a.piste == piste
                    and a.day == first.day
                    and a.discipline == discipline
                    and a.kind == "pool"
                    and a.start >= first.start
                ),
                key=lambda a: a.start,
            )
            taken: list[Activity] = []
            for a in run:
                here = self.seats.get(a.id, ())
                if slot >= len(here) or here[slot] != r.id:
                    break
                taken.append(a)
            held = {a.id: self.held[r.id][a.id] for a in taken}
            for a in taken:
                self._unseat(r.id, a.id)
            found = [
                x
                for x in relievers
                if first.day in x.days
                and x.qualified(discipline)
                and (slot > 0 or x.leads(discipline))
                and all(x.id not in self.seats.get(a.id, ()) for a in taken)
                and all(self._free(x.id, *held[a.id]) for a in taken)
                and not any(self._fencing(x, a.day, a.start, a.end) for a in taken)
            ]
            if not found:
                return False
            best = min(
                found,
                key=lambda x: officials.order(
                    x.backs(discipline),
                    x.leads(discipline),
                    slot,
                    self.minutes.get(x.id, 0),
                    x.ordinal,
                    spared=bool(x.finals),
                ),
            )
            for a in taken:
                here = list(self.seats[a.id])
                here[slot] = best.id
                self.seats[a.id] = tuple(here)
                self._seat(best.id, a.id, held[a.id])
            self.handovers.append(Handover(piste, first.id, slot, r.id, best.id))
        return True

    def _relieve_pools(
        self, r: Referee, spans: list[tuple[int, int, int]], relievers: list[Referee]
    ) -> bool:
        """With rotation every pool is its own block: the official is relieved
        of each pool overlapping the fence wave, in any discipline, each
        staffed again by the same order. A seat on an elimination or finals
        block there rules the wave out. Nothing is handed over midway (design
        add-referee-rotation D4)."""
        over = sorted(
            (
                self.index[activity]
                for activity, (day, start, end) in self.held.get(r.id, {}).items()
                if activity in self.index
                and any(d == day and _overlaps(s, e, start, end) for d, s, e in spans)
            ),
            key=lambda a: (a.day, a.start, a.piste),
        )
        if any(a.kind != "pool" for a in over):
            return False
        for a in over:
            slot = self.seats[a.id].index(r.id)
            span = self.held[r.id][a.id]
            self._unseat(r.id, a.id)
            found = [
                x
                for x in relievers
                if a.day in x.days
                and x.qualified(a.discipline)
                and (slot > 0 or x.leads(a.discipline))
                and x.id not in self.seats.get(a.id, ())
                and self._free(x.id, *span)
                and not self._fencing(x, a.day, a.start, a.end)
            ]
            if not found:
                return False
            best = min(
                found,
                key=lambda x: officials.order(
                    x.backs(a.discipline),
                    x.leads(a.discipline),
                    slot,
                    self.minutes.get(x.id, 0),
                    x.ordinal,
                    spared=bool(x.finals),
                    fresh=self._fresh(x.id, a.day, a.start),
                ),
            )
            here = list(self.seats[a.id])
            here[slot] = best.id
            self.seats[a.id] = tuple(here)
            self._seat(best.id, a.id, span)
        return True

    def keep_pistes(self) -> None:
        """With rotation, a referee who sits again in the next wave keeps the
        piste they just left (owner, 2026-11-28). Pools are taken in order of
        start; where a pool's place is held by someone whose last seat was
        elsewhere, while the referee of that place in the pool just before it
        on the same piste sits in a pool starting at the same minute, the two
        swap, if every hard rule holds and the swap calls no reserve and puts
        no main referee on a side place it did not before. Both pools start
        together, so nobody's rest changes. A referee on the piste of their
        last seat is never moved, so one pass ends it (design
        add-referee-rotation D9)."""
        by_id = {r.id: r for r in self.refs}
        pools = sorted(
            (a for a in self.placed if a.kind == "pool" and a.id in self.seats),
            key=lambda a: (a.day, a.start, a.piste, a.id),
        )

        def last_seat(official: int, day: int, before: int) -> Activity | None:
            ends = [
                (span[2], activity)
                for activity, span in self.held.get(official, {}).items()
                if span[0] == day and span[2] <= before and activity in self.index
            ]
            return self.index[max(ends)[1]] if ends else None

        def home(official: int, pool: Activity) -> bool:
            seat = last_seat(official, pool.day, pool.start)
            return seat is not None and seat.piste == pool.piste

        def cost(official: int, pool: Activity, slot: int) -> tuple[int, int]:
            r = by_id[official]
            return (int(r.backs(pool.discipline)), int(slot > 0 and r.leads(pool.discipline)))

        def may_sit(official: int, pool: Activity, slot: int, leaving: str) -> bool:
            r = by_id[official]
            return (
                pool.day in r.days
                and r.qualified(pool.discipline)
                and (slot > 0 or r.leads(pool.discipline))
                and official not in self.seats[pool.id]
                and not any(
                    d == pool.day and _overlaps(s, e, pool.start, pool.end)
                    for activity, (d, s, e) in self.held.get(official, {}).items()
                    if activity != leaving
                )
                and not self._fencing(r, pool.day, pool.start, pool.end)
            )

        for pool in pools:
            before = max(
                (
                    a
                    for a in self.placed
                    if a.piste == pool.piste and a.day == pool.day and a.end <= pool.start
                ),
                key=lambda a: a.end,
                default=None,
            )
            if before is None or before.kind != "pool" or before.id not in self.seats:
                continue
            for slot, holder in enumerate(self.seats[pool.id]):
                if slot >= len(self.seats[before.id]):
                    break
                keeper = self.seats[before.id][slot]
                if keeper == holder or home(holder, pool):
                    continue
                seat = last_seat(keeper, pool.day, pool.start)
                if seat is None or seat.id != before.id:
                    continue
                other = next(
                    (
                        a
                        for a in pools
                        if a is not pool
                        and a.day == pool.day
                        and a.start == pool.start
                        and keeper in self.seats[a.id]
                    ),
                    None,
                )
                if other is None:
                    continue
                there = self.seats[other.id].index(keeper)
                if not (
                    may_sit(keeper, pool, slot, other.id) and may_sit(holder, other, there, pool.id)
                ):
                    continue
                was = tuple(
                    map(sum, zip(cost(holder, pool, slot), cost(keeper, other, there), strict=True))
                )
                now = tuple(
                    map(sum, zip(cost(keeper, pool, slot), cost(holder, other, there), strict=True))
                )
                if now > was:
                    continue
                self._unseat(holder, pool.id)
                self._unseat(keeper, other.id)
                here = list(self.seats[pool.id])
                here[slot] = keeper
                self.seats[pool.id] = tuple(here)
                away = list(self.seats[other.id])
                away[there] = holder
                self.seats[other.id] = tuple(away)
                self._seat(keeper, pool.id, (pool.day, pool.start, pool.end))
                self._seat(holder, other.id, (other.day, other.start, other.end))

    def number_pools(self, kept: Set[str]) -> None:
        """Number each discipline's pools by wave, the pools in `kept` aside,
        and carry the new ids to all that names a pool. Where that would seat an
        official over the pool they are drawn in, which is known by its number,
        the discipline keeps the numbers it was placed under."""
        order = {p.id: p.ordinal for p in self.problem.pistes}
        seated: dict[int, list[Activity]] = {}
        for activity, people in self.seats.items():
            for official in people:
                seated.setdefault(official, []).append(self.index[activity])
        new: dict[str, Activity] = {}
        for discipline in {a.discipline for a in self.placed if a.kind == "pool"}:
            pools = [a for a in self.placed if a.discipline == discipline and a.kind == "pool"]
            found = renumbered(pools, waves(pools, discipline), order, kept)
            if keeps_fencers_free(found, self.refs, discipline, seated):
                new |= found

        def named(activity: str) -> str:
            return new[activity].id if activity in new else activity

        self.placed = [new.get(a.id, a) for a in self.placed]
        self.index = {a.id: a for a in self.placed}
        self.seats = {named(k): v for k, v in self.seats.items()}
        self.held = {o: {named(k): v for k, v in spans.items()} for o, spans in self.held.items()}
        self.handovers = [replace(h, activity=named(h.activity)) for h in self.handovers]

    # -------------------------------------------------- pistes

    def fits(self, piste: int, template: Template, day: int, start: int) -> bool:
        end = start + template.duration
        for b_start, b_end in self.busy.get((piste, day), ()):
            if _overlaps(start, end, b_start, b_end):
                return False
        return self.staff(piste, template, day, start) is not None

    def earliest(
        self, template: Template, pistes: list[int], day: int, ready: int
    ) -> tuple[int, int] | None:
        """(start, piste) at the earliest start any piste allows, lowest
        ordinal first among equal starts."""
        best: tuple[int, int] | None = None
        day_placed_ends = [a.end for a in self.placed if a.day == day]
        for order, piste in enumerate(pistes):
            candidates = sorted(
                {ready}
                | {e for _, e in self.busy.get((piste, day), ()) if e > ready}
                | {e for e in day_placed_ends if e > ready}
            )
            for start in candidates:
                if best is not None and start >= best[0]:
                    break
                if self.fits(piste, template, day, start):
                    if best is None or start < best[0]:
                        best = (start, order)
                    break
        if best is None:
            return None
        return best[0], pistes[best[1]]

    def _last_piste(self, official: int, day: int, start: int) -> int | None:
        """The piste of the official's last seat that day before `start`."""
        before = [
            a
            for activity in self.held.get(official, {})
            if (a := self.index[activity]).day == day and a.end <= start
        ]
        return max(before, key=lambda a: a.end).piste if before else None

    def steadiest(self, template: Template, pistes: list[int], day: int, start: int) -> int:
        """Of the pistes the activity could start on at `start`, the one that
        makes its referees change pistes least; on a re-plan, before that, the
        one it was published on. At least one of `pistes` fits it then (spec
        floor-planner, A referee stays on their piste where it costs nothing;
        design keep-referees-on-their-piste D2, D6)."""
        finals = {p.id for p in self.problem.pistes if p.finals}
        to_finals = template.kind == "bout" and any(p in finals for p in pistes)

        standing = self.standing.get(template.id)

        def cost(piste: int, people: tuple[int, ...]) -> tuple[bool, int, bool]:
            moved = standing is not None and piste != standing
            changes = sum(
                self._last_piste(official, day, start) not in (None, piste) for official in people
            )
            if not to_finals:
                return moved, changes, False
            for_final = [r for r in self.refs if r.id in people and template.discipline in r.finals]
            # off the finals piste, each of them still goes there for the final
            onward = 0 if piste in finals else len(for_final)
            return moved, changes + onward, (piste in finals) != bool(for_final)

        found: list[tuple[tuple[bool, int, bool], int, int]] = []
        for order, piste in enumerate(pistes):
            if not self.fits(piste, template, day, start):
                continue
            staffed = self.staff(piste, template, day, start)
            if staffed is not None:
                found.append((cost(piste, staffed[0]), order, piste))
        return min(found)[2]

    def put(
        self,
        activity: Activity,
        pause: int = 0,
        staffed: tuple[tuple[int, ...], _Span] | None = None,
    ) -> None:
        """A pool keeps its piste for the pause after it."""
        self.placed.append(activity)
        self.index[activity.id] = activity
        if activity.kind == "bout":
            self.bouts.setdefault(activity.discipline, []).append(activity)
        tail = pause if activity.kind == "pool" else 0
        self.busy.setdefault((activity.piste, activity.day), []).append(
            (activity.start, activity.end + tail)
        )
        if staffed is not None and staffed[0]:
            people, span = staffed
            self.seats[activity.id] = people
            for official in people:
                self._seat(official, activity.id, span)

    def planned_seats(self) -> tuple[PlannedSeat, ...]:
        by_id = {r.id: r for r in self.refs}
        out: list[PlannedSeat] = []
        for activity, people in sorted(self.seats.items()):
            discipline = self.index[activity].discipline if activity in self.index else None
            for slot, official in enumerate(people):
                r = by_id.get(official)
                reserve = r is not None and discipline is not None and r.backs(discipline)
                out.append(PlannedSeat(activity, slot, official, reserve))
        return tuple(out)


def waves(activities: Sequence[Activity], discipline: int) -> dict[str, int]:
    """Each pool's wave, from 1, by the clock: a wave is the pools that start
    before any pool of it has ended, and the first to start after that opens
    the next. Pools that start together therefore share a wave wherever they
    stand, and no piste holds two of one wave (spec floor-planner, Pools are
    numbered by wave)."""
    out: dict[str, int] = {}
    wave = 0
    # the day and minute the wave's first pool ends
    ends: tuple[int, int] | None = None
    pools = sorted(
        (a for a in activities if a.discipline == discipline and a.kind == "pool"),
        key=lambda a: (a.day, a.start, a.piste),
    )
    for pool in pools:
        end = (pool.day, pool.end)
        if ends is None or (pool.day, pool.start) >= ends:
            wave += 1
            ends = end
        else:
            ends = min(ends, end)
        out[pool.id] = wave
    return out


# ------------------------------------------------------------ the scheduler


@dataclass(frozen=True)
class _Position:
    """Where a segment stands in the tournament: day, then skeleton order."""

    day: int
    ordinal: int


def _listings(problem: Problem) -> dict[tuple[int, Item], list[_Position]]:
    out: dict[tuple[int, Item], list[_Position]] = {}
    for day in problem.days:
        for ordinal, segment in enumerate(day.segments):
            for lane in segment.lanes:
                for listed in lane.items:
                    out.setdefault(listed, []).append(_Position(day.index, ordinal))
    return out


def _lane_pistes(
    segment: Segment,
    reserve_open: bool,
    extra_pistes: int,
    fewer_pistes: int,
) -> list[tuple[list[int], list[int]]]:
    """Each lane's (regular, reserve) pistes as this run sees them. A
    hypothetical piste for sensitivity has a negative id of its own lane."""
    out: list[tuple[list[int], list[int]]] = []
    for index, lane in enumerate(segment.lanes):
        regular = list(lane.pistes)
        if fewer_pistes:
            regular = regular[: max(len(regular) - fewer_pistes, 0)]
        regular += [-(1000 * (index + 1) + n) for n in range(extra_pistes)]
        out.append((regular, list(lane.reserve) if reserve_open else []))
    return out


def schedule(
    problem: Problem,
    choices: Iterable[Choice],
    *,
    lifted: frozenset[str] = frozenset(),
    ignored_pin: int | None = None,
    extra_pistes: int = 0,
    fewer_pistes: int = 0,
    steady: bool = False,
) -> Outcome:
    """Place every activity of the chosen variant into the skeleton. `lifted`
    names hard rules left out and `ignored_pin` a pin left out, both only to
    explain an empty result; `extra_pistes` and `fewer_pistes` change every
    lane's regular piste count, only for sensitivity. `steady` lets a referee
    keep their piste where another is free at the same start; whether that is
    worth it is for `variants.scheduled` to say."""
    by_id = {d.id: d for d in problem.disciplines}
    chosen = {c.discipline: c for c in choices}
    need = needs(problem)
    capped = bool(problem.officials) and "officials" not in lifted
    floor = _Floor(
        problem=problem,
        need=need,
        capped=capped,
        pause={d.id: d.format.pause for d in problem.disciplines},
    )
    rest = 0 if "rest" in lifted else problem.params.min_rest
    listings = _listings(problem)
    finals_pistes = {p.id for p in problem.pistes if p.finals}

    def pause_of(discipline: int) -> int:
        return by_id[discipline].format.pause

    # a discipline whose one piste outnumbers its day's qualified referees,
    # or has no main referee to lead it, never fits
    if capped:
        for discipline_id in chosen:
            for (listed_discipline, item), positions in listings.items():
                if listed_discipline != discipline_id:
                    continue
                stage: Stage = "pool" if item == "pools" else "elim"
                wanted = need[(discipline_id, stage)]
                if wanted == 0:
                    continue
                for position in positions:
                    here = [
                        r
                        for r in problem.officials
                        if position.day in r.days and r.qualified(discipline_id)
                    ]
                    if wanted > len(here) or not any(r.leads(discipline_id) for r in here):
                        return Outcome((), understaffed=discipline_id)

    pending: dict[str, Template] = {}
    for discipline_id, choice in chosen.items():
        started = [a for a in problem.frozen if a.discipline == discipline_id and a.kind == "pool"]
        for template in templates(by_id[discipline_id], choice.k, rest, started):
            pending[template.id] = template

    # what has started stays where it stands, with who sits on it
    sitting: dict[str, list[tuple[int, int]]] = {}
    for seat in problem.frozen_seats:
        sitting.setdefault(seat.activity, []).append((seat.slot, seat.official))
    for activity in problem.frozen:
        people = tuple(o for _, o in sorted(sitting.get(activity.id, [])))
        floor.put(
            activity,
            pause_of(activity.discipline) if activity.discipline in by_id else 0,
            (people, (activity.day, activity.start, activity.end)),
        )
        pending.pop(activity.id, None)

    pinned: dict[str, tuple[int, PlacePin]] = {}
    for index, pin in enumerate(problem.pins):
        if index == ignored_pin or not isinstance(pin, PlacePin):
            continue
        if pin.activity in pending:
            pinned[pin.activity] = (index, pin)
        elif not any(a.id == pin.activity for a in problem.frozen):
            return Outcome(tuple(floor.placed), broken_pin=index)

    pinned_ids = frozenset(pinned)

    def deadline(template: Template) -> _Position | None:
        positions = listings.get((template.discipline, template.item))
        return positions[-1] if positions else None

    def predecessors_done(template: Template) -> bool:
        if template.round == 0:
            return True
        if template.round == 1:
            source = by_id[template.discipline].takes_from or template.discipline
            return not any(t.discipline == source and t.round == 0 for t in pending.values())
        return not any(
            t.discipline == template.discipline and t.round == template.round - 1
            for t in pending.values()
        )

    def ready_of(template: Template, day: int, start: int) -> int:
        ready = start
        discipline = by_id[template.discipline]
        if template.round == 1:
            seeds_from = discipline.takes_from or discipline.id
            pools = [
                a.end
                for a in floor.placed
                if a.discipline == seeds_from and a.round == 0 and a.day == day
            ]
            if pools:
                ready = max(ready, max(pools) + rest)
        elif template.round > 1:
            earlier = [
                a.end
                for a in floor.placed
                if a.discipline == template.discipline
                and a.round == template.round - 1
                and a.day == day
            ]
            if earlier:
                ready = max(ready, max(earlier) + round_gap(rest, template.final))
        return ready

    def priority(t: Template) -> tuple[bool, int, int, int, str]:
        # a pinned activity takes its place first; a taken-over discipline
        # waits on its source
        follows = 1 if by_id[t.discipline].takes_from is not None else 0
        return (t.id not in pinned, t.round, follows, -t.tail, t.id)

    def fill(
        segment: Segment,
        lanes: list[tuple[list[int], list[int]]],
        day: int,
        here: _Position,
        start: int,
        upper: int,
    ) -> tuple[Outcome | None, int, list[int]]:
        """One segment's two passes. Returns a failure (a broken pin, or an
        item that cannot follow what it needs), the content's end, and the
        reserve pistes used."""
        eligible: dict[str, list[int]] = {}

        def pistes_for(template: Template) -> list[int]:
            key = f"{template.discipline}:{template.item}"
            found = eligible.get(key)
            if found is None:
                regular: list[int] = []
                reserve: list[int] = []
                for lane, (lane_regular, lane_reserve) in zip(segment.lanes, lanes, strict=True):
                    if (template.discipline, template.item) in lane.items:
                        regular += lane_regular
                        reserve += lane_reserve
                found = regular + reserve
                # a final waits for a finals piste where its lane holds one
                # (spec floor-planner, Finals go on finals pistes)
                if template.final and finals_pistes:
                    marked = [p for p in found if p in finals_pistes]
                    if marked:
                        found = marked
                    else:
                        floor.finals_off.add((template.discipline, segment.id))
                eligible[key] = found
            return found

        reserve_ids = {p for _, lane_reserve in lanes for p in lane_reserve}
        content_end = start

        def place(template: Template, horizon: int | None) -> bool | Outcome:
            nonlocal content_end
            pistes = pistes_for(template)
            if not pistes:
                return False
            ready = ready_of(template, day, start)
            if template.id in pinned:
                index, pin = pinned[template.id]
                if pin.day != day or pin.piste not in pistes or pin.start < ready:
                    return False
                if horizon is not None and pin.start + template.duration > horizon:
                    return False
                if not floor.fits(pin.piste, template, day, pin.start):
                    return Outcome((), broken_pin=index)
                found: tuple[int, int] | None = (pin.start, pin.piste)
            else:
                found = floor.earliest(template, pistes, day, ready)
                # rotating pools are settled by `keep_pistes` once all are placed
                rotating = floor.rotate and template.kind == "pool"
                if steady and capped and not rotating and found and found[1] not in reserve_ids:
                    regular = [p for p in pistes if p not in reserve_ids]
                    found = found[0], floor.steadiest(template, regular, day, found[0])
            if found is None:
                return False
            at, piste = found
            if horizon is not None and at + template.duration > horizon:
                return False
            lane = next(
                (i for i, (reg, res) in enumerate(lanes) if piste in reg or piste in res), None
            )
            floor.put(
                _activity(template, piste, day, at, segment.id, lane),
                pause_of(template.discipline),
                floor.staff(piste, template, day, at),
            )
            content_end = max(content_end, at + template.duration)
            del pending[template.id]
            pinned.pop(template.id, None)
            if template.kind == "pool" and not any(
                t.discipline == template.discipline and t.kind == "pool" for t in pending.values()
            ):
                floor.handover(template.discipline)
            return True

        # the first pass: what must end here
        while True:
            due = sorted(
                (
                    t
                    for t in pending.values()
                    if deadline(t) == here and predecessors_done(t) and pistes_for(t)
                ),
                key=priority,
            )
            if not due:
                break
            progressed = False
            for template in due:
                if template.id not in pending or not predecessors_done(template):
                    continue
                outcome = place(template, None)
                if isinstance(outcome, Outcome):
                    return outcome, content_end, []
                if outcome:
                    progressed = True
                elif template.id in pinned:
                    index, _ = pinned[template.id]
                    return Outcome((), broken_pin=index), content_end, []
            if not progressed:
                break
        blocked = [t for t in pending.values() if deadline(t) == here]
        if blocked:
            return (
                Outcome((), Overrun(day, segment.id, 0, "order")),
                content_end,
                [],
            )

        # the second pass: what may run here and later, in the time there is
        horizon = min(max(start + segment.lower, content_end), upper)
        while True:
            progressed = False
            for template in sorted(pending.values(), key=priority):
                if template.id not in pending or not predecessors_done(template):
                    continue
                if not pistes_for(template):
                    continue
                outcome = place(template, horizon)
                if isinstance(outcome, Outcome):
                    return outcome, content_end, []
                progressed = progressed or bool(outcome)
            if not progressed:
                break

        used = sorted(
            {
                a.piste
                for a in floor.placed
                if a.day == day and a.piste in reserve_ids and a.start >= start
            }
        )
        return None, content_end, used

    plans: list[SegmentPlan] = []
    reserve_used: list[tuple[int, int]] = []
    frozen_start = dict(problem.frozen_starts)
    slack = problem.params.slack
    # what the nearest segment so far refused for want of a referee: a delay
    # there may only show as an overrun later
    refused: Short | None = None

    for day in problem.days:
        limits = latest_ends(day)
        clock = day.start
        for ordinal, (segment, limit) in enumerate(zip(day.segments, limits, strict=True)):
            here = _Position(day.index, ordinal)
            start = clock
            if segment.window is not None:
                start = max(start, segment.window[0])
            start = frozen_start.get(segment.id, start)
            idle = start - clock
            upper = limit.end
            bound: Bound = limit.bound
            by = limit.by
            if segment.cap is not None and start + segment.cap <= upper:
                upper, bound, by = start + segment.cap, "max", segment.id
                if segment.fixed is not None:
                    bound = "fixed"
            if start + segment.lower > upper:
                return Outcome(
                    tuple(floor.placed),
                    Overrun(day.index, by, start + segment.lower - upper, bound, refused),
                    segments=tuple(plans),
                )
            if not segment.lanes:
                end = start + segment.lower
                plans.append(
                    SegmentPlan(
                        day.index, segment.id, start, end, start, idle_before=idle, has_items=False
                    )
                )
                clock = end
                continue

            content_end = start
            failure: Outcome | None = None
            used: list[int] = []
            for reserve_open in (False, True):
                state = floor.snapshot()
                kept_pending = dict(pending)
                kept_pinned = dict(pinned)
                floor.short = None
                lanes = _lane_pistes(segment, reserve_open, extra_pistes, fewer_pistes)
                failure, content_end, used = fill(segment, lanes, day.index, here, start, upper)
                if failure is None and content_end <= upper:
                    break
                if reserve_open or not any(lane.reserve for lane in segment.lanes):
                    break
                floor.restore(state)
                pending.clear()
                pending.update(kept_pending)
                pinned.clear()
                pinned.update(kept_pinned)
            refused = floor.short or refused
            if failure is not None:
                overrun = failure.overrun
                if overrun is not None:
                    overrun = replace(overrun, short=refused)
                return Outcome(
                    tuple(floor.placed),
                    overrun,
                    broken_pin=failure.broken_pin,
                    segments=tuple(plans),
                )
            if content_end > upper:
                return Outcome(
                    tuple(floor.placed),
                    Overrun(day.index, by, content_end - upper, bound, refused),
                    segments=tuple(plans),
                )
            reserve_used += [(piste, segment.id) for piste in used]

            content = content_end - start
            wanted = start + math.ceil(content * (100 + slack) / 100)
            end = max(start + segment.lower, min(wanted, upper))
            target = math.ceil(content * slack / 100)
            have = end - content_end
            planned_bound: Bound | None = None
            if end == upper and wanted > upper:
                planned_bound = bound
            elif end == start + segment.lower and wanted < end:
                planned_bound = "min" if segment.fixed is None else "fixed"
            plans.append(
                SegmentPlan(
                    day=day.index,
                    segment=segment.id,
                    start=start,
                    end=end,
                    content_end=content_end,
                    shortfall=max(target - have, 0),
                    surplus=max(have - target, 0),
                    idle_before=idle,
                    bound=planned_bound,
                )
            )
            clock = end

    if pending:
        # an item listed nowhere, or after its own deadline: Setup names it
        # incomplete; here it is an overrun of the last segment it could use
        template = min(pending.values(), key=priority)
        positions = listings.get((template.discipline, template.item))
        if positions:
            last = positions[-1]
            segment_id = problem.days[last.day].segments[last.ordinal].id
            return Outcome(tuple(floor.placed), Overrun(last.day, segment_id, 0, "order", refused))
        return Outcome(tuple(floor.placed), Overrun(0, 0, 0, "order", refused))

    if floor.rotate and floor.capped:
        floor.keep_pistes()
    floor.number_pools({a.id for a in problem.frozen} | set(pinned_ids))
    placed = tuple(sorted(floor.placed, key=lambda a: (a.day, a.start, a.piste, a.id)))
    return Outcome(
        placed,
        segments=tuple(plans),
        reserve_used=tuple(sorted(set(reserve_used))),
        seats=floor.planned_seats(),
        handovers=tuple(floor.handovers),
        fence_waves=tuple(floor.fence_waves),
        fence_shortage=tuple(floor.fence_shortage),
        finals_off=tuple(sorted(floor.finals_off)),
    )


def _activity(
    template: Template,
    piste: int,
    day: int,
    start: int,
    segment: int | None = None,
    lane: int | None = None,
) -> Activity:
    return Activity(
        id=template.id,
        discipline=template.discipline,
        kind="pool" if template.kind == "pool" else "bout",
        ordinal=template.ordinal,
        round=template.round,
        piste=piste,
        day=day,
        start=start,
        end=start + template.duration,
        final=template.final,
        size=template.size,
        segment=segment,
        lane=lane,
    )

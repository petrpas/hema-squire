"""Variants: enumerate the free decisions, schedule each, keep the
non-dominated, order them, and say why when none is left (spec floor-planner;
design add-floor-planner D4, D5, design add-day-skeleton D5).

The skeleton is a fact of Setup; the free decisions are the k's. Reserve
pistes open per segment inside the scheduler.
"""

import itertools
from collections.abc import Sequence
from typing import TypedDict

from app.floor.engine.model import (
    Activity,
    Choice,
    Collision,
    DisciplineFacts,
    Exclusion,
    Infeasible,
    KPin,
    Metrics,
    Plan,
    Problem,
    Referees,
    Result,
    Short,
    day_counts,
)
from app.floor.engine.officials import blocks
from app.floor.engine.schedule import (
    RULES,
    Outcome,
    Overrun,
    needs,
    schedule,
    skeleton_overrun,
    waves,
)
from app.floor.engine.structure import offered_counts, pool_counts, pool_sizes

CAP = 2000


def _k_choices(
    problem: Problem, discipline: DisciplineFacts, ignored_pin: int | None
) -> tuple[int, ...]:
    if discipline.takes_from is not None:
        return (0,)
    fmt = discipline.format
    for index, pin in enumerate(problem.pins):
        if index != ignored_pin and isinstance(pin, KPin) and pin.discipline == discipline.id:
            # a pin answers to the format alone: a lineup that grew after an
            # announced draw does not undo its count (design draw-teams-apart D6)
            allowed = pool_counts(discipline.n_pool, fmt.pool_min, fmt.pool_max)
            return tuple(k for k in allowed if k == pin.k)
    return offered_counts(discipline.n_pool, fmt.pool_min, fmt.pool_max, discipline.largest_team)


def _preferred(ks: Sequence[int], prefer_larger: bool) -> int:
    return ks[0] if prefer_larger else ks[-1]


def _space(problem: Problem, ignored_pin: int | None) -> tuple[list[list[Choice]], tuple[int, ...]]:
    """Each discipline's options, and the disciplines the cap fixed."""
    ks: dict[int, tuple[int, ...]] = {
        d.id: _k_choices(problem, d, ignored_pin) for d in problem.disciplines
    }
    capped: list[int] = []

    def size() -> int:
        total = 1
        for d in problem.disciplines:
            total *= max(len(ks[d.id]), 1)
        return total

    # fix the disciplines with the fewest k choices first, one at a time
    for discipline in sorted(problem.disciplines, key=lambda d: (len(ks[d.id]), d.id)):
        if size() <= CAP:
            break
        if len(ks[discipline.id]) > 1:
            ks[discipline.id] = (_preferred(ks[discipline.id], problem.params.prefer_larger_pools),)
            capped.append(discipline.id)
    options = [[Choice(discipline=d.id, k=k) for k in ks[d.id]] for d in problem.disciplines]
    return options, tuple(capped)


# ------------------------------------------------------------ waves and metrics


def _overlap(a: Activity, b: Activity) -> bool:
    return a.day == b.day and a.start < b.end and b.start < a.end


def exclusions(problem: Problem, activities: Sequence[Activity]) -> tuple[Exclusion, ...]:
    out: list[Exclusion] = []
    for a_id, b_id, shared in problem.shared:
        if shared <= 0:
            continue
        for a, b in ((a_id, b_id), (b_id, a_id)):
            wave_of = waves(activities, a)
            theirs = [x for x in activities if x.discipline == b]
            parallel = sorted(
                {
                    wave_of[pool.id]
                    for pool in activities
                    if pool.id in wave_of and any(_overlap(pool, other) for other in theirs)
                }
            )
            if not parallel:
                continue
            free = sum(
                pool.size
                for pool in activities
                if pool.id in wave_of and wave_of[pool.id] not in parallel
            )
            out.append(
                Exclusion(a=a, b=b, parallel_waves=tuple(parallel), shared=shared, free_places=free)
            )
    return tuple(out)


def collisions(problem: Problem, activities: Sequence[Activity]) -> tuple[Collision, ...]:
    out: set[Collision] = set()
    for a_id, b_id, shared in problem.shared:
        if shared <= 0:
            continue
        ours = [x for x in activities if x.discipline == a_id and x.kind == "bout"]
        theirs = [x for x in activities if x.discipline == b_id and x.kind == "bout"]
        for x in ours:
            for y in theirs:
                if _overlap(x, y):
                    out.add(Collision(a=a_id, round_a=x.round, b=b_id, round_b=y.round))
    return tuple(sorted(out, key=lambda c: (c.a, c.round_a, c.b, c.round_b)))


def shortages(found: Sequence[Exclusion]) -> tuple[tuple[int, int, int], ...]:
    """Each short pair of disciplines, lower id first, with the persons who fit
    outside no parallel wave (spec floor-planner, The plan hands exclusion sets
    and collision lists to the draw). Where both have a parallel wave either may
    keep them out, so the smaller deficit counts. Where one has, its pools run
    beside the other's elimination, which no draw moves, and its own counts."""
    by_pair: dict[tuple[int, int], int] = {}
    for e in found:
        pair = (min(e.a, e.b), max(e.a, e.b))
        deficit = max(e.shared - e.free_places, 0)
        by_pair[pair] = min(by_pair.get(pair, deficit), deficit)
    return tuple((a, b, missing) for (a, b), missing in by_pair.items() if missing > 0)


def _plan(problem: Problem, choices: Sequence[Choice], outcome: Outcome) -> Plan:
    activities = outcome.activities
    if not problem.schedule:
        return _structure_plan(problem, choices)
    found = exclusions(problem, activities)
    clash = collisions(problem, activities)
    # a day ends when its last segment does, slack included
    last_end = tuple(
        (
            day.index,
            max((s.end for s in outcome.segments if s.day == day.index), default=day.start),
        )
        for day in problem.days
    )
    load_pairs = {(min(e.a, e.b), max(e.a, e.b)): e.shared for e in found}
    pools = [a.size for a in activities if a.kind == "pool"]
    metrics = Metrics(
        last_end=last_end,
        exclusion_load=sum(load_pairs.values()),
        collisions=len(clash),
        shortage=sum(missing for _, _, missing in shortages(found)),
        average_pool=round(sum(pools) / len(pools), 3) if pools else 0.0,
        reserve_used=tuple(sorted({piste for piste, _ in outcome.reserve_used})),
        segments=outcome.segments,
        deviation=sum(2 * s.shortfall + s.surplus for s in outcome.segments),
        reserve_segments=outcome.reserve_used,
        **_staffing(problem, outcome),
    )
    return Plan(
        choices=tuple(choices),
        activities=activities,
        metrics=metrics,
        exclusions=found,
        collisions=clash,
        seats=outcome.seats,
        handovers=outcome.handovers,
        fence_waves=outcome.fence_waves,
    )


# (official, discipline, minutes before its final, pause before it or None)
_Rest = tuple[int, int, int, int | None]


class _Staffing(TypedDict):
    reserve_places: int
    reserve_calls: tuple[tuple[int, int, int, int, int], ...]
    seated: tuple[tuple[int, int, int], ...]
    max_load: int
    staff: tuple[Referees, ...]
    fence_shortage: tuple[tuple[int, int], ...]
    finals_off: tuple[tuple[int, int], ...]
    finals_rest: tuple[_Rest, ...]


def _staffing(problem: Problem, outcome: Outcome) -> _Staffing:
    """The variant's referee figures (spec floor-planner, What the variant
    carries): reserves called per block, minutes seated per segment and
    official, and the highest share of a segment one official is seated."""
    by_activity = {a.id: a for a in outcome.activities}
    planned: dict[str, list[int | None]] = {}
    for seat in outcome.seats:
        row = planned.setdefault(seat.activity, [])
        row.extend([None] * (seat.slot + 1 - len(row)))
        row[seat.slot] = seat.official
    pause = {d.id: d.format.pause for d in problem.disciplines}
    reserve_of = {r.id: r for r in problem.officials}
    calls: set[tuple[int, int, int, int, int]] = set()
    for block in blocks(
        outcome.activities,
        pause,
        needs(problem),
        {k: tuple(v) for k, v in planned.items()},
        rotate=problem.params.rotate,
    ):
        first = planned.get(block.activities[0], [])
        for official in first:
            r = reserve_of.get(official) if official is not None else None
            if r is not None and r.backs(block.discipline):
                calls.add((r.id, block.discipline, block.day, block.start, block.end))
    seated: dict[tuple[int, int], int] = {}
    for seat in outcome.seats:
        activity = by_activity.get(seat.activity)
        if activity is None or activity.segment is None:
            continue
        key = (activity.segment, seat.official)
        seated[key] = seated.get(key, 0) + activity.end - activity.start
    spans = {s.segment: s.end - s.start for s in outcome.segments}
    load = max(
        (
            minutes * 100 // spans[segment]
            for (segment, _), minutes in seated.items()
            if spans.get(segment, 0) > 0
        ),
        default=0,
    )
    return _Staffing(
        reserve_places=sum(1 for s in outcome.seats if s.reserve),
        reserve_calls=tuple(sorted(calls, key=lambda c: (c[2], c[3], c[0]))),
        seated=tuple(sorted((seg, off, m) for (seg, off), m in seated.items())),
        max_load=load,
        staff=day_counts(problem.officials, problem.days) if problem.officials else (),
        fence_shortage=outcome.fence_shortage,
        finals_off=outcome.finals_off,
        finals_rest=_finals_rest(problem, outcome),
    )


def _finals_rest(
    problem: Problem, outcome: Outcome
) -> tuple[tuple[int, int, int, int | None], ...]:
    """For each finals referee and discipline: the minutes they sit before
    its final starts, and the pause between their last seat before it and
    that start (spec floor-plan, The finals referees' rest)."""
    by_activity = {a.id: a for a in outcome.activities}
    starts: dict[int, tuple[int, int]] = {}
    for a in outcome.activities:
        if a.final and (a.discipline not in starts or (a.day, a.start) < starts[a.discipline]):
            starts[a.discipline] = (a.day, a.start)
    out: list[_Rest] = []
    for r in problem.officials:
        for discipline in sorted(r.finals):
            at = starts.get(discipline)
            if at is None:
                continue
            before = [
                a
                for seat in outcome.seats
                if seat.official == r.id
                and (a := by_activity.get(seat.activity)) is not None
                and a.day == at[0]
                and a.end <= at[1]
            ]
            minutes = sum(a.end - a.start for a in before)
            pause = at[1] - max(a.end for a in before) if before else None
            out.append((r.id, discipline, minutes, pause))
    return tuple(out)


def _criteria(plan: Plan) -> tuple[int, ...]:
    return (
        # whether there is a shortage, not its size: publishing refuses either
        # (design rank-publishable-variants-first D1)
        int(plan.metrics.shortage > 0),
        *(end for _, end in plan.metrics.last_end),
        plan.metrics.deviation,
        plan.metrics.exclusion_load,
        plan.metrics.collisions,
        len(plan.metrics.reserve_used),
        plan.metrics.reserve_places,
    )


def _no_worse(x: Plan, y: Plan) -> bool:
    return all(a <= b for a, b in zip(_criteria(x), _criteria(y), strict=True))


def _dominates(x: Plan, y: Plan) -> bool:
    return _no_worse(x, y) and _criteria(x) != _criteria(y)


def pareto(plans: Sequence[Plan]) -> list[Plan]:
    return [p for p in plans if not any(_dominates(q, p) for q in plans if q is not p)]


def _order(plan: Plan, prefer_larger: bool) -> tuple[float, ...]:
    """What can be published first, then each day's end, the slack deviation
    and the pool-size preference (spec floor-planner, Variants are the
    non-dominated plans)."""
    m = plan.metrics
    size = -m.average_pool if prefer_larger else m.average_pool
    return (
        float(m.shortage > 0),
        *(float(end) for _, end in m.last_end),
        float(m.deviation),
        size,
        float(m.exclusion_load),
        float(m.collisions),
    )


# ------------------------------------------------------------ the entry point


def _feasible(
    problem: Problem,
    *,
    lifted: frozenset[str] = frozenset(),
    ignored_pin: int | None = None,
    stop_at_first: bool = False,
) -> tuple[list[Plan], tuple[int, ...], Overrun | None]:
    """The feasible plans, the capped disciplines, and the least overrun met."""
    options, capped = _space(problem, ignored_pin)
    plans: list[Plan] = []
    least: Overrun | None = None
    if any(not choices for choices in options):
        return [], capped, least
    for combination in itertools.product(*options):
        outcome = scheduled(problem, combination, lifted=lifted, ignored_pin=ignored_pin)
        if outcome.broken_pin is not None or outcome.understaffed is not None:
            continue
        if outcome.overrun is not None:
            if least is None or outcome.overrun.minutes < least.minutes:
                least = outcome.overrun
            continue
        plans.append(_plan(problem, combination, outcome))
        if stop_at_first:
            break
    return plans, capped, least


def piste_changes(outcome: Outcome) -> int:
    """How many times a referee's seat is on another piste than their last one
    that day."""
    by_activity = {a.id: a for a in outcome.activities}
    walked: dict[tuple[int, int], list[Activity]] = {}
    for seat in outcome.seats:
        activity = by_activity[seat.activity]
        walked.setdefault((seat.official, activity.day), []).append(activity)
    changes = 0
    for seats in walked.values():
        seats.sort(key=lambda a: a.start)
        changes += sum(a.piste != b.piste for a, b in itertools.pairwise(seats))
    return changes


def held(outcome: Outcome) -> bool:
    return outcome.broken_pin is None and outcome.understaffed is None and outcome.overrun is None


def scheduled(
    problem: Problem,
    choices: Sequence[Choice],
    *,
    lifted: frozenset[str] = frozenset(),
    ignored_pin: int | None = None,
    extra_pistes: int = 0,
    fewer_pistes: int = 0,
) -> Outcome:
    """The variant placed into the skeleton; the scheduler opens a segment's
    reserve where the segment cannot be planned without it.

    Where a referee changes pistes, it is placed once more with referees kept
    on theirs, and that is taken where it saves a change, is worse on nothing
    dominance is judged on, and leaves no more referees without a wave to
    fence in. On a re-plan it is placed once more in any case, now on the
    published pistes first, and saving a change is not asked. Whether the
    variant can be held at all is the first placement's to say (design
    keep-referees-on-their-piste D3, D6, D7)."""
    if not problem.schedule:
        return Outcome(())

    def place(*, steady: bool) -> Outcome:
        return schedule(
            problem,
            choices,
            lifted=lifted,
            ignored_pin=ignored_pin,
            extra_pistes=extra_pistes,
            fewer_pistes=fewer_pistes,
            steady=steady,
        )

    first = place(steady=False)
    replanned = bool(problem.standing)
    if not held(first) or (piste_changes(first) == 0 and not replanned):
        return first
    second = place(steady=True)
    if (
        held(second)
        and (replanned or piste_changes(second) < piste_changes(first))
        and set(second.fence_shortage) <= set(first.fence_shortage)
        and _no_worse(_plan(problem, choices, second), _plan(problem, choices, first))
    ):
        return second
    return first


def evaluate(problem: Problem, choices: Sequence[Choice]) -> Plan | None:
    """One stated variant, scheduled; None where it cannot be held."""
    outcome = scheduled(problem, choices)
    if not held(outcome):
        return None
    return _plan(problem, choices, outcome)


def plan(problem: Problem) -> Result:
    """Every non-dominated variant, ordered by preference; or why there is none."""
    if problem.schedule:
        tight = skeleton_overrun(problem)
        if tight is not None:
            return Result(variants=(), infeasible=_overrun(tight))
    plans, capped, least_overrun = _feasible(problem)
    if plans:
        kept = sorted(
            pareto(plans), key=lambda p: (*_order(p, problem.params.prefer_larger_pools), p.key)
        )
        return Result(variants=tuple(kept), capped=capped)
    return Result(variants=(), infeasible=_explain(problem, least_overrun), capped=capped)


def _structure_plan(problem: Problem, choices: Sequence[Choice]) -> Plan:
    """A variant of pool counts only, without placement."""
    n = {d.id: d.n_pool for d in problem.disciplines}
    pools = [size for c in choices if c.k > 0 for size in pool_sizes(n[c.discipline], c.k)]
    metrics = Metrics(
        last_end=(),
        exclusion_load=0,
        collisions=0,
        shortage=0,
        average_pool=round(sum(pools) / len(pools), 3) if pools else 0.0,
    )
    return Plan(
        choices=tuple(choices), activities=(), metrics=metrics, exclusions=(), collisions=()
    )


def _overrun(found: Overrun) -> Infeasible:
    return Infeasible(
        reason="overrun",
        subject=f"{found.day}:{found.segment}",
        minutes=found.minutes,
        detail=found.bound,
    )


def _short_of_referees(problem: Problem) -> tuple[bool, Short | None]:
    """Whether a variant would exist with officials not counted, and the place
    no referee can fill in it once they are. A discipline its day cannot staff
    at all is refused before anything is placed, and has no such place."""
    if not problem.officials:
        return False, None
    found, _, _ = _feasible(problem, lifted=frozenset({"officials"}), stop_at_first=True)
    if not found:
        return False, None
    overrun = scheduled(problem, found[0].choices).overrun
    return True, overrun.short if overrun is not None else None


def _explain(problem: Problem, least_overrun: Overrun | None) -> Infeasible:
    # a discipline whose structure alone cannot fit is named before any pin
    for discipline in problem.disciplines:
        if discipline.takes_from is not None:
            continue
        fmt = discipline.format
        if not pool_counts(discipline.n_pool, fmt.pool_min, fmt.pool_max):
            return Infeasible(
                reason="structure",
                subject=str(discipline.id),
                detail=f"N={discipline.n_pool} {fmt.pool_min}-{fmt.pool_max}",
            )
    for index in range(len(problem.pins)):
        found, _, _ = _feasible(problem, ignored_pin=index, stop_at_first=True)
        if found:
            return Infeasible(reason="pin", subject=str(index))
    if not problem.schedule:
        return Infeasible(reason="overrun", subject="", minutes=0)
    unstaffed, short = _short_of_referees(problem)
    for rule in RULES:
        if rule == "officials":
            helps = unstaffed
        else:
            helps = bool(_feasible(problem, lifted=frozenset({rule}), stop_at_first=True)[0])
        if helps:
            return Infeasible(reason="rule", subject=rule, short=short)
    # no referee is named here: a variant without them would have named the rule
    if least_overrun is None:
        return Infeasible(reason="overrun", subject="", minutes=0)
    return _overrun(least_overrun)

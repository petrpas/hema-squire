"""Scheduling into the day's skeleton (spec floor-planner, Activities are
scheduled within days, pistes and precedence; Each segment is planned with
its slack; spec floor-day-skeleton). No database."""

from dataclasses import replace

from hypothesis import given, settings
from hypothesis import strategies as st

from app.floor.engine.model import Activity, Choice, Params, PlacePin, Problem
from app.floor.engine.schedule import Outcome, schedule, templates
from app.floor.engine.structure import pool_counts
from app.floor.engine.variants import plan
from tests.floor.engine_fixtures import (
    crew,
    day,
    discipline,
    fmt,
    items,
    lane,
    minutes,
    problem,
    segment,
)


def overlapping(a: Activity, b: Activity) -> bool:
    return a.day == b.day and a.start < b.end and b.start < a.end


def item_of(a: Activity) -> str:
    if a.kind == "pool":
        return "pools"
    return "finals" if a.final else "elim"


def check_invariants(prob: Problem, outcome: Outcome) -> None:
    """What every placement holds, whatever the skeleton."""
    activities = outcome.activities
    facts = {d.id: d for d in prob.disciplines}
    rest = prob.params.min_rest
    spans = {(s.day, s.segment): s for s in outcome.segments}
    segments = {(d.index, s.id): s for d in prob.days for s in d.segments}
    reserve = {(p, s) for p, s in outcome.reserve_used}
    # segments run in order, each within its window and the day
    for d in prob.days:
        clock = d.start
        for s in d.segments:
            planned = spans[(d.index, s.id)]
            assert planned.start >= clock, s.id
            assert planned.end - planned.start >= s.lower, s.id
            if s.cap is not None:
                assert planned.end - planned.start <= s.cap, s.id
            if s.window is not None:
                assert s.window[0] <= planned.start and planned.end <= s.window[1], s.id
            if s.lanes:
                assert planned.end - planned.content_end >= 0
            clock = planned.end
        assert clock <= d.end
    for i, a in enumerate(activities):
        # every activity lies within one segment that lists its item, on a
        # piste of a lane listing it
        home = [
            (key, s)
            for key, s in spans.items()
            if key[0] == a.day and s.start <= a.start and a.end <= s.end
        ]
        assert len(home) == 1, a.id
        (key, _) = home[0]
        listing = [ln for ln in segments[key].lanes if (a.discipline, item_of(a)) in ln.items]
        assert listing, a.id
        on_regular = any(a.piste in ln.pistes for ln in listing)
        on_reserve = any(a.piste in ln.reserve for ln in listing)
        assert on_regular or (on_reserve and (a.piste, key[1]) in reserve), a.id
        # it names that segment and the lane holding its piste and its item
        # (design add-plan-workbench D7)
        assert a.segment == key[1], a.id
        assert a.lane is not None, a.id
        named = segments[key].lanes[a.lane]
        assert a.piste in named.pistes + named.reserve, a.id
        assert (a.discipline, item_of(a)) in named.items, a.id
        for b in activities[i + 1 :]:
            if a.piste == b.piste:
                assert not overlapping(a, b), (a.id, b.id)
        if a.kind == "pool":
            pause = facts[a.discipline].format.pause
            after = [b for b in activities if b.piste == a.piste and b.day == a.day]
            assert all(b.start >= a.end + pause or b.end <= a.start for b in after if b is not a)
    for d in prob.disciplines:
        mine = [a for a in activities if a.discipline == d.id]
        pools = [a for a in mine if a.round == 0]
        for bout in (a for a in mine if a.round >= 1):
            same_day_pools = [p.end for p in pools if p.day == bout.day]
            if bout.round == 1 and same_day_pools:
                assert bout.start >= max(same_day_pools) + rest, bout.id
            earlier = [a.end for a in mine if a.round == bout.round - 1 and a.day == bout.day]
            if bout.round > 1 and earlier:
                # half the rest, rounded up, before a later round; all of it
                # before the finals (owner decision 2026-11-28)
                gap = rest if bout.final else -(-rest // 2)
                assert bout.start >= max(earlier) + gap, bout.id


def k_of(n: int, lo: int = 4, hi: int = 7) -> int | None:
    ks = pool_counts(n, lo, hi)
    return ks[0] if ks else None


@settings(max_examples=20)
@given(
    sizes=st.lists(st.integers(8, 40), min_size=1, max_size=3),
    count=st.integers(2, 6),
    advance=st.sampled_from([None, 8, 16]),
    split=st.booleans(),
    lunch=st.booleans(),
)
def test_every_placement_keeps_to_its_segments_pistes_and_precedence(
    sizes, count, advance, split, lunch
):
    disciplines = tuple(
        discipline(i + 1, n, format=fmt(4, 7, advance=advance, third=True))
        for i, n in enumerate(sizes)
    )
    ids = tuple(d.id for d in disciplines)
    pistes = tuple(range(1, count + 1))
    # pools may run in the first segment and the next; eliminations after
    first = segment(1, lane(pistes, items(*ids, only=("pools",))), min="1:00")
    skeleton = [segment(0, fixed="0:30"), first]
    if lunch:
        skeleton.append(segment(2, fixed="1:00", window=("11:00", "16:00")))
    if split and count >= 2:
        half = count // 2
        elim = segment(
            3,
            lane(pistes[:half], items(*ids, only=("pools", "elim"))),
            lane(pistes[half:], items(*ids, only=("pools",))),
        )
    else:
        elim = segment(3, lane(pistes, items(*ids, only=("pools", "elim"))))
    skeleton += [
        elim,
        segment(4, lane(pistes, items(*ids, only=("finals",)))),
        segment(5, fixed="0:30"),
    ]
    prob = problem(*disciplines, days=(day(0, "09:00", "23:59", *skeleton),), piste_count=count)
    choices = []
    for d in disciplines:
        k = k_of(d.n_pool)
        if k is None:
            return
        choices.append(Choice(discipline=d.id, k=k))

    outcome = schedule(prob, choices)

    if outcome.overrun is not None:
        return
    check_invariants(prob, outcome)
    # nothing is left unplaced
    assert len(outcome.activities) == sum(
        len(templates(d, k_of(d.n_pool) or 0)) for d in disciplines
    )


@settings(max_examples=20)
@given(
    content=st.integers(30, 300),
    slack=st.integers(0, 30),
    cap=st.one_of(st.none(), st.integers(60, 360)),
    lower=st.integers(0, 120),
)
def test_slack_is_planned_length_less_content_within_the_bounds(content, slack, cap, lower):
    # one pool of seven on one piste: content is 21 bouts × the bout length
    bout = max(content // 21, 1)
    d = discipline(1, 7, format=fmt(7, 7, pool_bout=bout))
    seg = replace(
        segment(1, lane((1,), items(1))),
        min=lower,
        max=None if cap is None else max(cap, lower),
    )
    prob = problem(
        d,
        days=(day(0, "08:00", "23:59", seg),),
        piste_count=1,
        params=Params(slack=slack),
    )

    outcome = schedule(prob, [Choice(1, 1)])

    if outcome.overrun is not None:
        # only a maximum can be overrun here: the day is long
        assert seg.cap is not None
        return
    (planned,) = outcome.segments
    length = planned.end - planned.start
    assert length >= seg.lower
    if seg.cap is not None:
        assert length <= seg.cap
    have = planned.end - planned.content_end
    target = -(-(planned.content_end - planned.start) * slack // 100)
    assert planned.shortfall == max(target - have, 0)
    assert planned.surplus == max(have - target, 0)


@settings(max_examples=20)
@given(
    sizes=st.lists(st.integers(10, 40), min_size=1, max_size=3),
    cap=st.integers(2, 6),
    pool_refs=st.integers(1, 2),
)
def test_concurrency_never_exceeds_the_referees(sizes, cap, pool_refs):
    disciplines = tuple(
        discipline(i + 1, n, format=fmt(referees=(pool_refs, 2))) for i, n in enumerate(sizes)
    )
    prob = problem(
        *disciplines,
        days=(day(0, "08:00", "23:59"),),
        piste_count=6,
        officials=crew(cap),
    )
    choices = [
        Choice(discipline=d.id, k=pool_counts(d.n_pool, 5, 7)[0])
        for d in disciplines
        if pool_counts(d.n_pool, 5, 7)
    ]

    activities = schedule(prob, choices).activities

    for a in activities:
        at_start = [b for b in activities if b.start <= a.start < b.end]
        need = sum(pool_refs if b.kind == "pool" else 2 for b in at_start)
        assert need <= cap


def test_referees_cap_the_pistes():
    # five pistes, four referees, two referees a pool: two pools at a time
    d = discipline(1, 40, format=fmt(referees=(2, 1)))
    prob = problem(d, days=(day(0, "08:00", "23:59"),), piste_count=5, officials=crew(4))

    activities = schedule(prob, [Choice(1, pool_counts(40, 5, 7)[0])]).activities

    for a in (a for a in activities if a.kind == "pool"):
        assert sum(1 for b in activities if b.start <= a.start < b.end) <= 2


def test_items_keep_to_their_segments():
    sb, ls = discipline(1, 24, key="SB"), discipline(2, 30, key="LS")
    prob = problem(
        sb,
        ls,
        days=(
            day(
                0,
                "09:00",
                "21:00",
                segment(1, lane((1, 2, 3, 4), items(1, 2, only=("pools",)))),
                segment(2, fixed="1:00", window=("11:00", "16:00")),
                segment(3, lane((1, 2, 3, 4), items(1, 2, only=("elim", "finals")))),
            ),
        ),
    )

    outcome = schedule(prob, [Choice(1, 4), Choice(2, 5)])

    pools, lunch, elim = outcome.segments
    assert all(a.end <= pools.end for a in outcome.activities if a.kind == "pool")
    assert all(a.start >= elim.start for a in outcome.activities if a.kind == "bout")
    assert lunch.start >= minutes("11:00") and lunch.end - lunch.start == 60


def test_finals_at_the_end_of_the_day_by_the_skeleton():
    prob = problem(
        discipline(1, 24, key="LS"),
        discipline(2, 30, key="SB"),
        days=(
            day(
                0,
                "09:00",
                "21:00",
                segment(1, lane((1, 2, 3, 4), items(1, 2, only=("pools", "elim")))),
                segment(2, lane((1, 2), items(1, 2, only=("finals",)))),
            ),
        ),
    )

    activities = schedule(prob, [Choice(1, 4), Choice(2, 5)]).activities

    finals = [a for a in activities if a.final]
    others = [a for a in activities if not a.final]
    assert {f.discipline for f in finals} == {1, 2}
    assert min(f.start for f in finals) >= max(o.end for o in others)


def test_finals_on_another_day():
    every = (1, 2, 3, 4)
    prob = problem(
        discipline(1, 24, key="SB", format=fmt(third=True)),
        days=(
            day(0, "09:00", "19:00", segment(1, lane(every, items(1, only=("pools", "elim"))))),
            day(1, "09:00", "19:00", segment(2, lane(every, items(1, only=("finals",))))),
        ),
    )

    activities = schedule(prob, [Choice(1, 4)]).activities

    finals = {a.id: a.day for a in activities if a.final}
    assert finals == {"SB:r5:1": 1, "SB:third": 1}
    assert all(a.day == 0 for a in activities if not a.final)


def test_a_window_holds_lunch_and_leaves_idle_time():
    d = discipline(1, 7, format=fmt(7, 7))
    prob = problem(
        d,
        days=(
            day(
                0,
                "09:00",
                "19:00",
                segment(1, lane((1,), items(1, only=("pools",)))),
                segment(2, fixed="1:00", window=("11:00", "16:00")),
                segment(3, lane((1,), items(1, only=("elim", "finals")))),
            ),
        ),
        piste_count=1,
    )

    outcome = schedule(prob, [Choice(1, 1)])

    pools, lunch, _ = outcome.segments
    # 21 bouts × 4 = 84 minutes from 09:00, plus 10 % slack: 10:33
    assert (pools.content_end, pools.end) == (minutes("10:24"), minutes("10:33"))
    assert (lunch.start, lunch.end) == (minutes("11:00"), minutes("12:00"))
    assert lunch.idle_before == 27


def test_optional_pools_do_not_lengthen_a_segment():
    every = (1, 2)
    sb = discipline(1, 14, key="SB", format=fmt(7, 7))
    ls = discipline(2, 28, key="LS", format=fmt(7, 7))
    prob = problem(
        sb,
        ls,
        days=(
            day(
                0,
                "09:00",
                "21:00",
                segment(1, lane(every, items(1, 2, only=("pools",))), max="3:00"),
                segment(
                    2, lane(every, items(1, 2, only=("elim", "finals")) | items(2, only=("pools",)))
                ),
            ),
        ),
        piste_count=2,
    )

    outcome = schedule(prob, [Choice(1, 2), Choice(2, 4)])

    first, second = outcome.segments
    # Sabre's two pools run side by side: 84 minutes, and no longer
    assert first.content_end == minutes("09:00") + 84
    in_first = {a.id for a in outcome.activities if a.end <= first.end}
    assert in_first == {"SB:pool:1", "SB:pool:2"}
    assert all(a.start >= second.start for a in outcome.activities if a.discipline == 2)


def test_ten_percent_added():
    d = discipline(1, 7, format=fmt(7, 7))
    prob = problem(
        d,
        days=(
            day(
                0,
                "09:00",
                "19:00",
                segment(1, lane((1,), items(1, only=("pools",))), max="4:00"),
                segment(2, lane((1,), items(1, only=("elim", "finals")))),
            ),
        ),
        piste_count=1,
    )

    (first, _) = schedule(prob, [Choice(1, 1)]).segments

    # 84 minutes of content; ceil(8.4) = 9 minutes of slack
    assert first.end - first.content_end == 9
    assert (first.shortfall, first.surplus) == (0, 0)


def test_a_maximum_cuts_the_slack_short():
    d = discipline(1, 7, format=fmt(7, 7))
    prob = problem(
        d,
        days=(
            day(
                0,
                "09:00",
                "19:00",
                segment(1, lane((1,), items(1, only=("pools",))), max="1:30"),
                segment(2, lane((1,), items(1, only=("elim", "finals")))),
            ),
        ),
        piste_count=1,
    )

    (first, _) = schedule(prob, [Choice(1, 1)]).segments

    assert first.end - first.start == 90
    assert first.end - first.content_end == 6
    assert (first.shortfall, first.bound) == (3, "max")


def test_a_minimum_makes_surplus():
    d = discipline(1, 7, format=fmt(7, 7))
    prob = problem(
        d,
        days=(
            day(
                0,
                "09:00",
                "19:00",
                segment(1, lane((1,), items(1, only=("pools",))), min="2:00"),
                segment(2, lane((1,), items(1, only=("elim", "finals")))),
            ),
        ),
        piste_count=1,
    )

    (first, _) = schedule(prob, [Choice(1, 1)]).segments

    assert first.end - first.start == 120
    assert (first.surplus, first.bound) == (36 - 9, "min")


def test_a_segment_too_short_is_named():
    d = discipline(1, 7, format=fmt(7, 7))
    prob = problem(
        d,
        days=(day(0, "09:00", "19:00", segment(1, lane((1,), items(1)), max="1:00")),),
        piste_count=1,
    )

    outcome = schedule(prob, [Choice(1, 1)])

    assert outcome.overrun is not None
    assert (outcome.overrun.segment, outcome.overrun.bound) == (1, "max")
    assert outcome.overrun.minutes > 0


def fixed_pools(length: str) -> Problem:
    """84 minutes of pools on one piste, 9 of slack wanted, in a fixed length."""
    return problem(
        discipline(1, 7, format=fmt(7, 7)),
        days=(
            day(
                0,
                "09:00",
                "19:00",
                segment(1, lane((1,), items(1, only=("pools",))), fixed=length),
                segment(2, lane((1,), items(1, only=("elim", "finals")))),
            ),
        ),
        piste_count=1,
    )


def test_a_fixed_length_too_short_is_named_as_itself():
    overrun = schedule(fixed_pools("0:30"), [Choice(1, 1)]).overrun

    assert overrun is not None
    # the fixed length and the overrun add up to the minutes needed
    assert (overrun.segment, overrun.bound, overrun.minutes) == (1, "fixed", 84 - 30)


def test_a_fixed_length_bounds_the_slack_as_itself():
    (cut, _) = schedule(fixed_pools("1:30"), [Choice(1, 1)]).segments
    (over, _) = schedule(fixed_pools("2:00"), [Choice(1, 1)]).segments

    assert (cut.shortfall, cut.bound) == (3, "fixed")
    assert (over.surplus, over.bound) == (36 - 9, "fixed")


def test_a_window_missed_is_named():
    d = discipline(1, 7, format=fmt(7, 7))
    prob = problem(
        d,
        days=(
            day(
                0,
                "09:00",
                "19:00",
                segment(1, lane((1,), items(1, only=("pools",)))),
                segment(2, fixed="1:00", window=("09:00", "10:30")),
                segment(3, lane((1,), items(1, only=("elim", "finals")))),
            ),
        ),
        piste_count=1,
    )

    outcome = schedule(prob, [Choice(1, 1)])

    # the pools end at 10:24; Oběd must end by 10:30, so start by 09:30
    assert outcome.overrun is not None
    assert (outcome.overrun.segment, outcome.overrun.bound) == (2, "window")
    assert outcome.overrun.minutes == 54


def test_a_day_too_short_states_its_overrun():
    prob = problem(discipline(1, 60), days=(day(0, "09:00", "11:00"),), piste_count=2)

    outcome = schedule(prob, [Choice(1, pool_counts(60, 5, 7)[0])])

    assert outcome.overrun is not None
    assert outcome.overrun.bound == "day_end"
    last = max(a.end for a in outcome.activities)
    assert outcome.overrun.minutes == last - minutes("11:00")


def test_a_reserve_piste_is_held_back_when_regular_ones_suffice():
    prob = problem(discipline(1, 30), piste_count=4, reserve=1)

    outcome = schedule(prob, [Choice(1, 5)])

    assert 4 not in {a.piste for a in outcome.activities}
    assert outcome.reserve_used == ()


def test_a_reserve_piste_is_used_when_the_segment_needs_it():
    # three regular pistes overrun 13:15 by 54 minutes; the two reserve ones
    # end it 20 minutes early, elimination gaps included
    prob = problem(discipline(1, 40), days=(day(0, "09:00", "13:15"),), piste_count=5, reserve=2)

    outcome = schedule(prob, [Choice(1, 6)])

    assert outcome.overrun is None
    assert outcome.reserve_used
    assert {p for p, _ in outcome.reserve_used} <= {4, 5}
    assert {s for _, s in outcome.reserve_used} == {100}


def test_a_free_piste_is_never_used():
    prob = problem(
        discipline(1, 30),
        days=(day(0, "09:00", "19:00", segment(1, lane((1, 2), items(1)))),),
        piste_count=3,
    )

    activities = schedule(prob, [Choice(1, 5)]).activities

    assert 3 not in {a.piste for a in activities}


def test_lanes_keep_to_their_pistes():
    prob = problem(
        discipline(1, 24, key="SB"),
        discipline(2, 30, key="LS"),
        days=(
            day(
                0,
                "09:00",
                "21:00",
                segment(1, lane((1, 2), items(1)), lane((3, 4), items(2))),
            ),
        ),
    )

    outcome = schedule(prob, [Choice(1, 4), Choice(2, 5)])

    assert {a.piste for a in outcome.activities if a.discipline == 1} <= {1, 2}
    assert {a.piste for a in outcome.activities if a.discipline == 2} <= {3, 4}
    (only,) = outcome.segments
    assert only.content_end == max(a.end for a in outcome.activities)


def test_a_taken_over_discipline_waits_for_its_source():
    prob = problem(
        discipline(1, 30, key="LS"),
        discipline(2, 12, key="LT", takes_from=1),
        piste_count=4,
        params=Params(min_rest=15),
    )

    activities = schedule(prob, [Choice(1, 5), Choice(2, 0)]).activities

    assert not [a for a in activities if a.discipline == 2 and a.kind == "pool"]
    source_end = max(a.end for a in activities if a.discipline == 1 and a.kind == "pool")
    first = min(a.start for a in activities if a.discipline == 2)
    assert first >= source_end + 15


def test_a_piste_keeps_the_pause_after_a_pool():
    prob = problem(discipline(1, 12, format=fmt(6, 6, pause=10)), piste_count=1)

    activities = schedule(prob, [Choice(1, 2)]).activities

    first, second = sorted((a for a in activities if a.kind == "pool"), key=lambda a: a.start)
    assert second.start - first.end >= 10
    assert first.end - first.start == 15 * 4


def test_rest_between_pools_and_elimination():
    prob = problem(discipline(1, 12), piste_count=2, params=Params(min_rest=25))

    activities = schedule(prob, [Choice(1, 2)]).activities

    pools_end = max(a.end for a in activities if a.round == 0)
    first_bout = min(a.start for a in activities if a.round == 1)
    assert first_bout - pools_end >= 25


def test_a_place_pin_holds_within_its_segment():
    prob = problem(
        discipline(1, 14, key="SB", format=fmt(7, 7)),
        pins=(PlacePin(activity="SB:pool:2", piste=1, day=0, start=minutes("10:00")),),
        piste_count=2,
    )

    outcome = schedule(prob, [Choice(1, 2)])

    pinned = next(a for a in outcome.activities if a.id == "SB:pool:2")
    assert (pinned.piste, pinned.start) == (1, minutes("10:00"))


def test_a_started_segment_keeps_its_start():
    prob = problem(discipline(1, 14, key="SB", format=fmt(7, 7)), piste_count=2)
    frozen = replace(prob, frozen_starts=((100, minutes("09:20")),))

    outcome = schedule(frozen, [Choice(1, 2)])

    assert outcome.segments[0].start == minutes("09:20")
    assert min(a.start for a in outcome.activities) >= minutes("09:20")


@settings(max_examples=20)
@given(mains=st.integers(1, 5), side=st.integers(0, 6), pistes=st.integers(2, 6))
def test_main_referees_cap_the_pistes(mains, side, pistes):
    prob = problem(
        discipline(1, 30),
        discipline(2, 24),
        piste_count=pistes,
        officials=crew(mains + side, mains=mains),
    )

    for variant in plan(prob).variants:
        for a in variant.activities:
            running = {b.piste for b in variant.activities if b.start <= a.start < b.end}
            assert len(running) <= mains

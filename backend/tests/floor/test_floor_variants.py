"""Variants, explanations, the draw handover and sensitivity (spec
floor-planner). No database."""

import itertools
from dataclasses import replace

from hypothesis import given, settings
from hypothesis import strategies as st

from app.floor.engine.model import Choice, Exclusion, KPin, Params
from app.floor.engine.sensitivity import sensitivity
from app.floor.engine.structure import offered_counts
from app.floor.engine.variants import evaluate, plan, shortages
from tests.floor.engine_fixtures import (
    crew,
    day,
    discipline,
    fmt,
    items,
    lane,
    problem,
    segment,
    team_discipline,
)


def test_determinism():
    prob = problem(
        discipline(1, 29), discipline(2, 41), days=(day(0), day(1)), on={2: 1}, piste_count=4
    )

    first, second = plan(prob), plan(prob)

    assert [v.key for v in first.variants] == [v.key for v in second.variants]
    assert first.variants == second.variants


def test_a_plan_made_ahead_counts_registrations():
    result = plan(problem(discipline(1, 31)))

    pools = [a for a in result.variants[0].activities if a.kind == "pool"]
    assert sum(a.size for a in pools) == 31


def test_the_skeleton_is_a_fact_of_setup():
    prob = problem(discipline(1, 29), discipline(2, 20), days=(day(0), day(1)), on={2: 1})

    result = plan(prob)

    assert result.variants
    for variant in result.variants:
        assert all(a.day == (0 if a.discipline == 1 else 1) for a in variant.activities)


def test_a_sprawling_variant_does_not_win():
    # 30 in 5–6: k = 5 (pools of 6) or k = 6 (pools of 5) on six pistes, one
    # wave either way; a 2 h minimum holds the pools, so the shorter pools
    # leave more surplus there, and both end the day alike
    every = (1, 2, 3, 4, 5, 6)
    prob = problem(
        discipline(1, 30, format=fmt(5, 6)),
        days=(
            day(
                0,
                "09:00",
                "19:00",
                segment(1, lane(every, items(1, only=("pools",))), min="2:00"),
                segment(2, lane(every, items(1, only=("elim", "finals")))),
            ),
        ),
        piste_count=6,
        params=Params(prefer_larger_pools=False),
    )

    result = plan(prob)

    deviations = [v.metrics.deviation for v in result.variants]
    assert deviations == sorted(deviations)
    # the larger pools fill the minimum better and come first, against the
    # preference for smaller pools
    assert result.variants[0].choices[0].k == 5


def test_a_segment_too_short_is_named_when_no_variant_exists():
    prob = problem(
        discipline(1, 29),
        days=(day(0, "09:00", "19:00", segment(7, lane((1, 2), items(1)), max="1:00")),),
        piste_count=2,
    )

    result = plan(prob)

    assert result.infeasible is not None
    assert (result.infeasible.reason, result.infeasible.subject) == ("overrun", "0:7")
    assert result.infeasible.detail == "max"


def test_a_pin_is_named_as_the_obstacle():
    # three pools of eight do not fit two hours; six of four would
    prob = problem(
        discipline(2, 24, key="SB", format=fmt(3, 8)),
        days=(day(0, "09:00", "11:00"),),
        piste_count=4,
        pins=(KPin(2, 3),),
    )

    result = plan(prob)

    assert result.variants == ()
    assert result.infeasible is not None
    assert (result.infeasible.reason, result.infeasible.subject) == ("pin", "0")


def test_preferences_order_and_do_not_remove():
    # 30 in 5–6: k = 5 (sizes 6) or k = 6 (sizes 5); both finish by evening
    prob = problem(discipline(1, 30, format=fmt(5, 6)), piste_count=6, params=Params(slack=0))

    larger = plan(prob)
    smaller = plan(replace(prob, params=Params(prefer_larger_pools=False)))

    ks = {c.k for v in larger.variants for c in v.choices}
    assert ks <= {5, 6} and len(larger.variants) == len(smaller.variants)
    if len(larger.variants) == 2:
        assert larger.variants[0].choices[0].k == 5


def test_a_pinned_k_outside_the_range_names_the_pin():
    result = plan(problem(discipline(1, 29), pins=(KPin(1, 4),)))

    assert result.infeasible is not None
    assert (result.infeasible.reason, result.infeasible.subject) == ("pin", "0")


def test_shared_fencers_are_kept_out_of_the_parallel_wave():
    # Longsword runs two waves on three pistes; Sabre's pools run beside the second
    prob = problem(
        discipline(1, 36, key="LS"),
        discipline(2, 12, key="SB", format=fmt(6, 6)),
        piste_count=4,
        shared=((1, 2, 6),),
        pins=(KPin(1, 6), KPin(2, 2)),
    )

    variant = plan(prob).variants[0]

    longsword = [e for e in variant.exclusions if e.a == 1]
    assert longsword, variant.exclusions
    assert longsword[0].shared == 6
    assert variant.metrics.exclusion_load == 6


def test_a_shortage_is_reported():
    # everything runs at once: neither side has a wave outside the overlap
    prob = problem(
        discipline(1, 12, key="LS", format=fmt(6, 6)),
        discipline(2, 12, key="SB", format=fmt(6, 6)),
        piste_count=4,
        shared=((1, 2, 8),),
    )

    variant = plan(prob).variants[0]

    assert variant.metrics.shortage == 8


def test_a_pair_is_short_where_neither_side_has_room():
    # 24 shared: 10 places here, 12 there; the side with more room decides
    found = (
        Exclusion(a=1, b=2, parallel_waves=(1,), shared=24, free_places=10),
        Exclusion(a=2, b=1, parallel_waves=(1, 2), shared=24, free_places=12),
    )

    assert shortages(found) == ((1, 2, 12),)


def test_one_discipline_with_room_is_no_shortage():
    found = (
        Exclusion(a=1, b=2, parallel_waves=(3,), shared=24, free_places=36),
        Exclusion(a=2, b=1, parallel_waves=(1,), shared=24, free_places=10),
    )

    assert shortages(found) == ()


def test_pools_beside_an_elimination_alone_are_short():
    # Sabre's pools are over before Longsword's start; Longsword's run beside
    # Sabre's elimination, which no draw moves
    prob = problem(
        discipline(1, 12, key="LS", format=fmt(6, 6)),
        discipline(2, 12, key="SB", format=fmt(6, 6)),
        days=(
            day(
                0,
                "09:00",
                "19:00",
                segment(1, lane((1, 2), items(2, only=("pools",)))),
                segment(
                    2,
                    lane((1, 2), items(1, only=("pools",))),
                    lane((3, 4), items(2, only=("elim", "finals"))),
                ),
                segment(3, lane((1, 2), items(1, only=("elim", "finals")))),
            ),
        ),
        piste_count=4,
        shared=((1, 2, 10),),
    )

    variant = plan(prob).variants[0]

    (only,) = variant.exclusions
    assert (only.a, only.b, only.free_places) == (1, 2, 0)
    assert variant.metrics.shortage == 10


def test_an_unpublishable_variant_does_not_remove_a_publishable_one():
    # Na Duel! 2026: eight Sabre pools end the day first, but the 24 who fence
    # both fit outside no parallel wave; seven leave them room
    pistes = (1, 2, 3)
    prob = problem(
        discipline(1, 42, key="SB", format=fmt(5, 7)),
        discipline(2, 28, key="BU", format=fmt(5, 7)),
        days=(
            day(
                0,
                "09:00",
                "23:00",
                segment(1, lane(pistes, items(1, 2, only=("pools",)))),
                segment(2, lane(pistes, items(1, only=("elim", "finals")))),
                segment(3, lane(pistes, items(2, only=("elim", "finals")))),
            ),
        ),
        piste_count=3,
        shared=((1, 2, 24),),
        params=Params(min_rest=0, slack=0),
    )

    found = plan(prob).variants

    assert [tuple(c.k for c in v.choices) for v in found] == [(7, 5), (6, 5), (8, 5)]
    assert [v.metrics.shortage > 0 for v in found] == [False, False, True]
    ends = [v.metrics.last_end[0][1] for v in found]
    assert ends[2] < ends[0] < ends[1]


@settings(deadline=None)
@given(
    first=st.integers(10, 42),
    second=st.integers(10, 30),
    share=st.integers(1, 30),
    piste_count=st.integers(2, 5),
    larger=st.booleans(),
)
def test_what_can_be_published_comes_first(first, second, share, piste_count, larger):
    entrants = {1: first, 2: second}
    prob = problem(
        *(discipline(d, n) for d, n in entrants.items()),
        days=(day(0, "08:00", "23:59"),),
        piste_count=piste_count,
        shared=((1, 2, min(share, first, second)),),
        params=Params(prefer_larger_pools=larger),
    )

    short = [v.metrics.shortage > 0 for v in plan(prob).variants]

    assert short == sorted(short)
    combinations = itertools.product(
        *([Choice(d, k) for k in offered_counts(n, 5, 7, 0)] for d, n in entrants.items())
    )
    every = [v for c in combinations if (v := evaluate(prob, c)) is not None]
    assert (False in short) == any(v.metrics.shortage == 0 for v in every)


def test_the_officials_limit_is_named():
    # one referee a piste; four referees: the fifth piste and beyond change nothing
    d = discipline(1, 60, format=fmt(5, 6))
    prob = problem(d, days=(day(0, "08:00", "23:59"),), piste_count=3, officials=crew(4))
    variant = plan(prob).variants[0]

    effect = sensitivity(prob, variant).days[0]

    assert effect.one_more is not None and effect.one_more < 0
    assert effect.two_more == effect.one_more
    assert effect.limit == "officials"


def test_structure_thresholds():
    prob = problem(discipline(1, 29))
    variant = plan(prob).variants[0]

    (threshold,) = sensitivity(prob, variant).thresholds

    # 29 → only k = 5; 28 adds k = 4 (7, 7, 7, 7); 30 adds k = 6 (5 × 6)
    assert (threshold.below, threshold.above) == (28, 30)


def test_a_critical_lane_is_named():
    # 84 minutes of pools under a 1:30 maximum: 6 minutes of slack, 9 wanted
    prob = problem(
        discipline(1, 7, format=fmt(7, 7)),
        days=(
            day(
                0,
                "09:00",
                "19:00",
                segment(3, lane((1,), items(1, only=("pools",))), max="1:30"),
                segment(4, lane((1,), items(1, only=("elim", "finals")))),
            ),
        ),
        piste_count=1,
    )
    variant = plan(prob).variants[0]

    (critical,) = sensitivity(prob, variant).critical

    assert (critical.segment, critical.end - critical.content_end, critical.bound) == (3, 6, "max")


# ------------------------------------------------------------ enough pools for a team


def counts(result) -> set[int]:
    return {choice.k for variant in result.variants for choice in variant.choices}


def test_a_team_discipline_gets_pools_enough():
    # 24 fencers in 5–8: k = 3 (eights) and k = 4 (sixes) both fit the format
    teams = team_discipline(1, 6, 4, format=fmt(5, 8, team_match=20))

    # without a schedule nothing is dominated, so every k considered is seen
    assert counts(plan(problem(teams, schedule=False))) == {4}
    alone = replace(teams, largest_team=0)
    assert counts(plan(problem(alone, schedule=False))) == {3, 4}


def test_a_small_team_discipline_takes_what_the_format_allows():
    teams = team_discipline(1, 4, 3, format=fmt(5, 7, team_match=20))

    assert counts(plan(problem(teams, schedule=False))) == {2}


def test_a_pinned_k_answers_to_the_format_alone():
    teams = team_discipline(1, 6, 4, format=fmt(5, 8, team_match=20))

    assert counts(plan(problem(teams, pins=(KPin(1, 3),), schedule=False))) == {3}

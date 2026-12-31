"""Referees stay on their piste (spec floor-planner, A referee stays on their
piste where it costs nothing; design keep-referees-on-their-piste). No
database."""

from dataclasses import replace

from hypothesis import given, settings
from hypothesis import strategies as st

from app.floor.engine.model import Activity, Choice, Params, Plan, Problem, Referee
from app.floor.engine.schedule import Outcome, schedule
from app.floor.engine.sensitivity import sensitivity
from app.floor.engine.structure import offered_counts
from app.floor.engine.variants import (
    _criteria,
    _plan,
    evaluate,
    held,
    piste_changes,
    plan,
    scheduled,
)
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


def walk(found: Outcome | Plan, official: int) -> list[Activity]:
    """The activities the official sits on, in order."""
    by_id = {a.id: a for a in found.activities}
    return sorted(
        (by_id[s.activity] for s in found.seats if s.official == official), key=lambda a: a.start
    )


# ------------------------------------------------------------ the choice of a piste

# one referee for Sabre only, and one who takes a Sword & Buckler pool after it
SABRE_ONLY = crew(1, serves=(1,))
BOTH = crew(1, first=2, serves=(1, 2))


def after_two_pools(*, pistes: tuple[int, ...], reserve: tuple[int, ...] = ()) -> Problem:
    """Two Sabre pools side by side, then one of Sword & Buckler that waits
    for the referee of the second."""
    return problem(
        discipline(1, 10, format=fmt(5, 5)),
        discipline(2, 5, format=fmt(5, 5)),
        days=(
            day(
                0,
                "09:00",
                "19:00",
                # room for two pools one after the other, not for three
                segment(1, lane(pistes, items(1, 2, only=("pools",)), reserve=reserve), max="1:30"),
                segment(2, lane(pistes, items(1, 2, only=("elim", "finals")))),
            ),
        ),
        piste_count=len(pistes) + len(reserve),
        officials=SABRE_ONLY + BOTH,
    )


POOLS = [Choice(1, 2), Choice(2, 1)]


def pool_walk(prob: Problem, *, steady: bool) -> list[tuple[int, int]]:
    outcome = schedule(prob, POOLS, steady=steady)
    assert held(outcome)
    return [(a.piste, a.start) for a in walk(outcome, 2) if a.kind == "pool"]


def test_a_referee_keeps_the_piste_that_is_free_too():
    prob = after_two_pools(pistes=(1, 2))

    # both pistes are free again at 9:45, the pause after the first pools over
    assert pool_walk(prob, steady=False) == [(2, minutes("9:00")), (1, minutes("9:45"))]
    assert pool_walk(prob, steady=True) == [(2, minutes("9:00")), (2, minutes("9:45"))]


def test_no_start_waits_for_a_piste():
    # piste 2 is kept for the pause until 9:45, and piste 3 is free at 9:40
    prob = after_two_pools(pistes=(1, 2, 3))

    assert pool_walk(prob, steady=True) == [(2, minutes("9:00")), (3, minutes("9:40"))]


def test_a_reserve_piste_is_not_taken_over_a_regular_one():
    # the referee stands on the reserve piste, open because one piste is too few
    prob = after_two_pools(pistes=(1,), reserve=(2,))

    assert pool_walk(prob, steady=True) == [(2, minutes("9:00")), (1, minutes("9:45"))]


def test_the_finals_referee_opens_the_elimination_on_the_finals_piste():
    finalist, other = crew(1, finals=(1,)) + crew(1, first=2)
    prob = problem(
        discipline(1, 12, format=fmt(6, 6)),
        piste_count=2,
        officials=(finalist, other),
        finals=(1,),
    )

    outcome = schedule(prob, [Choice(1, 2)], steady=True)

    assert {a.piste for a in walk(outcome, 1)} == {1}
    assert {a.piste for a in walk(outcome, 2)} == {2}


def test_they_go_to_the_finals_piste_early_where_it_is_one_change_either_way():
    # the pools run on pistes 2 and 3, the elimination on piste 1 as well
    finalist, other = crew(1, finals=(1,)) + crew(1, first=2)
    prob = problem(
        discipline(1, 12, format=fmt(6, 6)),
        days=(
            day(
                0,
                "09:00",
                "19:00",
                segment(1, lane((2, 3), items(1, only=("pools",)))),
                segment(2, lane((1, 2, 3), items(1, only=("elim", "finals")))),
            ),
        ),
        piste_count=3,
        officials=(finalist, other),
        finals=(1,),
    )

    outcome = schedule(prob, [Choice(1, 2)], steady=True)

    assert [a.piste for a in walk(outcome, 1) if a.kind == "pool"] == [2]
    assert {a.piste for a in walk(outcome, 1) if a.kind == "bout"} == {1}
    assert {a.piste for a in walk(outcome, 2)} == {3}


# ------------------------------------------------------------ it costs nothing


@st.composite
def problems(draw: st.DrawFn) -> tuple[Problem, list[Choice]]:
    count = draw(st.integers(1, 3))
    ids = range(1, count + 1)
    disciplines = tuple(
        discipline(
            d,
            draw(st.integers(10, 40)),
            format=fmt(
                third=draw(st.booleans()),
                pause=draw(st.sampled_from((5, 10))),
                referees=(draw(st.integers(1, 2)), draw(st.integers(1, 2))),
            ),
        )
        for d in ids
    )
    some = st.frozensets(st.sampled_from(list(ids)))
    officials: list[Referee] = []
    for n in range(1, draw(st.integers(2, 8)) + 1):
        serves = draw(some)
        officials.append(
            Referee(
                id=n,
                ordinal=n,
                days=frozenset({0}),
                serves=serves,
                main=serves,
                finals=draw(some) & serves,
                fences=draw(some) if draw(st.integers(0, 3)) == 0 else frozenset(),
            )
        )
    pistes = draw(st.integers(2, 5))
    marked = draw(st.integers(0, pistes))
    prob = problem(
        *disciplines,
        days=(day(0, "08:00", "23:00"),),
        piste_count=pistes,
        reserve=draw(st.integers(0, 1)),
        shared=tuple((a, b, draw(st.integers(0, 12))) for a in ids for b in ids if a < b),
        officials=tuple(officials),
        params=Params(rotate=draw(st.booleans())),
        finals=(marked,) if marked else (),
    )
    choices = [
        Choice(d.id, draw(st.sampled_from(offered_counts(d.n_pool, 5, 7)))) for d in disciplines
    ]
    return prob, choices


def pools_of(outcome: Outcome) -> set[tuple[str, int, int, tuple[int, ...]]]:
    seats: dict[str, list[int]] = {}
    for s in sorted(outcome.seats, key=lambda s: s.slot):
        seats.setdefault(s.activity, []).append(s.official)
    return {
        (a.id, a.piste, a.start, tuple(seats.get(a.id, ())))
        for a in outcome.activities
        if a.kind == "pool"
    }


@settings(deadline=None)
@given(problems())
def test_no_variant_is_worse_for_it(drawn):
    prob, choices = drawn

    without, chosen = schedule(prob, choices), scheduled(prob, choices)

    assert held(chosen) == held(without)
    if not held(without):
        assert chosen == without
        return
    assert piste_changes(chosen) <= piste_changes(without)
    before, after = _plan(prob, choices, without), _plan(prob, choices, chosen)
    assert all(a <= b for a, b in zip(_criteria(after), _criteria(before), strict=True))
    assert set(chosen.fence_shortage) <= set(without.fence_shortage)
    if prob.params.rotate:
        assert pools_of(chosen) == pools_of(without)


def test_a_variant_is_planned_without_it_where_the_day_would_end_later():
    # kept on their pistes, the referees leave the last bouts a minute later
    prob = problem(
        discipline(1, 12),
        discipline(2, 6),
        piste_count=3,
        officials=crew(1, serves=(1,)) + crew(2, first=2, serves=(1, 2)),
        finals=(1,),
    )
    choices = [Choice(1, 2), Choice(2, 1)]
    without, kept = schedule(prob, choices), schedule(prob, choices, steady=True)
    assert piste_changes(kept) < piste_changes(without)
    assert kept.segments[0].end > without.segments[0].end

    assert scheduled(prob, choices) == without


def test_a_fencing_referee_does_not_lose_their_wave_for_it():
    # official 2 fences discipline 2; kept on their pistes, no one relieves them
    first, second, third = (
        crew(1, serves=(1,)) + crew(1, first=2, serves=(2,)) + crew(1, first=3, serves=(1, 2))
    )
    prob = problem(
        discipline(1, 15),
        discipline(2, 15),
        days=(day(0, "08:00", "23:30"),),
        piste_count=2,
        officials=(
            replace(first, fences=frozenset({1})),
            replace(second, fences=frozenset({2})),
            third,
        ),
    )
    choices = [Choice(1, 3), Choice(2, 3)]
    without, kept = schedule(prob, choices), schedule(prob, choices, steady=True)
    assert piste_changes(kept) < piste_changes(without)
    assert (without.fence_shortage, kept.fence_shortage) == ((), ((2, 2),))

    assert scheduled(prob, choices) == without


# ------------------------------------------------------------ a started day


def test_a_started_day_is_planned_again_as_it_was():
    prob = problem(
        discipline(1, 11),
        discipline(2, 20),
        days=(day(0, "08:00", "23:30"),),
        piste_count=2,
        officials=crew(2, serves=(1, 2)),
    )
    choices = [Choice(1, 2), Choice(2, 3)]
    published = scheduled(prob, choices)
    started = tuple(a for a in published.activities if a.start <= minutes("9:29"))
    ids = {a.id for a in started}
    again = replace(
        prob,
        frozen=started,
        frozen_seats=tuple(s for s in published.seats if s.activity in ids),
        frozen_starts=((100, minutes("8:00")),),
    )
    # what is published is needed: neither rule alone finds the day again
    assert schedule(again, choices).activities != published.activities
    assert schedule(again, choices, steady=True).activities != published.activities

    standing = tuple((a.id, a.piste) for a in published.activities if a.id not in ids)
    after = scheduled(replace(again, standing=standing), choices)

    assert after.activities == published.activities
    assert after.seats == published.seats


# ------------------------------------------------------------ Na Duel


def na_duel(pistes: int = 3) -> Problem:
    """42 in Sabre and 28 in Sword & Buckler, 24 of them in both; the pools
    together, then each elimination; piste 1 for the finals."""
    every = tuple(range(1, pistes + 1))
    sabre = crew(1, serves=(1,), finals=(1,)) + crew(2, first=2, serves=(1,))
    buckler = crew(1, first=4, serves=(2,)) + crew(1, first=5, serves=(2,), finals=(2,))
    return problem(
        discipline(1, 42, format=fmt(third=True)),
        discipline(2, 28, format=fmt(third=True)),
        days=(
            day(
                0,
                "09:00",
                "22:00",
                segment(1, fixed="1:00"),
                segment(2, lane(every, items(1, 2, only=("pools",)))),
                segment(3, lane(every, items(1, only=("elim", "finals")))),
                segment(4, fixed="0:30"),
                segment(5, lane(every, items(2, only=("elim", "finals")))),
                segment(6, fixed="1:00"),
            ),
        ),
        piste_count=pistes,
        shared=((1, 2, 24),),
        officials=sabre + buckler,
        params=Params(min_rest=0, slack=0),
        finals=(1,),
    )


DUEL = [Choice(1, 7), Choice(2, 5)]


def test_na_duel_changes_pistes_once():
    prob = na_duel()

    variant = plan(prob).variants[0]

    assert list(variant.choices) == DUEL
    assert variant.metrics.last_end == ((0, minutes("19:23")),)
    assert {a.piste for a in walk(variant, 4)} == {2}
    route = [a.piste for a in walk(variant, 5)]
    assert route == sorted(route, reverse=True)
    assert set(route) == {3, 1}
    # the day ends as it does without it, where the two change three times
    without = _plan(prob, DUEL, schedule(prob, DUEL))
    assert without.metrics.last_end == variant.metrics.last_end


# ------------------------------------------------------------ sensitivity


@settings(deadline=None)
@given(problems())
def test_sensitivity_compares_plans_made_alike(drawn):
    """One more piste gives what the planner gives where Setup has it."""
    prob, choices = drawn
    chosen = evaluate(prob, choices)
    if chosen is None:
        return
    (segment_,) = prob.days[0].segments
    (only,) = segment_.lanes
    wider = replace(only, pistes=(*only.pistes, 99))
    there = replace(
        prob, days=(replace(prob.days[0], segments=(replace(segment_, lanes=(wider,)),)),)
    )

    (effect,) = sensitivity(prob, chosen).days

    more = evaluate(there, choices)
    expected = None if more is None else more.metrics.last_end[0][1] - chosen.metrics.last_end[0][1]
    assert effect.one_more == expected


def test_another_piste_does_not_seem_to_end_the_day_later():
    # with another piste placed by the old rule, the day ended a minute later
    prob = problem(
        discipline(1, 6),
        discipline(2, 7),
        piste_count=3,
        officials=crew(1, serves=(2,), finals=(2,)) + crew(1, first=2, serves=(1, 2)),
    )
    choices = [Choice(1, 1), Choice(2, 1)]
    chosen = evaluate(prob, choices)
    assert chosen is not None
    ((_, end),) = chosen.metrics.last_end
    assert schedule(prob, choices, extra_pistes=1).segments[0].end > end

    (effect,) = sensitivity(prob, chosen).days

    assert effect.one_more == 0

"""Pools are numbered by wave once they are placed (spec floor-planner, Pools
are numbered by wave). No database."""

from dataclasses import replace

from hypothesis import given, settings
from hypothesis import strategies as st

from app.floor.engine.model import Activity, Choice, Params, PlacePin, Problem
from app.floor.engine.schedule import Outcome, schedule, waves
from tests.floor.engine_fixtures import crew, day, discipline, fmt, problem


def pools_of(outcome: Outcome, discipline: int = 1) -> list[Activity]:
    """The discipline's pools by number."""
    found = [a for a in outcome.activities if a.discipline == discipline and a.kind == "pool"]
    return sorted(found, key=lambda a: a.ordinal)


def thirteen() -> tuple[Problem, list[Choice]]:
    d = discipline(1, 63, format=fmt(4, 5))
    prob = problem(d, days=(day(0, "08:00", "23:59"),), piste_count=5)
    return prob, [Choice(discipline=1, k=13)]


def test_the_first_wave_holds_the_first_pools():
    prob, choices = thirteen()
    outcome = schedule(prob, choices)

    wave_of = waves(outcome.activities, 1)
    found = [(a.ordinal, wave_of[a.id], a.piste) for a in pools_of(outcome)]
    assert found == [(n + 1, n // 5 + 1, n % 5 + 1) for n in range(13)]
    assert all(a.id == f"D1:pool:{a.ordinal}" for a in pools_of(outcome))


def test_a_piste_that_joins_later_holds_the_wave_that_runs_then():
    # piste 1 held another discipline during the first wave
    def pool(number: int, piste: int, start: int, end: int) -> Activity:
        return Activity(f"D1:pool:{number}", 1, "pool", number, 0, piste, 0, start, end)

    placed = [
        pool(1, 2, 610, 670),
        pool(2, 3, 610, 670),
        pool(3, 1, 675, 735),
        pool(4, 3, 675, 715),
        pool(5, 2, 715, 755),
    ]

    assert list(waves(placed, 1).values()) == [1, 1, 2, 2, 3]


@settings(max_examples=25, deadline=None)
@given(
    sizes=st.lists(st.integers(10, 60), min_size=1, max_size=2),
    pistes=st.integers(1, 5),
    referees=st.integers(0, 6),
    rotate=st.booleans(),
)
def test_numbers_follow_the_waves_and_the_seats_their_pools(sizes, pistes, referees, rotate):
    disciplines = [discipline(i + 1, n, format=fmt(4, 6)) for i, n in enumerate(sizes)]
    prob = problem(
        *disciplines,
        days=(day(0, "00:00", "23:59"),),
        piste_count=pistes,
        officials=crew(referees),
        params=Params(rotate=rotate),
    )
    outcome = schedule(prob, [Choice(discipline=d.id, k=-(-d.n_pool // 5)) for d in disciplines])
    if outcome.overrun is not None or outcome.understaffed is not None:
        return

    for d in disciplines:
        found = pools_of(outcome, d.id)
        wave_of = waves(outcome.activities, d.id)
        assert [a.ordinal for a in found] == list(range(1, len(found) + 1))
        order = [(wave_of[a.id], a.start) for a in found]
        assert order == sorted(order)
        # the waves follow the clock, and no piste holds two pools of one
        starts = [a.start for a in found]
        assert starts == sorted(starts)
        assert len({(wave_of[a.id], a.piste) for a in found}) == len(found)
    # every seat still names a pool that is there, and nobody sits twice at once
    by_id = {a.id: a for a in outcome.activities}
    held: dict[int, list[Activity]] = {}
    for seat in outcome.seats:
        held.setdefault(seat.official, []).append(by_id[seat.activity])
    for mine in held.values():
        mine.sort(key=lambda a: a.start)
        assert all(a.end <= b.start for a, b in zip(mine, mine[1:], strict=False))


def test_replanning_a_started_day_keeps_every_pool_as_it_was():
    prob, choices = thirteen()
    before = schedule(prob, choices)
    started = tuple(a for a in pools_of(before) if a.start < 9 * 60)
    assert 0 < len(started) < 13

    after = schedule(replace(prob, frozen=started), choices)

    def pools(outcome: Outcome) -> list[tuple[int, int, int, int]]:
        return [(a.ordinal, a.piste, a.start, a.size) for a in pools_of(outcome)]

    assert pools(after) == pools(before)


def test_a_pinned_pool_keeps_its_number_and_the_rest_share_the_others():
    prob, choices = thirteen()
    pin = PlacePin(activity="D1:pool:12", piste=2, day=0, start=8 * 60)

    outcome = schedule(replace(prob, pins=(pin,)), choices)

    found = {a.ordinal: a for a in pools_of(outcome)}
    assert (found[12].piste, found[12].start) == (2, 8 * 60)
    wave_of = waves(outcome.activities, 1)
    others = [wave_of[a.id] for n, a in sorted(found.items()) if n != 12]
    assert others == sorted(others)


def test_an_official_drawn_in_a_pool_does_not_referee_over_it():
    prob, choices = thirteen()
    for number in range(1, 14):
        jan, *rest = crew(6)
        own = frozenset({(1, f"D1:pool:{number}")})
        jan = replace(jan, fences=frozenset({1}), pool=own)

        outcome = schedule(replace(prob, officials=(jan, *rest)), choices)

        by_id = {a.id: a for a in outcome.activities}
        pool = by_id[f"D1:pool:{number}"]
        for seat in outcome.seats:
            if seat.official == jan.id:
                a = by_id[seat.activity]
                assert a.end <= pool.start or pool.end <= a.start

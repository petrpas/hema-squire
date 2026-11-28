"""Rotating referees in pools (spec floor-planner, Referees are seated while
activities are placed: Rotation in pools; design add-referee-rotation). No
database."""

from dataclasses import replace

from app.floor.engine.model import Activity, FenceWave, Params, Plan, Problem
from app.floor.engine.officials import order
from app.floor.engine.schedule import waves
from app.floor.engine.variants import plan
from tests.floor.engine_fixtures import crew, discipline, fmt, problem

ROTATE = Params(rotate=True)


def first(prob: Problem) -> Plan:
    found = plan(prob)
    assert found.variants, found.infeasible
    return found.variants[0]


def seated(variant: Plan) -> dict[str, tuple[int, ...]]:
    out: dict[str, list[int]] = {}
    for seat in sorted(variant.seats, key=lambda s: (s.activity, s.slot)):
        out.setdefault(seat.activity, []).append(seat.official)
    return {k: tuple(v) for k, v in out.items()}


def pools(variant: Plan) -> list[Activity]:
    return sorted(
        (a for a in variant.activities if a.kind == "pool"), key=lambda a: (a.start, a.piste)
    )


def by_wave(variant: Plan) -> dict[int, set[int]]:
    people = seated(variant)
    wave_of = waves(variant.activities, 1)
    out: dict[int, set[int]] = {}
    for a in pools(variant):
        out.setdefault(wave_of[a.id], set()).update(people[a.id])
    return out


def longsword(n: int = 72, **params) -> Problem:
    """Twelve pools of six on four pistes, three waves; eight advance."""
    return problem(
        discipline(1, n, format=fmt(6, 6, advance=8)),
        piste_count=4,
        officials=crew(6),
        params=Params(**params),
    )


def test_pools_rotate_through_the_free_referees():
    variant = first(longsword(rotate=True))

    # A–F are officials 1–6, in that order in Setup
    assert by_wave(variant) == {1: {1, 2, 3, 4}, 2: {5, 6, 1, 2}, 3: {3, 4, 5, 6}}


def test_without_rotation_a_piste_keeps_its_referee():
    variant = first(longsword(rotate=False))

    people = seated(variant)
    for piste in {a.piste for a in pools(variant)}:
        assert len({people[a.id] for a in pools(variant) if a.piste == piste}) == 1


def test_nobody_to_spare_rotates_nobody_and_delays_nothing():
    four = replace(longsword(rotate=True), officials=crew(4))
    still = replace(longsword(rotate=False), officials=crew(4))

    rotating, keeping = first(four), first(still)

    assert sorted((a.id, a.piste, a.start) for a in rotating.activities) == sorted(
        (a.id, a.piste, a.start) for a in keeping.activities
    )


def test_a_changeover_costs_no_time():
    # one piste, two pools of six, two referees
    prob = problem(
        discipline(1, 12, format=fmt(6, 6, advance=2, pause=10)),
        piste_count=1,
        officials=crew(2),
        params=ROTATE,
    )

    variant = first(prob)

    one, two = pools(variant)
    people = seated(variant)
    assert two.start == one.end + 10
    assert people[one.id] != people[two.id]


def test_the_freshest_is_taken_over_the_least_loaded():
    # at 11:00 Adam has been free since 10:40 and seated 60 minutes, Zdeněk
    # free since 10:10 and seated 120: both side referees on a side place
    adam = order(False, False, 1, 60, 1, fresh=20)
    zdenek = order(False, False, 1, 120, 2, fresh=50)

    assert zdenek < adam


def test_roles_still_come_first():
    # a reserve referee free since the morning still comes after a regular one
    regular = order(False, False, 1, 120, 2, fresh=5)
    reserve = order(True, False, 1, 0, 1, fresh=600)

    assert regular < reserve


def test_the_elimination_does_not_rotate():
    variant = first(longsword(rotate=True))

    people = seated(variant)
    bouts = sorted(
        (a for a in variant.activities if a.kind == "bout" and not a.final),
        key=lambda a: (a.piste, a.start),
    )
    pause = 5
    for x, y in zip(bouts, bouts[1:], strict=False):
        if x.piste == y.piste and y.start - x.end <= pause:
            assert people[x.id] == people[y.id], (x.id, y.id)


def test_a_fencing_referee_is_relieved_pool_by_pool():
    jan = replace(crew(6)[0], fences=frozenset({1}))
    prob = replace(longsword(rotate=True), officials=(jan, *crew(6)[1:]))

    variant = first(prob)

    (wave,) = [w for w in variant.fence_waves if w.official == jan.id]
    assert wave == FenceWave(official=jan.id, discipline=1, wave=3)
    wave_of = waves(variant.activities, 1)
    fenced = [a for a in pools(variant) if wave_of[a.id] == 3]
    people = seated(variant)
    assert all(jan.id not in people[a.id] for a in fenced)
    assert not variant.handovers


def piste_of(variant: Plan) -> dict[tuple[int, int], int]:
    """(official, wave) → the piste they sit on in that wave."""
    people = seated(variant)
    wave_of = waves(variant.activities, 1)
    return {(o, wave_of[a.id]): a.piste for a in pools(variant) for o in people[a.id]}


def test_a_referee_sitting_again_keeps_their_piste():
    # two pistes, three referees: the fresh one (3) comes in for the second
    # wave, and the one who sits again (1) keeps piste 1 rather than trading it
    # for piste 2 with the newcomer, as both pools start together
    prob = problem(
        discipline(1, 24, format=fmt(6, 6, advance=4)),
        piste_count=2,
        officials=crew(3),
        params=ROTATE,
    )

    variant = first(prob)

    where = piste_of(variant)
    assert where[(1, 2)] == where[(1, 1)]
    assert (3, 2) in where


def test_who_sits_again_in_the_same_wave_stays_where_they_were():
    variant = first(longsword(rotate=True))

    where = piste_of(variant)
    # A and B (1, 2) sit the first two waves, E and F (5, 6) the last two
    for official, wave in ((1, 2), (2, 2), (5, 3), (6, 3)):
        assert where[(official, wave)] == where[(official, wave - 1)], official

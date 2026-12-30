"""The even spread of teams over pools (spec floor-draw, A team is spread
evenly over the pools). No database."""

import itertools
from collections import Counter

import pytest
from hypothesis import given
from hypothesis import strategies as st

from app.floor.engine.draw import (
    Assignment,
    NoEvenDraw,
    PoolConfig,
    PoolFencer,
    Spread,
    Weights,
    construct,
    solve,
)


def lineup(teams: list[str], **more) -> list[PoolFencer]:
    """Fencers seeded in the order their teams are listed."""
    return [
        PoolFencer(key=f"F{seed}", seed=seed, nationality=None, club=None, team=team, **more)
        for seed, team in enumerate(teams, start=1)
    ]


def one_wave(pools: int) -> PoolConfig:
    return PoolConfig(num_pools=pools, waves=(0,) * pools)


def held(pools: Assignment) -> dict[str, list[int]]:
    """Each team's numbers, pool by pool."""
    teams = {f.team for pool in pools for f in pool if f.team is not None}
    return {t: [sum(1 for f in pool if f.team == t) for pool in pools] for t in teams}


def assert_even(pools: Assignment) -> None:
    assert all(max(numbers) - min(numbers) <= 1 for numbers in held(pools).values())
    sizes = [len(pool) for pool in pools]
    assert max(sizes) - min(sizes) <= 1


@st.composite
def seeded_teams(draw) -> list[PoolFencer]:
    """Up to eight teams of up to nine, their members anywhere in the seeding
    and sharing a few clubs, which pull against the spread."""
    sizes = draw(st.lists(st.integers(1, 9), min_size=1, max_size=8))
    order = draw(st.permutations([f"T{n}" for n, size in enumerate(sizes) for _ in range(size)]))
    clubs = draw(
        st.lists(st.sampled_from(["A", "B", None]), min_size=len(order), max_size=len(order))
    )
    return [
        PoolFencer(key=f"F{seed}", seed=seed, nationality=None, club=club, team=team)
        for seed, (team, club) in enumerate(zip(order, clubs, strict=True), start=1)
    ]


@given(fencers=seeded_teams(), pools=st.integers(1, 8))
def test_without_waves_every_draw_is_even(fencers, pools):
    config = one_wave(min(pools, len(fencers)))

    built = construct(fencers, config, Weights())
    drawn, _ = solve(fencers, config, Weights())

    assert_even(built)
    assert_even(drawn)
    assert sorted(f.key for pool in drawn for f in pool) == sorted(f.key for f in fencers)
    # the spread was reached inside the seed rows: one of each row to a pool
    n = config.num_pools
    for pool in built:
        rows = [(f.seed - 1) // n for f in pool]
        assert len(set(rows)) == len(rows)


def possible(fencers: list[PoolFencer], config: PoolConfig) -> bool:
    """Whether any assignment at all is even and bars no one."""
    choices = [
        [pool for pool in range(config.num_pools) if not config.barred(f, pool)] for f in fencers
    ]
    for assignment in itertools.product(*choices):
        numbers = Counter(assignment)
        sizes = [numbers[p] for p in range(config.num_pools)]
        if max(sizes) - min(sizes) > 1:
            continue
        cells = Counter(zip((f.team for f in fencers), assignment, strict=True))
        if all(
            max(row) - min(row) <= 1
            for team in {f.team for f in fencers}
            for row in [[cells[(team, p)] for p in range(config.num_pools)]]
        ):
            return True
    return False


@st.composite
def barred_teams(draw) -> tuple[list[PoolFencer], PoolConfig]:
    pools = draw(st.integers(2, 3))
    waves = st.none() | st.sets(st.integers(0, pools - 1), min_size=1).map(
        lambda found: tuple(sorted(found))
    )
    members = draw(st.lists(st.tuples(st.sampled_from("ABC"), waves), min_size=pools, max_size=7))
    fencers = [
        PoolFencer(key=f"F{seed}", seed=seed, nationality=None, club=None, team=team, waves=allowed)
        for seed, (team, allowed) in enumerate(members, start=1)
    ]
    # every pool a wave of its own
    return fencers, PoolConfig(num_pools=pools, waves=tuple(range(pools)))


@given(case=barred_teams())
def test_a_draw_is_refused_exactly_where_there_is_none(case):
    fencers, config = case

    try:
        drawn, score = solve(fencers, config, Weights())
    except NoEvenDraw as refusal:
        assert not possible(fencers, config)
        assert refusal.teams
    else:
        assert_even(drawn)
        assert score.wave == 0


def test_the_team_and_the_waves_that_cannot_hold_it_are_named():
    # all four Draci also fence beside the first wave; the second has three pools
    teams = [t for _ in range(4) for t in ("Draci", "Vlci", "Lvi", "Sovy", "Rysi", "Kuny")]
    fencers = [
        PoolFencer(
            key=f"F{seed}",
            seed=seed,
            nationality=None,
            club=None,
            team=team,
            other_disciplines=("X",) if team == "Draci" else (),
        )
        for seed, team in enumerate(teams, start=1)
    ]
    config = PoolConfig(num_pools=8, waves=(0,) * 5 + (1,) * 3, parallel_waves=(0,))

    with pytest.raises(NoEvenDraw) as refusal:
        solve(fencers, config, Weights())

    assert (refusal.value.teams, refusal.value.waves) == (("Draci",), (0,))


def test_two_teams_that_only_clash_together_are_both_named():
    # each fits the one pool left to it, but that pool has one place
    fencers = [
        PoolFencer("a", 1, None, None, team="A", waves=(0,)),
        PoolFencer("b", 2, None, None, team="B", waves=(0,)),
        PoolFencer("c", 3, None, None, team="C"),
    ]
    config = PoolConfig(num_pools=3, waves=(0, 1, 1))

    with pytest.raises(NoEvenDraw) as refusal:
        solve(fencers, config, Weights())

    assert set(refusal.value.teams) == {"A", "B"}


def test_a_swap_that_joins_teammates_is_told_by_the_team():
    a1, b1, b2, a2 = lineup(["A", "B", "B", "A"])
    spread = Spread([[a1, b2], [b1, a2]])

    assert spread.broken_by(b2, 0, a2, 1) == ("B", "A")
    assert spread.broken_by(a1, 0, a2, 1) == ()

"""The ranking's four criteria, the bouts that do not count and the checks
(spec floor-pools, Standings rank by four criteria). No database."""

import itertools
from dataclasses import replace

from hypothesis import given
from hypothesis import strategies as st

from app.floor.engine.pool_stats import BoutResult, Outcome, Ranked, check, compute


def bout(a: str, b: str, score_a: int, score_b: int) -> BoutResult:
    outcomes: tuple[Outcome, Outcome] = (
        ("win", "loss")
        if score_a > score_b
        else ("loss", "win")
        if score_b > score_a
        else ("draw", "draw")
    )
    return BoutResult(a, b, score_a, score_b, *outcomes)


def unfenced(a: str, b: str, score_a: int = 0, score_b: int = 0) -> BoutResult:
    return BoutResult(a, b, score_a, score_b, "no", "no")


def order(entrants: list[Ranked], bouts: list[BoutResult]) -> list[str]:
    return [s.key for s in compute(entrants, bouts)]


@st.composite
def pools(draw) -> tuple[list[Ranked], list[BoutResult]]:
    """Three to six fencers with their own seeds, and some of their bouts.
    Low scores, so that the criteria tie often."""
    n = draw(st.integers(3, 6))
    seeds = draw(st.permutations(range(1, n + 1)))
    entrants = [Ranked(f"F{i}", seed, draw(st.booleans())) for i, seed in enumerate(seeds)]
    bouts = [
        bout(a.key, b.key, draw(st.integers(0, 3)), draw(st.integers(0, 3)))
        for a, b in itertools.combinations(entrants, 2)
        if draw(st.booleans())
    ]
    return entrants, bouts


@given(pools(), st.randoms())
def test_the_order_does_not_depend_on_the_order_of_input(pool, random):
    entrants, bouts = pool
    shuffled, reordered = list(entrants), list(bouts)
    random.shuffle(shuffled)
    random.shuffle(reordered)

    assert compute(shuffled, reordered) == compute(entrants, bouts)


@given(pools(), st.integers(0, 9), st.integers(0, 9))
def test_a_bout_not_fenced_changes_no_figure(pool, score_a, score_b):
    entrants, bouts = pool
    extra = unfenced(entrants[0].key, entrants[1].key, score_a, score_b)

    assert compute(entrants, [*bouts, extra]) == compute(entrants, bouts)


@given(pools())
def test_everyone_who_continues_stands_above_everyone_who_does_not(pool):
    entrants, bouts = pool
    stopped = {e.key for e in entrants if e.stopped}

    marks = [key in stopped for key in order(entrants, bouts)]

    assert marks == sorted(marks)


def test_the_higher_share_of_victories_goes_first():
    # one victory of one against two of three, though with a lower index
    entrants = [Ranked("a", 1), Ranked("b", 2)]
    bouts = [
        bout("a", "x", 5, 0),
        bout("a", "y", 5, 0),
        bout("a", "z", 4, 5),
        bout("b", "x", 5, 4),
    ]

    assert order(entrants, bouts) == ["b", "a"]


def test_then_the_higher_index():
    entrants = [Ranked("a", 2), Ranked("b", 1)]

    assert order(entrants, [bout("a", "x", 5, 4), bout("b", "x", 5, 1)]) == ["b", "a"]


def test_then_fewer_touches_received():
    # both V/M 0.8 and index 10: 24 to 14 against 20 to 10
    more = [(5, 1), (5, 2), (5, 3), (5, 3), (4, 5)]
    fewer = [(5, 1), (5, 1), (5, 2), (5, 1), (0, 5)]
    bouts = [bout("more", f"x{i}", *s) for i, s in enumerate(more)]
    bouts += [bout("fewer", f"y{i}", *s) for i, s in enumerate(fewer)]

    found = compute([Ranked("more", 9), Ranked("fewer", 1)], bouts)

    assert [(s.key, s.vm, s.ind, s.ts, s.tr) for s in found] == [
        ("fewer", 0.8, 10, 20, 10),
        ("more", 0.8, 10, 24, 14),
    ]


def test_then_the_one_seeded_lower():
    entrants = [Ranked("third", 3), Ranked("twelfth", 12)]

    assert order(entrants, [bout("third", "x", 5, 2), bout("twelfth", "y", 5, 2)]) == [
        "twelfth",
        "third",
    ]


def test_a_bout_not_fenced_hurts_nobody_and_raises_no_warning():
    entrants = [Ranked(key, seed) for seed, key in enumerate("abcdef", 1)]
    bouts = [
        bout(a, b, 5, 2) for a, b in itertools.combinations("abcdef", 2) if (a, b) != ("a", "f")
    ]

    found = check([(1, entrants)], [*bouts, unfenced("a", "f")])
    a = next(s for s in compute(entrants, [*bouts, unfenced("a", "f")]) if s.key == "a")

    assert (a.v, a.m, a.vm) == (4, 4, 1.0)
    assert found == []


def test_the_checks_name_a_missing_bout():
    entrants = [Ranked("a", 1), Ranked("b", 2), Ranked("c", 3)]
    bouts = [bout("a", "b", 5, 3), bout("a", "c", 2, 5)]

    found = check([(1, entrants)], bouts)
    # nobody waits for the bout once one of its two stopped
    excused = check([(1, [entrants[0], entrants[1], replace(entrants[2], stopped=True)])], bouts)

    assert [(w.code, w.subject) for w in found] == [("bouts_missing", "b"), ("bouts_missing", "c")]
    assert excused == []

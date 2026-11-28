"""Gaps between elimination rounds (spec floor-planner, Activities are
scheduled within days, pistes, precedence and referees: Rest; owner decision
2026-11-28). No database."""

from app.floor.engine.model import Activity, Choice, Params
from app.floor.engine.schedule import Outcome, schedule
from tests.floor.engine_fixtures import day, discipline, fmt, items, lane, problem, segment

PISTES = (1, 2, 3, 4)


def _rounds(outcome: Outcome) -> dict[int, list[Activity]]:
    out: dict[int, list[Activity]] = {}
    for a in outcome.activities:
        if a.round >= 1:
            out.setdefault(a.round, []).append(a)
    return out


def _gaps(outcome: Outcome) -> list[int]:
    """Per later round, the minutes from the last end of the round before it
    to its first start."""
    rounds = _rounds(outcome)
    return [
        min(a.start for a in rounds[r]) - max(a.end for a in rounds[r - 1])
        for r in sorted(rounds)
        if r > 1
    ]


def _sixteen(rest: int = 10):
    """Sixteen fencers in three pools, a bracket of sixteen with a third-place
    bout, on four pistes with nothing else on them."""
    prob = problem(
        discipline(1, 16, format=fmt(4, 8, third=True)),
        piste_count=4,
        params=Params(min_rest=rest),
    )
    return prob, [Choice(1, 3)]


def test_half_the_rest_between_rounds_and_all_of_it_before_the_finals():
    prob, choices = _sixteen()

    outcome = schedule(prob, choices)

    assert outcome.overrun is None
    # round of 16 → quarter-finals → semifinals: 5 each; → finals: 10
    assert _gaps(outcome) == [5, 5, 10]


def test_the_third_place_bout_waits_the_full_rest_too():
    prob, choices = _sixteen()

    outcome = schedule(prob, choices)

    rounds = _rounds(outcome)
    semis_end = max(a.end for a in rounds[max(rounds) - 1])
    third = next(a for a in outcome.activities if a.id.endswith(":third"))
    assert third.start - semis_end >= 10


def test_half_an_odd_rest_rounds_up():
    prob, choices = _sixteen(rest=15)

    outcome = schedule(prob, choices)

    assert _gaps(outcome) == [8, 8, 15]


def test_a_bracket_of_two_rests_once_after_the_pools():
    prob = problem(discipline(1, 10, format=fmt(5, 5, advance=2)), piste_count=2)

    outcome = schedule(prob, [Choice(1, 2)])

    pools_end = max(a.end for a in outcome.activities if a.round == 0)
    (final,) = [a for a in outcome.activities if a.round == 1]
    assert final.final
    assert final.start - pools_end == 10


def test_lifting_the_rest_lifts_the_gaps():
    prob, choices = _sixteen()

    outcome = schedule(prob, choices, lifted=frozenset({"rest"}))

    assert _gaps(outcome) == [0, 0, 0]


def test_a_bracket_of_64_on_four_pistes():
    sabre = discipline(1, 64, format=fmt(8, 8, third=True, elim_bout=7))
    skeleton = (
        segment(1, lane(PISTES, items(1, only=("pools",)))),
        segment(2, fixed="1:00"),
        segment(3, lane(PISTES, items(1, only=("elim", "finals")))),
    )
    prob = problem(sabre, days=(day(0, "08:00", "23:59", *skeleton),), params=Params(min_rest=10))

    outcome = schedule(prob, [Choice(1, 8)])

    assert outcome.overrun is None
    elimination = next(s for s in outcome.segments if s.segment == 3)
    # 17 waves of 7 minutes, four gaps of 5 between rounds, 10 before the finals
    assert elimination.content_end - elimination.start == 17 * 7 + 4 * 5 + 10 == 149

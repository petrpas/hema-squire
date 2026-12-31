"""The elimination's shape (spec floor-bracket). No database."""

import pytest
from hypothesis import given
from hypothesis import strategies as st

from app.floor.engine.bracket import (
    Feed,
    Match,
    first_round,
    matches,
    pages,
    planned_place,
    rounds,
    seed_order,
    seed_teams,
    team_figure,
)
from app.floor.engine.structure import bracket

# the order in which `hema-agent`'s elimination templates place the seeds, which
# the first tournaments were fenced by
ADOPTED = {
    8: [1, 8, 4, 5, 2, 7, 3, 6],
    16: [1, 16, 8, 9, 4, 13, 5, 12, 2, 15, 7, 10, 3, 14, 6, 11],
    # fmt: off
    32: [
        1,
        32,
        16,
        17,
        8,
        25,
        9,
        24,
        4,
        29,
        13,
        20,
        5,
        28,
        12,
        21,
        2,
        31,
        15,
        18,
        7,
        26,
        10,
        23,
        3,
        30,
        14,
        19,
        6,
        27,
        11,
        22,
    ],
    64: [
        1,
        64,
        32,
        33,
        16,
        49,
        17,
        48,
        8,
        57,
        25,
        40,
        9,
        56,
        24,
        41,
        4,
        61,
        29,
        36,
        13,
        52,
        20,
        45,
        5,
        60,
        28,
        37,
        12,
        53,
        21,
        44,
        2,
        63,
        31,
        34,
        15,
        50,
        18,
        47,
        7,
        58,
        26,
        39,
        10,
        55,
        23,
        42,
        3,
        62,
        30,
        35,
        14,
        51,
        19,
        46,
        6,
        59,
        27,
        38,
        11,
        54,
        22,
        43,
    ],
    # fmt: on
}


@pytest.mark.parametrize("size", ADOPTED)
def test_the_order_is_the_adopted_one(size):
    assert seed_order(size) == ADOPTED[size]


def test_twenty_advance_into_thirty_two():
    slots = first_round(32, 20)
    order = seed_order(32)

    byes = {order[s.position ^ 1] for s in slots if s.seed is None}
    assert byes == set(range(1, 13))
    assert order.index(1) < 16 <= order.index(2)


@given(power=st.integers(1, 6), data=st.data())
def test_seeds_one_and_two_split_and_the_byes_go_to_the_top(power, data):
    size = 2**power
    advancing = data.draw(st.integers(size // 2 + 1, size)) if size > 2 else 2
    order = seed_order(size)
    slots = first_round(size, advancing)

    assert (order.index(1) < size // 2) != (order.index(2) < size // 2)
    byes = sorted(order[s.position ^ 1] for s in slots if s.seed is None)
    assert byes == list(range(1, size - advancing + 1))


def sides(found: list[Match]) -> list[int | Feed]:
    return [side for match in found for side in (match.a, match.b)]


@given(advancing=st.integers(2, 128), third=st.booleans())
def test_the_matches_are_every_bout_there_is(advancing, third):
    size = bracket(advancing).size
    found = matches(size, advancing, third_place=third)
    played = [m for m in found if not m.third]

    # everybody but the winner loses once
    assert len(played) == advancing - 1
    assert len(found) - len(played) == (1 if third and advancing >= 4 else 0)
    # nobody meets a bye: every seed stands on one side from the start
    seeds = [side for side in sides(played) if not isinstance(side, Feed)]
    assert sorted(seeds) == list(range(1, advancing + 1))
    # every bout but the final sends its winner to exactly one side
    fed = [(s.round, s.position) for s in sides(played) if isinstance(s, Feed)]
    assert sorted(fed) == sorted((m.round, m.position) for m in played)[:-1]
    # numbered as the bouts fenced in the round
    for round_ in range(rounds(size)):
        numbers = [m.number for m in played if m.round == round_]
        assert numbers == list(range(1, len(numbers) + 1))


def test_the_third_place_waits_for_the_semifinals_losers():
    third = matches(16, 16, third_place=True)[-1]

    assert third == Match(3, 1, 2, True, Feed(2, 0, loser=True), Feed(2, 1, loser=True))
    # three who advance fence one semifinal, so its loser is third
    assert not any(m.third for m in matches(4, 3, third_place=True))


@pytest.mark.parametrize("size", [2, 4, 8, 16, 32, 64, 128])
@given(data=st.data(), third=st.booleans())
def test_every_match_is_on_one_page(size, data, third):
    advancing = data.draw(st.integers(size // 2 + 1, size))
    found = matches(size, advancing, third_place=third)

    printed = pages(size, found)

    placed = [(m.round, m.position) for page in printed for m in page.matches]
    assert sorted(placed) == [(m.round, m.position) for m in found]
    assert [m.third for m in printed[-1].matches].count(True) == sum(m.third for m in found)
    assert len(printed) == (1 if size <= 16 else size // 16 + 1)
    for page in printed:
        # its bouts are fed on it, but for the first round and the third place
        held = {(m.round, m.position) for m in page.matches}
        for m in page.matches:
            fed = [s for s in (m.a, m.b) if isinstance(s, Feed) and s.round >= page.first]
            assert all((s.round, s.position) in held for s in fed)
        # and one bout leaves it
        assert sum(m.round == max(r for r, _ in held) and not m.third for m in page.matches) == 1


def test_teams_are_seeded_by_their_best_members():
    draci = team_figure("Draci", [2, 4, 9, 20, 31], 3)
    vlci = team_figure("Vlci", [3, 5, 6], 3)
    assert draci is not None and vlci is not None

    assert draci.figure == 5.0
    assert round(vlci.figure, 2) == 4.67
    assert [t.key for t in seed_teams([draci, vlci])] == ["Vlci", "Draci"]
    assert draci.places == (2, 4, 9)
    # a team that stopped goes last, whatever its figure
    assert [t.key for t in seed_teams([draci, vlci], {"Vlci"})] == ["Draci", "Vlci"]


def test_a_team_short_of_k_placed_members_has_no_figure():
    assert team_figure("Short", [1, 2], 3) is None


def plan_for(advancing: int, third: bool = False) -> list[int]:
    """The planner's bouts per round, the third-place bout beside the final."""
    planned = list(bracket(advancing).rounds)
    if third and len(planned) > 1:
        planned[-1] += 1
    return planned


def places(advancing: int, planned: list[int], third: bool = False) -> dict:
    """Every fenced bout of a bracket for `advancing`, by (round, position),
    with its planned place."""
    size = bracket(advancing).size
    byes = {s.position // 2 for s in first_round(size, advancing) if s.seed is None}
    bouts = [
        (r, p)
        for r in range(rounds(size))
        for p in range(size // 2 ** (r + 1))
        if r > 0 or p not in byes
    ]
    if third and size >= 4:
        bouts.append((rounds(size) - 1, 1))
    return {(r, p): planned_place(size, advancing, planned, r, p) for r, p in bouts}


@given(
    expected=st.integers(2, 128),
    advancing=st.integers(2, 128),
    planned_third=st.booleans(),
    third=st.booleans(),
)
def test_no_two_bouts_share_a_planned_place(expected, advancing, planned_third, third):
    planned = plan_for(expected, planned_third)
    found = [p for p in places(advancing, planned, third).values() if p is not None]

    assert len(found) == len(set(found))
    assert all(1 <= number <= planned[round_ - 1] for round_, number in found)


@given(advancing=st.integers(2, 128), third=st.booleans())
def test_a_bracket_that_went_to_plan_fills_it(advancing, third):
    planned = plan_for(advancing, third)

    assert set(places(advancing, planned, third).values()) == {
        (r, n) for r, count in enumerate(planned, start=1) for n in range(1, count + 1)
    }


def test_the_first_rounds_byes_are_not_numbered():
    found = places(20, plan_for(20))

    first = [found[key] for key in sorted(found) if key[0] == 0]
    assert first == [(1, 1), (1, 2), (1, 3), (1, 4)]
    assert planned_place(32, 20, plan_for(20), 0, 0) is None
    # every later round holds all its bouts, so its number is the position
    assert found[(1, 5)] == (2, 6)


def test_fewer_byes_than_planned_leave_the_last_bouts_without_a_place():
    found = places(20, plan_for(18))

    assert [found[key] for key in sorted(found) if key[0] == 0] == [(1, 1), (1, 2), None, None]


def test_a_round_fewer_than_planned_matches_from_the_final():
    # 33 planned: one bout before the round of 32, which is nobody's
    found = places(32, plan_for(33))

    assert found[(0, 0)] == (2, 1) and found[(0, 15)] == (2, 16)
    assert found[(4, 0)] == (6, 1)
    assert (1, 1) not in found.values()


def test_a_round_more_than_planned_has_no_place():
    found = places(20, plan_for(16))

    assert {place for (r, _), place in found.items() if r == 0} == {None}
    assert found[(1, 0)] == (1, 1) and found[(1, 7)] == (1, 8)


def test_the_third_place_stands_beside_the_final():
    assert places(16, plan_for(16, third=True), third=True)[(3, 1)] == (4, 2)
    assert places(8, plan_for(16, third=True), third=True)[(2, 1)] == (4, 2)
    # planned without one
    assert places(16, plan_for(16), third=True)[(3, 1)] is None

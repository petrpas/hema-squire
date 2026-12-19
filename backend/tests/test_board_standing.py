"""Board's replay: persons by name, ordering rules, shared places (spec
board-standing, design add-board D4, D5)."""

from hypothesis import given
from hypothesis import strategies as st

from app.board.standing import (
    ORDER,
    PERSON_FIELD,
    RuleView,
    order_target,
    person_key,
    replay,
)


def row(name, place=None, club=None, nationality=None):
    return {"name": name, "place": place, "club": club, "nationality": nationality}


def order(rule_id, slug, key, **payload):
    return RuleView(id=rule_id, kind=ORDER, target=order_target(slug, key), payload=payload)


def person(rule_id, key, field, value, **extra):
    return RuleView(
        id=rule_id, kind=PERSON_FIELD, target=key, payload={"field": field, "value": value, **extra}
    )


def names(entries):
    return [(e.place, e.name) for e in entries]


def test_the_key_ignores_word_order_case_and_diacritics():
    assert person_key("Novák Jan") == person_key("jan  NOVAK")
    assert person_key("Jan Petr Novák") != person_key("Jan Novák")


def test_a_team_is_never_a_person_of_the_same_name():
    assert person_key("Bohemia", team=True) != person_key("Bohemia")


def test_equal_places_share_and_numbering_skips():
    board = replay(
        {"LS": [row("A", 1), row("B", 2), row("C", 3), row("D", 3), row("E", 5)]}, {}, []
    )
    assert names(board.standings["LS"].placed) == [
        (1, "A"),
        (2, "B"),
        (3, "C"),
        (3, "D"),
        (5, "E"),
    ]


def test_a_dense_ranking_is_read_as_order_plus_sharing():
    board = replay({"LS": [row("A", 1), row("B", 2), row("C", 2), row("D", 3)]}, {}, [])
    assert names(board.standings["LS"].placed) == [(1, "A"), (2, "B"), (2, "C"), (4, "D")]


def test_a_roster_starts_unplaced_in_alphabetical_order():
    board = replay({"LS": [row("Zdeněk Zíka"), row("Adam Adámek"), row("Čeněk Čech")]}, {}, [])
    standing = board.standings["LS"]
    assert standing.placed == []
    assert [e.name for e in standing.unplaced] == ["Adam Adámek", "Čeněk Čech", "Zdeněk Zíka"]


def test_picking_right_to_left_places_in_the_order_picked():
    source = {"LS": [row("Kříž Karel"), row("Adámek Adam"), row("Novák Jan")]}
    picks = [
        order(1, "LS", person_key("Kříž Karel"), op="place", position=1),
        order(2, "LS", person_key("Adámek Adam"), op="place", position=2),
        order(3, "LS", person_key("Novák Jan"), op="place", position=3),
    ]
    standing = replay(source, {}, picks).standings["LS"]
    assert names(standing.placed) == [(1, "Kříž Karel"), (2, "Adámek Adam"), (3, "Novák Jan")]
    assert standing.unplaced == []


def test_unplacing_the_head_of_a_shared_place_hands_the_place_on():
    source = {"LS": [row("A", 1), row("B", 2), row("C", 2), row("D", 4)]}
    rules = [order(1, "LS", person_key("B"), op="unplace")]
    standing = replay(source, {}, rules).standings["LS"]
    assert names(standing.placed) == [(1, "A"), (2, "C"), (3, "D")]
    assert [e.name for e in standing.unplaced] == ["B"]


def test_sharing_and_unsharing():
    source = {"LS": [row("A", 1), row("B", 2), row("C", 3)]}
    shared = replay(source, {}, [order(1, "LS", person_key("C"), op="share", on=True)])
    assert names(shared.standings["LS"].placed) == [(1, "A"), (2, "B"), (2, "C")]
    unshared = replay(
        source,
        {},
        [
            order(1, "LS", person_key("C"), op="share", on=True),
            order(2, "LS", person_key("C"), op="share", on=False),
        ],
    )
    assert names(unshared.standings["LS"].placed) == [(1, "A"), (2, "B"), (3, "C")]


def test_a_hand_added_fencer_leaves_with_its_rule():
    source = {"LS": [row("A", 1)]}
    added = [
        order(1, "LS", person_key("Eva Malá"), op="add", name="Eva Malá"),
        order(2, "LS", person_key("Eva Malá"), op="place", position=2),
    ]
    with_her = replay(source, {}, added).standings["LS"]
    assert names(with_her.placed) == [(1, "A"), (2, "Eva Malá")]
    assert with_her.placed[1].added_by == 1
    without = replay(source, {}, added[1:]).standings["LS"]
    assert names(without.placed) == [(1, "A")]


def test_a_correction_applies_in_every_discipline():
    source = {"LS": [row("Franta Vomáčka", 1, nationality="CZ")], "SB": [row("Franta Vomáčka")]}
    board = replay(source, {}, [person(1, person_key("Franta Vomáčka"), "nationality", "SK")])
    assert board.standings["LS"].placed[0].nationality == "SK"
    assert board.standings["SB"].unplaced[0].nationality == "SK"
    (franta,) = board.persons
    assert franta.disciplines == ["LS", "SB"]
    assert franta.values["nationality"] == ["SK"]


def test_a_correction_finding_nobody_is_orphaned_not_lost():
    rule = person(1, person_key("Franta Vomáčka"), "nationality", "SK")
    board = replay({"LS": [row("Someone Else", 1)]}, {}, [rule])
    assert board.orphaned == [rule]
    back = replay({"LS": [row("Vomáčka Franta", 1, nationality="CZ")]}, {}, [rule])
    assert back.orphaned == []
    assert back.standings["LS"].placed[0].nationality == "SK"


def test_an_hr_id_brings_the_hr_name_and_keeps_the_person():
    key = person_key("Jan Novak")
    rules = [
        person(1, key, "hr_id", 10234, hr_name="Jan Novák"),
        person(2, key, "club", "Prague HEMA"),
    ]
    entry = replay({"LS": [row("Jan Novak", 1)]}, {}, rules).standings["LS"].placed[0]
    assert (entry.name, entry.source_name, entry.hr_id, entry.club) == (
        "Jan Novák",
        "Jan Novak",
        10234,
        "Prague HEMA",
    )


def test_sources_that_disagree_are_both_stated():
    source = {"LS": [row("Jan Novák", 1, club="A")], "SB": [row("Jan Novák", 1, club="B")]}
    (jan,) = replay(source, {}, []).persons
    assert jan.values["club"] == ["A", "B"]


def test_an_ordering_rule_of_another_discipline_changes_nothing_here():
    source = {"LS": [row("A", 1), row("B", 2)], "SB": [row("A", 1), row("B", 2)]}
    board = replay(source, {}, [order(1, "SB", person_key("B"), op="place", position=1)])
    assert names(board.standings["LS"].placed) == [(1, "A"), (2, "B")]
    assert names(board.standings["SB"].placed) == [(1, "B"), (2, "A")]


NAMES = [f"Fencer {letter}" for letter in "ABCDEFGH"]

_rule = st.one_of(
    st.builds(
        lambda who, position: ("place", who, {"position": position}),
        st.sampled_from(NAMES),
        st.integers(min_value=1, max_value=12),
    ),
    st.builds(lambda who, on: ("share", who, {"on": on}), st.sampled_from(NAMES), st.booleans()),
    st.builds(lambda who: ("unplace", who, {}), st.sampled_from(NAMES)),
)


@given(
    places=st.lists(st.one_of(st.none(), st.integers(1, 8)), min_size=8, max_size=8),
    rules=st.lists(_rule, max_size=30),
)
def test_every_row_stands_exactly_once_whatever_the_rules(places, rules):
    source = {"LS": [row(name, place) for name, place in zip(NAMES, places, strict=True)]}
    views = [
        order(index, "LS", person_key(who), op=op, **payload)
        for index, (op, who, payload) in enumerate(rules, start=1)
    ]
    standing = replay(source, {}, views).standings["LS"]
    seen = [e.name for e in (*standing.placed, *standing.unplaced)]
    assert sorted(seen) == sorted(NAMES)
    numbers = [e.place for e in standing.placed]
    assert numbers == sorted(n for n in numbers if n is not None)
    if standing.placed:
        assert numbers[0] == 1
        assert not standing.placed[0].shares

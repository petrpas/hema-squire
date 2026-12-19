"""Recognising an uploaded standing's columns (spec board-sources, design add-board D7)."""

import pytest
from fastapi import HTTPException

from app.board.columns import guess, rows_for


def table(header, *lines):
    return [dict(zip(header, line, strict=True)) for line in lines]


def roles(columns):
    return {c.header: c.role for c in columns}


def test_a_column_of_countries_is_nationality_whatever_its_heading():
    rows = table(
        ["Pořadí", "Jméno", "Klub", "Země"],
        ["1", "Jan Novák", "CZ", "Ostravští šermíři"],
        ["2", "Petr Svoboda", "SK", "HEMA Bratislava"],
        ["3", "Anna Malá", "AT", "Ostravští šermíři"],
        ["4", "Eva Velká", "CZ", "Schola Gladiatoria"],
    )
    assert roles(guess(rows)) == {
        "Pořadí": "place",
        "Jméno": "name",
        "Klub": "nationality",
        "Země": "club",
    }


def test_first_and_last_name_apart():
    rows = table(
        ["Příjmení", "Křestní", "Klub"],
        ["Novák", "Jan", "HEMA Brno"],
        ["Svoboda", "Jan", "HEMA Brno"],
        ["Malá", "Anna", "Schola Gladiatoria"],
    )
    found = roles(guess(rows))
    assert found["Příjmení"] == "last_name"
    assert found["Křestní"] == "first_name"
    loaded = rows_for(rows, found, surname_first=False, team=False)
    assert [r["name"] for r in loaded] == ["Jan Novák", "Jan Svoboda", "Anna Malá"]


def test_an_hr_id_beside_a_place_is_not_a_place():
    rows = table(
        ["#", "Fencer", "HR"],
        ["1", "Jan Novák", "10234"],
        ["2", "Petr Svoboda", "88"],
        ["3", "Anna Malá", "5567"],
    )
    assert roles(guess(rows)) == {"#": "place", "Fencer": "name", "HR": "hr_id"}


def test_without_a_place_column_the_rows_are_the_order():
    rows = table(["Name", "Club"], ["Jan Novák", "A club"], ["Petr Svoboda", "A club"])
    loaded = rows_for(rows, roles(guess(rows)), surname_first=False, team=False)
    assert [(r["place"], r["name"]) for r in loaded] == [(1, "Jan Novák"), (2, "Petr Svoboda")]


def test_surname_first_is_turned_round():
    rows = table(["Name"], ["Novák Jan"], ["Svoboda Petr"])
    loaded = rows_for(rows, {"Name": "name"}, surname_first=True, team=False)
    assert [r["name"] for r in loaded] == ["Jan Novák", "Petr Svoboda"]


def test_shared_places_are_kept():
    rows = table(["P", "Name"], ["1", "A B"], ["2", "C D"], ["3", "E F"], ["3", "G H"])
    loaded = rows_for(rows, {"P": "place", "Name": "name"}, surname_first=False, team=False)
    assert [r["place"] for r in loaded] == [1, 2, 3, 3]


def test_a_table_without_a_name_is_refused():
    rows = table(["P", "Club"], ["1", "A"])
    with pytest.raises(HTTPException) as refused:
        rows_for(rows, {"P": "place", "Club": "club"}, surname_first=False, team=False)
    assert refused.value.detail == "no_name_column"


def test_two_rows_of_one_person_are_refused_naming_both():
    rows = table(["Name"], ["A B"], ["Jan Novák"], ["C D"], ["Novák Jan"])
    with pytest.raises(HTTPException) as refused:
        rows_for(rows, {"Name": "name"}, surname_first=False, team=False)
    assert refused.value.detail == {
        "code": "same_person_twice",
        "rows": [3, 5],
        "name": "Novák Jan",
    }

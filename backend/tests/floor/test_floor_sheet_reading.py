"""What is made of the model's answer to a photographed sheet (spec
floor-sheet-photo, A photo of the sheet is read into the pool's bouts; design
read-sheet-photo D6). The model is a stand-in."""

import pytest
from pydantic_ai.models.test import TestModel

from app.floor.sheetreading import Doubt, Printed, PrintedBout, Unreadable, ask, judge

FENCERS = ("Jan Novák", "Jana Nováková", "Þórr Bjørnsson")
SHEET = Printed(
    fencers=FENCERS,
    bouts=(PrintedBout(1, 1, 2), PrintedBout(2, 3, 1), PrintedBout(3, 2, 3)),
    points=5,
)


def row(number: int, a: int | None, b: int | None, **changed: object) -> dict[str, object]:
    bout = SHEET.bouts[number - 1]
    return {
        "number": number,
        "left": FENCERS[bout.a - 1],
        "right": FENCERS[bout.b - 1],
        "score_left": a,
        "score_right": b,
        "unsure": False,
        "note": None,
        **changed,
    }


def cells(*filled: tuple[int, int, int]) -> list[dict[str, int]]:
    return [{"row": r, "column": c, "touches": t} for r, c, t in filled]


def read(bouts: list[dict[str, object]], table: list[dict[str, int]] | None = None):
    model = TestModel(custom_output_args={"bouts": bouts, "table": table or []})
    return judge(ask(model, b"a photo").output, SHEET)


def doubts(bouts, table=None) -> list[list[Doubt]]:
    return [list(bout.doubts) for bout in read(bouts, table)]


def test_a_clear_sheet_is_read_without_a_doubt():
    found = read(
        [row(1, 5, 3), row(2, 0, 5, note="  zranění "), row(3, 4, 4)],
        cells((1, 2, 5), (2, 1, 3), (3, 1, 0), (1, 3, 5), (2, 3, 4), (3, 2, 4)),
    )

    assert [(b.number, b.score_a, b.score_b, b.note) for b in found] == [
        (1, 5, 3, None),
        (2, 0, 5, "zranění"),
        (3, 4, 4, None),
    ]
    assert all(not b.doubts for b in found)


def test_a_score_not_read_stays_empty_and_an_unsure_one_is_marked():
    found = read([row(1, 5, None), row(2, 1, 5, unsure=True), row(3, 500, -1)])

    assert [(b.score_a, b.score_b) for b in found] == [(5, None), (1, 5), (None, None)]
    assert [b.doubts for b in found] == [
        (Doubt("missing"),),
        (Doubt("unsure"),),
        (Doubt("missing"),),
    ]


def test_a_row_naming_other_fencers_is_marked():
    assert doubts(
        [
            # the two names a letter or two apart are not taken for each other
            row(1, 5, 3, left="Jana Nováková", right="Jan Novák"),
            # diacritics lost and a slip in the reading are no other person
            row(2, 5, 3, left="Porr Bjornson", right="JAN NOVAK"),
            row(3, 5, 3, right="Karel Dvořák"),
        ]
    ) == [[Doubt("names")], [], [Doubt("names")]]


def test_a_score_table_that_says_otherwise_marks_the_bout_with_what_it_says():
    assert doubts(
        [row(1, 5, 3), row(2, 5, 1), row(3, 5, 0)],
        # bout 1 is 5:2 there, of bout 2 only the right side is filled in and
        # agrees, of bout 3 only the right side and it does not
        cells((1, 2, 5), (2, 1, 2), (1, 3, 1), (3, 2, 4)),
    ) == [[Doubt("table", 5, 2)], [], [Doubt("table", None, 4)]]


def test_a_score_over_the_target_is_marked():
    assert doubts([row(1, 5, 3), row(2, 6, 3), row(3, 1, 15)]) == [
        [],
        [Doubt("target")],
        [Doubt("target")],
    ]


@pytest.mark.parametrize(
    "bouts",
    [[], [row(1, 5, 3), row(3, 5, 3)], [row(1, 5, 3), row(2, 5, 3), row(3, 5, 3), row(3, 3, 5)]],
)
def test_a_reading_that_does_not_cover_the_bouts_fails(bouts):
    with pytest.raises(Unreadable):
        read(bouts)

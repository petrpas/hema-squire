"""The pool sheet's template (spec floor-pools, Pool sheets list the bouts in
order; design print-pool-sheets D1, D3, D4, D8, D9), and the bracket's pages
(spec floor-bracket, Brackets print and report progress). No database."""

import re
from typing import get_args

import pytest

from app.floor.adapters.office import PrintFace
from app.floor.engine.pool_order import order
from app.floor.sheets import PoolSheet, SheetBout, bracket_sheet, initials, pool_sheets

# every limit on a print's pages holds in both (spec floor-console, Floor prints
# are set in the tournament's print face)
FACES = get_args(PrintFace)


def pdf_pages(content: bytes) -> int:
    return len(re.findall(rb"/MediaBox", content))


def full_sheet(size: int) -> PoolSheet:
    """A sheet with everything stated and nothing short."""
    names = [
        f"Maximiliána Bartolomějská-Schwarzenbergová z Hradce Králové {n}"
        for n in range(1, size + 1)
    ]
    return PoolSheet(
        tournament="Mezinárodní memoriál mistra Jana z Trocnova v historickém šermu " * 2,
        discipline="Dlouhý meč smíšený, pokročilí a mistři, kvalifikace " * 2,
        number=12,
        piste="Velká hala, planš u hlavního vchodu",
        start="10:30",
        points=7,
        fencers=names,
        bouts=[
            SheetBout(n, names[left - 1], names[right - 1])
            for n, (left, right) in enumerate(order(size), start=1)
        ],
    )


@pytest.mark.parametrize("face", FACES)
@pytest.mark.parametrize(
    ("size", "pages"), [(3, 1), (4, 1), (5, 1), (6, 1), (7, 1), (8, 1), (9, 2), (10, 2)]
)
def test_a_full_sheet_keeps_to_its_pages(size, pages, face):
    assert pdf_pages(pool_sheets([full_sheet(size)], roster=False, face=face)) == pages


def test_a_name_is_text_and_never_syntax():
    names = ["#set page(width: 1cm)", "*A* _b_ $x$ @c <d>", "\\ ] ["]
    sheet = PoolSheet(
        "#pagebreak()", "[LS]", 1, None, None, None, names, [SheetBout(1, names[0], names[1])]
    )

    assert pdf_pages(pool_sheets([sheet], roster=True, face="Crimson Pro")) == 2


@pytest.mark.parametrize("face", FACES)
@pytest.mark.parametrize("pools", [1, 2, 4, 5, 12, 16])
def test_the_pools_for_the_wall_take_one_page_before_the_sheets(pools, face):
    pdf = pool_sheets([full_sheet(6)] * pools, roster=True, face=face)

    assert pdf_pages(pdf) == 1 + pools


@pytest.mark.parametrize("face", FACES)
def test_a_draw_too_large_for_one_page_goes_on_to_the_next(face):
    assert pdf_pages(pool_sheets([full_sheet(7)] * 30, roster=True, face=face)) == 2 + 30


# a team's heading with its point targets, as the endpoint states it
TEAM_HEADING = (
    "Dlouhý meč družstva, pokročilí a mistři"
    " · eliminace 5 bodů na střet, celkem do 45 bodů"
    " · finále 7 bodů na střet, celkem do 63 bodů"
)


@pytest.mark.parametrize("face", FACES)
@pytest.mark.parametrize("tournament", ["Cup", "Mezinárodní memoriál mistra Jana z Trocnova " * 3])
@pytest.mark.parametrize(("size", "pages"), [(8, 1), (16, 1), (32, 1), (64, 2)])
def test_a_long_heading_keeps_the_bracket_to_its_pages(size, pages, tournament, face):
    entrants: list[str | None] = [f"Družstvo {n}" for n in range(1, size + 1)]

    pdf = bracket_sheet(tournament, TEAM_HEADING, size, entrants, [], face=face)

    assert pdf_pages(pdf) == pages


@pytest.mark.parametrize(
    ("names", "expected"),
    [
        (["Adéla Malá", "boris van der Berg", "Cyril"], ["AM", "BB", "C"]),
        # letters only for those who share initials, and only as many as it takes
        (["Jan Novák", "Jiří Němec", "Eva Malá"], ["JNo", "JNě", "EM"]),
        (["Jan Novák", "Jiří Novotný", "Jana Němcová"], ["JNová", "JNovo", "JNě"]),
        # nothing in the surname tells them apart
        (["Jan Novák", "Eva Malá", "Jana Nováková", "Jan Němec"], ["JN1", "EM", "JN2", "JNě"]),
    ],
)
def test_initials_tell_the_fencers_of_a_pool_apart(names, expected):
    assert initials(names) == expected

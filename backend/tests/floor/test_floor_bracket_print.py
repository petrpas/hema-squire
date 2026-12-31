"""The bracket on paper (spec floor-bracket, Brackets print and report progress;
design print-bracket-by-sixteen)."""

import json
from xml.etree import ElementTree

import pytest
import typst
from sqlalchemy import select

from app.floor import sheets
from app.floor.engine import bracket as engine
from app.floor.models import FloorFormat, FloorPoolRanking
from app.models import Discipline
from tests.floor.test_floor_bracket import closed_pools, confirmed, open_bouts, view
from tests.floor.test_floor_bracket_results import won_by
from tests.floor.test_floor_pools import finish
from tests.floor.test_floor_roster import db_session, tournament
from tests.floor.test_floor_setup import BASE, ok
from tests.floor.test_floor_sheets import FACES, pdf_pages
from tests.floor.test_floor_team_draw import draw, ready

LONG = "Maximiliána Bartolomějská-Schwarzenbergová z Hradce Králové"
TOURNAMENT = "Mezinárodní memoriál mistra Jana z Trocnova v historickém šermu " * 2
DISCIPLINE = "Longsword teams, advanced and masters"
POINTS = [
    "elimination 5 points per bout, match total 45",
    "final 7 points per bout, match total 63",
]


def full_bracket(size: int, advancing: int, *, name: str = LONG) -> sheets.Bracket:
    """A bracket with everything stated and recorded: side a wins every bout."""
    seeds = {seed: f"{name} {seed}" for seed in range(1, advancing + 1)}
    bouts: dict[tuple[int, int], sheets.BracketBout] = {}

    def entrant(side: engine.Side) -> str | None:
        if not isinstance(side, engine.Feed):
            return seeds[side]
        fed = bouts[(side.round, side.position)]
        return fed.b if side.loser else fed.a

    for m in engine.matches(size, advancing, third_place=True):
        a, b = entrant(m.a), entrant(m.b)
        bouts[(m.round, m.position)] = sheets.BracketBout(a, b, 125, 119, a)
    return sheets.Bracket(size, advancing, engine.has_third(advancing), seeds, bouts)


# ------------------------------------------------------------ the pages

SIZES = [(2, 1), (4, 1), (8, 1), (16, 1), (32, 3), (64, 5), (128, 9)]


@pytest.mark.parametrize("face", FACES)
@pytest.mark.parametrize(("size", "pages"), SIZES)
def test_a_full_bracket_keeps_to_its_pages(size, pages, face):
    pdf = sheets.bracket_sheet(TOURNAMENT, DISCIPLINE, POINTS, full_bracket(size, size), face=face)

    assert pdf_pages(pdf) == pages


def test_a_name_is_text_and_never_syntax():
    bracket = full_bracket(4, 4, name="#pagebreak() *A* _b_ $x$ @c <d> ] [ \\")

    pdf = sheets.bracket_sheet("#pagebreak()", "[LS]", ["$"], bracket, face="Crimson Pro")

    assert pdf_pages(pdf) == 1


SVG = "{http://www.w3.org/2000/svg}"


def glyphs(svg: bytes) -> list[tuple[float, float]]:
    """Where each glyph of the page starts, in points from its top left corner."""
    found: list[tuple[float, float]] = []

    def walk(node: ElementTree.Element, x: float, y: float, sx: float, sy: float) -> None:
        # each group is moved and scaled within the one around it, never turned
        kind, _, rest = node.get("transform", "").partition("(")
        values = [float(n) for n in rest.rstrip(")").split()]
        if kind == "translate":
            # a move straight to the right is written as one number
            down = values[1] if len(values) > 1 else 0.0
            x, y = x + sx * values[0], y + sy * down
        elif kind == "scale":
            sx, sy = sx * values[0], sy * values[-1]
        elif kind == "matrix":
            x, y = x + sx * values[4], y + sy * values[5]
            sx, sy = sx * values[0], sy * values[3]
        for child in node:
            if child.tag == f"{SVG}use":
                found.append((x + sx * float(child.get("x", 0)), y))
            elif child.tag == f"{SVG}g":
                walk(child, x, y, sx, sy)

    # Typst's own output, a moment old
    walk(ElementTree.fromstring(svg), 0, 0, 1, 1)  # noqa: S314
    return found


@pytest.mark.parametrize("face", FACES)
@pytest.mark.parametrize(("size", "advancing"), [(2, 2), (4, 4), (16, 11), (32, 32)])
def test_nothing_written_leaves_the_page(size, advancing, face):
    inputs = sheets.bracket_inputs(TOURNAMENT, DISCIPLINE, POINTS, full_bracket(size, advancing))
    drawn: bytes | list[bytes] = typst.compile(
        str(sheets._TEMPLATES / "bracket.typ"),
        format="svg",
        font_paths=[str(sheets._FONTS)],
        ignore_system_fonts=True,
        sys_inputs={**inputs, "face": face},
    )
    margin = 12.5 / 25.4 * 72
    width, height = 210 / 25.4 * 72, 297 / 25.4 * 72

    for page in [drawn] if isinstance(drawn, bytes) else drawn:
        placed = glyphs(page)
        assert len(placed) > 100
        assert min(x for x, _ in placed) >= margin - 1
        assert max(x for x, _ in placed) <= width - margin
        assert min(y for _, y in placed) >= margin
        assert max(y for _, y in placed) <= height - margin


# ------------------------------------------------------------ what a page states


def pages_of(size: int, advancing: int, *, played: bool = False) -> list[dict]:
    bracket = full_bracket(size, advancing, name="Fencer")
    if not played:
        empty = {at: sheets.BracketBout(None, None, None, None, None) for at in bracket.bouts}
        bracket = sheets.Bracket(size, advancing, bracket.third_place, bracket.seeds, empty)
    return json.loads(sheets.bracket_inputs("Cup", "LS", [], bracket)["bracket"])["pages"]


def waits(bout: dict) -> list[str | None]:
    return [side["says"] for side in bout["sides"]]


def test_a_part_cut_out_says_what_it_is():
    second = pages_of(64, 64)[1]

    assert (second["title"], second["goes"]) == ("Elimination 2/4", "to Semifinal 1")
    assert [c["name"] for c in second["columns"]] == [
        "Round of 64",
        "Round of 32",
        "Round of 16",
        "Quarterfinals",
    ]


def test_the_last_page_names_the_parts_it_waits_for():
    last = pages_of(64, 64)[-1]
    of_32 = pages_of(32, 32)[-1]

    assert [waits(b) for b in last["columns"][0]["bouts"]] == [
        ["Winner of 1/4", "Winner of 2/4"],
        ["Winner of 3/4", "Winner of 4/4"],
    ]
    # the lines lead to the final, and everybody knows who fences for the third place
    assert waits(last["columns"][1]["bouts"][0]) == [None, None]
    assert waits(last["third"]) == [None, None]
    # of 32 the semifinals are the parts' own last bouts
    assert waits(of_32["columns"][0]["bouts"][0]) == ["Winner of 1/2", "Winner of 2/2"]
    assert waits(of_32["third"]) == [None, None]


def test_a_bye_is_not_drawn_and_its_fencer_starts_in_the_second_round():
    (page,) = pages_of(16, 15, played=True)
    first, second = page["columns"][0]["bouts"], page["columns"][1]["bouts"]

    assert [b is None for b in first] == [True] + [False] * 7
    # with the seed where the fencer first stands, and not again after a win
    assert [(s["seed"], s["name"]) for s in second[0]["sides"]] == [
        (1, "Fencer 1"),
        (None, "Fencer 8"),
    ]


# ------------------------------------------------------------ through the API


@pytest.fixture
def typeset(monkeypatch) -> list[dict]:
    """What the last bracket's template was handed; it is typeset all the same."""
    seen: list[dict] = []
    compiled = typst.compile

    def noting(source, *, sys_inputs, **kwargs):
        seen[:] = [json.loads(sys_inputs["bracket"])]
        return compiled(source, sys_inputs=sys_inputs, **kwargs)

    monkeypatch.setattr(sheets.typst, "compile", noting)
    return seen


def printed(client, headers, discipline: int, typeset: list[dict]) -> dict:
    response = client.get(f"{BASE}/bracket/{discipline}/sheet", headers=headers)
    assert response.status_code == 200, response.text
    (sheet,) = typeset
    assert pdf_pages(response.content) == len(sheet["pages"])
    return sheet


def test_results_so_far_reach_the_page(client, auth_headers, typeset):
    organizer, ls = confirmed(client, auth_headers, third=True)
    body = view(client, organizer, ls)
    names = body["names"]
    scored, unscored = open_bouts(body)[:2]
    assert (scored["round"], unscored["round"]) == (0, 0)
    assert won_by(client, organizer, ls, scored, "b", score_a=9, score_b=15).status_code == 200
    assert won_by(client, organizer, ls, unscored, "a").status_code == 200

    (page,) = printed(client, organizer, ls, typeset)["pages"]

    first, second = page["columns"][0]["bouts"], page["columns"][1]["bouts"]
    assert [s["score"] for s in first[scored["position"]]["sides"]] == [9, 15]
    assert [s["score"] for s in first[unscored["position"]]["sides"]] == [None, None]
    for bout, winner in ((scored, "b"), (unscored, "a")):
        side = second[bout["position"] // 2]["sides"][bout["position"] % 2]
        assert side["name"] == names[bout[winner]]


def test_results_reach_every_part(client, auth_headers, typeset):
    organizer, ls = closed_pools(client, auth_headers, third=True)
    session = db_session()
    tid = tournament(session).id
    for place in range(11, 65):
        session.add(
            FloorPoolRanking(
                tournament_id=tid,
                discipline_id=ls,
                entrant_key=f"ghost:{place}",
                place=place,
                stats={"v": 0, "m": 0, "vm": 0, "ts": 0, "tr": 0, "ind": 0},
            )
        )
    session.commit()
    ok(client.post(f"{BASE}/bracket/{ls}/confirm", headers=organizer))
    body = view(client, organizer, ls)
    assert body["bracket"]["size"] == 64
    # the first two parts, the upper half of every round before the semifinals
    while pending := [
        b for b in open_bouts(body) if b["round"] < 4 and b["position"] < 32 >> (b["round"] + 1)
    ]:
        response = won_by(client, organizer, ls, pending[0], "a", score_a=7, score_b=3)
        assert response.status_code == 200, response.text
        body = response.json()

    pages = printed(client, organizer, ls, typeset)["pages"]

    parts = [f"Elimination {n}/4" for n in range(1, 5)]
    assert [p["title"] for p in pages] == [*parts, "Finals"]
    for page in pages[:2]:
        played = [bout for column in page["columns"] for bout in column["bouts"]]
        assert len(played) == 15
        assert all(b["winner"] and [s["score"] for s in b["sides"]] == [7, 3] for b in played)
    first, second = pages[-1]["columns"][0]["bouts"]
    last_winners = [page["columns"][-1]["bouts"][0]["winner"] for page in pages[:2]]
    assert [s["name"] for s in first["sides"]] == last_winners
    assert waits(second) == ["Winner of 3/4", "Winner of 4/4"]


def test_an_individual_bracket_states_its_point_targets(client, auth_headers, typeset):
    organizer, ls = confirmed(client, auth_headers)
    session = db_session()
    fmt = session.scalars(select(FloorFormat).where(FloorFormat.discipline_id == ls)).one()
    fmt.points_elim, fmt.points_final = 7, None
    session.commit()

    assert printed(client, organizer, ls, typeset)["points"] == ["elimination to 7 points"]


def test_a_team_bracket_states_its_points(client, auth_headers, typeset):
    organizer, tm, _ = ready(client, auth_headers)
    session = db_session()
    discipline = session.get(Discipline, tm)
    assert discipline is not None
    discipline.team_min = 3
    fmt = session.scalars(select(FloorFormat).where(FloorFormat.discipline_id == tm)).one()
    fmt.points_team_bout, fmt.third_place = 5, True
    session.commit()
    ok(draw(client, organizer, tm))
    ok(client.post(f"{BASE}/pools/{tm}/announce", headers=organizer))
    finish(client, organizer, tm)
    ok(client.post(f"{BASE}/pools/{tm}/close", headers=organizer))
    ok(client.post(f"{BASE}/bracket/{tm}/confirm", headers=organizer))

    sheet = printed(client, organizer, tm, typeset)

    assert sheet["points"][0] == "elimination 5 points per bout, match total 45"
    (page,) = sheet["pages"]
    assert [c["name"] for c in page["columns"]] == ["Semifinals", "Final"]
    assert page["third"] is not None

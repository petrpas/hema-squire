"""A discipline's standing typeset to PDF and PNG (spec results-print)."""

import base64
import io
import re
import zlib

import pytest
from PIL import Image

from app.board import printout
from app.board.standing import Entry
from app.config import settings
from app.models import Role
from tests.test_board_api import ROLES, setup, upload

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def table(count: int, club: str = "HEMA Brno") -> str:
    rows = "".join(f"{i},Šermíř {i},{club},CZ\n" for i in range(1, count + 1))
    return "Place,Name,Club,Nat\n" + rows


def loaded(client, auth_headers, count: int = 3, club: str = "HEMA Brno"):
    organizer = auth_headers()
    # unpublished: printing does not wait for publication
    setup(client, organizer, publish_it=False)
    response = upload(client, organizer, "LS", table(count, club), ROLES)
    assert response.status_code == 201, response.text
    return organizer


def print_pdf(client, headers, discipline="LS", english=False):
    return client.post(
        f"/api/tournaments/cup/board/{discipline}/results.pdf",
        json={"english": english},
        headers=headers,
    )


def print_png(client, headers, discipline="LS", english=False):
    return client.post(
        f"/api/tournaments/cup/board/{discipline}/results.png",
        json={"english": english},
        headers=headers,
    )


def pdf_pages(content: bytes) -> int:
    return len(re.findall(rb"/MediaBox", content))


@pytest.fixture
def captured(monkeypatch):
    """What the endpoint hands the typesetter, without typesetting it."""
    seen: dict[str, object] = {}

    def fake(heading, headers, rows, fmt, face, team=False):
        seen.update(heading=heading, headers=headers, rows=rows, fmt=fmt, face=face, team=team)
        return [b"%PDF-fake"]

    monkeypatch.setattr(printout, "render", fake)
    return seen


def test_the_pdf_is_a_named_pdf_of_an_unpublished_discipline(client, auth_headers):
    organizer = loaded(client, auth_headers)

    response = print_pdf(client, organizer)

    assert response.status_code == 200, response.text
    assert response.content.startswith(b"%PDF")
    assert response.headers["content-type"] == "application/pdf"
    assert response.headers["content-disposition"] == 'attachment; filename="cup-LS-results.pdf"'


def test_one_png_keeps_the_plain_name(client, auth_headers):
    organizer = loaded(client, auth_headers, count=50)

    response = print_png(client, organizer)

    assert response.status_code == 200, response.text
    files = response.json()["files"]
    assert [f["filename"] for f in files] == ["cup-LS-results.png"]
    assert base64.b64decode(files[0]["data"]).startswith(PNG_SIGNATURE)


def test_seventy_one_rows_are_two_numbered_images(client, auth_headers):
    organizer = loaded(client, auth_headers, count=71)

    response = print_png(client, organizer)

    files = response.json()["files"]
    assert [f["filename"] for f in files] == ["cup-LS-results-1.png", "cup-LS-results-2.png"]
    heights = [Image.open(io.BytesIO(base64.b64decode(f["data"]))).height for f in files]
    # 36 rows and 35 rows under the same heading: within a row's height
    assert abs(heights[0] - heights[1]) < heights[0] / 30


def test_nothing_placed_is_refused(client, auth_headers):
    organizer = loaded(client, auth_headers)

    # SB has no source, so nothing is placed in it
    assert print_pdf(client, organizer, "SB").status_code == 409
    response = print_png(client, organizer, "SB")
    assert response.status_code == 409
    assert response.json()["detail"] == "nothing_placed"


def test_a_stranger_and_an_unknown_discipline_are_refused(client, auth_headers):
    organizer = loaded(client, auth_headers)
    stranger = auth_headers(email="f@example.com", name="F", role=Role.FENCER)

    assert print_pdf(client, stranger).status_code == 403
    assert print_pdf(client, organizer, "XX").status_code == 404


def test_only_placed_rows_print_numbered_by_place(client, auth_headers, captured):
    organizer = auth_headers()
    setup(client, organizer, publish_it=False)
    text = (
        "Place,Name,Club,Nat\n"
        "1,Jan Novák,HEMA Brno,CZ\n"
        "2,Franta Vomáčka,Ostrava,Czech Republic\n"
        "3,Eva Malá,HEMA Brno,SK\n"
        "3,Petr Svoboda,Krkavci,CZ\n"
        "5,Adam Kříž,Krkavci,CZ\n"
        ",Nikdo Nepřišel,Krkavci,CZ\n"
    )
    assert upload(client, organizer, "LS", text, ROLES).status_code == 201
    franta = next(
        p["key"]
        for p in client.get("/api/tournaments/cup/board", headers=organizer).json()["persons"]
        if "Franta Vomáčka" in p["values"]["name"]
    )
    client.post(
        "/api/tournaments/cup/board/persons",
        json={"key": franta, "field": "club", "value": "Duelanti"},
        headers=organizer,
    )

    assert print_pdf(client, organizer).status_code == 200

    assert captured["rows"] == [
        ["1", "Jan Novák", "CZ", "HEMA Brno"],
        ["2", "Franta Vomáčka", "CZ", "Duelanti"],
        ["3", "Eva Malá", "SK", "HEMA Brno"],
        ["3", "Petr Svoboda", "CZ", "Krkavci"],
        ["5", "Adam Kříž", "CZ", "Krkavci"],
    ]


def test_the_language_follows_the_console_or_the_english_tick(client, auth_headers, captured):
    # the suite's organizer works in Czech
    organizer = loaded(client, auth_headers)

    print_pdf(client, organizer)
    assert captured["heading"] == ("Cup", "Konečné pořadí", "Longsword Open")
    assert captured["headers"] == ["Č.", "Šermíř", "Nár.", "Klub"]

    print_pdf(client, organizer, english=True)
    assert captured["heading"] == ("Cup", "Final Standings", "Longsword Open")
    assert captured["headers"] == ["No.", "Fencer", "Nat.", "Club"]


def team(members) -> Entry:
    return Entry(
        key="wolves",
        source_name="Wolves",
        name="Wolves",
        club="Krkavci",
        nationality="CZ",
        hr_id=None,
        members=members,
        place=2,
    )


def test_a_team_row_is_its_place_its_name_and_its_members_names_only():
    members = [
        {"name": "Petr Paščenko", "club": "Duelanti", "nationality": "CZ"},
        {"name": "Jan Blažek", "club": "Rotyka", "nationality": "SK"},
    ]

    assert printout.team_row(team(members)) == ["2", "Wolves", "Petr Paščenko, Jan Blažek"]


def test_a_team_without_members_is_its_line_alone():
    assert printout.team_row(team(None)) == ["2", "Wolves", ""]
    assert printout.team_row(team([])) == ["2", "Wolves", ""]


@pytest.mark.parametrize(
    ("count", "sizes"),
    [(50, [50]), (51, [26, 25]), (71, [36, 35]), (100, [50, 50]), (101, [34, 34, 33])],
)
def test_a_png_splits_into_the_fewest_equal_images(count, sizes):
    rows = list(range(count))

    parts = printout.split(rows, "png")

    assert [len(part) for part in parts] == sizes
    # nothing lost, nothing reordered
    assert [row for part in parts for row in part] == rows


@pytest.mark.parametrize(("count", "sizes"), [(35, [35]), (37, [35, 2]), (70, [35, 35])])
def test_a_pdf_splits_into_pages_of_thirty_five(count, sizes):
    assert [len(part) for part in printout.split(list(range(count)), "pdf")] == sizes


@pytest.mark.parametrize(
    ("fmt", "count", "sizes"),
    [("pdf", 16, [16]), ("pdf", 17, [16, 1]), ("png", 20, [20]), ("png", 21, [11, 10])],
)
def test_teams_split_sixteen_to_a_page_and_twenty_to_an_image(fmt, count, sizes):
    parts = printout.split(list(range(count)), fmt, team=True)

    assert [len(part) for part in parts] == sizes


def test_a_team_pdf_holds_a_page_per_sixteen_teams():
    teams = [[str(i), f"Tým {i}", "Petr Paščenko, Jan Blažek, Karel Daneš"] for i in range(1, 18)]

    (pdf,) = printout.render(
        ("Cup", "Final Standings", "LST"), [], teams, "pdf", "Crimson Pro", team=True
    )

    assert pdf_pages(pdf) == 2


def test_a_team_name_in_typst_syntax_prints_as_text():
    hostile = [["1", "#set page(width: 1cm)", '#import "x"']]
    plain = [["1", "Wolves", "Jan"]]

    (hostile_png,) = printout.render(
        ("Cup", "Final Standings", "LST"), [], hostile, "png", "Crimson Pro", team=True
    )
    (plain_png,) = printout.render(
        ("Cup", "Final Standings", "LST"), [], plain, "png", "Crimson Pro", team=True
    )

    assert Image.open(io.BytesIO(hostile_png)).width == Image.open(io.BytesIO(plain_png)).width


def rows(count: int, club: str = "HEMA Brno") -> list[list[str]]:
    return [[str(i), f"Šermíř {i}", "CZ", club] for i in range(1, count + 1)]


@pytest.mark.parametrize(("count", "pages"), [(37, 2), (70, 2), (71, 3)])
def test_the_pdf_holds_a_page_per_thirty_five(count, pages):
    files = printout.render(
        ("Cup", "Final Standings", "LS"),
        ["No.", "Fencer", "Nat.", "Club"],
        rows(count),
        "pdf",
        "Crimson Pro",
    )

    assert len(files) == 1
    assert pdf_pages(files[0]) == pages


def test_wrapped_clubs_still_fit_their_page():
    long_club = "Goliath - šermiarsky cech mesta Poprad a ještě delší název, který se zalomí"
    standing = [
        [str(i), f"Šermíř {i}", "CZ", long_club if i % 3 == 0 else "HEMA Brno"]
        for i in range(1, 71)
    ]

    files = printout.render(
        ("Cup", "Final Standings", "LS"),
        ["No.", "Fencer", "Nat.", "Club"],
        standing,
        "pdf",
        "Crimson Pro",
    )

    # 70 rows, a third of them on two lines: still two pages, none spilled
    assert pdf_pages(files[0]) == 2


def test_typst_syntax_prints_as_text():
    hostile = rows(3, club="#set page(width: 1cm)")
    plain = rows(3)

    (hostile_png,) = printout.render(
        ("Cup", "Final Standings", "LS"),
        ["No.", "Fencer", "Nat.", "Club"],
        hostile,
        "png",
        "Crimson Pro",
    )
    (plain_png,) = printout.render(
        ("Cup", "Final Standings", "LS"),
        ["No.", "Fencer", "Nat.", "Club"],
        plain,
        "png",
        "Crimson Pro",
    )

    # the page keeps its 48em width: the club never became a set rule
    assert Image.open(io.BytesIO(hostile_png)).width == Image.open(io.BytesIO(plain_png)).width


def text_sizes(pdf: bytes) -> list[float]:
    """Every text size the PDF sets, read from its content streams."""
    found: set[float] = set()
    for stream in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", pdf, re.S):
        try:
            content = zlib.decompress(stream.group(1))
        except zlib.error:
            continue
        found |= {float(size) for size in re.findall(rb"/\S+ ([\d.]+) Tf", content)}
    return sorted(found)


def test_full_pages_are_filled_in_one_size_and_wrapping_sets_it_smaller():
    headers = ["No.", "Fencer", "Nat.", "Club"]
    long_club = "Goliath - šermiarsky cech mesta Poprad a ještě delší název, který se zalomí"
    plain = rows(37)
    wrapping = [
        [str(i), f"Šermíř {i}", "CZ", long_club if i % 3 == 0 else "HEMA Brno"]
        for i in range(1, 71)
    ]

    plain_sizes = text_sizes(
        printout.render(("Cup", "Final Standings", "LS"), headers, plain, "pdf", "Crimson Pro")[0]
    )
    wrapping_sizes = text_sizes(
        printout.render(("Cup", "Final Standings", "LS"), headers, wrapping, "pdf", "Crimson Pro")[
            0
        ]
    )

    # the rows and the heading: one size each across both pages, the short
    # last page included
    assert len(plain_sizes) == 2
    # grown past the rosters' 12pt to fill a page of 35 single-line rows
    assert plain_sizes[0] > 12
    assert wrapping_sizes[0] < plain_sizes[0]


def test_a_team_discipline_prints_from_the_team_template(client, auth_headers, captured):
    organizer = auth_headers()
    setup(client, organizer, publish_it=False)
    client.post(
        "/api/tournaments/cup/disciplines",
        json={
            "slug": "LST",
            "weapon": "LS",
            "kind": "team",
            "team_min": 3,
            "team_max": 3,
            "capacity": 8,
            "fee": 3000,
        },
        headers=organizer,
    )
    text = "Place,Name,Club,Nat\n1,Duelanti,Duelanti,CZ\n2,Hadráři,Hadráři,CZ\n"
    assert upload(client, organizer, "LST", text, ROLES).status_code == 201

    assert print_pdf(client, organizer, "LST").status_code == 200

    assert captured["team"] is True
    # a table carries no members: each team is its line alone, no club, no nationality
    assert captured["rows"] == [["1", "Duelanti", ""], ["2", "Hadráři", ""]]


def test_a_narrow_team_list_is_a_narrower_image():
    teams = [[str(i), f"Tým {i}", "Petr Paščenko, Jan Blažek, Karel Daneš"] for i in range(1, 17)]
    fencers = rows(16)

    (team_png,) = printout.render(
        ("Cup", "Final Standings", "LST"), [], teams, "png", "Crimson Pro", team=True
    )
    (fencer_png,) = printout.render(
        ("Cup", "Final Standings", "LS"),
        ["No.", "Fencer", "Nat.", "Club"],
        fencers,
        "png",
        "Crimson Pro",
    )

    assert Image.open(io.BytesIO(team_png)).width < Image.open(io.BytesIO(fencer_png)).width


@pytest.mark.parametrize(
    ("listed", "face"),
    [("organizer@example.com", "GFS Neohellenic"), ("someone@example.com", "Crimson Pro")],
)
def test_the_standing_is_set_in_the_owners_face(
    client, auth_headers, captured, monkeypatch, listed, face
):
    """The house face only where the tournament's owner is listed (spec
    results-print, The printout's look)."""
    monkeypatch.setattr(settings, "house_font_owners", listed)
    organizer = loaded(client, auth_headers)

    response = print_pdf(client, organizer)

    assert response.status_code == 200, response.text
    assert captured["face"] == face

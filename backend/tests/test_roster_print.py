"""A discipline roster typeset to PDF and PNG (spec roster-print)."""

import io
import re

import pytest
from PIL import Image

from app import rosterprint
from app.config import settings
from tests.test_export_tables import organizer_with_tournament

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def roster_rows(count, club="Klub"):
    return [[str(i), f"Šermíř {i}", "CZE", club, "10234", "12", "Ano"] for i in range(1, count + 1)]


def print_roster(client, headers, fmt="pdf", **body):
    payload = {"discipline": "LS", "rows": roster_rows(3), "line_after": None, **body}
    return client.post(f"/api/tournaments/cup/export/roster.{fmt}", json=payload, headers=headers)


def test_both_formats_are_their_format(client, auth_headers):
    organizer = organizer_with_tournament(client, auth_headers)

    pdf = print_roster(client, organizer, "pdf")
    png = print_roster(client, organizer, "png")

    assert pdf.status_code == 200, pdf.text
    assert pdf.content.startswith(b"%PDF")
    assert pdf.headers["content-type"] == "application/pdf"
    assert png.status_code == 200, png.text
    assert png.content.startswith(PNG_SIGNATURE)


def test_the_file_is_named_for_tournament_and_discipline(client, auth_headers):
    organizer = organizer_with_tournament(client, auth_headers)

    response = print_roster(client, organizer, "png", discipline="SA")

    assert response.headers["content-disposition"] == 'attachment; filename="cup-SA.png"'


def test_typst_syntax_in_a_club_is_text(client, auth_headers):
    organizer = organizer_with_tournament(client, auth_headers)

    response = print_roster(
        client, organizer, "pdf", rows=roster_rows(2, club='#import "x"'), line_after=1
    )

    assert response.status_code == 200, response.text


def test_a_long_roster_is_one_image(client, auth_headers):
    organizer = organizer_with_tournament(client, auth_headers)

    response = print_roster(client, organizer, "png", rows=roster_rows(60), line_after=24)

    assert response.status_code == 200, response.text
    image = Image.open(io.BytesIO(response.content))
    # 60 rows on one page: far taller than the page is wide
    assert image.height > 1.5 * image.width


def test_a_long_roster_prints_on_a4_pages(client, auth_headers):
    organizer = organizer_with_tournament(client, auth_headers)

    response = print_roster(client, organizer, "pdf", rows=roster_rows(90), line_after=24)

    assert response.status_code == 200, response.text
    boxes = re.findall(rb"/MediaBox\s*\[([^\]]*)\]", response.content)
    # several pages, every one of them A4 (595 x 842 pt)
    assert len(boxes) > 1
    for box in boxes:
        width, height = (float(n) for n in box.split()[2:4])
        assert (round(width), round(height)) == (595, 842)


def test_english_changes_the_printed_headers(client, auth_headers):
    # a Czech-speaking organizer: the console's language is what English replaces
    organizer = organizer_with_tournament(
        client, lambda **kwargs: auth_headers(language="cs", **kwargs)
    )

    czech = print_roster(client, organizer, "png", english=False)
    english = print_roster(client, organizer, "png", english=True)

    assert english.status_code == 200, english.text
    assert english.content != czech.content


def add_team_discipline(client, organizer):
    client.post(
        "/api/tournaments/cup/disciplines",
        json={
            "slug": "LS-T",
            "weapon": "LS",
            "kind": "team",
            "team_min": 3,
            "team_max": 3,
            "capacity": 8,
            "fee": 3000,
        },
        headers=organizer,
    )


def team_rows(team="Wolves"):
    return [
        ["1", team, "Šermíř 1", "CZE", "Klub", "10234", "12", "Ano"],
        ["", "", "Šermíř 2", "CZE", "Klub", "", "", ""],
        ["2", "Bears", "Šermíř 3", "CZE", "Klub", "", "", "Ne"],
    ]


def test_a_team_discipline_prints_flat_from_its_own_template(client, auth_headers):
    organizer = organizer_with_tournament(client, auth_headers)
    add_team_discipline(client, organizer)

    for fmt, signature in (("pdf", b"%PDF"), ("png", PNG_SIGNATURE)):
        response = print_roster(
            client,
            organizer,
            fmt,
            discipline="LS-T",
            rows=team_rows(),
            line_after=2,
            team_starts=[0, 2],
            english=True,
        )
        assert response.status_code == 200, response.text
        assert response.content.startswith(signature)


def test_typst_syntax_in_a_team_name_is_text(client, auth_headers):
    organizer = organizer_with_tournament(client, auth_headers)
    add_team_discipline(client, organizer)

    response = print_roster(
        client,
        organizer,
        "png",
        discipline="LS-T",
        rows=team_rows(team="#set page(width: 1cm)"),
        team_starts=[0, 2],
    )

    assert response.status_code == 200, response.text
    image = Image.open(io.BytesIO(response.content))
    # the page keeps its 48em width: the name never became a set rule
    assert image.width > 1000


def test_a_roster_of_the_other_kinds_width_is_refused(client, auth_headers):
    organizer = organizer_with_tournament(client, auth_headers)
    add_team_discipline(client, organizer)

    team_as_individual = print_roster(client, organizer, discipline="LS-T")
    individual_as_team = print_roster(client, organizer, rows=team_rows())

    assert team_as_individual.status_code == 422
    assert team_as_individual.json()["detail"] == "roster_width"
    assert individual_as_team.status_code == 422


def test_a_foreign_organizer_is_refused(client, auth_headers):
    organizer_with_tournament(client, auth_headers)
    stranger = auth_headers(email="other@example.com", name="Other")

    response = print_roster(client, stranger)

    assert response.status_code == 403


def test_the_rows_are_capped(client, auth_headers):
    organizer = organizer_with_tournament(client, auth_headers)

    response = print_roster(client, organizer, rows=roster_rows(1001))

    assert response.status_code == 422


@pytest.mark.parametrize(
    ("listed", "face"),
    [("organizer@example.com", "GFS Neohellenic"), ("someone@example.com", "Crimson Pro")],
)
def test_the_roster_is_set_in_the_owners_face(client, auth_headers, monkeypatch, listed, face):
    """The house face only where the tournament's owner is listed (spec
    roster-print, The print face follows the tournament's owner)."""
    monkeypatch.setattr(settings, "house_font_owners", listed)
    seen: list[str] = []

    def fake(tables, fmt, face):
        seen.append(face)
        return b"%PDF-fake"

    monkeypatch.setattr(rosterprint, "render", fake)
    organizer = organizer_with_tournament(client, auth_headers)

    response = print_roster(client, organizer, "pdf")

    assert response.status_code == 200, response.text
    assert seen == [face]


# ---------------------------------------------------------------- item lists


@pytest.fixture
def printed(monkeypatch):
    """What the routes hand to be typeset, the typesetting itself left out."""
    seen: list = []

    def fake(tables, fmt, face):
        seen.append(tables)
        return b"%PDF-fake"

    monkeypatch.setattr(rosterprint, "render", fake)
    return seen


def add_item(client, organizer, name, category, **fields):
    response = client.post(
        "/api/tournaments/cup/extra-items",
        json={"name": name, "category": category, "price": 0, **fields},
        headers=organizer,
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


def person(items=""):
    return ["1", "Jan Novák", "CZE", "Klub", items, "Ne"]


def print_category(client, organizer, category, fmt="pdf", **body):
    return client.post(
        f"/api/tournaments/cup/export/roster.{fmt}",
        json={"category": category, "rows": [person()], **body},
        headers=organizer,
    )


def test_an_item_category_typesets_to_both_formats(client, auth_headers):
    organizer = organizer_with_tournament(client, auth_headers)
    add_item(client, organizer, "Šavle", "rental", price=100)

    for fmt, signature in (("pdf", b"%PDF"), ("png", PNG_SIGNATURE)):
        response = print_category(
            client, organizer, "rental", fmt, rows=[person("Šavle x2, " * 60)]
        )
        assert response.status_code == 200, response.text
        assert response.content.startswith(signature)
        assert f'filename="cup-rental.{fmt}"' in response.headers["content-disposition"]


def test_a_free_list_is_typeset_without_paid(client, auth_headers, printed):
    organizer = organizer_with_tournament(client, auth_headers)
    add_item(client, organizer, "Šavle", "rental", price=100)
    add_item(client, organizer, "Triko", "merch", price=0)
    client.post(
        "/api/tournaments/cup/disciplines",
        json={"slug": "FREE", "weapon": "LS", "capacity": 10, "fee": 0},
        headers=organizer,
    )

    for response in (
        print_category(client, organizer, "rental", english=True),
        print_category(client, organizer, "merch", english=True),
        print_roster(client, organizer, discipline="FREE", english=True),
    ):
        assert response.status_code == 200, response.text

    (priced,), (free,), (discipline,) = printed
    assert priced.headers == ["No.", "Name", "Nat.", "Club", "Items", "Paid"]
    assert free.headers == ["No.", "Name", "Nat.", "Club", "Items"]
    assert free.rows == [person()[:-1]]
    # the full seven cells were sent, as v1's clients always have
    assert discipline.headers == ["No.", "Fencer", "Nat.", "Club", "HRID", "Rank"]
    assert {len(row) for row in discipline.rows} == {6}


def test_a_seminar_prints_under_its_own_name_and_price(client, auth_headers, printed):
    organizer = organizer_with_tournament(client, auth_headers)
    free = add_item(client, organizer, "Rapír", "seminar")
    priced = add_item(
        client, organizer, "Messer", "seminar", price=300, option_label="Úroveň", max_qty=1
    )

    for item in (free, priced):
        response = print_category(client, organizer, "seminar", item=item, english=True)
        assert response.status_code == 200, response.text

    (first,), (second,) = printed
    assert (first.title, first.headers) == ("Cup — Rapír", ["No.", "Name", "Nat.", "Club"])
    assert second.title == "Cup — Messer"
    assert second.headers == ["No.", "Name", "Nat.", "Club", "Úroveň", "Paid"]


def test_a_list_must_name_one_table_the_tournament_has(client, auth_headers):
    organizer = organizer_with_tournament(client, auth_headers)
    add_item(client, organizer, "Šavle", "rental")
    seminar = add_item(client, organizer, "Rapír", "seminar")

    def refusal(**body):
        response = client.post(
            "/api/tournaments/cup/export/roster.pdf",
            json={"rows": [person()], **body},
            headers=organizer,
        )
        return response.status_code, response.json()["detail"]

    assert refusal()[0] == 422
    assert refusal(discipline="LS", category="rental")[0] == 422
    assert refusal(category="merch") == (404, "unknown_export_table")
    assert refusal(category="rental", item=seminar) == (422, "roster_item")
    assert refusal(category="seminar") == (422, "roster_item")
    assert refusal(category="seminar", item=seminar + 100) == (404, "unknown_export_table")
    assert refusal(category="rental", rows=roster_rows(1)) == (422, "roster_width")


# ---------------------------------------------------------------- every table


def print_tables(client, headers, tables, **body):
    return client.post(
        "/api/tournaments/cup/export/tables.pdf",
        json={"tables": tables, "english": True, **body},
        headers=headers,
    )


def test_every_table_prints_in_the_bands_order(client, auth_headers, printed):
    organizer = organizer_with_tournament(client, auth_headers)
    add_item(client, organizer, "Šavle", "rental", price=100)
    first = add_item(client, organizer, "Rapír", "seminar")
    second = add_item(client, organizer, "Messer", "seminar", price=300)
    tables = [
        {"kind": "category", "key": "seminar", "item": second, "rows": []},
        {"kind": "category", "key": "seminar", "item": first, "rows": [person()]},
        {"kind": "discipline", "key": "SA", "rows": roster_rows(2), "line_after": 1},
        {"kind": "category", "key": "rental", "rows": [person("Šavle")]},
        {"kind": "discipline", "key": "LS", "rows": []},
        {"kind": "fencers", "rows": [["1", "Jan", "CZE", "Klub", "", "LS, SA", "Ne"]]},
    ]

    bare = print_tables(client, organizer, tables)
    whole = print_tables(client, organizer, tables, summary=True, finances=True)

    assert whole.status_code == 200, whole.text
    assert 'filename="cup-export.pdf"' in whole.headers["content-disposition"]
    lists = ["Fencers", "Longsword Open", "Sabre Open", "Rentals", "Rapír", "Messer"]
    assert bare.status_code == 200, bare.text
    assert [table.title for table in printed[0]] == [f"Cup — {name}" for name in lists]
    assert [table.title for table in printed[1]] == [
        f"Cup — {name}" for name in (*lists, "Summary", "Revenue (CZK)")
    ]
    assert printed[1][2].last_in == 1


def test_the_summary_and_the_revenue_typeset(client, auth_headers):
    organizer = organizer_with_tournament(client, auth_headers)
    add_item(client, organizer, "Šavle", "rental", price=100)

    response = print_tables(
        client, organizer, [{"kind": "fencers", "rows": []}], summary=True, finances=True
    )

    assert response.status_code == 200, response.text
    # fencers, summary, revenue: a page each
    assert len(re.findall(rb"/MediaBox", response.content)) == 3


def test_a_table_unknown_or_repeated_is_refused(client, auth_headers):
    organizer = organizer_with_tournament(client, auth_headers)
    fencers = {"kind": "fencers", "rows": []}
    unknown = {"kind": "category", "key": "merch", "rows": []}

    repeated = print_tables(client, organizer, [fencers, fencers])
    missing = print_tables(client, organizer, [fencers, unknown])

    assert (repeated.status_code, repeated.json()["detail"]) == (422, "repeated_export_table")
    assert (missing.status_code, missing.json()["detail"]) == (404, "unknown_export_table")
    outsider = auth_headers(email="outsider@example.com", name="Outsider")
    assert print_tables(client, outsider, [fencers]).status_code == 403


def test_a_draft_prints_no_tables(client, auth_headers):
    organizer = auth_headers()
    client.post(
        "/api/tournaments",
        json={"slug": "cup", "display_name": "Cup", "date": "2099-12-05"},
        headers=organizer,
    )

    response = print_tables(client, organizer, [{"kind": "fencers", "rows": []}])

    assert response.status_code == 409, response.text

"""The standings of all disciplines as one XLSX and one JSON (spec
results-data-export)."""

import datetime
import io
import re

import openpyxl
from hypothesis import given
from hypothesis import strategies as st

from app.board import resultsfile
from app.board.schemas import ResultsFileOut
from app.board.standing import Board, DisciplineStanding, Entry
from app.models import Discipline, DisciplineKind, Role, Tournament
from tests.test_board_api import ROLES, setup, upload


def entry(place: int | None, name: str, **fields) -> Entry:
    return Entry(
        key=name,
        source_name=name,
        name=name,
        club=fields.get("club"),
        nationality=fields.get("nationality"),
        hr_id=fields.get("hr_id"),
        members=fields.get("members"),
        place=place,
    )


def discipline(number: int, slug: str, name: str, *, team: bool = False) -> Discipline:
    return Discipline(
        id=number,
        slug=slug,
        name=name,
        weapon="LS",
        gender="W",
        material="",
        kind=DisciplineKind.TEAM if team else DisciplineKind.INDIVIDUAL,
    )


def document(
    *held: tuple[Discipline, list[Entry]], published: tuple[int, ...] = ()
) -> ResultsFileOut:
    tournament = Tournament(
        slug="cup",
        display_name="Cup",
        city=None,
        date=datetime.date(2099, 12, 5),
        disciplines=[d for d, _ in held],
    )
    standings = {
        d.slug: DisciplineStanding(
            slug=d.slug,
            team=d.kind is DisciplineKind.TEAM,
            has_source=True,
            placed=placed,
            unplaced=[entry(None, "Nikdo Nepřišel")],
        )
        for d, placed in held
    }
    return resultsfile.gather(
        tournament, Board(standings=standings, persons=[], orphaned=[]), set(published)
    )


def read(data: bytes) -> dict[str, list[tuple]]:
    book = openpyxl.load_workbook(io.BytesIO(data))
    return {sheet.title: list(sheet.iter_rows(values_only=True)) for sheet in book.worksheets}


def crew(*names: str) -> list[dict]:
    return [{"name": n, "club": "Draci", "nationality": "Czech Republic"} for n in names]


def test_every_placed_discipline_is_held_and_says_whether_it_is_published():
    held = document(
        (discipline(1, "LS", "Longsword"), [entry(1, "Jan Novák")]),
        (discipline(2, "RA", "Rapier"), []),
        (discipline(3, "SA", "Sabre"), [entry(1, "Eva Malá")]),
        published=(1,),
    )
    assert [(d.slug, d.published) for d in held.disciplines] == [("LS", True), ("SA", False)]
    first = held.disciplines[0]
    assert (first.weapon, first.gender, first.material) == ("LS", "Women", "Steel")


def test_shared_places_are_kept_and_the_unplaced_left_out():
    held = document(
        (
            discipline(1, "LS", "Longsword"),
            [entry(p, f"F{i}") for i, p in enumerate((1, 2, 3, 3, 5))],
        )
    )
    assert [row.place for row in held.disciplines[0].standing] == [1, 2, 3, 3, 5]


def test_a_missing_value_is_null_and_a_nationality_a_code_or_as_written():
    held = document(
        (
            discipline(1, "LS", "Longsword"),
            [
                entry(1, "Jan Novák", club="", nationality=""),
                entry(2, "Eva Malá", nationality="Slovakia", hr_id=12),
                entry(3, "Karl", nationality="Bohemia"),
            ],
        )
    )
    first, second, third = (r.model_dump() for r in held.disciplines[0].standing)
    assert first == {
        "place": 1,
        "name": "Jan Novák",
        "club": None,
        "nationality": None,
        "hr_id": None,
        "members": None,
    }
    assert (second["nationality"], second["hr_id"]) == ("SK", 12)
    assert third["nationality"] == "Bohemia"
    assert held.model_dump()["tournament"]["city"] is None


def test_a_team_has_members_and_no_hr_id():
    held = document(
        (
            discipline(1, "TLS", "Týmy", team=True),
            [entry(1, "Draci", hr_id=7, members=crew("Petr", "Jan")), entry(2, "Fénix")],
        )
    )
    first, second = held.disciplines[0].standing
    assert first.hr_id is None
    assert first.members is not None
    assert [(m.name, m.club, m.nationality) for m in first.members] == [
        ("Petr", "Draci", "CZ"),
        ("Jan", "Draci", "CZ"),
    ]
    assert second.members == []


def test_the_workbook_sets_a_sheet_per_discipline_and_one_of_a_teams_fencers():
    sheets = read(
        resultsfile.workbook(
            document(
                (
                    discipline(1, "TLS", "Team Longsword", team=True),
                    [
                        entry(1, "Duelanti", members=crew("Petr", "Jan")),
                        entry(2, "Fénix", members=crew("Karel")),
                        entry(3, "Bez členů"),
                    ],
                ),
                (
                    discipline(2, "SA", "Sabre Open"),
                    [entry(1, "Eva Malá", club="Krkavci", nationality="SK", hr_id=12)],
                ),
                (discipline(3, "TSA", "Team Sabre", team=True), [entry(1, "Vlci")]),
            ),
            "en",
        )
    )
    assert list(sheets) == [
        "Team Longsword",
        "Team Longsword – Fencers",
        "Sabre Open",
        "Team Sabre",
    ]
    assert sheets["Team Longsword"] == [
        ("No.", "Team", "Members"),
        (1, "Duelanti", "Petr, Jan"),
        (2, "Fénix", "Karel"),
        (3, "Bez členů", None),
    ]
    assert sheets["Team Longsword – Fencers"] == [
        ("No.", "Team", "Fencer", "Nat.", "Club"),
        (1, "Duelanti", "Petr", "CZ", "Draci"),
        (1, "Duelanti", "Jan", "CZ", "Draci"),
        (2, "Fénix", "Karel", "CZ", "Draci"),
    ]
    assert sheets["Sabre Open"] == [
        ("No.", "Fencer", "Nat.", "Club", "HR ID"),
        (1, "Eva Malá", "SK", "Krkavci", 12),
    ]


def test_text_stays_text_and_a_character_xml_forbids_is_dropped():
    hostile = ['=HYPERLINK("x")', "#N/A", "+1", "a\x00b\x0bc\uffffd"]
    data = resultsfile.workbook(
        document(
            (
                discipline(1, "LS", "Longsword"),
                [entry(i, f"F{i}", club=club) for i, club in enumerate(hostile, start=1)],
            )
        ),
        "en",
    )
    cells = [row[3] for row in openpyxl.load_workbook(io.BytesIO(data))["Longsword"]][1:]
    assert [cell.value for cell in cells] == ['=HYPERLINK("x")', "#N/A", "+1", "abcd"]
    assert {cell.data_type for cell in cells} == {"s"}


# names near the limit and near one another, where shortening makes them collide
_names = st.lists(
    st.one_of(
        st.text(max_size=40),
        st.text(alphabet="aA'/ (2)", max_size=40),
        st.sampled_from(["History", "x" * 31, "X" * 40, "x" * 27 + " (2)", "🗡" * 20]),
    ),
    max_size=12,
)


@given(_names, st.sampled_from([" – Šermíři", " – Fencers"]))
def test_sheet_names_are_distinct_and_allowed(names, ending):
    taken: set[str] = set()
    titles = []
    for name in names:
        titles.append(resultsfile.sheet_name(name, "LS", taken))
        fencers = resultsfile.sheet_name(name, "LS", taken, ending)
        assert fencers.endswith(ending)
        titles.append(fencers)
    assert len({title.casefold() for title in titles}) == len(titles)
    for title in titles:
        assert 1 <= len(title.encode("utf-16-le")) // 2 <= 31
        assert not re.search(r"[\[\]:*?/\\]", title)
        assert title.strip("'") == title
        assert title.casefold() != "history"


XLSX = "/api/tournaments/cup/board/results.xlsx"
JSON = "/api/tournaments/cup/board/results.json"
TABLE = "Place,Name,Club,Nat\n1,Jan Novák,HEMA Brno,CZ\n2,Eva Malá,,SK\n"


def test_only_boards_own_people_download_and_only_once_something_is_placed(client, auth_headers):
    organizer = auth_headers()
    setup(client, organizer)
    stranger = auth_headers(email="f@example.com", name="F", role=Role.FENCER)
    for headers, status in ((stranger, 403), (organizer, 409)):
        for response in (
            client.post(XLSX, json={}, headers=headers),
            client.get(JSON, headers=headers),
        ):
            assert response.status_code == status
    assert client.get(JSON, headers=organizer).json()["detail"] == "nothing_placed"


def test_both_files_are_named_and_only_the_workbook_follows_the_language(client, auth_headers):
    organizer = auth_headers()
    setup(client, organizer, publish_it=False)
    assert upload(client, organizer, "LS", TABLE, ROLES).status_code == 201

    czech = client.post(XLSX, json={}, headers=organizer)
    assert czech.headers["content-disposition"] == 'attachment; filename="cup-results.xlsx"'
    english = client.post(XLSX, json={"english": True}, headers=organizer)
    assert [read(r.content)["Longsword Open"][0] for r in (czech, english)] == [
        ("Č.", "Šermíř", "Nár.", "Klub", "HR ID"),
        ("No.", "Fencer", "Nat.", "Club", "HR ID"),
    ]

    first = client.get(JSON, headers=organizer)
    assert first.headers["content-disposition"] == 'attachment; filename="cup-results.json"'
    changed = client.patch("/api/account", json={"language": "en"}, headers=organizer)
    assert changed.status_code == 200, changed.text
    # the account is English now, so the workbook is, and the document is not touched
    switched = client.post(XLSX, json={}, headers=organizer)
    assert read(switched.content)["Longsword Open"][0][0] == "No."
    assert client.get(JSON, headers=organizer).content == first.content
    assert first.json()["disciplines"][0]["standing"][1] == {
        "place": 2,
        "name": "Eva Malá",
        "club": None,
        "nationality": "SK",
        "hr_id": None,
        "members": None,
    }

"""The tournament as a Fencing Time file (spec fencing-time-export)."""

from datetime import date

import pytest
from defusedxml import ElementTree

from app import fencingtime_export, hr_index
from app.board import fencingtime
from app.models import Discipline, DisciplineKind, RegistrationsKeptBy, Tournament
from tests.test_export_tables import (
    LONGSWORD,
    SABRE,
    organizer_with_tournament,
    override,
    register_bound_fencer,
    sheet_rows,
    take_snapshot,
)

N = "{http://www.fencingtime.com}"


def discipline(slug, weapon, gender="", capacity=10, kind=DisciplineKind.INDIVIDUAL):
    return Discipline(
        slug=slug,
        name=f"{slug} event",
        weapon=weapon,
        gender=gender,
        material="",
        kind=kind,
        capacity=capacity,
    )


def tournament(*disciplines, kept_by=RegistrationsKeptBy.SQUIRE):
    return Tournament(
        slug="cup",
        display_name="Cup & Co",
        date=date(2099, 12, 5),
        city="Brno",
        registrations_kept_by=kept_by,
        disciplines=list(disciplines),
    )


def row(name, disciplines, ratings=None, **fields):
    return {
        "id": f"reg:{name}",
        "name": name,
        "disciplines": disciplines,
        "substitute_for": [],
        "ratings": ratings or {},
        "paid": True,
        "nationality": "CZ",
        "club": None,
        "hr_id": None,
        **fields,
    }


def read(tournament, rows, active=False):
    """The file as {event name: (weapon, [(surname, rank)])} and its fencers
    by surname."""
    root = ElementTree.fromstring(fencingtime_export.export(tournament, rows, active))
    fencers = {f.get("id"): f for f in root.iter(f"{N}Fencer")}
    rankings = {
        (r.get("pointList"), r.get("weapon"), r.get("fencerID")): int(r.text or "")
        for r in root.iter(f"{N}Ranking")
    }
    events = {}
    for event in root.findall(f"{N}Tournament/{N}ArrayOfEvent/{N}Event"):
        listed = []
        points = event.findtext(f"{N}SeedStrategy/{N}PointList1")
        weapon = event.findtext(f"{N}Weapon")
        for entry in event.iter(f"{N}EventFencer"):
            rank = int(entry.findtext(f"{N}Rank1") or "")
            assert rankings[points, weapon, entry.get("id")] == rank
            listed.append((fencers[entry.get("id")].findtext(f"{N}LastName"), rank))
        events[event.findtext(f"{N}AltName")] = (weapon, listed)
    return events, {f.findtext(f"{N}LastName"): f for f in fencers.values()}


def test_one_person_is_seeded_apart_in_each_event():
    events, fencers = read(
        tournament(discipline("LS", "LS"), discipline("SB", "SB")),
        [
            row("Jan Novák", ["LS", "SB"], {"LS": 1500.0, "SB": 900.0}),
            row("Eva Malá", ["LS", "SB"], {"LS": 1200.0, "SB": 1100.0}),
            row("Ivo Nový", ["LS"], {"LS": 1200.0}),
            row("Petr Bez", ["LS"]),
        ],
    )
    assert events == {
        "LS event": ("Epee", [("Novák", 1), ("Malá", 2), ("Nový", 2), ("Bez", 9999)]),
        "SB event": ("Epee", [("Malá", 1), ("Novák", 2)]),
    }
    assert len(fencers) == 4


def test_the_queue_the_unpaid_and_teams_stay_out():
    cup = tournament(discipline("SA", "SA"), discipline("T", "SA", kind=DisciplineKind.TEAM))
    rows = [
        row("Ada Seated", ["SA"]),
        row("Bo Unpaid", ["SA"], paid=False),
        row("Cy Queued", [], substitute_for=["SA"]),
        row("Di Deleted", ["SA"], _deleted=True),
    ]
    assert read(cup, rows)[0] == {"SA event": ("Saber", [("Seated", 9999), ("Unpaid", 9999)])}
    assert read(cup, rows, active=True)[0] == {"SA event": ("Saber", [("Seated", 9999)])}
    with pytest.raises(fencingtime_export.NobodyToExportError):
        fencingtime_export.export(cup, rows[1:], True)


def test_without_a_queue_the_file_ends_at_the_capacity():
    """Whoever is past the capacity stays out however they rate."""
    cup = tournament(discipline("SA", "SA", capacity=2), kept_by=RegistrationsKeptBy.ORGANIZER)
    rows = [row(f"X N{i}", ["SA"], {"SA": 1000.0 + i}) for i in range(3)]
    assert read(cup, rows)[0]["SA event"][1] == [("N1", 1), ("N0", 2)]


def test_what_is_known_of_a_fencer_and_nothing_more():
    _, fencers = read(
        tournament(discipline("LS", "LS"), discipline("LSW", "LS", gender="W")),
        [
            row("Anna von Muster", ["LS", "LSW"], nationality="DE", club="Klub Á", hr_id=7),
            row("Jan Novák", ["LS"], nationality=None, club="klub a"),
        ],
    )
    known, unknown = fencers["von Muster"], fencers["Novák"]
    tags = ("FirstName", "Gender", "Country", "FIEID")
    assert [known.findtext(N + tag) for tag in tags] == ["Anna", "F", "GER", "7"]
    assert [unknown.findtext(N + tag) for tag in tags] == ["Jan", "", "", "0"]
    # one club, two spellings
    assert known.findtext(f"{N}Club1") == unknown.findtext(f"{N}Club1") == "1"


@pytest.mark.parametrize("code", ["CZ", "DE", "CH", "NL", "SK", "PL", "GB", "HR"])
def test_a_sporting_code_reads_back(code):
    assert hr_index.country_code(hr_index.sporting_code(code)) == code


def test_the_route_answers_a_file_board_can_open(client, auth_headers):
    organizer = organizer_with_tournament(client, auth_headers)
    url = "/api/tournaments/cup/export/fencing-time"
    assert client.post(url, json={}, headers=organizer).json()["detail"] == "nobody_to_export"
    fencer = register_bound_fencer(client, auth_headers)
    take_snapshot(client, organizer, [(LONGSWORD, 1400.0, 20), (SABRE, 1100.0, 44)])
    rows, _ = sheet_rows(client, organizer)
    target = next(iter(rows.values()))["id"]
    assert override(client, organizer, target, "SA", 1900).status_code < 300

    offered = client.get(url, headers=organizer).json()
    assert [(e["slug"], e["weapon"]) for e in offered] == [("LS", "Epee"), ("SA", "Saber")]

    response = client.post(url, json={"weapons": {"LS": "Foil"}}, headers=organizer)
    assert response.status_code == 200, response.text
    assert 'filename="cup.ftx4"' in response.headers["content-disposition"]
    assert [(e.weapon, e.fencers, e.reason) for e in fencingtime.read(response.content)] == [
        ("Foil", 1, "not_final"),
        ("Saber", 1, "not_final"),
    ]
    assert client.post(url, json={}, headers=fencer).status_code == 403


def test_a_free_discipline_is_not_narrowed_to_the_paid():
    free, priced = discipline("SA", "SA"), discipline("LS", "LS")
    free.fee, priced.fee = 0, 1000
    rows = [row("Ada Paid", ["SA", "LS"]), row("Bo Unpaid", ["SA", "LS"], paid=False)]
    events, _ = read(tournament(free, priced), rows, active=True)
    assert [name for name, _ in events["SA event"][1]] == ["Paid", "Unpaid"]
    assert [name for name, _ in events["LS event"][1]] == ["Paid"]

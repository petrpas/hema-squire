"""A Fencing Time file as a Board source (spec board-sources, design
add-ftx4-board-source). The fixture is a real file with every name, club and
guid replaced by an invented one."""

import io
import re
from pathlib import Path

import pytest
from sqlalchemy import select

from app.board import fencingtime
from app.db import get_session
from app.main import app
from app.models import BoardSource, Role
from tests.conftest import post_restore
from tests.test_board_api import ROLES, TABLE, board, discipline, key_of, setup, upload
from tests.test_export_json import fresh_deployment

SAMPLE = (Path(__file__).parent / "fixtures" / "fencing-time.ftx4").read_text("utf-8-sig")
GUID = "0e069f0d-1384-4820-8afa-00865fc1cdc2"


def swap(text: str, old: str, new: str) -> str:
    assert text.count(old) == 1, (old, text.count(old))
    return text.replace(old, new)


def placed_as(cid: int, place: int, text: str) -> str:
    """The sample with one competitor's final place written as `text`."""
    head, results = SAMPLE.split('<Round type="Results"')
    seed = f'<RoundSeed cid="{cid}" actual="{place}">{place}</RoundSeed>'
    return head + '<Round type="Results"' + swap(results, seed, seed.replace(f">{place}<", text))


def event_block() -> str:
    match = re.search(r'<Event id="1" guid=.*?</Event>', SAMPLE, re.S)
    assert match is not None
    return match.group(0)


def with_events(*blocks: str) -> str:
    return swap(SAMPLE, event_block(), "\n".join(blocks))


def team_event() -> str:
    block = event_block().replace(GUID, "team-guid")
    return block.replace('guid="team-guid" type="ind"', 'guid="team-guid" type="team"')


def running_event() -> str:
    """The event with its bracket still being fenced."""
    head, bracket = event_block().replace(GUID, "running-guid").split('<Round type="Elimination"')
    return (
        head
        + '<Round type="Elimination"'
        + bracket.replace("<Finished>True</Finished>", "<Finished>False</Finished>", 1)
    )


def test_the_final_places_are_read_with_clubs_and_countries():
    (event,) = fencingtime.read(SAMPLE.encode())
    assert (event.title, event.fencers, event.reason) == ("Mixed Epee", 42, None)
    assert [row["place"] for row in event.rows] == list(range(1, 43))
    assert [(r["name"], r["club"], r["nationality"]) for r in event.rows[:4]] == [
        ("Dalibor Rys", "Příkladní fechtýři", "CZ"),
        ("Ctirad Ůlek", "Dýka Test", "CZ"),
        ("Alfréd Ělko", "Dýka Test", "CZ"),
        ("Ctirad Žalud", "Šermírna Zítra", "CZ"),
    ]
    clubless = [row["name"] for row in event.rows if row["club"] is None]
    assert clubless == ["Ctirad Šípek"]


def test_a_result_that_is_not_a_place_is_unplaced():
    (event,) = fencingtime.read(placed_as(28, 42, ">Excluded<").encode())
    assert len(event.rows) == 42
    assert [row["ref"] for row in event.rows if row["place"] is None] == ["competitor:28"]


def test_a_country_is_read_from_its_sporting_code_and_kept_where_unknown():
    def nationality(code: str):
        head, tail = SAMPLE.split('<EventFencer id="36"')
        text = head + '<EventFencer id="36"' + tail.replace("CZE", code, 1)
        (event,) = fencingtime.read(text.encode())
        return next(r["nationality"] for r in event.rows if r["ref"] == "competitor:1")

    assert nationality("GER") == "DE"
    assert nationality("XYZ") == "XYZ"


def test_team_and_unfinished_events_are_listed_with_their_reasons():
    text = with_events(event_block(), team_event(), running_event())
    events = fencingtime.read(text.encode())
    assert [(e.guid, e.reason, len(e.rows)) for e in events] == [
        (GUID, None, 42),
        ("team-guid", "team", 0),
        ("running-guid", "not_final", 0),
    ]


@pytest.mark.parametrize(
    "text",
    [
        "<poule><tireur/></poule>",
        SAMPLE.replace('xmlns="http://www.fencingtime.com"', 'xmlns="http://example.com"'),
        '<!DOCTYPE x [<!ENTITY a "b">]>' + SAMPLE.split("?>", 1)[1],
        "Place,Name\n1,Jan\n",
        "",
    ],
    ids=["foreign-xml", "foreign-namespace", "entity", "table", "empty"],
)
def test_another_file_is_not_a_fencing_time_one(text):
    with pytest.raises(fencingtime.NotFencingTimeError):
        fencingtime.read(text.encode())


def test_a_result_pointing_at_nobody_names_what_is_missing():
    text = swap(SAMPLE, '<Fencer id="36">', '<Fencer id="9936">')
    with pytest.raises(fencingtime.IncompleteFileError) as refused:
        fencingtime.read(text.encode())
    assert refused.value.missing == "Fencer 36"


def send(client, headers, path, text=SAMPLE, **fields):
    return client.post(
        f"/api/tournaments/cup/board/{path}",
        files={"file": ("epee.ftx4", io.BytesIO(text.encode()), "application/octet-stream")},
        data=fields,
        headers=headers,
    )


def test_the_preview_shows_first_rows_and_stores_nothing(client, auth_headers):
    organizer = auth_headers()
    setup(client, organizer)
    text = with_events(event_block(), running_event())
    response = send(client, organizer, "fencing-time/preview", text)
    assert response.status_code == 200, response.text
    finished, running = response.json()["events"]
    assert finished["reason"] is None and len(finished["samples"]) == 5
    assert finished["samples"][0] == {
        "place": 1,
        "name": "Dalibor Rys",
        "club": "Příkladní fechtýři",
        "nationality": "CZ",
    }
    assert running["reason"] == "not_final" and running["samples"] == []
    assert discipline(board(client, organizer), "LS")["source"] is None


def test_loading_replaces_the_source_and_drops_the_hand_order(client, auth_headers):
    organizer = auth_headers()
    setup(client, organizer)
    assert upload(client, organizer, "LS", TABLE, ROLES).status_code == 201
    franta = key_of(board(client, organizer), "Franta Vomáčka")
    client.post(
        "/api/tournaments/cup/board/LS/order",
        json={"op": "place", "key": franta, "position": 1},
        headers=organizer,
    )

    loaded = send(client, organizer, "LS/fencing-time", placed_as(41, 4, ">3T<"), event=GUID)
    assert loaded.status_code == 201, loaded.text
    ls = discipline(board(client, organizer), "LS")
    source = ls["source"]
    assert (source["kind"], source["label"], source["rows"]) == (
        "fencing_time",
        "epee.ftx4 · Mixed Epee",
        42,
    )
    assert ls["order_rules"] == 0
    # two thirds share, in the file's order, and the next fencer is fifth
    assert [(e["place"], e["name"]) for e in ls["placed"][:5]] == [
        (1, "Dalibor Rys"),
        (2, "Ctirad Ůlek"),
        (3, "Ctirad Žalud"),
        (3, "Alfréd Ělko"),
        (5, "Emerich Ypsilon"),
    ]


def test_what_cannot_be_loaded_is_refused_and_the_source_stands(client, auth_headers):
    organizer = auth_headers()
    setup(client, organizer)
    upload(client, organizer, "LS", TABLE, ROLES)
    client.post(
        "/api/tournaments/cup/disciplines",
        json={
            "slug": "LST",
            "weapon": "LS",
            "kind": "team",
            "team_min": 3,
            "team_max": 4,
            "capacity": 10,
            "fee": 500,
        },
        headers=organizer,
    ).raise_for_status()

    def refusal(path, text=SAMPLE, **fields):
        response = send(client, organizer, path, text, **fields)
        assert response.status_code == 422, response.text
        return response.json()["detail"]

    load = "LS/fencing-time"
    mixed = with_events(event_block(), team_event(), running_event())
    assert refusal(load, event="another-file") == "unknown_event"
    assert refusal(load, mixed, event="team-guid") == "event_team"
    assert refusal(load, mixed, event="running-guid") == "event_not_final"
    assert refusal("LST/fencing-time", event=GUID) == "fencing_time_team_discipline"
    for path, fields in (("fencing-time/preview", {}), (load, {"event": GUID})):
        assert refusal(path, "<poule/>", **fields) == "not_fencing_time"
        assert refusal(path, with_events(team_event()), **fields) == "no_event_to_load"

    # Rys (1st) and Ůlek (2nd) made one person by name
    fencers = SAMPLE.replace("<LastName>Ůlek</LastName>", "<LastName>Rys</LastName>").replace(
        "<FirstName>Ctirad</FirstName>", "<FirstName>Dalibor</FirstName>"
    )
    twice = refusal(load, fencers, event=GUID)
    assert twice["code"] == "same_person_twice"
    assert twice["names"] == ["Dalibor Rys", "Dalibor Rys"]

    assert discipline(board(client, organizer), "LS")["source"]["label"] == "ls.csv"


def test_someone_outside_the_console_team_is_refused(client, auth_headers):
    organizer = auth_headers()
    setup(client, organizer)
    stranger = auth_headers(email="f@example.com", name="F", role=Role.FENCER)
    assert send(client, stranger, "fencing-time/preview").status_code == 403
    assert send(client, stranger, "LS/fencing-time", event=GUID).status_code == 403


def test_a_fencing_time_source_round_trips_through_the_export(client, auth_headers):
    organizer = auth_headers()
    setup(client, organizer)
    assert send(client, organizer, "LS/fencing-time", event=GUID).status_code == 201
    before = discipline(board(client, organizer), "LS")
    document = client.get("/api/tournaments/cup/export/json", headers=organizer).json()

    fresh_organizer, restore_client = fresh_deployment(client, auth_headers)
    assert post_restore(restore_client, fresh_organizer, document).status_code == 201
    after = discipline(board(restore_client, fresh_organizer), "LS")
    assert after["placed"] == before["placed"]
    assert (after["source"]["kind"], after["source"]["label"], after["source"]["rows"]) == (
        "fencing_time",
        "epee.ftx4 · Mixed Epee",
        42,
    )
    session = next(app.dependency_overrides[get_session]())
    assert session.scalars(select(BoardSource.roles)).all() == [{"event": GUID, "name": ""}]

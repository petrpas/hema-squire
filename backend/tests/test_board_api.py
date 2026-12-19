"""Board through its API: sources, hand order, corrections, publication, the
public answer, and its rules kept apart from Office's (specs board-console,
board-sources, board-standing, board-publication, edit-rules)."""

import io
import json

from app.models import Role
from tests.conftest import post_restore, publish
from tests.test_export_json import fresh_deployment


def setup(client, organizer, *, publish_it=True):
    client.post(
        "/api/tournaments",
        json={"slug": "cup", "display_name": "Cup", "date": "2099-12-05"},
        headers=organizer,
    )
    for slug, weapon in (("LS", "LS"), ("SB", "SB")):
        client.post(
            "/api/tournaments/cup/disciplines",
            json={"slug": slug, "weapon": weapon, "capacity": 10, "fee": 500},
            headers=organizer,
        )
    if publish_it:
        publish(client, organizer, "cup")


def upload(client, headers, discipline, text, roles, surname_first=False, name="ls.csv"):
    return client.post(
        f"/api/tournaments/cup/board/{discipline}/table",
        files={"file": (name, io.BytesIO(text.encode()), "text/csv")},
        data={"roles": json.dumps(roles), "surname_first": str(surname_first).lower()},
        headers=headers,
    )


TABLE = (
    "Place,Name,Club,Nat\n"
    "1,Jan Novák,HEMA Brno,CZ\n"
    "2,Franta Vomáčka,Ostrava,CZ\n"
    "3,Eva Malá,HEMA Brno,SK\n"
)
ROLES = {"Place": "place", "Name": "name", "Club": "club", "Nat": "nationality"}


def board(client, headers):
    response = client.get("/api/tournaments/cup/board", headers=headers)
    assert response.status_code == 200, response.text
    return response.json()


def discipline(answer, slug):
    return next(d for d in answer["disciplines"] if d["slug"] == slug)


def key_of(answer, name):
    return next(p["key"] for p in answer["persons"] if name in p["values"]["name"])


def test_a_stranger_is_refused_and_an_event_has_no_board(client, auth_headers):
    organizer = auth_headers()
    setup(client, organizer)
    stranger = auth_headers(email="f@example.com", name="F", role=Role.FENCER)
    assert client.get("/api/tournaments/cup/board", headers=stranger).status_code == 403

    client.post(
        "/api/tournaments",
        json={"slug": "party", "display_name": "Party", "date": "2099-12-05"},
        headers=organizer,
    )
    assert client.get("/api/tournaments/party/board", headers=organizer).status_code == 404


def test_the_preview_proposes_roles_and_stores_nothing(client, auth_headers):
    organizer = auth_headers()
    setup(client, organizer)
    text = "Pořadí,Jméno,Klub,Země\n1,Jan Novák,CZ,HEMA Brno\n2,Petr Svoboda,SK,HEMA Brno\n"
    response = client.post(
        "/api/tournaments/cup/board/preview",
        files={"file": ("x.csv", io.BytesIO(text.encode()), "text/csv")},
        headers=organizer,
    )
    assert response.status_code == 200, response.text
    assert {c["header"]: c["role"] for c in response.json()["columns"]}["Klub"] == "nationality"
    assert discipline(board(client, organizer), "LS")["source"] is None


def test_a_new_table_drops_the_hand_order_and_keeps_corrections(client, auth_headers):
    organizer = auth_headers()
    setup(client, organizer)
    assert upload(client, organizer, "LS", TABLE, ROLES).status_code == 201
    answer = board(client, organizer)
    franta = key_of(answer, "Franta Vomáčka")
    client.post(
        "/api/tournaments/cup/board/LS/order",
        json={"op": "place", "key": franta, "position": 1},
        headers=organizer,
    )
    client.post(
        "/api/tournaments/cup/board/persons",
        json={"key": franta, "field": "nationality", "value": "SK"},
        headers=organizer,
    )
    assert [e["name"] for e in discipline(board(client, organizer), "LS")["placed"]][0] == (
        "Franta Vomáčka"
    )
    replacing = client.get("/api/tournaments/cup/board/LS/replacing", headers=organizer).json()
    assert replacing == {"has_source": True, "order_rules": 1, "published": False}

    corrected = "Name,Club,Nat\nJan Novák,HEMA Brno,CZ\nVomáčka Franta,Ostrava,CZ\n"
    assert (
        upload(
            client,
            organizer,
            "LS",
            corrected,
            {"Name": "name", "Club": "club", "Nat": "nationality"},
        ).status_code
        == 201
    )
    ls = discipline(board(client, organizer), "LS")
    assert [(e["place"], e["name"], e["nationality"]) for e in ls["placed"]] == [
        (1, "Jan Novák", "CZ"),
        (2, "Vomáčka Franta", "SK"),
    ]
    assert ls["order_rules"] == 0
    assert [s["label"] for s in ls["earlier"]] == ["ls.csv"]

    journal = client.get("/api/tournaments/cup/board/journal", headers=organizer).json()
    assert [(j["kind"], j["action"]) for j in journal][:1] == [("board_order", "deleted")]


def test_two_rows_of_one_person_are_refused(client, auth_headers):
    organizer = auth_headers()
    setup(client, organizer)
    response = upload(client, organizer, "LS", "Name\nJan Novák\nNovák Jan\n", {"Name": "name"})
    assert response.status_code == 422
    assert response.json()["detail"]["rows"] == [2, 3]


def test_the_office_roster_is_taken_unplaced(client, auth_headers):
    organizer = auth_headers()
    setup(client, organizer)
    for email, name in (("z@example.com", "Zdeněk Zíka"), ("a@example.com", "Adam Adámek")):
        response = client.post(
            "/api/tournaments/cup/register",
            json={"disciplines": ["LS"]},
            headers=auth_headers(email=email, name=name, role=Role.FENCER),
        )
        assert response.status_code in (200, 201), response.text

    assert client.post("/api/tournaments/cup/board/SB/roster", headers=organizer).status_code == 409
    assert client.post("/api/tournaments/cup/board/LS/roster", headers=organizer).status_code == 201
    ls = discipline(board(client, organizer), "LS")
    assert ls["placed"] == []
    assert [e["name"] for e in ls["unplaced"]] == ["Adam Adámek", "Zdeněk Zíka"]
    assert ls["source"]["kind"] == "office"


def test_publication_is_what_the_public_reads(client, auth_headers):
    organizer = auth_headers()
    setup(client, organizer)
    upload(client, organizer, "LS", TABLE, ROLES)
    upload(client, organizer, "SB", "Name\nAnna Malá\n", {"Name": "name"})
    eva = key_of(board(client, organizer), "Eva Malá")
    client.post(
        "/api/tournaments/cup/board/LS/order", json={"op": "unplace", "key": eva}, headers=organizer
    )

    assert client.get("/api/tournaments/cup/results").json() == {"disciplines": []}
    assert client.get("/api/tournaments/cup/public").json()["has_results"] is False

    assert (
        client.post("/api/tournaments/cup/board/LS/publish", headers=organizer).status_code == 201
    )
    results = client.get("/api/tournaments/cup/results").json()
    assert [d["slug"] for d in results["disciplines"]] == ["LS"]
    assert [(e["place"], e["name"]) for e in results["disciplines"][0]["standing"]] == [
        (1, "Jan Novák"),
        (2, "Franta Vomáčka"),
    ]
    assert client.get("/api/tournaments/cup/public").json()["has_results"] is True

    jan = key_of(board(client, organizer), "Jan Novák")
    client.post(
        "/api/tournaments/cup/board/LS/order",
        json={"op": "place", "key": jan, "position": 2},
        headers=organizer,
    )
    standing = client.get("/api/tournaments/cup/results").json()["disciplines"][0]["standing"]
    assert [e["name"] for e in standing] == ["Franta Vomáčka", "Jan Novák"]

    client.post("/api/tournaments/cup/board/LS/withdraw", headers=organizer)
    assert client.get("/api/tournaments/cup/results").json() == {"disciplines": []}


def test_nothing_placed_cannot_be_published(client, auth_headers):
    organizer = auth_headers()
    setup(client, organizer)
    upload(client, organizer, "LS", "Name\nJan Novák\n", {"Name": "name"})
    jan = key_of(board(client, organizer), "Jan Novák")
    client.post(
        "/api/tournaments/cup/board/LS/order", json={"op": "unplace", "key": jan}, headers=organizer
    )
    response = client.post("/api/tournaments/cup/board/LS/publish", headers=organizer)
    assert response.status_code == 409


def test_board_rules_stay_out_of_the_office(client, auth_headers):
    organizer = auth_headers()
    setup(client, organizer)
    upload(client, organizer, "LS", TABLE, ROLES)
    jan = key_of(board(client, organizer), "Jan Novák")
    rule = client.post(
        "/api/tournaments/cup/board/persons",
        json={"key": jan, "field": "club", "value": "Elsewhere"},
        headers=organizer,
    ).json()["rule"]

    assert client.get("/api/tournaments/cup/rules", headers=organizer).json() == []
    assert client.get("/api/tournaments/cup/rules/journal", headers=organizer).json() == []
    assert client.delete(f"/api/tournaments/cup/rules/{rule}", headers=organizer).status_code == 404
    office_rule = client.post(
        "/api/tournaments/cup/rules",
        json={"phase": "board", "kind": "field_edit", "target": "x", "payload": {}},
        headers=organizer,
    )
    assert office_rule.status_code == 422

    assert (
        client.delete(f"/api/tournaments/cup/board/rules/{rule}", headers=organizer).status_code
        == 204
    )
    jan_now = next(p for p in board(client, organizer)["persons"] if p["key"] == jan)
    assert jan_now["values"]["club"] == ["HEMA Brno"]


def test_a_discipline_with_a_board_source_is_not_deleted(client, auth_headers):
    organizer = auth_headers()
    setup(client, organizer, publish_it=False)
    upload(client, organizer, "SB", "Name\nAnna Malá\n", {"Name": "name"})
    response = client.delete("/api/tournaments/cup/disciplines/SB", headers=organizer)
    assert response.status_code == 409


def test_a_board_round_trips_through_the_export(client, auth_headers):
    organizer = auth_headers()
    setup(client, organizer)
    upload(client, organizer, "LS", "Name\nSomeone Else\n", {"Name": "name"}, name="first.csv")
    upload(client, organizer, "LS", TABLE, ROLES)
    franta = key_of(board(client, organizer), "Franta Vomáčka")
    client.post(
        "/api/tournaments/cup/board/persons",
        json={"key": franta, "field": "nationality", "value": "SK"},
        headers=organizer,
    )
    client.post(
        "/api/tournaments/cup/board/LS/order",
        json={"op": "share", "key": franta, "on": True},
        headers=organizer,
    )
    client.post("/api/tournaments/cup/board/LS/publish", headers=organizer)
    before = board(client, organizer)
    document = client.get("/api/tournaments/cup/export/json", headers=organizer).json()
    assert document["schema_version"] == 27

    fresh_organizer, restore_client = fresh_deployment(client, auth_headers)
    assert post_restore(restore_client, fresh_organizer, document).status_code == 201
    after = board(restore_client, fresh_organizer)

    def comparable(answer):
        ls = discipline(answer, "LS")
        return (
            [(e["place"], e["name"], e["nationality"]) for e in ls["placed"]],
            ls["published"],
            [s["label"] for s in ls["earlier"]],
            ls["source"]["label"],
        )

    assert comparable(after) == comparable(before)
    assert comparable(after)[0][1] == (1, "Franta Vomáčka", "SK")


def test_an_older_document_restores_with_no_board(client, auth_headers):
    organizer = auth_headers()
    setup(client, organizer)
    upload(client, organizer, "LS", TABLE, ROLES)
    client.post("/api/tournaments/cup/board/LS/publish", headers=organizer)
    document = client.get("/api/tournaments/cup/export/json", headers=organizer).json()
    document["schema_version"] = 26
    del document["board"]

    fresh_organizer, restore_client = fresh_deployment(client, auth_headers)
    assert post_restore(restore_client, fresh_organizer, document).status_code == 201
    assert discipline(board(restore_client, fresh_organizer), "LS")["source"] is None
    results = restore_client.get("/api/tournaments/cup/results", headers=fresh_organizer)
    assert results.json() == {"disciplines": []}

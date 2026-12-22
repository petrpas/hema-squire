"""Who reaches v1 and how far (spec public-api, A versioned public API is
served at /api/v1; What v1 withholds; Every v1 refusal carries a stable code
and a hint; design add-public-api-v1 D2)."""

import time

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import auth
from app.api_v1 import contract
from app.main import app
from app.models import ApiTokenActivity, Fencer, Role, Tournament
from tests.api_token_support import bearer, expire_tokens, make_token
from tests.api_v1.v1_support import V1, codes, create, v1_token


def test_the_document_and_reference_need_no_account(client):
    document = client.get(f"{V1}/openapi.json")
    reference = client.get(f"{V1}/docs")

    assert document.status_code == 200
    assert document.json()["servers"] == [{"url": "/api/v1"}]
    assert reference.status_code == 200
    assert "/api/v1/openapi.json" in reference.text


def test_no_credential_is_refused_in_the_envelope(client):
    response = client.get(f"{V1}/tournaments")

    assert (response.status_code, codes(response)) == (401, ["not_authenticated"])


def test_a_session_reaches_v1_as_well(client, auth_headers):
    organizer = auth_headers()

    create(client, organizer)

    assert client.get(f"{V1}/tournaments/cup", headers=organizer).status_code == 200


def test_a_read_token_is_refused_a_write(client, auth_headers):
    """The spec's scenario: data at read, a data write, 403 naming what is
    missing."""
    organizer = auth_headers()
    create(client, organizer)
    token = v1_token(client, organizer, setup="write", data="read")

    response = client.post(
        f"{V1}/tournaments/cup/rules",
        json={"phase": "fencers", "kind": "row_delete", "target": "x", "payload": {}},
        headers=token,
    )

    assert (response.status_code, codes(response)) == (403, ["token_permission_missing"])
    assert response.json()["errors"][0]["params"] == {"area": "data", "level": "write"}


def test_a_token_without_an_area_reads_nothing_of_it(client, auth_headers):
    organizer = auth_headers()
    create(client, organizer)
    token = v1_token(client, organizer, setup="write", data="off")

    response = client.get(f"{V1}/tournaments/cup/fencers", headers=token)

    assert (response.status_code, codes(response)) == (403, ["token_permission_missing"])
    assert response.json()["errors"][0]["params"] == {"area": "data", "level": "read"}


def test_creating_needs_setup_write_and_the_organizer_role(client, auth_headers):
    organizer = auth_headers()
    reader = v1_token(client, organizer, setup="read", data="off")
    fencer = auth_headers(email="f@example.com", name="F", role=Role.FENCER)
    fencer_token = v1_token(client, fencer)
    body = {"slug": "cup", "display_name": "Cup", "date": "2099-12-05"}

    by_reader = client.post(f"{V1}/tournaments", json=body, headers=reader)
    by_fencer = client.post(f"{V1}/tournaments", json=body, headers=fencer_token)

    assert (by_reader.status_code, codes(by_reader)) == (403, ["token_permission_missing"])
    assert (by_fencer.status_code, codes(by_fencer)) == (403, ["insufficient_role"])


def test_a_token_reaches_no_further_than_its_account(client, auth_headers):
    owner = auth_headers()
    create(client, owner)
    stranger = auth_headers(email="other@example.com", name="Other")
    token = v1_token(client, stranger)

    read = client.get(f"{V1}/tournaments/cup", headers=token)
    listed = client.get(f"{V1}/tournaments", headers=token)

    assert (read.status_code, codes(read)) == (403, ["not_an_organizer"])
    assert listed.json() == []


def test_an_owner_owing_the_terms_is_refused(client, auth_headers, engine):
    organizer = auth_headers()
    token = v1_token(client, organizer)
    create(client, token)
    with Session(engine) as session:
        fencer = session.scalars(select(Fencer)).one()
        fencer.organizer_terms_version = "2000-01-01"
        session.commit()

    response = client.get(f"{V1}/tournaments/cup", headers=token)

    assert (response.status_code, codes(response)) == (403, ["organizer_terms_due"])


def test_a_first_tournament_is_answered_although_the_terms_then_fall_due(
    client, auth_headers, engine
):
    """Creating makes the account an owner, and an owner without the terms is
    refused the console; the creation still answers what it created, and the
    next step is the one refused (spec public-api, A v1 operation does what
    the console does)."""
    organizer = auth_headers()
    token = v1_token(client, organizer)
    with Session(engine) as session:
        fencer = session.scalars(select(Fencer)).one()
        fencer.organizer_terms_version = None
        session.commit()

    created = create(client, token)
    read = client.get(f"{V1}/tournaments/cup", headers=token)

    assert created["slug"] == "cup"
    assert (read.status_code, codes(read)) == (403, ["organizer_terms_due"])


def test_an_expired_token_says_so(client, auth_headers, engine):
    organizer = auth_headers()
    token = v1_token(client, organizer)
    expire_tokens(engine)

    response = client.get(f"{V1}/tournaments", headers=token)

    assert (response.status_code, codes(response)) == (401, ["token_expired"])


def test_a_write_is_recorded_once_under_its_v1_path(client, auth_headers, engine):
    """The activity record sees the v1 call, not the console call behind it."""
    organizer = auth_headers()
    token = v1_token(client, organizer)
    create(client, token)

    client.patch(f"{V1}/tournaments/cup", json={"city": "Brno"}, headers=token)

    with Session(engine) as session:
        tournament_id = session.scalars(select(Tournament.id)).one()
        recorded = [
            (entry.method, entry.path, entry.status, entry.tournament_id)
            for entry in session.scalars(select(ApiTokenActivity).order_by(ApiTokenActivity.id))
        ]
    assert recorded == [
        ("POST", "/api/v1/tournaments", 201, None),
        ("PATCH", "/api/v1/tournaments/{slug}", 200, tournament_id),
    ]


# ---------------------------------------------------------------- withheld


WITHHELD = [
    ("POST", "/api/tournaments/cup/publish"),
    ("POST", "/api/tournaments/cup/cancel"),
    ("DELETE", "/api/tournaments/cup"),
    ("GET", "/api/tournaments/cup/team"),
    ("POST", "/api/tournaments/cup/team"),
    ("PUT", "/api/tournaments/cup/fio-token"),
    ("DELETE", "/api/tournaments/cup/fio-token"),
]


@pytest.mark.parametrize(("method", "path"), WITHHELD)
def test_a_withheld_route_refuses_a_token(client, auth_headers, method, path):
    organizer = auth_headers()
    create(client, organizer)
    token = v1_token(client, organizer)

    response = client.request(method, path, headers=token)

    assert response.status_code == 401
    assert response.json()["detail"] == "token_not_accepted"


def test_a_withheld_operation_is_not_in_the_document():
    document = contract.render(contract.mounted_v1(app))
    operations = {
        operation["operationId"]
        for item in document["paths"].values()
        for operation in item.values()
    }
    for word in ("publish", "cancel", "team", "fio", "owner", "logo", "cover", "sheet", "restore"):
        assert not any(word in operation for operation in operations), word
    assert not any("publish" in path or "fio" in path for path in document["paths"])
    assert not any(
        method == "delete" and path == "/tournaments/{slug}"
        for path, item in document["paths"].items()
        for method in item
    )


# ---------------------------------------------------------------- the loopback credential


def test_a_loopback_credential_is_the_account_it_names(client, auth_headers):
    organizer = auth_headers()
    create(client, organizer)
    fencer_id = client.get("/api/account", headers=organizer).json()["id"]

    response = client.get(
        "/api/tournaments/cup", headers=bearer(auth.mint_loopback_credential(fencer_id, None))
    )

    assert response.status_code == 200


def test_a_forged_or_stale_loopback_credential_is_refused(client, auth_headers, monkeypatch):
    organizer = auth_headers()
    create(client, organizer)
    fencer_id = client.get("/api/account", headers=organizer).json()["id"]
    genuine = auth.mint_loopback_credential(fencer_id, None)
    claims, _, _signature = genuine.rpartition(".")
    # another account's id under the first one's signature
    forged = genuine.replace(f"{auth.LOOPBACK_PREFIX}{fencer_id}.", f"{auth.LOOPBACK_PREFIX}99.")
    unsigned = f"{claims}.{'0' * 64}"
    monkeypatch.setattr(time, "time", lambda: 10.0)
    stale = auth.mint_loopback_credential(fencer_id, None)
    monkeypatch.undo()

    for credential in (forged, unsigned, stale):
        response = client.get("/api/tournaments/cup", headers=bearer(credential))
        assert response.status_code == 401, credential
        assert response.json()["detail"] == "invalid_token"


def test_a_token_is_not_taken_for_a_loopback_credential(client, auth_headers):
    organizer = auth_headers()
    token = make_token(client, organizer)

    response = client.get(
        "/api/tournaments", headers=bearer(auth.LOOPBACK_PREFIX + token.removeprefix("hsq_pat_"))
    )

    assert response.status_code == 401


# ---------------------------------------------------------------- path parameters


@pytest.mark.parametrize("segment", ["%2E%2E", "%2E", "..%2F..", "%1F", "a%3Fb%3Dc", "%23x"])
def test_a_path_parameter_stays_one_segment_of_the_console_path(client, auth_headers, segment):
    """Starlette decodes a parameter before v1 sees it; interpolated as it is,
    `..` would climb out of the discipline to the tournament itself, and a
    DELETE through it remove what v1 withholds. Each one is refused as the
    discipline it names, and the tournament stays."""
    organizer = auth_headers()
    token = v1_token(client, organizer)
    create(client, token)

    deleted = client.delete(f"{V1}/tournaments/cup/disciplines/{segment}", headers=token)

    assert deleted.status_code in {404, 405}, deleted.text
    assert client.get(f"{V1}/tournaments/cup", headers=token).status_code == 200


def test_a_path_the_mount_cannot_match_is_refused_in_the_envelope(client, auth_headers):
    """An encoded line break stops Starlette's mount pattern, so the root's
    router refuses the path; under `/api/v1` it still answers v1's envelope,
    and elsewhere the console's own shape."""
    organizer = auth_headers()
    token = v1_token(client, organizer)
    create(client, token)

    under_v1 = client.delete(f"{V1}/tournaments/cup/disciplines/a%0Ab", headers=token)
    elsewhere = client.get("/api/nowhere", headers=organizer)

    assert (under_v1.status_code, codes(under_v1)) == (404, ["not_found"])
    assert elsewhere.status_code == 404
    assert elsewhere.json() == {"detail": "Not Found"}

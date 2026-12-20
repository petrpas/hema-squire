"""Where a personal access token is admitted, and how far it reaches (spec
api-tokens): refused by every route that does not declare it, held to the meet
of its grant and the account's console access where one does, counted per
token, and its writes recorded."""

import re

import pytest
from fastapi.dependencies.models import Dependant
from fastapi.routing import APIRoute, iter_route_contexts
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import auth, ratelimit
from app.config import settings
from app.main import app
from app.models import ApiTokenActivity, Fencer, Role, Tournament
from tests.api_token_support import (
    CREATE_PROBE,
    SETUP_PROBE,
    bearer,
    make_token,
    make_tournament,
)

DATA_PROBE_CUP = "/api/test-probe/cup/data"
SETUP_PROBE_CUP = SETUP_PROBE.format(slug="cup")


def _reads_bearer(dependant: Dependant) -> bool:
    return any(
        dependency.call is auth._bearer or _reads_bearer(dependency)  # noqa: SLF001
        for dependency in dependant.dependencies
    )


def _concrete(path: str) -> str:
    """A path that reaches the route's own checks: the tournament exists, so
    a route that looks it up before the credential does not stop at 404."""
    return re.sub(r"\{[^}]+\}", "1", path.replace("{slug}", "cup"))


def test_every_existing_route_refuses_a_token(client, auth_headers):
    """The allow-list holds by construction: every route that reads a
    credential at all answers a valid token with `token_not_accepted`, the
    password, the address, deletion and the team among them, whatever the
    token may do. The tournament exists, so no route stops at its own 404
    before the credential is read. These are the console's routes: v1 is an
    application mounted apart, not among them, and reaches them only through
    its loopback credential (design add-public-api-v1 D2)."""
    organizer = auth_headers()
    make_tournament(client, organizer)
    headers = bearer(make_token(client, organizer, setup="write", data="write"))
    checked = 0
    answered = []
    # FastAPI keeps an included router as one lazy entry of `app.routes`; the
    # contexts are the routes as served, each with its full path
    for context in iter_route_contexts(app.routes):
        route = context.route
        if not isinstance(route, APIRoute) or not _reads_bearer(route.dependant):
            continue
        # an APIRoute's context always carries its path
        assert context.path is not None
        for method in context.methods or ():
            response = client.request(method, _concrete(context.path), headers=headers)
            checked += 1
            if response.status_code != 401 or response.json()["detail"] != "token_not_accepted":
                answered.append(f"{method} {context.path} -> {response.status_code}")
    assert answered == []
    assert checked > 100


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("POST", "/api/account/password"),
        ("PATCH", "/api/account"),
        ("POST", "/api/account/email"),
        ("POST", "/api/account/deletion"),
        ("POST", "/api/account/tokens"),
        ("GET", "/api/account/tokens"),
        ("POST", "/api/tournaments/cup/team"),
    ],
)
def test_account_routes_refuse_a_token(client, auth_headers, method, path):
    organizer = auth_headers()
    make_tournament(client, organizer)
    token = make_token(client, organizer, setup="write", data="write")
    response = client.request(method, path, json={}, headers=bearer(token))
    assert response.status_code == 401
    assert response.json()["detail"] == "token_not_accepted"


def test_a_route_that_declares_tokens_takes_a_session_too(client, auth_headers, probe):
    organizer = auth_headers()
    make_tournament(client, organizer)
    assert client.post(SETUP_PROBE_CUP, headers=organizer).status_code == 200


def test_read_does_not_write(client, auth_headers, probe):
    organizer = auth_headers()
    make_tournament(client, organizer)
    reader = bearer(make_token(client, organizer, setup="read", data="read"))
    assert client.get(SETUP_PROBE_CUP, headers=reader).status_code == 200
    refused = client.post(SETUP_PROBE_CUP, headers=reader)
    assert refused.status_code == 403
    assert refused.json()["detail"] == {
        "code": "token_permission_missing",
        "area": "setup",
        "level": "write",
    }


def test_write_includes_read_and_areas_stay_apart(client, auth_headers, probe):
    organizer = auth_headers()
    make_tournament(client, organizer)
    writer = bearer(make_token(client, organizer, setup="write", data="off"))
    assert client.post(SETUP_PROBE_CUP, headers=writer).status_code == 200
    assert client.get(SETUP_PROBE_CUP, headers=writer).status_code == 200
    data = client.post(DATA_PROBE_CUP, headers=writer)
    assert data.status_code == 403
    assert data.json()["detail"]["area"] == "data"


def test_a_token_never_exceeds_its_account(client, auth_headers, probe):
    owner = auth_headers()
    make_tournament(client, owner)
    stranger = auth_headers(email="stranger@example.com", name="Stranger")
    token = bearer(make_token(client, stranger, setup="write", data="write"))
    refused = client.post(SETUP_PROBE_CUP, headers=token)
    assert refused.status_code == 403
    assert refused.json()["detail"] == "not_an_organizer"


def test_a_token_follows_the_account_off_a_team(client, auth_headers, engine, probe):
    owner = auth_headers()
    make_tournament(client, owner)
    helper = auth_headers(email="helper@example.com", name="Helper")
    added = client.post(
        "/api/tournaments/cup/team", json={"email": "helper@example.com"}, headers=owner
    )
    assert added.status_code == 201, added.text
    token = bearer(make_token(client, helper))
    assert client.post(SETUP_PROBE_CUP, headers=token).status_code == 200

    with Session(engine) as session:
        helper_id = session.scalar(select(Fencer.id).where(Fencer.email == "helper@example.com"))
    removed = client.delete(f"/api/tournaments/cup/team/{helper_id}", headers=owner)
    assert removed.status_code == 204, removed.text
    refused = client.post(SETUP_PROBE_CUP, headers=token)
    assert refused.status_code == 403
    assert refused.json()["detail"] == "not_an_organizer"


def test_an_owner_owing_the_terms_is_refused(client, auth_headers, engine, probe):
    owner = auth_headers()
    make_tournament(client, owner)
    token = bearer(make_token(client, owner))
    with Session(engine) as session:
        fencer = session.scalars(
            select(Fencer).where(Fencer.email == "organizer@example.com")
        ).one()
        fencer.organizer_terms_version = "2000-01-01"
        session.commit()
    refused = client.post(SETUP_PROBE_CUP, headers=token)
    assert refused.status_code == 403
    assert refused.json()["detail"] == "organizer_terms_due"


def test_a_tournament_made_later_is_covered(client, auth_headers, probe):
    organizer = auth_headers()
    token = bearer(make_token(client, organizer))
    make_tournament(client, organizer, slug="later")
    assert client.post(SETUP_PROBE.format(slug="later"), headers=token).status_code == 200


def test_creating_a_tournament_needs_setup_write_and_the_role(client, auth_headers, engine, probe):
    organizer = auth_headers()
    writer = bearer(make_token(client, organizer, setup="write", name="w"))
    reader = bearer(make_token(client, organizer, setup="read", data="write", name="r"))
    assert client.post(CREATE_PROBE, headers=writer).status_code == 200
    refused = client.post(CREATE_PROBE, headers=reader)
    assert refused.status_code == 403
    assert refused.json()["detail"]["code"] == "token_permission_missing"

    with Session(engine) as session:
        fencer = session.scalars(
            select(Fencer).where(Fencer.email == "organizer@example.com")
        ).one()
        fencer.role = Role.FENCER
        session.commit()
    demoted = client.post(CREATE_PROBE, headers=writer)
    assert demoted.status_code == 403
    assert demoted.json()["detail"] == "insufficient_role"


@pytest.fixture
def token_limits(monkeypatch):
    monkeypatch.setattr(settings, "rate_limit_enabled", True)
    ratelimit.reset_token_limits()
    yield
    ratelimit.reset_token_limits()


def test_the_rate_limit_is_per_token(client, auth_headers, probe, token_limits):
    """Both tokens come from the one test client's address: one running out
    leaves the other served."""
    organizer = auth_headers()
    make_tournament(client, organizer)
    busy = bearer(make_token(client, organizer, name="busy"))
    quiet = bearer(make_token(client, organizer, name="quiet"))
    for _ in range(120):
        assert client.get(SETUP_PROBE_CUP, headers=busy).status_code == 200
    refused = client.get(SETUP_PROBE_CUP, headers=busy)
    assert refused.status_code == 429
    assert refused.json()["detail"] == "rate_limited"
    assert client.get(SETUP_PROBE_CUP, headers=quiet).status_code == 200


def test_a_write_leaves_a_line_and_a_read_none(client, auth_headers, engine, probe):
    organizer = auth_headers()
    make_tournament(client, organizer)
    token = bearer(make_token(client, organizer, setup="write", data="read"))
    assert client.get(SETUP_PROBE_CUP, headers=token).status_code == 200
    with Session(engine) as session:
        assert session.scalars(select(ApiTokenActivity)).all() == []

    assert client.post(SETUP_PROBE_CUP, headers=token).status_code == 200
    assert client.post(DATA_PROBE_CUP, headers=token).status_code == 403
    with Session(engine) as session:
        cup_id = session.scalar(select(Tournament.id).where(Tournament.slug == "cup"))
        lines = session.scalars(select(ApiTokenActivity).order_by(ApiTokenActivity.id)).all()
        assert [(line.method, line.path, line.status, line.tournament_id) for line in lines] == [
            ("POST", SETUP_PROBE, 200, cup_id),
            ("POST", "/api/test-probe/{slug}/data", 403, cup_id),
        ]

    listed = client.get("/api/account/tokens", headers=organizer).json()
    assert listed[0]["last_used_at"] is not None
    assert [line["status"] for line in listed[0]["activity"]] == [403, 200]
    assert listed[0]["activity"][0]["tournament"] == "Cup"


def test_a_session_write_leaves_no_line(client, auth_headers, engine, probe):
    organizer = auth_headers()
    make_tournament(client, organizer)
    assert client.post(SETUP_PROBE_CUP, headers=organizer).status_code == 200
    with Session(engine) as session:
        assert session.scalars(select(ApiTokenActivity)).all() == []

"""Making, listing and ending personal access tokens, and their retention
(spec api-tokens, profile-page, data-retention)."""

import hashlib
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import account_deletion, retention
from app.models import (
    ApiToken,
    ApiTokenActivity,
    ApiTokenGrant,
    Fencer,
    OutgoingMail,
    Role,
    TokenArea,
    TokenLevel,
)
from app.outgoing import QueuedMailer
from tests.api_token_support import (
    PASSWORD,
    SETUP_PROBE,
    backdate_tokens,
    bearer,
    create_token,
    expire_tokens,
    make_token,
    make_tournament,
    tokens_of,
)
from tests.conftest import change_email

EMAIL = "organizer@example.com"
PROBE = SETUP_PROBE.format(slug="cup")


def token_mail(engine) -> list[OutgoingMail]:
    with Session(engine) as session:
        return list(
            session.scalars(select(OutgoingMail).where(OutgoingMail.subject.contains("API")))
        )


# ------------------------------------------------------------------ creation


def test_creation_returns_the_token_once_and_keeps_only_its_digest(client, auth_headers, engine):
    organizer = auth_headers()
    response = create_token(client, organizer, setup="write", data="read", name="CI")
    assert response.status_code == 201, response.text
    token = response.json()["token"]
    assert token.startswith("hsq_pat_")
    assert len(token) == len("hsq_pat_") + 43

    [stored] = tokens_of(engine, EMAIL)
    assert stored.token_hash == hashlib.sha256(token.encode()).hexdigest()
    assert stored.hint == token[-4:]
    assert (stored.expires_at - stored.created_at).days == 90

    listed = client.get("/api/account/tokens", headers=organizer)
    assert token not in listed.text
    [row] = listed.json()
    assert row["hint"] == token[-4:]
    assert {(g["area"], g["level"]) for g in row["grants"]} == {
        ("setup", "write"),
        ("data", "read"),
    }
    assert row["ended"] is None


def test_creation_mails_a_notice_without_the_token(client, auth_headers, engine, mailbox):
    organizer = auth_headers()
    token = make_token(client, organizer, setup="write", data="off", name="Můj skript")
    [message] = [m for m in mailbox.sent if "API" in str(m["Subject"])]
    assert str(message["To"]) == EMAIL
    body = message.get_body(preferencelist=("plain",)).get_content()
    assert "Můj skript" in body
    assert "Nastavení turnajů: číst a zapisovat" in body
    assert "Data šermířů: vypnuto" in body
    assert "/profile?tab=api" in body
    assert token not in body
    assert token[8:] not in body


@pytest.fixture
def mailbox(client):
    from app.mail import get_mailer
    from app.main import app

    class Collecting:
        def __init__(self):
            self.sent = []

        def send(self, message):
            self.sent.append(message)

    collecting = Collecting()
    app.dependency_overrides[get_mailer] = lambda: collecting
    yield collecting
    app.dependency_overrides.pop(get_mailer, None)


def test_a_wrong_password_makes_nothing(client, auth_headers, engine):
    organizer = auth_headers()
    response = create_token(client, organizer, password="wrong-horse")
    assert response.status_code == 403
    assert response.json()["detail"] == "wrong_password"
    assert tokens_of(engine, EMAIL) == []
    assert token_mail(engine) == []


@pytest.mark.parametrize(
    ("levels", "code"),
    [
        ({"days": 400}, "token_validity_too_long"),
        ({"days": 45}, "token_validity_invalid"),
        ({"setup": "off", "data": "off"}, "token_without_permission"),
    ],
)
def test_creation_refusals(client, auth_headers, engine, levels, code):
    organizer = auth_headers()
    response = create_token(client, organizer, **levels)
    assert response.status_code == 422
    assert response.json()["detail"] == code
    assert tokens_of(engine, EMAIL) == []
    assert token_mail(engine) == []


@pytest.mark.parametrize("days", [30, 90, 365])
def test_the_offered_validities(client, auth_headers, engine, days):
    make_token(client, auth_headers(), days=days)
    [stored] = tokens_of(engine, EMAIL)
    assert (stored.expires_at - stored.created_at).days == days


def test_another_accounts_token_cannot_be_revoked(client, auth_headers, engine):
    make_token(client, auth_headers())
    other = auth_headers(email="other@example.com", name="Other")
    [stored] = tokens_of(engine, EMAIL)
    response = client.post(f"/api/account/tokens/{stored.id}/revoke", headers=other)
    assert response.status_code == 404
    assert tokens_of(engine, EMAIL)[0].revoked_at is None


# ------------------------------------------------------------------- the tab


def test_the_api_tab_is_offered_to_organizers_and_holders_only(client, auth_headers, engine):
    fencer = auth_headers(email="fencer@example.com", name="Fencer", role=Role.FENCER)
    assert client.get("/api/account", headers=fencer).json()["api_tab"] is False
    organizer = auth_headers()
    assert client.get("/api/account", headers=organizer).json()["api_tab"] is True

    # a fencer who still holds a token, made while they were an organizer
    with Session(engine) as session:
        account = session.scalars(select(Fencer).where(Fencer.email == EMAIL)).one()
        account.role = Role.FENCER
        session.commit()
    assert client.get("/api/account", headers=organizer).json()["api_tab"] is False
    with Session(engine) as session:
        account = session.scalars(select(Fencer).where(Fencer.email == EMAIL)).one()
        account.role = Role.ORGANIZER
        session.commit()
    make_token(client, organizer)
    with Session(engine) as session:
        account = session.scalars(select(Fencer).where(Fencer.email == EMAIL)).one()
        account.role = Role.FENCER
        session.commit()
    assert client.get("/api/account", headers=organizer).json()["api_tab"] is True


def test_a_team_seat_offers_the_tab(client, auth_headers):
    owner = auth_headers()
    make_tournament(client, owner)
    helper = auth_headers(email="helper@example.com", name="Helper", role=Role.FENCER)
    client.post("/api/tournaments/cup/team", json={"email": "helper@example.com"}, headers=owner)
    assert client.get("/api/account", headers=helper).json()["api_tab"] is True


# ---------------------------------------------------------------- how it ends


@pytest.fixture
def live(client, auth_headers, probe):
    organizer = auth_headers()
    make_tournament(client, organizer)
    token = bearer(make_token(client, organizer))
    assert client.get(PROBE, headers=token).status_code == 200
    return organizer, token


def ended(client, organizer) -> list[str | None]:
    return [row["ended"] for row in client.get("/api/account/tokens", headers=organizer).json()]


def test_revocation_ends_it_from_the_next_request(client, engine, live):
    organizer, token = live
    [stored] = tokens_of(engine, EMAIL)
    revoked = client.post(f"/api/account/tokens/{stored.id}/revoke", headers=organizer)
    assert revoked.status_code == 200
    assert revoked.json()["ended"] == "revoked"
    refused = client.get(PROBE, headers=token)
    assert refused.status_code == 401
    assert refused.json()["detail"] == "invalid_token"


def test_expiry(client, engine, live):
    organizer, token = live
    expire_tokens(engine)
    refused = client.get(PROBE, headers=token)
    assert refused.status_code == 401
    assert refused.json()["detail"] == "token_expired"
    assert ended(client, organizer) == ["expired"]


def test_a_password_change_ends_earlier_tokens_and_not_later_ones(client, engine, live):
    organizer, token = live
    backdate_tokens(engine, EMAIL)
    changed = client.post(
        "/api/account/password",
        json={"current_password": PASSWORD, "new_password": "new-horse-battery"},
        headers=organizer,
    )
    assert changed.status_code == 200, changed.text
    session = {"Authorization": f"Bearer {changed.json()['token']}"}
    refused = client.get(PROBE, headers=token)
    assert refused.status_code == 401
    assert refused.json()["detail"] == "invalid_token"
    assert ended(client, session) == ["signed_out"]

    later = client.post(
        "/api/account/tokens",
        json={
            "name": "later",
            "validity_days": 30,
            "setup": "write",
            "data": "off",
            "password": "new-horse-battery",
        },
        headers=session,
    )
    assert later.status_code == 201, later.text
    assert client.get(PROBE, headers=bearer(later.json()["token"])).status_code == 200


def test_a_reset_ends_every_token(client, auth_headers, engine, probe, mailbox):
    organizer = auth_headers()
    make_tournament(client, organizer)
    first = bearer(make_token(client, organizer, name="one"))
    second = bearer(make_token(client, organizer, name="two"))
    backdate_tokens(engine, EMAIL)
    asked = client.post("/api/auth/password-reset", json={"email": EMAIL})
    assert asked.status_code == 202, asked.text
    body = mailbox.sent[-1].get_body(preferencelist=("plain",)).get_content()
    key = body.split("/reset#", 1)[1].split()[0]
    confirmed = client.post(
        "/api/auth/password-reset/confirm", json={"key": key, "password": "new-horse-battery"}
    )
    assert confirmed.status_code == 200, confirmed.text
    for token in (first, second):
        assert client.get(PROBE, headers=token).status_code == 401
    session = {"Authorization": f"Bearer {confirmed.json()['token']}"}
    assert ended(client, session) == ["signed_out", "signed_out"]


def test_an_address_change_ends_tokens(client, engine, live):
    organizer, token = live
    backdate_tokens(engine, EMAIL)
    change_email(client, organizer, "new@example.com")
    refused = client.get(PROBE, headers=token)
    assert refused.status_code == 401
    assert refused.json()["detail"] == "invalid_token"


def test_an_executed_deletion_removes_the_tokens(client, auth_headers, engine, probe):
    owner = auth_headers()
    make_tournament(client, owner)
    helper = auth_headers(email="helper@example.com", name="Helper")
    client.post("/api/tournaments/cup/team", json={"email": "helper@example.com"}, headers=owner)
    token = bearer(make_token(client, helper))
    assert client.post(PROBE, headers=token).status_code == 200

    with Session(engine) as session:
        fencer = session.scalars(select(Fencer).where(Fencer.email == "helper@example.com")).one()
        assert account_deletion.execute(session, fencer, QueuedMailer(session))
        session.commit()
        assert session.scalars(select(ApiToken)).all() == []
        assert session.scalars(select(ApiTokenGrant)).all() == []
        assert session.scalars(select(ApiTokenActivity)).all() == []
    assert client.get(PROBE, headers=token).status_code == 401


# ----------------------------------------------------------------- retention


def _token(session: Session, fencer_id: int, name: str, **moments) -> ApiToken:
    now = datetime.now(UTC)
    token = ApiToken(
        fencer_id=fencer_id,
        name=name,
        token_hash=hashlib.sha256(name.encode()).hexdigest(),
        hint="abcd",
        created_at=moments.get("created_at", now - timedelta(days=200)),
        expires_at=moments.get("expires_at", now + timedelta(days=100)),
        revoked_at=moments.get("revoked_at"),
    )
    token.grants.append(ApiTokenGrant(area=TokenArea.SETUP, level=TokenLevel.READ))
    session.add(token)
    session.flush()
    return token


def _write(session: Session, token: ApiToken, days_ago: int) -> None:
    session.add(
        ApiTokenActivity(
            token_id=token.id,
            method="PATCH",
            path="/x",
            status=200,
            at=datetime.now(UTC) - timedelta(days=days_ago),
        )
    )


def test_retention_takes_old_writes_and_tokens_ended_long_ago(client, auth_headers, engine):
    auth_headers()
    now = datetime.now(UTC)
    with Session(engine) as session:
        fencer_id = session.scalars(select(Fencer.id).where(Fencer.email == EMAIL)).one()
        live = _token(session, fencer_id, "live")
        _write(session, live, 91)
        _write(session, live, 89)
        expired = _token(session, fencer_id, "expired", expires_at=now - timedelta(days=91))
        _write(session, expired, 89)
        revoked = _token(session, fencer_id, "revoked", revoked_at=now - timedelta(days=91))
        recent = _token(session, fencer_id, "recent", revoked_at=now - timedelta(days=30))
        live_id, recent_id = live.id, recent.id
        del expired, revoked
        session.commit()

        counts = retention.prune_by_age(session, now)
        session.commit()

        assert {t.id for t in session.scalars(select(ApiToken))} == {live_id, recent_id}
        assert {g.token_id for g in session.scalars(select(ApiTokenGrant))} == {live_id, recent_id}
        lines = session.scalars(select(ApiTokenActivity)).all()
        # the live token's write of 89 days ago, and nothing else
        assert [line.token_id for line in lines] == [live_id]
        assert lines[0].at.replace(tzinfo=UTC) > now - timedelta(days=90)
        assert counts["tokens"] == 2

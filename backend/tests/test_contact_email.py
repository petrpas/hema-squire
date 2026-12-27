"""Where a reply to a tournament's messages goes (specs tournament-contact-email
and outgoing-mail, A reply to a registration message reaches the organizer)."""

import dataclasses
import email
import email.policy
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import emails
from app.config import settings
from app.i18n import t
from app.mail import build_message, get_mailer
from app.main import app
from app.models import Fencer, PendingContactEmail, Role, Tournament
from app.substitution import Identity, Prepared
from tests.conftest import change_email
from tests.test_mail_content import (
    CollectingMailer,
    body,
    register,
    the_registration,
    tournament,
)
from tests.test_mail_language import TOURNAMENT_SENDS, _send

OWNER = "organizer@example.com"
CLUB = "info@klub.cz"
URL = "/api/tournaments/cup/contact-email"


@pytest.fixture
def mailbox():
    mailer = CollectingMailer()
    app.dependency_overrides[get_mailer] = lambda: mailer
    yield mailer
    app.dependency_overrides.pop(get_mailer, None)


@pytest.fixture
def owner(client, auth_headers):
    headers = auth_headers(email=OWNER)
    created = client.post(
        "/api/tournaments",
        json={"slug": "cup", "display_name": "Cup", "date": "2099-12-05"},
        headers=headers,
    )
    assert created.status_code == 201, created.text
    return headers


def in_force(engine) -> str | None:
    with Session(engine) as session:
        return emails.contact_address(session.scalars(select(Tournament)).one())


def ask(client, headers, address=CLUB):
    return client.put(URL, json={"email": address}, headers=headers)


def key_of(message) -> str:
    return body(message).split("/confirm-contact#", 1)[1].split()[0]


def confirm(client, key):
    return client.post("/api/contact-email/confirm", json={"key": key})


def set_address(client, headers, mailbox, address=CLUB) -> None:
    assert ask(client, headers, address).status_code == 200
    assert confirm(client, key_of(mailbox.sent[-1])).status_code == 200


def add_helper(client, auth_headers, owner) -> dict:
    helper = auth_headers(email="helper@example.com", name="Helper")
    added = client.post(
        "/api/tournaments/cup/team", json={"email": "helper@example.com"}, headers=owner
    )
    assert added.status_code == 201, added.text
    return helper


def transfer(client, owner):
    moved = client.post(
        "/api/tournaments/cup/transfer-ownership",
        json={"email": "helper@example.com"},
        headers=owner,
    )
    assert moved.status_code == 200, moved.text


# --- the default ------------------------------------------------------------


def test_a_new_tournament_has_its_creators_address(client, owner):
    assert client.get(URL, headers=owner).json() == {
        "email": OWNER,
        "is_default": True,
        "pending": None,
    }


def test_the_default_follows_a_transfer_and_an_address_change(client, auth_headers, owner, engine):
    helper = add_helper(client, auth_headers, owner)
    transfer(client, owner)
    assert in_force(engine) == "helper@example.com"
    change_email(client, helper, "moved@example.com")
    assert in_force(engine) == "moved@example.com"


def test_a_set_address_survives_a_transfer(client, auth_headers, owner, engine, mailbox):
    add_helper(client, auth_headers, owner)
    set_address(client, owner, mailbox)
    transfer(client, owner)
    assert in_force(engine) == CLUB


def test_an_ownerless_tournament_has_no_contact_address():
    assert emails.contact_address(Tournament(display_name="Cup")) is None
    assert emails.contact_address(Tournament(owner=Fencer(email=None))) is None


# --- setting another --------------------------------------------------------


def test_another_address_waits_for_its_mailbox(client, owner, engine, mailbox):
    asked = ask(client, owner)
    assert asked.json() == {"email": OWNER, "is_default": True, "pending": CLUB}
    (link,) = mailbox.sent
    assert link["To"] == CLUB
    assert "Cup" in body(link)

    # inspecting, as a mail scanner might, changes nothing and spends nothing
    key = key_of(link)
    for _ in range(2):
        seen = client.post("/api/contact-email/inspect", json={"key": key})
        assert seen.json() == {"email": CLUB, "tournament": "Cup"}
    assert in_force(engine) == OWNER

    assert confirm(client, key).json() == {"email": CLUB, "tournament": "Cup"}
    assert client.get(URL, headers=owner).json() == {
        "email": CLUB,
        "is_default": False,
        "pending": None,
    }
    # used
    assert confirm(client, key).status_code == 410


def test_a_newer_request_ends_the_earlier_link(client, owner, engine, mailbox):
    ask(client, owner)
    ask(client, owner, "second@klub.cz")
    first, second = (key_of(message) for message in mailbox.sent)
    assert confirm(client, first).status_code == 410
    assert in_force(engine) == OWNER
    assert confirm(client, second).status_code == 200
    assert in_force(engine) == "second@klub.cz"


def test_an_expired_link_is_dead_and_no_longer_pending(client, owner, engine, mailbox):
    ask(client, owner)
    with Session(engine) as session:
        pending = session.scalars(select(PendingContactEmail)).one()
        pending.expires_at = datetime.now(UTC) - timedelta(minutes=1)
        session.commit()
    key = key_of(mailbox.sent[-1])
    assert client.post("/api/contact-email/inspect", json={"key": key}).status_code == 410
    assert confirm(client, key).status_code == 410
    assert in_force(engine) == OWNER
    assert client.get(URL, headers=owner).json()["pending"] is None


@pytest.mark.parametrize("by_admin", [False, True])
def test_a_change_of_owner_ends_the_link(client, auth_headers, owner, engine, mailbox, by_admin):
    add_helper(client, auth_headers, owner)
    ask(client, owner)
    key = key_of(mailbox.sent[-1])
    if by_admin:
        admin = auth_headers(email="admin@example.com", name="Admin", role=Role.ADMIN)
        assigned = client.post(
            "/api/tournaments/cup/assign-owner",
            json={"email": "helper@example.com"},
            headers=admin,
        )
        assert assigned.status_code == 200, assigned.text
    else:
        transfer(client, owner)
    assert confirm(client, key).status_code == 410
    assert in_force(engine) == "helper@example.com"


@pytest.mark.parametrize("by_typing_it", [False, True])
def test_returning_to_the_owners_address_is_immediate(client, owner, engine, mailbox, by_typing_it):
    set_address(client, owner, mailbox)
    ask(client, owner, "other@klub.cz")
    key = key_of(mailbox.sent[-1])
    mailed = len(mailbox.sent)

    back = ask(client, owner, OWNER.upper()) if by_typing_it else client.delete(URL, headers=owner)
    assert back.json() == {"email": OWNER, "is_default": True, "pending": None}
    assert len(mailbox.sent) == mailed
    assert confirm(client, key).status_code == 410


@pytest.mark.parametrize("address", ["NoReply@squire.example", "cup@mail.hemasquire.eu"])
def test_squires_own_address_is_refused(client, owner, mailbox, monkeypatch, address):
    monkeypatch.setattr(settings, "email_sender", "noreply@squire.example")
    refused = ask(client, owner, address)
    assert refused.status_code == 422
    assert refused.json()["detail"] == "contact_email_is_squires"
    assert mailbox.sent == []


def test_a_team_member_is_refused(client, auth_headers, owner, engine, mailbox):
    helper = add_helper(client, auth_headers, owner)
    assert client.get(URL, headers=helper).status_code == 403
    assert ask(client, helper).status_code == 403
    assert client.delete(URL, headers=helper).status_code == 403
    assert mailbox.sent == []


# --- the messages -----------------------------------------------------------


def _received(message):
    """The message as its recipient's mail system parses it."""
    return email.message_from_bytes(bytes(message), policy=email.policy.default)


def test_a_tournaments_name_is_the_sender_whatever_it_holds():
    message = _received(
        build_message(
            "jan@example.com",
            "noreply@hemasquire.eu",
            "s",
            "b",
            reply_to=CLUB,
            sender_name="Šermířský turnaj, Brno\r\nBcc: x@example.com",
        )
    )
    (sender,) = message["From"].addresses
    assert sender.addr_spec == "noreply@hemasquire.eu"
    assert sender.display_name == "Šermířský turnaj, Brno Bcc: x@example.com"
    assert message["Bcc"] is None
    assert message["Reply-To"] == CLUB


def _answers_to(message, address: str) -> None:
    assert message["Reply-To"] == address
    assert _received(message)["From"].addresses[0].display_name == "Cup"
    assert message["Auto-Submitted"] == "auto-generated"


@pytest.mark.parametrize("name", TOURNAMENT_SENDS)
def test_every_registration_message_is_answered_to_the_organizer(
    client, auth_headers, mailbox, name
):
    tournament(client, auth_headers(email=OWNER))
    register(client, auth_headers(email="jan@example.com", name="Jan"))
    registration = the_registration()

    for language in ("cs", "en"):
        for message in _send(name, registration, language):
            _answers_to(message, OWNER)
            assert t("email.replyReachesOrganizer", language) in body(message)

    # with neither an address nor an owner, nothing promises a reply
    registration.tournament.owner = None
    for message in _send(name, registration, "en"):
        assert message["Reply-To"] is None
        assert t("email.replyReachesOrganizer", "en") not in body(message)


def test_the_departing_fencer_can_answer_too(client, auth_headers, mailbox):
    tournament(client, auth_headers(email=OWNER))
    register(client, auth_headers(email="jan@example.com", name="Jan"))
    registration = the_registration()
    registration.tournament.contact_email = CLUB
    prepared = Prepared(
        substitute=registration.fencer,
        contact=None,
        previous=dataclasses.replace(
            Identity(name="Old", hr_id=None, nationality=None, club=None, email=None),
            email="old@example.com",
        ),
        registration=registration,
    )
    mailer = CollectingMailer()
    emails.send_substitution(mailer, registration.tournament, prepared)
    (departed,) = [message for message in mailer.sent if message["To"] == "old@example.com"]
    _answers_to(departed, CLUB)
    assert t("email.replyReachesOrganizer", "cs") in body(departed)


def test_other_mail_names_no_contact_address(client, owner, mailbox):
    ask(client, owner)
    client.post("/api/auth/password-reset", json={"email": OWNER})
    assert len(mailbox.sent) == 2
    for message in mailbox.sent:
        assert message["Reply-To"] is None
        assert message["Auto-Submitted"] == "auto-generated"

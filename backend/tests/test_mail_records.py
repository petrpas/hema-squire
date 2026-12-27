"""What is kept of a message about a registration (spec outgoing-mail, A
registration message leaves a readable record)."""

import inspect

import pytest
from sqlalchemy import select

from app import emails
from app.config import settings
from app.i18n import t
from app.mail import get_mailer
from app.main import app
from app.models import MailRecord, OutgoingMail, Registration
from app.outgoing import QueuedMailer
from tests.test_guest_registration import guest_register, setup
from tests.test_mail_content import CollectingMailer, body, db_session, register, tournament
from tests.test_mail_language import ACCOUNT_MAIL, TOURNAMENT_SENDS, _arguments


@pytest.fixture
def mailbox():
    mailer = CollectingMailer()
    app.dependency_overrides[get_mailer] = lambda: mailer
    yield mailer
    app.dependency_overrides.pop(get_mailer, None)


def queue(name: str, session, registration: Registration) -> list[OutgoingMail]:
    """What the named send leaves in the queue, handed the queue's own mailer."""
    mailer = QueuedMailer(session)
    supplied = _arguments(CollectingMailer(), registration) | {"mailer": mailer}
    function = getattr(emails, name)
    function(
        **{
            parameter: supplied[parameter]
            for parameter, spec in inspect.signature(function).parameters.items()
            if spec.default is inspect.Parameter.empty
        }
    )
    session.commit()
    return mailer.queued


@pytest.mark.parametrize("name", TOURNAMENT_SENDS)
def test_every_registration_send_leaves_one_record(client, auth_headers, mailbox, name):
    tournament(client, auth_headers())
    register(client, auth_headers(email="jan@example.com", name="Jan"))
    session = db_session()
    registration = session.scalars(select(Registration)).one()

    [row] = queue(name, session, registration)

    record = row.record
    assert record is not None
    assert record.tournament_id == registration.tournament_id
    assert record.registration_id == registration.id
    assert (record.recipient, record.subject) == (row.recipient, row.subject)
    assert t(
        "email.tournamentLink", "cs", link=emails.tournament_link(registration.tournament)
    ) in (record.text)


def test_account_mail_leaves_none(client, auth_headers, mailbox):
    """Signing up, asking for a reset and changing a password all write."""
    me = auth_headers(email="jan@example.com", name="Jan")
    client.post("/api/auth/password-reset", json={"email": "jan@example.com"})
    client.post(
        "/api/account/password",
        json={"current_password": "correct-horse", "new_password": "battery-staple"},
        headers=me,
    )
    session = db_session()
    assert len(list(session.scalars(select(OutgoingMail)))) >= 3
    assert list(session.scalars(select(MailRecord))) == []
    # and every send that is not a registration's is one the enumeration names
    assert not set(TOURNAMENT_SENDS) & ACCOUNT_MAIL


@pytest.mark.parametrize("language", ["cs", "en"])
@pytest.mark.parametrize("name", [n for n in TOURNAMENT_SENDS if n != "send_substitution"])
def test_no_record_of_a_guests_message_holds_the_link(
    client, auth_headers, mailbox, name, language
):
    setup(client, auth_headers())
    key = guest_register(client).json()["manage_key"]
    session = db_session()
    registration = session.scalars(select(Registration)).one()
    registration.fencer.language = language

    [row] = queue(name, session, registration)

    # the message itself carries it, or the test would prove nothing
    assert row.raw is not None
    assert row.record is not None
    assert t("email.manageLinkWithheld", language) in row.record.text
    for secret in (key, "manage#"):
        assert secret not in row.record.text
        assert secret not in row.record.subject


def test_a_guests_record_holds_no_link_before_or_after_delivery(client, auth_headers, mailbox):
    setup(client, auth_headers())
    key = guest_register(client).json()["manage_key"]
    assert key in body(mailbox.sent[-1])

    records = list(db_session().scalars(select(MailRecord)))

    assert records
    assert all(record.sent_at is not None for record in records)
    assert all(key not in record.text for record in records)


def test_the_departed_fencers_record_mentions_no_link(client, auth_headers, mailbox):
    """Their message carried none: the seat's link is its new holder's."""
    organizer = auth_headers()
    setup(client, organizer)
    guest_register(client)
    target = client.get("/api/tournaments/cup/sheet", headers=organizer).json()["rows"][0]["id"]
    response = client.post(
        "/api/tournaments/cup/rules",
        json={
            "phase": "fencers",
            "kind": "row_substitute",
            "target": target,
            "payload": {"name": "Petr Náhradník", "email": "petr@example.com"},
        },
        headers=organizer,
    )
    assert response.status_code == 201, response.text

    departed = list(
        db_session().scalars(select(MailRecord).where(MailRecord.recipient == "jana@example.com"))
    )[-1]
    assert "Petr Náhradník" in departed.text
    assert t("email.manageLinkWithheld", "cs") not in departed.text


def test_attachments_are_kept_by_name(client, auth_headers, mailbox):
    tournament(client, auth_headers(), bank_account="CZ6508000000192000145399")
    register(client, auth_headers(email="jan@example.com", name="Jan"))

    record = db_session().scalars(select(MailRecord)).one()

    sent = [part.get_filename() for part in mailbox.sent[-1].iter_attachments()]
    assert sent
    assert record.attachments == sent


def test_a_pruned_tournament_records_nothing_more(client, auth_headers, mailbox):
    """Pruning runs once, so a record made after it would never go."""
    tournament(client, auth_headers())
    register(client, auth_headers(email="jan@example.com", name="Jan"))
    session = db_session()
    registration = session.scalars(select(Registration)).one()
    registration.tournament.personal_data_pruned_at = registration.registered_at

    [row] = queue("send_payment_reminder", session, registration)

    assert row.record is None
    assert settings.email_sender.encode() in (row.raw or b"")

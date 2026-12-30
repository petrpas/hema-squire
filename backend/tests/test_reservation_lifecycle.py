"""fix-reservation-lifecycle: re-registration after expiry, the amendment
endpoint, grace reinstatement in matching, the organizer's flagged-transaction
actions, and the credit journal / outstanding_cents accounting they share.

Task 9.1: neither test_registration_gating.py nor test_registrations.py
asserted a blanket 409 for an expired registration specifically (only for a
still-RESERVED double registration, which stays a 409). There was nothing to
turn into positive coverage there; that coverage is added fresh here.
"""

import io
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy import select

from app.db import get_session
from app.mail import get_mailer
from app.main import app
from app.models import (
    BankTransaction,
    PaymentEvent,
    RefundState,
    Registration,
    RegistrationState,
    Tournament,
)
from tests.conftest import (
    AcceptingFio,
    credit_registration,
    enable_payments,
    paid_at_of,
    publish,
    set_fio_token,
)

IBAN = "CZ6508000000192000145399"


class CollectingMailer:
    def __init__(self):
        self.sent = []

    def send(self, message):
        self.sent.append(message)

    def to(self, address):
        return [m for m in self.sent if m["To"] == address]


class FakeFio(AcceptingFio):
    """A bank whose feed the test fills in. Accepts every token, like the
    suite's default, so recording one exercises the endpoint without reaching
    Fio."""

    def __init__(self):
        self.transactions = []

    def fetch(self, token, date_from, date_to):
        return self.transactions


@pytest.fixture
def mailbox():
    mailer = CollectingMailer()
    app.dependency_overrides[get_mailer] = lambda: mailer
    yield mailer
    app.dependency_overrides.pop(get_mailer, None)


@pytest.fixture
def fio():
    from app.bank import get_fio_client

    client = FakeFio()
    app.dependency_overrides[get_fio_client] = lambda: client
    yield client
    app.dependency_overrides.pop(get_fio_client, None)


def db_session():
    return next(app.dependency_overrides[get_session]())


def setup_tournament(client, organizer, capacity=10, **patch):
    client.post(
        "/api/tournaments",
        json={"slug": "cup", "display_name": "Cup", "date": "2099-12-05"},
        headers=organizer,
    )
    enable_payments(client, organizer, "cup")
    base = {
        "city": "Brno",
        "organizers": [{"name": "Cup Org", "link": None}],
        "bank_account": IBAN,
    }
    client.patch("/api/tournaments/cup", json=base | patch, headers=organizer)
    set_fio_token(client, organizer, "cup")
    client.post(
        "/api/tournaments/cup/disciplines",
        json={"slug": "LS", "weapon": "LS", "capacity": capacity, "fee": 1000},
        headers=organizer,
    )
    publish(client, organizer, "cup")


def register(client, headers, **overrides):
    payload = {"disciplines": ["LS"], **overrides}
    return client.post("/api/tournaments/cup/register", json=payload, headers=headers)


def amend(client, headers, **overrides):
    payload = {"disciplines": ["LS"], **overrides}
    return client.post("/api/tournaments/cup/my-registration/amend", json=payload, headers=headers)


def registration_by_vs(vs) -> Registration:
    return db_session().scalar(select(Registration).where(Registration.vs == vs))


def expire(vs, hours_ago=1, at=None):
    """Force a registration straight to EXPIRED, `hours_ago` past its window or
    with its window closed at `at`."""
    session = db_session()
    registration = session.scalar(select(Registration).where(Registration.vs == vs))
    registration.state = RegistrationState.EXPIRED
    registration.expires_at = at or datetime.now(UTC) - timedelta(hours=hours_ago)
    session.commit()


def mark_paid(vs):
    session = db_session()
    registration = session.scalar(select(Registration).where(Registration.vs == vs))
    credit_registration(session, registration, registration.total_amount * 100)


def event_kinds(vs):
    session = db_session()
    registration = session.scalar(select(Registration).where(Registration.vs == vs))
    return [
        e.kind
        for e in session.scalars(
            select(PaymentEvent)
            .where(PaymentEvent.registration_id == registration.id)
            .order_by(PaymentEvent.id)
        ).all()
    ]


def transfer(vs, amount_czk, external_id="9001", currency="CZK"):
    from app.bank import IncomingTransaction

    return IncomingTransaction(
        external_id=external_id,
        date=datetime(2026, 7, 15).date(),
        amount_cents=amount_czk * 100,
        currency=currency,
        vs=vs,
        message=f"VS {vs}",
        payer_name="Jan Novák",
        payer_account="123/0800",
    )


def unmatched_transaction(client, organizer):
    queue = client.get("/api/tournaments/cup/payments/uncredited", headers=organizer).json()
    (flagged,) = [t for t in queue if t["status"] == "flagged"]
    return flagged


# --- 9.2 Re-registration after expiry ---------------------------------------


def test_reregistration_after_expiry_with_seat_free(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer, capacity=10)
    fencer = auth_headers(email="f1@example.com", name="F1")
    first = register(client, fencer).json()
    expire(first["vs"])

    # the blanket already_registered guard no longer blocks this
    second = register(client, fencer)
    assert second.status_code == 201, second.text
    body = second.json()
    assert body["state"] == "reserved"
    assert body["vs"] != first["vs"]  # a fresh VS every cycle
    assert body["expires_at"] is not None
    assert body["entries"][0]["is_substitute"] is False


def test_reregistration_after_expiry_into_full_discipline_queues(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer, capacity=1)
    fencer = auth_headers(email="f1@example.com", name="F1")
    first = register(client, fencer).json()
    expire(first["vs"])

    other = auth_headers(email="f2@example.com", name="F2")
    register(client, other)  # takes the only seat

    second = register(client, fencer).json()
    assert second["entries"][0]["is_substitute"] is True


def test_repeated_expiry_not_penalized(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer, capacity=10)
    fencer = auth_headers(email="f1@example.com", name="F1")
    first = register(client, fencer).json()
    expire(first["vs"])
    second = register(client, fencer).json()
    expire(second["vs"])
    third = register(client, fencer)
    assert third.status_code == 201


# --- 9.3 Reserved amendment --------------------------------------------------


def test_reserved_amendment_keeps_vs_and_window_and_recomputes_total(client, auth_headers, mailbox):
    organizer = auth_headers()
    setup_tournament(client, organizer)
    item = client.post(
        "/api/tournaments/cup/extra-items",
        json={"name": "Afterparty ticket", "category": "afterparty", "price": 300},
        headers=organizer,
    ).json()
    fencer = auth_headers(email="f1@example.com", name="F1")
    initial = register(client, fencer).json()
    mailbox.sent.clear()

    amended = amend(client, fencer, extras=[{"extra_item_id": item["id"], "qty": 1}])
    assert amended.status_code == 200, amended.text
    body = amended.json()
    assert body["vs"] == initial["vs"]
    assert body["expires_at"] == initial["expires_at"]
    assert body["total_amount"] == initial["total_amount"] + 300
    assert body["state"] == "reserved"
    assert len(mailbox.sent) == 1  # amendment confirmation reissued


# --- 9.4 Paid amendment ------------------------------------------------------


def test_paid_amendment_upward_owes_the_surcharge_and_opens_a_window_for_it(
    client, auth_headers, mailbox
):
    """A raise beyond tolerance unsettles: whether a registration is paid for
    is read from its credits against its total, and 1000 against 1300 is not
    paid. The surcharge is what it now owes, and money newly asked for gets a
    window to be paid in — without one it would carry the deadline it
    registered under, which the expiry pass would act on next tick."""
    organizer = auth_headers()
    setup_tournament(client, organizer)
    item = client.post(
        "/api/tournaments/cup/extra-items",
        json={"name": "Afterparty ticket", "category": "afterparty", "price": 300},
        headers=organizer,
    ).json()
    fencer = auth_headers(email="f1@example.com", name="F1")
    initial = register(client, fencer).json()
    mark_paid(initial["vs"])
    mailbox.sent.clear()

    amended = amend(client, fencer, extras=[{"extra_item_id": item["id"], "qty": 1}]).json()
    assert amended["state"] == "reserved"
    assert amended["total_amount"] == 1300
    assert amended["outstanding_amount"] == "300.00"
    assert amended["refund_state"] == "not_applicable"
    assert len(mailbox.sent) == 1  # surcharge instructions, not a plain confirmation
    # a fresh window, not the one it registered under
    assert amended["expires_at"] > initial["expires_at"]


def test_paid_amendment_within_tolerance_stays_paid_on_its_own_window(client, auth_headers):
    """The window opens only where the raise actually left money owing. A
    correction the tolerance absorbs settles nothing new and renews no hold."""
    organizer = auth_headers()
    setup_tournament(client, organizer, amount_tolerance_percent=50)
    item = client.post(
        "/api/tournaments/cup/extra-items",
        json={"name": "Coffee", "category": "afterparty", "price": 100},
        headers=organizer,
    ).json()
    fencer = auth_headers(email="f1@example.com", name="F1")
    initial = register(client, fencer).json()
    mark_paid(initial["vs"])

    amended = amend(client, fencer, extras=[{"extra_item_id": item["id"], "qty": 1}]).json()
    assert amended["state"] == "paid"
    assert amended["expires_at"] == initial["expires_at"]


def test_paid_amendment_downward_records_overpayment_pending_refund(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer)
    item = client.post(
        "/api/tournaments/cup/extra-items",
        json={"name": "Afterparty ticket", "category": "afterparty", "price": 300},
        headers=organizer,
    ).json()
    fencer = auth_headers(email="f1@example.com", name="F1")
    initial = register(client, fencer, extras=[{"extra_item_id": item["id"], "qty": 1}]).json()
    assert initial["total_amount"] == 1300
    mark_paid(initial["vs"])

    amended = amend(client, fencer, extras=[]).json()
    assert amended["state"] == "paid"
    assert amended["total_amount"] == 1000
    assert amended["outstanding_amount"] == "-300.00"
    assert amended["refund_state"] == "pending"


# --- 9.5 Amendment edge cases -------------------------------------------------


def test_amendment_adding_full_discipline_is_accepted_as_substitute(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer, capacity=10)
    client.post(
        "/api/tournaments/cup/disciplines",
        json={"slug": "SB", "weapon": "SB", "capacity": 1, "fee": 500},
        headers=organizer,
    )
    fencer = auth_headers(email="f1@example.com", name="F1")
    register(client, fencer, disciplines=["LS"])
    other = auth_headers(email="f2@example.com", name="F2")
    register(client, other, disciplines=["SB"])  # fills SB

    amended = amend(client, fencer, disciplines=["LS", "SB"])
    assert amended.status_code == 200, amended.text
    entries = {e["slug"]: e["is_substitute"] for e in amended.json()["entries"]}
    # the kept, still-open discipline is unaffected; only the full one queues
    assert entries == {"LS": False, "SB": True}


def test_amendment_wholly_into_the_queue_closes_the_payment_window(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer, capacity=10)
    client.post(
        "/api/tournaments/cup/disciplines",
        json={"slug": "SB", "weapon": "SB", "capacity": 1, "fee": 500},
        headers=organizer,
    )
    fencer = auth_headers(email="f1@example.com", name="F1")
    initial = register(client, fencer, disciplines=["LS"]).json()
    assert initial["expires_at"] is not None
    other = auth_headers(email="f2@example.com", name="F2")
    register(client, other, disciplines=["SB"])  # fills SB

    amended = amend(client, fencer, disciplines=["SB"])
    assert amended.status_code == 200, amended.text
    body = amended.json()
    assert [e["is_substitute"] for e in body["entries"]] == [True]
    assert body["total_amount"] == 0
    assert body["expires_at"] is None
    assert body["vs"] == initial["vs"]


def test_amendment_from_the_queue_to_a_free_seat_opens_a_payment_window(client, auth_headers):
    """The seat is owed for from the amendment on, so it has a window of the
    ordinary length to be paid in and is not held unpaid without a deadline."""
    organizer = auth_headers()
    setup_tournament(client, organizer, capacity=10, reservation_validity_days=7)
    client.post(
        "/api/tournaments/cup/disciplines",
        json={"slug": "SB", "weapon": "SB", "capacity": 1, "fee": 500},
        headers=organizer,
    )
    other = auth_headers(email="f2@example.com", name="F2")
    register(client, other, disciplines=["SB"])  # fills SB
    fencer = auth_headers(email="f1@example.com", name="F1")
    initial = register(client, fencer, disciplines=["LS"]).json()
    queued = amend(client, fencer, disciplines=["SB"]).json()
    assert queued["expires_at"] is None

    before = datetime.now(UTC)
    amended = amend(client, fencer, disciplines=["LS"])
    after = datetime.now(UTC)

    assert amended.status_code == 200, amended.text
    body = amended.json()
    assert [e["is_substitute"] for e in body["entries"]] == [False]
    assert body["outstanding_amount"] == "1000.00"
    assert body["vs"] == initial["vs"]
    assert body["expires_at"] is not None
    opened = datetime.fromisoformat(body["expires_at"]) - timedelta(days=7)
    assert before <= opened <= after


def test_amendment_refused_after_amendments_close(client, auth_headers):
    organizer = auth_headers()
    yesterday = (datetime.now(UTC).date() - timedelta(days=1)).isoformat()
    setup_tournament(client, organizer, amendments_close=yesterday)
    fencer = auth_headers(email="f1@example.com", name="F1")
    register(client, fencer)

    response = amend(client, fencer)
    assert response.status_code == 403


def test_amendment_refused_on_expired_registration(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer)
    fencer = auth_headers(email="f1@example.com", name="F1")
    initial = register(client, fencer).json()
    expire(initial["vs"])

    response = amend(client, fencer)
    assert response.status_code == 409


def test_amendment_refused_on_cancelled_registration(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer)
    fencer = auth_headers(email="f1@example.com", name="F1")
    register(client, fencer)
    client.post("/api/tournaments/cup/my-registration/cancel", headers=fencer)

    response = amend(client, fencer)
    assert response.status_code == 404  # cancelled is invisible to get_my_registration


# --- 9.6 / 9.7 Grace reinstatement in matching --------------------------------


def test_payment_inside_grace_with_free_seat_reinstates_and_pays(client, auth_headers, fio):
    organizer = auth_headers()
    setup_tournament(client, organizer, capacity=10)
    fencer = auth_headers(email="f1@example.com", name="F1")
    initial = register(client, fencer).json()
    expire(initial["vs"], hours_ago=12)  # within the default 48h grace

    fio.transactions = [transfer(initial["vs"], 1000)]
    poll = client.post("/api/tournaments/cup/payments/fio-poll", headers=organizer).json()
    assert poll == {
        "new": 1,
        "duplicate": 0,
        "dropped": 0,
        "matched": 1,
        "flagged": 0,
        "unmatched": 0,
        "partial": 0,
        "set_aside": 0,
        # intake issues before it matches; this roster is in-app, so it issues
        # nothing (spec payments-intake)
        "issued": 0,
        "already_issued": 0,
        "skipped": [],
    }

    registration = client.get("/api/tournaments/cup/my-registration", headers=fencer).json()
    assert registration["state"] == "paid"
    assert "reinstated_in_grace" in event_kinds(initial["vs"])


def test_payment_inside_grace_with_seat_taken_stays_flagged_no_substitute_displaced(
    client, auth_headers, fio
):
    organizer = auth_headers()
    setup_tournament(client, organizer, capacity=1)
    fencer = auth_headers(email="f1@example.com", name="F1")
    initial = register(client, fencer).json()
    expire(initial["vs"], hours_ago=12)

    other = auth_headers(email="f2@example.com", name="F2")
    register(client, other)  # takes the freed seat

    fio.transactions = [transfer(initial["vs"], 1000)]
    poll = client.post("/api/tournaments/cup/payments/fio-poll", headers=organizer).json()
    assert poll["flagged"] == 1 and poll["matched"] == 0

    assert (
        client.get("/api/tournaments/cup/my-registration", headers=fencer).json()["state"]
        == "expired"
    )
    # the seat-holder is unaffected and not queued as a substitute
    other_now = client.get("/api/tournaments/cup/my-registration", headers=other).json()
    assert other_now["state"] == "reserved"
    assert other_now["entries"][0]["is_substitute"] is False
    assert unmatched_transaction(client, organizer)["status_reason"] == "expired_seat_taken"


def test_payment_inside_grace_with_team_slot_taken_stays_flagged(
    client, auth_headers, fio, mailbox
):
    organizer = auth_headers()
    setup_tournament(client, organizer)
    created = client.post(
        "/api/tournaments/cup/disciplines",
        json={
            "slug": "LS-T",
            "weapon": "LS",
            "kind": "team",
            "team_min": 1,
            "team_max": 3,
            "capacity": 1,
            "fee": 3000,
        },
        headers=organizer,
    )
    assert created.status_code == 201, created.text
    fencer = auth_headers(email="f1@example.com", name="F1")
    initial = register(
        client, fencer, disciplines=[], teams=[{"slug": "LS-T", "name": "First"}]
    ).json()
    expire(initial["vs"], hours_ago=12)
    other = auth_headers(email="f2@example.com", name="F2")
    taker = register(client, other, teams=[{"slug": "LS-T", "name": "Second"}]).json()
    assert registration_by_vs(taker["vs"]).teams[0].waitlisted is False  # took the freed slot
    mailbox.sent.clear()

    fio.transactions = [transfer(initial["vs"], 3000)]
    poll = client.post("/api/tournaments/cup/payments/fio-poll", headers=organizer).json()

    assert poll["flagged"] == 1 and poll["matched"] == 0
    assert registration_by_vs(initial["vs"]).state == RegistrationState.EXPIRED
    flagged = unmatched_transaction(client, organizer)
    assert flagged["status_reason"] == "expired_seat_taken"
    assert flagged["reinstate_available"] is False
    assert len(mailbox.to("f1@example.com")) == 1  # told the payment came too late


def test_payment_outside_grace_stays_flagged_with_its_own_reason(client, auth_headers, fio):
    organizer = auth_headers()
    setup_tournament(client, organizer, capacity=10)
    fencer = auth_headers(email="f1@example.com", name="F1")
    initial = register(client, fencer).json()
    expire(initial["vs"], at=datetime(2026, 7, 10, tzinfo=UTC))  # past the default 48h grace

    fio.transactions = [transfer(initial["vs"], 1000)]
    poll = client.post("/api/tournaments/cup/payments/fio-poll", headers=organizer).json()
    assert poll["flagged"] == 1 and poll["matched"] == 0
    assert unmatched_transaction(client, organizer)["status_reason"] == "expired_outside_grace"
    assert (
        client.get("/api/tournaments/cup/my-registration", headers=fencer).json()["state"]
        == "expired"
    )


def test_grace_is_judged_by_when_the_payment_arrived_not_when_it_is_reevaluated(
    client, auth_headers, fio, mailbox
):
    """A payment that came within the grace and found the seat taken keeps that
    reason once the grace has passed: no second letter, and it still reinstates
    when the seat frees."""
    organizer = auth_headers()
    setup_tournament(client, organizer, capacity=1)
    fencer = auth_headers(email="f1@example.com", name="F1")
    initial = register(client, fencer).json()
    expire(initial["vs"], hours_ago=12)
    other = auth_headers(email="f2@example.com", name="F2")
    register(client, other)  # takes the freed seat
    fio.transactions = [transfer(initial["vs"], 1000)]
    client.post("/api/tournaments/cup/payments/fio-poll", headers=organizer)
    sent = len(mailbox.to("f1@example.com"))

    # three days go by: the expiry and the arrival both recede by as much
    session = db_session()
    registration = session.scalar(select(Registration).where(Registration.vs == initial["vs"]))
    transaction = session.scalar(select(BankTransaction))
    registration.expires_at -= timedelta(days=3)
    transaction.ingested_at -= timedelta(days=3)
    session.commit()
    client.post("/api/tournaments/cup/payments/fio-poll", headers=organizer)

    assert unmatched_transaction(client, organizer)["status_reason"] == "expired_seat_taken"
    assert len(mailbox.to("f1@example.com")) == sent
    assert event_kinds(initial["vs"]).count("match_conflict") == 1

    client.post("/api/tournaments/cup/my-registration/cancel", headers=other)
    client.post("/api/tournaments/cup/payments/fio-poll", headers=organizer)
    now = client.get("/api/tournaments/cup/my-registration", headers=fencer).json()
    assert now["state"] == "paid"


def test_grace_is_judged_by_the_banks_date_however_late_the_payment_is_read(
    client, auth_headers, fio
):
    """Both payments are dated 15 July and read long afterwards. The grace of
    the first ends at half past midnight on the 15th where the tournament is
    held, still the 14th in UTC, and that whole day is in time; the grace of the
    second ends an hour earlier, on the 14th."""
    organizer = auth_headers()
    setup_tournament(client, organizer, capacity=10)
    in_time = auth_headers(email="f1@example.com", name="F1")
    in_time_vs = register(client, in_time).json()["vs"]
    late = auth_headers(email="f2@example.com", name="F2")
    late_vs = register(client, late).json()["vs"]
    expire(in_time_vs, at=datetime(2026, 7, 12, 22, 30, tzinfo=UTC))
    expire(late_vs, at=datetime(2026, 7, 12, 21, 30, tzinfo=UTC))

    fio.transactions = [
        transfer(in_time_vs, 400, external_id="1"),
        transfer(late_vs, 400, external_id="2"),
    ]
    client.post("/api/tournaments/cup/payments/fio-poll", headers=organizer)

    reinstated = registration_by_vs(in_time_vs)
    assert reinstated.state == RegistrationState.RESERVED
    assert reinstated.outstanding_cents == 60000
    assert reinstated.expires_at is not None
    assert reinstated.expires_at.replace(tzinfo=UTC) > datetime.now(UTC)  # a fresh window
    assert registration_by_vs(late_vs).state == RegistrationState.EXPIRED
    assert unmatched_transaction(client, organizer)["status_reason"] == "expired_outside_grace"


# --- 9.8 Cancelled registration never reinstates ------------------------------


def test_payment_on_cancelled_registration_never_reinstates(client, auth_headers, fio):
    organizer = auth_headers()
    setup_tournament(client, organizer, capacity=10)
    fencer = auth_headers(email="f1@example.com", name="F1")
    initial = register(client, fencer).json()
    client.post("/api/tournaments/cup/my-registration/cancel", headers=fencer)

    fio.transactions = [transfer(initial["vs"], 1000)]
    poll = client.post("/api/tournaments/cup/payments/fio-poll", headers=organizer).json()
    assert poll["flagged"] == 1 and poll["matched"] == 0
    assert registration_by_vs(initial["vs"]).state == RegistrationState.CANCELLED


# --- 9.9 Organizer actions on a flagged transaction ---------------------------


def test_organizer_reinstate_resolves_transaction_and_audits(client, auth_headers, fio):
    organizer = auth_headers()
    setup_tournament(client, organizer, capacity=10)
    fencer = auth_headers(email="f1@example.com", name="F1")
    initial = register(client, fencer).json()
    # outside grace, so it stays flagged
    expire(initial["vs"], at=datetime(2026, 7, 10, tzinfo=UTC))

    fio.transactions = [transfer(initial["vs"], 1000)]
    client.post("/api/tournaments/cup/payments/fio-poll", headers=organizer)
    flagged = unmatched_transaction(client, organizer)
    assert flagged["reinstate_available"] is True

    reinstated = client.post(
        f"/api/tournaments/cup/payments/transactions/{flagged['id']}/reinstate",
        headers=organizer,
    )
    assert reinstated.status_code == 200, reinstated.text
    assert reinstated.json()["status"] == "matched"

    registration = client.get("/api/tournaments/cup/my-registration", headers=fencer).json()
    assert registration["state"] == "paid"
    assert "reinstated_by_organizer" in event_kinds(initial["vs"])

    # no longer in the flagged queue
    queue = client.get("/api/tournaments/cup/payments/uncredited", headers=organizer).json()
    assert flagged["id"] not in [t["id"] for t in queue]


def test_organizer_reinstate_dates_the_registration_to_the_transaction(client, auth_headers, fio):
    """Reinstatement dates the registration by the money: the day it arrived,
    not the day the organizer decided (design paid-at-is-value-date D5)."""
    organizer = auth_headers()
    setup_tournament(client, organizer, capacity=10)
    fencer = auth_headers(email="f1@example.com", name="F1")
    initial = register(client, fencer).json()
    expire(initial["vs"], at=datetime(2026, 7, 10, tzinfo=UTC))

    fio.transactions = [transfer(initial["vs"], 1000)]
    client.post("/api/tournaments/cup/payments/fio-poll", headers=organizer)
    flagged = unmatched_transaction(client, organizer)
    client.post(
        f"/api/tournaments/cup/payments/transactions/{flagged['id']}/reinstate",
        headers=organizer,
    )

    settled_at = paid_at_of(registration_by_vs(initial["vs"]))
    assert settled_at is not None
    paid_at = settled_at.replace(tzinfo=UTC)
    # `transfer` dates every transaction 15 July; the tournament is in Prague
    assert paid_at == datetime(2026, 7, 15, tzinfo=ZoneInfo("Europe/Prague")).astimezone(UTC)


def test_organizer_mark_for_refund_resolves_transaction_and_audits(client, auth_headers, fio):
    organizer = auth_headers()
    setup_tournament(client, organizer, capacity=10)
    fencer = auth_headers(email="f1@example.com", name="F1")
    initial = register(client, fencer).json()
    expire(initial["vs"], at=datetime(2026, 7, 10, tzinfo=UTC))

    fio.transactions = [transfer(initial["vs"], 1000)]
    client.post("/api/tournaments/cup/payments/fio-poll", headers=organizer)
    flagged = unmatched_transaction(client, organizer)

    resolved = client.post(
        f"/api/tournaments/cup/payments/transactions/{flagged['id']}/mark-for-refund",
        headers=organizer,
    )
    assert resolved.status_code == 200, resolved.text

    registration = registration_by_vs(initial["vs"])
    assert registration.state == RegistrationState.EXPIRED  # unchanged, just resolved
    assert registration.refund_state == RefundState.PENDING
    assert "marked_for_refund" in event_kinds(initial["vs"])

    queue = client.get("/api/tournaments/cup/payments/uncredited", headers=organizer).json()
    assert flagged["id"] not in [t["id"] for t in queue]


def test_reinstate_offered_only_where_capacity_allows(client, auth_headers, fio):
    organizer = auth_headers()
    setup_tournament(client, organizer, capacity=1)
    fencer = auth_headers(email="f1@example.com", name="F1")
    initial = register(client, fencer).json()
    expire(initial["vs"], hours_ago=72)
    other = auth_headers(email="f2@example.com", name="F2")
    register(client, other)  # takes the only seat

    fio.transactions = [transfer(initial["vs"], 1000)]
    client.post("/api/tournaments/cup/payments/fio-poll", headers=organizer)
    flagged = unmatched_transaction(client, organizer)
    assert flagged["reinstate_available"] is False

    refused = client.post(
        f"/api/tournaments/cup/payments/transactions/{flagged['id']}/reinstate",
        headers=organizer,
    )
    assert refused.status_code == 409


# --- 9.10 crediting symmetry -------------------------------------------------


def test_credit_written_on_match_and_reversed_by_unapply(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer, capacity=10)
    fencer = auth_headers(email="f1@example.com", name="F1")
    initial = register(client, fencer).json()

    csv = (
        "meta;data\n\n"
        "ID pohybu;Datum;Objem;Měna;VS;KS;SS;Zpráva pro příjemce;Název protiúčtu;Protiúčet\n"
        "77;01.08.2026;1 000,00;CZK;;;;platba za registraci;Klubový účet;123\n"
    ).encode()
    client.post(
        "/api/tournaments/cup/payments/import-statement",
        files={"file": ("v.csv", io.BytesIO(csv), "text/csv")},
        headers=organizer,
    )
    unmatched = client.get("/api/tournaments/cup/payments/uncredited", headers=organizer).json()
    transaction_id = unmatched[0]["id"]
    rule = client.post(
        "/api/tournaments/cup/payments/link",
        json={"transaction_id": transaction_id, "vs": [initial["vs"]]},
        headers=organizer,
    ).json()
    assert registration_by_vs(initial["vs"]).credited_in("local") == 100000

    client.delete(f"/api/tournaments/cup/rules/{rule['rule_id']}", headers=organizer)
    assert registration_by_vs(initial["vs"]).credited_in("local") == 0


def test_foreign_currency_credit_unchanged_by_later_rate_edit(client, auth_headers, fio):
    """A EUR payment is credited to its own counter, matched against the
    stored EUR total with no conversion — so a later rate edit cannot move it
    (design Decision 3/4)."""
    organizer = auth_headers()
    setup_tournament(client, organizer, capacity=10, eur_rate="25.5")
    # the tournament is already published: give the discipline its EUR price
    # before enabling EUR mode, so it never passes through an incomplete
    # moment (design D3 of add-explicit-publishing)
    client.patch(
        "/api/tournaments/cup/disciplines/LS",
        json={"slug": "LS", "weapon": "LS", "capacity": 10, "fee": 1000, "fee_eur": 40},
        headers=organizer,
    )
    client.patch(
        "/api/tournaments/cup",
        json={"eur_payments_enabled": True, "bank_account_holder": "TJ Šerm Praha"},
        headers=organizer,
    )
    fencer = auth_headers(email="f1@example.com", name="F1")
    initial = register(client, fencer).json()
    assert initial["total_amount"] == 1000
    assert initial["total_eur"] == 40

    fio.transactions = [transfer(initial["vs"], 40, currency="EUR")]
    poll = client.post("/api/tournaments/cup/payments/fio-poll", headers=organizer).json()
    assert poll["matched"] == 1

    registration = registration_by_vs(initial["vs"])
    assert registration.credited_in("local") == 0
    assert registration.credited_in("eur") == 4000
    credited_before = registration.credited_in("eur")

    client.patch("/api/tournaments/cup", json={"eur_rate": "30"}, headers=organizer)
    assert registration_by_vs(initial["vs"]).credited_in("eur") == credited_before


# --- 9.11 Tournament parameter validation -------------------------------------


def test_amendments_close_after_registration_closes_rejected(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer)
    response = client.patch(
        "/api/tournaments/cup",
        json={
            "registration_closes": "2026-11-01",
            "amendments_close": "2026-11-15",
        },
        headers=organizer,
    )
    assert response.status_code == 422
    assert response.json()["detail"] == {
        "errors": [
            {
                "field": "amendments_close",
                "code": "amendments_close_after_registration_closes",
                "params": {},
            }
        ]
    }


def test_expiry_grace_hours_zero_disables_automatic_reinstatement(client, auth_headers, fio):
    organizer = auth_headers()
    setup_tournament(client, organizer, capacity=10)
    # the grace is not the organizer's to set; a stored value other than 48 is
    # still honoured, so it is written where only Squire writes it
    session = db_session()
    tournament = session.scalar(select(Tournament).where(Tournament.slug == "cup"))
    assert tournament is not None
    tournament.expiry_grace_hours = 0
    session.commit()
    fencer = auth_headers(email="f1@example.com", name="F1")
    initial = register(client, fencer).json()
    # the day after expiry: well within the default 48h grace, but grace is 0 here
    expire(initial["vs"], at=datetime(2026, 7, 14, 10, tzinfo=UTC))

    fio.transactions = [transfer(initial["vs"], 1000)]
    poll = client.post("/api/tournaments/cup/payments/fio-poll", headers=organizer).json()
    assert poll["flagged"] == 1 and poll["matched"] == 0
    assert unmatched_transaction(client, organizer)["status_reason"] == "expired_outside_grace"


# --- Reinstatement that falls short (spec payments, Payments arriving after expiry)


def _body(message) -> str:
    return message.get_body(preferencelist=("plain",)).get_content()


def test_organizer_reinstate_on_a_short_payment_leaves_it_owing(client, auth_headers, fio, mailbox):
    organizer = auth_headers()
    setup_tournament(client, organizer, capacity=10)
    fencer = auth_headers(email="f1@example.com", name="F1")
    initial = register(client, fencer).json()
    expire(initial["vs"], at=datetime(2026, 7, 10, tzinfo=UTC))
    fio.transactions = [transfer(initial["vs"], 400)]
    client.post("/api/tournaments/cup/payments/fio-poll", headers=organizer)
    flagged = unmatched_transaction(client, organizer)
    mailbox.sent.clear()

    before = datetime.now(UTC)
    response = client.post(
        f"/api/tournaments/cup/payments/transactions/{flagged['id']}/reinstate",
        headers=organizer,
    )
    assert response.status_code == 200, response.text

    registration = registration_by_vs(initial["vs"])
    assert registration.state == RegistrationState.RESERVED
    assert not registration.settled
    assert registration.outstanding_cents == 60000
    assert registration.expires_at is not None
    assert registration.expires_at.replace(tzinfo=UTC) > before  # a fresh window

    (message,) = mailbox.to("f1@example.com")
    text = _body(message)
    assert "400 Kč" in text
    assert "Zbývá doplatit: 600 Kč" in text
    assert "potvrzena" not in text
    assert [part.get_filename() for part in message.iter_attachments()] == ["platba-doplatek.png"]


def test_grace_reinstatement_on_a_short_payment_sends_one_reinstatement_mail(
    client, auth_headers, fio, mailbox
):
    organizer = auth_headers()
    setup_tournament(client, organizer, capacity=10)
    fencer = auth_headers(email="f1@example.com", name="F1")
    initial = register(client, fencer).json()
    expire(initial["vs"], hours_ago=12)  # within grace
    mailbox.sent.clear()

    fio.transactions = [transfer(initial["vs"], 400)]
    client.post("/api/tournaments/cup/payments/fio-poll", headers=organizer)

    registration = registration_by_vs(initial["vs"])
    assert registration.state == RegistrationState.RESERVED
    assert registration.expires_at is not None
    assert registration.expires_at.replace(tzinfo=UTC) > datetime.now(UTC)
    (message,) = mailbox.to("f1@example.com")
    assert "Rezervace obnovena, zbývá doplatit" in message["Subject"]
    assert "Zbývá doplatit: 600 Kč" in _body(message)


def test_a_full_reinstatement_states_the_amount_received(client, auth_headers, fio, mailbox):
    organizer = auth_headers()
    setup_tournament(client, organizer, capacity=10)
    fencer = auth_headers(email="f1@example.com", name="F1")
    initial = register(client, fencer).json()
    expire(initial["vs"], hours_ago=12)
    mailbox.sent.clear()

    fio.transactions = [transfer(initial["vs"], 1000)]
    client.post("/api/tournaments/cup/payments/fio-poll", headers=organizer)

    (message,) = mailbox.to("f1@example.com")
    assert "Rezervace obnovena, platba přijata" in message["Subject"]
    assert "platba 1000 Kč" in _body(message)
    assert "potvrzena" in _body(message)


def test_organizer_cannot_set_the_expiry_grace(client, auth_headers):
    """spec tournament-admin, Grace period is not an organizer parameter: a
    write is refused by name rather than stored or silently ignored."""
    organizer = auth_headers()
    setup_tournament(client, organizer)
    response = client.patch(
        "/api/tournaments/cup", json={"expiry_grace_hours": 500}, headers=organizer
    )
    assert response.status_code == 422
    assert "expiry_grace_hours" in response.text
    detail = client.get("/api/tournaments/cup", headers=organizer).json()
    assert detail["expiry_grace_hours"] == 48

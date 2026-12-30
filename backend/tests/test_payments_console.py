"""What the payments console reads: the expired-holding queue and the
outstanding balance on the fencer table.

The expired-holding money sits in neither transaction queue — the payment
matched and was credited — so until this endpoint nothing in the console could
see it.
"""

import contextlib
from datetime import UTC, datetime

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.db import Base, get_session
from app.mail import get_mailer
from app.main import app
from app.models import Registration
from tests.conftest import post_restore
from tests.test_matching import age_reserved, enroll, force_expired, import_rows, setup


class CollectingMailer:
    def __init__(self):
        self.sent = []

    def send(self, message):
        self.sent.append(message)


@pytest.fixture
def mailbox():
    mailer = CollectingMailer()
    app.dependency_overrides[get_mailer] = lambda: mailer
    yield mailer
    app.dependency_overrides.pop(get_mailer, None)


def expired_holding(client, headers, slug="cup"):
    return client.get(f"/api/tournaments/{slug}/payments/expired-holding", headers=headers)


def expire_holding_payment(client, organizer, vs, paid="600,00"):
    """Part-pay a reservation, then run the lifecycle past its window."""
    import_rows(client, organizer, [f"1;01.08.2026;{paid};CZK;{vs};;;;;"])
    age_reserved(vs, expires_in_hours=-1)
    client.post("/api/tournaments/cup/payments/process", headers=organizer)


def test_reservation_expired_holding_a_payment_is_listed(client, auth_headers, mailbox):
    organizer = auth_headers()
    setup(client, organizer)
    _, vs = enroll(client, auth_headers)
    expire_holding_payment(client, organizer, vs)

    response = expired_holding(client, organizer)
    assert response.status_code == 200
    [row] = response.json()
    assert row["vs"] == vs
    assert row["fencer_name"] == "Jan"
    assert row["credited_amount"] == "600.00"
    # no EUR credit was taken, so the sibling is absent rather than zero
    assert row["credited_eur_amount"] is None
    assert row["expired_at"] is not None


def test_ordinary_expiry_is_not_listed(client, auth_headers, mailbox):
    organizer = auth_headers()
    setup(client, organizer)
    _, vs = enroll(client, auth_headers)
    # never paid anything: the scheduler writes reservation_expired, not the
    # holding-payment event
    age_reserved(vs, expires_in_hours=-1)
    client.post("/api/tournaments/cup/payments/process", headers=organizer)

    assert expired_holding(client, organizer).json() == []


def test_reinstated_reservation_drops_off_the_queue(client, auth_headers, mailbox):
    organizer = auth_headers()
    setup(client, organizer)
    fencer, vs = enroll(client, auth_headers)
    expire_holding_payment(client, organizer, vs)
    assert len(expired_holding(client, organizer).json()) == 1

    # settling the rest reinstates it; the event stays in the log, but the
    # queue is a work list that empties
    import_rows(client, organizer, [f"2;02.08.2026;400,00;CZK;{vs};;;;;"])
    state = client.get("/api/tournaments/cup/my-registration", headers=fencer).json()
    assert state["state"] != "expired"

    assert expired_holding(client, organizer).json() == []


def test_non_organizer_is_refused(client, auth_headers, mailbox):
    organizer = auth_headers()
    setup(client, organizer)
    _, vs = enroll(client, auth_headers)
    expire_holding_payment(client, organizer, vs)

    outsider = auth_headers(email="nosy@example.com", name="Nosy")
    assert expired_holding(client, outsider).status_code == 403


def sheet_row(client, headers, vs, slug="cup"):
    rows = client.get(f"/api/tournaments/{slug}/sheet", headers=headers).json()["rows"]
    return next(row for row in rows if row["vs"] == vs)


def test_part_paid_registration_carries_its_remaining_balance(client, auth_headers, mailbox):
    organizer = auth_headers()
    setup(client, organizer)
    _, vs = enroll(client, auth_headers)
    import_rows(client, organizer, [f"1;01.08.2026;600,00;CZK;{vs};;;;;"])

    row = sheet_row(client, organizer, vs)
    assert row["total_amount"] == 1000
    assert row["outstanding_amount"] == "400.00"
    # one balance and the currency it is in — never a second figure for the
    # lane nobody paid into
    assert row["outstanding_currency"] == "CZK"
    assert "outstanding_eur_amount" not in row


def test_settled_registration_reads_zero(client, auth_headers, mailbox):
    organizer = auth_headers()
    setup(client, organizer)
    _, vs = enroll(client, auth_headers)
    import_rows(client, organizer, [f"1;01.08.2026;1000,00;CZK;{vs};;;;;"])

    assert sheet_row(client, organizer, vs)["outstanding_amount"] == "0.00"


def test_a_shortfall_the_tolerance_accepted_is_still_stated(client, auth_headers, mailbox):
    """The tolerance decides the *state*, not this column.

    A euro transfer the payer's bank converted lands short of the local price;
    the tolerance accepts it and the registration becomes paid. Reading the
    column as zero then told the organizer their books balanced when they did
    not — on one real tournament, nine rows read "0 Kč" with 21 to 43 Kč
    missing behind each of them and the difference recorded nowhere (owner
    decision, 2026-09-06)."""
    organizer = auth_headers()
    setup(client, organizer)
    _, vs = enroll(client, auth_headers)
    # 960 against a 1000 total: inside the default 5% tolerance, so it settles
    import_rows(client, organizer, [f"1;01.08.2026;960,00;CZK;{vs};;;;;"])

    row = sheet_row(client, organizer, vs)
    assert row["paid"] is True
    assert row["outstanding_amount"] == "40.00"


def waive(client, organizer, vs, reason="volny vstup"):
    """The waiver, addressed to the registration behind the symbol."""
    session = next(app.dependency_overrides[get_session]())
    registration = session.scalar(select(Registration).where(Registration.vs == vs))
    return client.post(
        f"/api/tournaments/cup/registrations/{registration.id}/settled"
        f"?settled=true&reason={reason}",
        headers=organizer,
    )


def test_a_waiver_over_a_part_payment_states_what_it_forgave(client, auth_headers, mailbox):
    """A waiver owes nothing, so the balance column reads zero and cannot say
    how much was written off. The row carries the figure separately, and the
    console names it: a fencer who paid 600 of 1000 and had the rest forgiven
    is not the same fact as one who paid nothing (owner decision,
    2026-09-06)."""
    organizer = auth_headers()
    setup(client, organizer)
    _, vs = enroll(client, auth_headers)
    import_rows(client, organizer, [f"1;01.08.2026;600,00;CZK;{vs};;;;;"])

    assert waive(client, organizer, vs).status_code == 200

    row = sheet_row(client, organizer, vs)
    assert row["settled_by_hand"] is True
    assert row["outstanding_amount"] == "0.00"
    assert row["waived_amount"] == "400.00"


def test_a_waiver_over_nothing_names_no_figure(client, auth_headers, mailbox):
    """Nothing was credited, so the whole price was forgiven and there is no
    part to name; the console says so in words."""
    organizer = auth_headers()
    setup(client, organizer)
    _, vs = enroll(client, auth_headers)

    assert waive(client, organizer, vs).status_code == 200

    row = sheet_row(client, organizer, vs)
    assert row["settled_by_hand"] is True
    assert row["waived_amount"] is None


def test_an_unwaived_row_carries_no_waived_figure(client, auth_headers, mailbox):
    organizer = auth_headers()
    setup(client, organizer)
    _, vs = enroll(client, auth_headers)
    import_rows(client, organizer, [f"1;01.08.2026;600,00;CZK;{vs};;;;;"])

    assert sheet_row(client, organizer, vs)["waived_amount"] is None


def test_a_trivial_overpayment_reads_as_one(client, auth_headers, mailbox):
    organizer = auth_headers()
    setup(client, organizer)
    _, vs = enroll(client, auth_headers)
    import_rows(client, organizer, [f"1;01.08.2026;1030,00;CZK;{vs};;;;;"])

    row = sheet_row(client, organizer, vs)
    assert row["paid"] is True
    # negative: what is over, stated with the sign it has
    assert row["outstanding_amount"] == "-30.00"


def test_balance_is_recomputed_on_rerun_not_stored(client, auth_headers, mailbox):
    organizer = auth_headers()
    setup(client, organizer)
    _, vs = enroll(client, auth_headers)
    import_rows(client, organizer, [f"1;01.08.2026;600,00;CZK;{vs};;;;;"])
    assert sheet_row(client, organizer, vs)["outstanding_amount"] == "400.00"

    # no rule maintains the column: crediting the rest moves it on the next read
    import_rows(client, organizer, [f"2;02.08.2026;400,00;CZK;{vs};;;;;"])
    assert sheet_row(client, organizer, vs)["outstanding_amount"] == "0.00"


def test_credited_money_survives_a_json_round_trip(client, auth_headers, mailbox):
    """A restore reconstructed totals but not credit until v11, so every
    registration came back reading as if nothing had been paid against it while
    its state still said paid. The outstanding column is the first thing that
    looks at what has been credited, and so the first to catch it.

    Since v14 the credit travels as the journal rows it actually is, each
    naming the transaction that carried it."""
    organizer = auth_headers()
    setup(client, organizer)
    _, vs = enroll(client, auth_headers)
    import_rows(client, organizer, [f"1;01.08.2026;600,00;CZK;{vs};;;;;"])
    assert sheet_row(client, organizer, vs)["outstanding_amount"] == "400.00"

    document = client.get("/api/tournaments/cup/export/json", headers=organizer).json()
    [credit] = document["payment_credits"]
    assert credit["amount_cents"] == 60000
    assert credit["currency"] == "CZK"
    assert credit["source_kind"] == "bank_transaction"
    assert credit["origin"] == "auto_vs"


@contextlib.contextmanager
def fresh_deployment():
    """The same app against an empty database, so a document can be restored
    without colliding with the tournament it was exported from."""
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    previous = app.dependency_overrides[get_session]

    def session():
        with Session(engine) as active:
            yield active

    app.dependency_overrides[get_session] = session
    try:
        yield
    finally:
        app.dependency_overrides[get_session] = previous


def test_restoring_a_pre_ledger_document_reads_as_uncredited(client, auth_headers, mailbox):
    """A document written before the journal existed carries no credits, so the
    registrations it restores have been credited nothing — not a KeyError.

    This one records no payment at all, which is the case that still loads. One
    that *did* carry an `amount_paid_cents` is refused instead: that figure is
    a sum whose composition was never recorded, and there is no honest way to
    turn it into the credits it was the sum of (spec data-export,
    `test_export_json`)."""
    organizer = auth_headers()
    setup(client, organizer)
    _, vs = enroll(client, auth_headers)
    import_rows(client, organizer, [f"1;01.08.2026;600,00;CZK;{vs};;;;;"])

    document = client.get("/api/tournaments/cup/export/json", headers=organizer).json()
    document["schema_version"] = 10
    document.pop("payment_credits")
    document.pop("payment_waivers")

    # a registration's VS is unique across the deployment, so the restore goes
    # into an empty one, as the export round-trip test does
    with fresh_deployment():
        new_organizer = auth_headers()
        restore = post_restore(client, new_organizer, document)
        assert restore.status_code == 201, restore.text
        assert sheet_row(client, new_organizer, vs)["outstanding_amount"] == "1000.00"


# ------------------------------------------------- the credited-payments table


def credited(client, headers, slug="cup"):
    return client.get(f"/api/tournaments/{slug}/payments/credited", headers=headers)


def test_a_credited_transaction_is_listed_with_who_it_credited(client, auth_headers, mailbox):
    """A transaction an automatic match credited sits in no resolution queue
    and carries no payment link, so before the two tables the console could
    not see it — and reversing is offered precisely for those."""
    organizer = auth_headers()
    setup(client, organizer)
    _, vs = enroll(client, auth_headers)
    import_rows(client, organizer, [f"1;01.08.2026;1000,00;CZK;{vs};;;;;"])

    response = credited(client, organizer)
    assert response.status_code == 200
    [row] = response.json()
    assert row["source_kind"] == "bank_transaction"
    assert row["amount"] == "1000.00"
    # why: a symbol the matcher read, not a pairing and not a person
    assert row["origin"] == "auto_vs"
    [credit] = row["credits"]
    assert credit["vs"] == vs
    assert credit["fencer_name"] == "Jan"
    assert credit["unsettles"] is True  # it is the whole of what settled them


def test_an_uncredited_transaction_is_not_in_the_view(client, auth_headers, mailbox):
    organizer = auth_headers()
    setup(client, organizer)
    enroll(client, auth_headers)
    import_rows(client, organizer, ["1;01.08.2026;1000,00;CZK;;;;;;"])  # no VS to resolve

    assert credited(client, organizer).json() == []
    # and is in the other table, with nothing stated about what to do with it
    (row,) = client.get("/api/tournaments/cup/payments/uncredited", headers=organizer).json()
    assert row["disposition"] == "none"


def test_reversing_from_the_view_empties_it_and_unsettles_the_registration(
    client, auth_headers, mailbox
):
    organizer = auth_headers()
    setup(client, organizer)
    _, vs = enroll(client, auth_headers)
    import_rows(client, organizer, [f"1;01.08.2026;1000,00;CZK;{vs};;;;;"])
    [row] = credited(client, organizer).json()

    # the preflight the console states before it confirms
    preflight = client.get(
        f"/api/tournaments/cup/payments/transactions/{row['source_id']}/reversal",
        headers=organizer,
    ).json()
    assert [entry["vs"] for entry in preflight["registrations"]] == [vs]
    assert preflight["registrations"][0]["unsettles"] is True

    reverse = client.post(
        f"/api/tournaments/cup/payments/transactions/{row['source_id']}/reverse",
        headers=organizer,
    )
    assert reverse.status_code == 200, reverse.text
    assert reverse.json()["status"] == "unmatched"
    assert credited(client, organizer).json() == []

    session = next(app.dependency_overrides[get_session]())
    registration = session.scalar(select(Registration).where(Registration.vs == vs))
    assert not registration.settled


# ------------------------------- what the two tables say that the queues could not


def uncredited(client, headers, slug="cup"):
    return client.get(f"/api/tournaments/{slug}/payments/uncredited", headers=headers)


def test_a_pairing_that_could_credit_nothing_is_refused_and_stays_work(
    client, auth_headers, mailbox
):
    """The hole the two tables close, closed at the pairing too.

    `apply_payment_links` used to mark a transaction `matched` even where it
    credited nothing — here because the registration is cancelled before the
    organizer pairs the payment. Such a pairing is now refused before it is
    written (spec payments, Manual matching), and the payment stays what the
    journal says it is: uncredited money, with no pairing claiming it.
    """
    organizer = auth_headers()
    setup(client, organizer)
    fencer, vs = enroll(client, auth_headers)
    import_rows(client, organizer, ["1;01.08.2026;1000,00;CZK;;;;klub platí;Klub;9"])
    (transaction,) = uncredited(client, organizer).json()

    # the fencer withdraws before the organizer's pairing can credit anything
    cancelled = client.post("/api/tournaments/cup/my-registration/cancel", headers=fencer)
    assert cancelled.status_code == 200, cancelled.text
    linked = client.post(
        "/api/tournaments/cup/payments/link",
        json={"transaction_id": transaction["id"], "vs": [vs]},
        headers=organizer,
    )
    assert linked.status_code == 409
    assert linked.json()["detail"] == "nothing_payable"

    assert credited(client, organizer).json() == []
    (row,) = uncredited(client, organizer).json()
    assert row["id"] == transaction["id"]
    assert row["disposition"] == "none"


def test_a_partial_payment_is_credited_money_not_work(client, auth_headers, mailbox):
    """Part of the money landed, so the payment belongs with what was credited.
    The old queues excluded a `partial` transaction by status; the journal
    includes it because it holds a live credit, which is the honest reading."""
    organizer = auth_headers()
    setup(client, organizer)
    _, vs = enroll(client, auth_headers)
    import_rows(client, organizer, [f"1;01.08.2026;600,00;CZK;{vs};;;;;"])

    (row,) = credited(client, organizer).json()
    assert row["amount"] == "600.00"
    (credit,) = row["credits"]
    assert credit["amount"] == "600.00"
    # it did not settle them, so losing it unsettles nothing
    assert credit["unsettles"] is False
    assert uncredited(client, organizer).json() == []


def test_one_payment_covering_three_registrations_names_all_three(client, auth_headers, mailbox):
    organizer = auth_headers()
    setup(client, organizer)
    _, vs_a = enroll(client, auth_headers, "a@example.com", "Adéla")
    _, vs_b = enroll(client, auth_headers, "b@example.com", "Boris")
    _, vs_c = enroll(client, auth_headers, "c@example.com", "Cyril")
    import_rows(
        client,
        organizer,
        [f"1;01.08.2026;3 000,00;CZK;;;;platba za {vs_a} {vs_b} a {vs_c};klub;9"],
    )

    (row,) = credited(client, organizer).json()
    assert row["amount"] == "3000.00"
    assert [credit["fencer_name"] for credit in row["credits"]] == ["Adéla", "Boris", "Cyril"]
    # each of them got their own share, not the whole transaction
    assert [credit["amount"] for credit in row["credits"]] == ["1000.00"] * 3


def test_a_refused_payment_states_its_reason_in_the_same_table(client, auth_headers, mailbox):
    organizer = auth_headers()
    setup(client, organizer)
    _, vs = enroll(client, auth_headers)
    # paid once, then the same amount arrives again against a settled row
    import_rows(client, organizer, [f"1;01.08.2026;1000,00;CZK;{vs};;;;;"])
    import_rows(client, organizer, [f"2;02.08.2026;1000,00;CZK;{vs};;;;;"])

    rows = uncredited(client, organizer).json()
    (refused,) = [row for row in rows if row["disposition"] == "refused"]
    assert refused["external_id"] == "2"
    assert refused["status_reason"] == "registration_paid"


def test_fencer_table_states_what_an_expiry_holds(client, auth_headers, mailbox):
    """The row tells an expiry holding money from an ordinary one, which is how
    the console shows it apart (spec payments, Expiry holding money is recorded
    distinctly)."""
    organizer = auth_headers()
    setup(client, organizer)
    _, vs = enroll(client, auth_headers)
    expire_holding_payment(client, organizer, vs)

    row = sheet_row(client, organizer, vs)
    assert row["state"] == "expired"
    assert row["held_amount"] == "600.00"
    assert row["held_currency"] == "CZK"


def test_fencer_table_states_nothing_held_by_an_ordinary_expiry(client, auth_headers, mailbox):
    organizer = auth_headers()
    setup(client, organizer)
    _, vs = enroll(client, auth_headers)
    age_reserved(vs, expires_in_hours=-1)
    client.post("/api/tournaments/cup/payments/process", headers=organizer)

    row = sheet_row(client, organizer, vs)
    assert row["state"] == "expired"
    assert row["held_amount"] is None


def test_reinstated_registration_holds_nothing_on_the_fencer_table(client, auth_headers, mailbox):
    organizer = auth_headers()
    setup(client, organizer)
    _, vs = enroll(client, auth_headers)
    expire_holding_payment(client, organizer, vs)
    import_rows(client, organizer, [f"2;02.08.2026;400,00;CZK;{vs};;;;;"])

    row = sheet_row(client, organizer, vs)
    assert row["state"] != "expired"
    assert row["held_amount"] is None


# --- An expired registration holding money is marked late (mark-late-payments)


def test_a_payment_after_expiry_leads_from_its_row_to_the_uncredited_table(
    client, auth_headers, mailbox
):
    organizer = auth_headers()
    setup(client, organizer)
    _, vs = enroll(client, auth_headers)
    force_expired(vs, at=datetime(2026, 7, 20, tzinfo=UTC))  # past the 48 h grace
    import_rows(client, organizer, [f"1;01.08.2026;1000,00;CZK;{vs};;;;;"])

    (payment,) = uncredited(client, organizer).json()
    late = sheet_row(client, organizer, vs)["late_payment"]
    # the row names the very payment the uncredited table lists, so pressing
    # the stamp arrives where the reinstate action is
    assert late == {
        "table": "uncredited",
        "key": str(payment["id"]),
        "amount": "1000.00",
        "currency": "CZK",
        "day": "2026-08-01",
        "count": 1,
    }


def test_held_credit_leads_to_the_payment_that_credited_it(client, auth_headers, mailbox):
    organizer = auth_headers()
    setup(client, organizer)
    _, vs = enroll(client, auth_headers)
    expire_holding_payment(client, organizer, vs)

    (payment,) = credited(client, organizer).json()
    late = sheet_row(client, organizer, vs)["late_payment"]
    assert late["table"] == "credited"
    assert late["key"] == f"{payment['source_kind']}-{payment['source_id']}"
    assert late["amount"] == "600.00"


def test_a_flagged_payment_wins_over_held_credit(client, auth_headers, mailbox):
    organizer = auth_headers()
    setup(client, organizer)
    _, vs = enroll(client, auth_headers)
    expire_holding_payment(client, organizer, vs)
    force_expired(vs, at=datetime(2026, 7, 20, tzinfo=UTC))
    import_rows(client, organizer, [f"2;05.08.2026;400,00;CZK;{vs};;;;;"])

    (payment,) = uncredited(client, organizer).json()
    late = sheet_row(client, organizer, vs)["late_payment"]
    assert late["table"] == "uncredited"
    assert late["key"] == str(payment["id"])


def test_several_late_payments_lead_to_the_most_recent(client, auth_headers, mailbox):
    organizer = auth_headers()
    setup(client, organizer)
    _, vs = enroll(client, auth_headers)
    force_expired(vs, at=datetime(2026, 7, 20, tzinfo=UTC))
    import_rows(
        client,
        organizer,
        [f"1;01.08.2026;500,00;CZK;{vs};;;;;", f"2;03.08.2026;500,00;CZK;{vs};;;;;"],
    )

    late = sheet_row(client, organizer, vs)["late_payment"]
    assert late["day"] == "2026-08-03"
    assert late["count"] == 2


def test_an_ordinary_expiry_and_a_live_row_carry_no_late_payment(client, auth_headers, mailbox):
    organizer = auth_headers()
    setup(client, organizer)
    _, expired_vs = enroll(client, auth_headers)
    _, live_vs = enroll(client, auth_headers, "b@example.com", "Boris")
    force_expired(expired_vs)

    assert sheet_row(client, organizer, expired_vs)["late_payment"] is None
    assert sheet_row(client, organizer, live_vs)["late_payment"] is None


def test_reinstating_takes_the_mark_away(client, auth_headers, mailbox):
    organizer = auth_headers()
    setup(client, organizer)
    _, vs = enroll(client, auth_headers)
    force_expired(vs, at=datetime(2026, 7, 20, tzinfo=UTC))
    import_rows(client, organizer, [f"1;01.08.2026;1000,00;CZK;{vs};;;;;"])
    (payment,) = uncredited(client, organizer).json()

    response = client.post(
        f"/api/tournaments/cup/payments/transactions/{payment['id']}/reinstate",
        headers=organizer,
    )
    assert response.status_code == 200
    row = sheet_row(client, organizer, vs)
    assert row["state"] != "expired"
    assert row["late_payment"] is None

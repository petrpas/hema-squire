import io
import threading
from concurrent.futures import ThreadPoolExecutor

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app import matching
from app.db import Base, apply_sqlite_pragmas
from app.mail import get_mailer
from app.main import app
from app.models import PaymentCredit, Rule
from tests.conftest import enable_payments, import_statement, public_seated, publish
from tests.test_matching import db_session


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


CSV = (
    "meta;data\n\n"
    "ID pohybu;Datum;Objem;Měna;VS;KS;SS;Zpráva pro příjemce;Název protiúčtu;Protiúčet\n"
    "77;01.08.2026;2 000,00;CZK;;;;platba za dva;Klubový účet;123\n"
).encode()


def setup(client, organizer):
    client.post(
        "/api/tournaments",
        json={"slug": "cup", "display_name": "Cup", "date": "2099-12-05"},
        headers=organizer,
    )
    enable_payments(client, organizer, "cup")
    client.patch(
        "/api/tournaments/cup",
        json={"city": "Brno", "organizers": [{"name": "Cup Org", "link": None}]},
        headers=organizer,
    )
    client.post(
        "/api/tournaments/cup/disciplines",
        json={"slug": "LS", "weapon": "LS", "capacity": 10, "fee": 1000},
        headers=organizer,
    )
    publish(client, organizer, "cup")


def enroll(client, auth_headers, email, name):
    headers = auth_headers(email=email, name=name)
    response = client.post(
        "/api/tournaments/cup/register", json={"disciplines": ["LS"]}, headers=headers
    )
    assert response.status_code == 201
    return headers, response.json()["vs"]


def import_csv(client, organizer):
    return import_statement(client, organizer, CSV)


def unmatched_transaction_id(client, organizer):
    queue = client.get("/api/tournaments/cup/payments/uncredited", headers=organizer).json()
    return queue[0]["id"]


def state_of(client, headers):
    return client.get("/api/tournaments/cup/my-registration", headers=headers).json()["state"]


def test_one_transfer_covers_two_fencers(client, auth_headers, mailbox):
    organizer = auth_headers()
    setup(client, organizer)
    fencer_a, vs_a = enroll(client, auth_headers, "a@example.com", "Adéla")
    fencer_b, vs_b = enroll(client, auth_headers, "b@example.com", "Boris")

    assert import_csv(client, organizer)["unmatched"] == 1
    transaction_id = unmatched_transaction_id(client, organizer)
    mailbox.sent.clear()

    linked = client.post(
        "/api/tournaments/cup/payments/link",
        json={"transaction_id": transaction_id, "vs": [vs_a, vs_b]},
        headers=organizer,
    )
    assert linked.status_code == 201, linked.text

    assert state_of(client, fencer_a) == "paid"
    assert state_of(client, fencer_b) == "paid"
    assert len(mailbox.sent) == 2  # both fencers got payment confirmations

    statuses = {row["name"]: row["paid"] for row in public_seated(client)}
    assert statuses == {"Adéla": "yes", "Boris": "yes"}

    # persisted as a rule in the payments phase
    listed = client.get(
        "/api/tournaments/cup/rules", params={"phase": "payments"}, headers=organizer
    ).json()
    assert listed[0]["kind"] == "payment_link"
    # What was credited to each registration is recorded at apply time (design
    # Decision 7), keyed by the registration rather than by its variable symbol:
    # a registration on a tournament whose organizer keeps the roster has no
    # symbol to key by (spec name-assisted-matching). Rules written before this
    # keyed by symbol and are still read back that way, so nothing stored needs
    # rewriting.
    payload = listed[0]["payload"]
    assert payload["vs"] == [vs_a, vs_b]
    # what the link credited is journal rows naming the rule, not a map inside
    # its payload: a credit belongs where every other credit is, subject to the
    # same reversal rule and the same idempotence guarantee (design D8)
    session = db_session()
    credits = session.scalars(
        select(PaymentCredit).where(PaymentCredit.rule_id == listed[0]["id"])
    ).all()
    assert sorted(credit.amount_cents for credit in credits) == [100000, 100000]
    assert all(credit.reversed_at is None for credit in credits)


def test_link_survives_reingestion(client, auth_headers, mailbox):
    organizer = auth_headers()
    setup(client, organizer)
    fencer_a, vs_a = enroll(client, auth_headers, "a@example.com", "Adéla")
    import_csv(client, organizer)
    transaction_id = unmatched_transaction_id(client, organizer)
    client.post(
        "/api/tournaments/cup/payments/link",
        json={"transaction_id": transaction_id, "vs": [vs_a]},
        headers=organizer,
    )
    mailbox.sent.clear()

    result = import_csv(client, organizer)  # overlapping re-import
    assert result["duplicate"] == 1
    assert state_of(client, fencer_a) == "paid"
    assert mailbox.sent == []  # no duplicate confirmation


def test_removing_link_rule_reverts(client, auth_headers, mailbox):
    organizer = auth_headers()
    setup(client, organizer)
    fencer_a, vs_a = enroll(client, auth_headers, "a@example.com", "Adéla")
    import_csv(client, organizer)
    transaction_id = unmatched_transaction_id(client, organizer)
    rule_id = client.post(
        "/api/tournaments/cup/payments/link",
        json={"transaction_id": transaction_id, "vs": [vs_a]},
        headers=organizer,
    ).json()["rule_id"]
    assert state_of(client, fencer_a) == "paid"

    delete = client.delete(f"/api/tournaments/cup/rules/{rule_id}", headers=organizer)
    assert delete.status_code == 204

    assert state_of(client, fencer_a) == "reserved"
    queue = client.get("/api/tournaments/cup/payments/uncredited", headers=organizer).json()
    assert [t["id"] for t in queue] == [transaction_id]
    assert queue[0]["status_reason"] == "manual_unlink"


def test_a_link_to_a_registration_already_paid_is_refused(client, auth_headers, mailbox):
    """The organizer mistakenly links an unrelated donation to a fencer whom a
    VS match has already paid. Nothing could take it, so the link is refused
    and the donation stays uncredited, rather than being marked matched with
    nothing credited (spec payments, Manual matching)."""
    organizer = auth_headers()
    setup(client, organizer)
    fencer_a, vs_a = enroll(client, auth_headers, "a@example.com", "Adéla")

    auto_csv = (
        "meta;x\n\n"
        "ID pohybu;Datum;Objem;Měna;VS;KS;SS;Zpráva pro příjemce;Název protiúčtu;Protiúčet\n"
        f"88;01.08.2026;1 000,00;CZK;{vs_a};;;;;\n"
        "77;01.08.2026;500,00;CZK;;;;dar;;\n"
    ).encode()
    client.post(
        "/api/tournaments/cup/payments/import-statement",
        files={"file": ("v.csv", io.BytesIO(auto_csv), "text/csv")},
        headers=organizer,
    )
    assert state_of(client, fencer_a) == "paid"  # auto-matched via VS

    transaction_id = unmatched_transaction_id(client, organizer)
    response = client.post(
        "/api/tournaments/cup/payments/link",
        json={"transaction_id": transaction_id, "vs": [vs_a]},
        headers=organizer,
    )

    assert response.status_code == 409
    assert response.json()["detail"] == "nothing_payable"
    assert state_of(client, fencer_a) == "paid"
    assert unmatched_transaction_id(client, organizer) == transaction_id


def test_a_partial_payment_is_linked_elsewhere_only_once_reversed(client, auth_headers, mailbox):
    """A payment short of the total is credited to the registration whose
    symbol it quotes though it never reads as matched. Linking it to somebody
    else would credit the same money twice, so it is refused until the first
    credit is reversed (spec payments, Manual matching)."""
    organizer = auth_headers()
    setup(client, organizer)
    fencer_a, vs_a = enroll(client, auth_headers, "a@example.com", "Adéla")
    fencer_b, vs_b = enroll(client, auth_headers, "b@example.com", "Boris")
    csv = (
        "meta;x\n\n"
        "ID pohybu;Datum;Objem;Měna;VS;KS;SS;Zpráva pro příjemce;Název protiúčtu;Protiúčet\n"
        f"88;01.08.2026;400,00;CZK;{vs_a};;;;;\n"
    ).encode()
    assert import_statement(client, organizer, csv)["partial"] == 1
    (payment,) = client.get("/api/tournaments/cup/payments/transactions", headers=organizer).json()

    def owed(headers):
        mine = client.get("/api/tournaments/cup/my-registration", headers=headers).json()
        return mine["outstanding_amount"]

    def link():
        return client.post(
            "/api/tournaments/cup/payments/link",
            json={"transaction_id": payment["id"], "vs": [vs_b]},
            headers=organizer,
        )

    refused = link()

    assert refused.status_code == 409
    assert refused.json()["detail"] == "already_matched"
    assert (owed(fencer_a), owed(fencer_b)) == ("600.00", "1000.00")

    client.post(
        f"/api/tournaments/cup/payments/transactions/{payment['id']}/reverse", headers=organizer
    )
    assert link().status_code == 201
    assert (owed(fencer_a), owed(fencer_b)) == ("1000.00", "600.00")


def test_a_reversed_link_stays_reversed_when_the_bank_is_read_again(client, auth_headers, mailbox):
    """Reversing a linked payment is the organizer's decision, and no
    automatic pass overrides it: the payment stays uncredited until somebody
    pairs it afresh (spec payment-ledger, One credit entry may be reversed on
    its own; payments, Automatic matching outcome)."""
    organizer = auth_headers()
    setup(client, organizer)
    fencer_a, vs_a = enroll(client, auth_headers, "a@example.com", "Adéla")
    fencer_b, vs_b = enroll(client, auth_headers, "b@example.com", "Boris")
    import_csv(client, organizer)
    transaction_id = unmatched_transaction_id(client, organizer)

    def link(vs):
        return client.post(
            "/api/tournaments/cup/payments/link",
            json={"transaction_id": transaction_id, "vs": [vs]},
            headers=organizer,
        )

    assert link(vs_a).status_code == 201
    reversal = client.post(
        f"/api/tournaments/cup/payments/transactions/{transaction_id}/reverse", headers=organizer
    )
    assert reversal.status_code == 200, reversal.text

    import_csv(client, organizer)

    assert state_of(client, fencer_a) == "reserved"
    assert unmatched_transaction_id(client, organizer) == transaction_id

    # paired afresh, the payment goes to whom the new pairing names
    assert link(vs_b).status_code == 201
    assert state_of(client, fencer_a) == "reserved"
    assert state_of(client, fencer_b) == "paid"


class TestSimultaneousLinks:
    @pytest.fixture
    def engine(self, tmp_path):
        """A file database with a connection per session, as production has:
        the suite's one shared connection cannot hold two links at once."""
        engine = create_engine(
            f"sqlite:///{tmp_path / 'squire.db'}", connect_args={"check_same_thread": False}
        )
        apply_sqlite_pragmas(engine)
        Base.metadata.create_all(engine)
        yield engine
        engine.dispose()

    @pytest.mark.parametrize("same_registration", [True, False])
    def test_one_payment_is_linked_once_and_the_other_link_refused(
        self, client, auth_headers, mailbox, engine, monkeypatch, same_registration
    ):
        """spec payment-ledger, Appending a credit is idempotent on its
        source. Each link waits for the other once it has found the payment
        uncredited; one that is held back before that never arrives, and the
        wait gives up."""
        organizer = auth_headers()
        setup(client, organizer)
        _, vs_a = enroll(client, auth_headers, "a@example.com", "Adéla")
        _, vs_b = enroll(client, auth_headers, "b@example.com", "Boris")
        import_csv(client, organizer)
        transaction_id = unmatched_transaction_id(client, organizer)
        both_found_it_uncredited = threading.Barrier(2)
        link_refusal = matching.link_refusal

        def meet_after_the_check(*args):
            try:
                both_found_it_uncredited.wait(timeout=1)
            except threading.BrokenBarrierError:
                pass
            return link_refusal(*args)

        monkeypatch.setattr(matching, "link_refusal", meet_after_the_check)

        def link(vs):
            return client.post(
                "/api/tournaments/cup/payments/link",
                json={"transaction_id": transaction_id, "vs": [vs]},
                headers=organizer,
            )

        with ThreadPoolExecutor(2) as pool:
            responses = list(pool.map(link, [vs_a, vs_a if same_registration else vs_b]))

        assert sorted(r.status_code for r in responses) == [201, 409]
        refused = next(r for r in responses if r.status_code == 409)
        assert refused.json()["detail"] == "already_matched"
        with Session(engine) as session:
            # the refused link leaves no rule behind to credit the payment later
            (rule,) = session.scalars(select(Rule).where(Rule.kind == "payment_link"))
            (credit,) = session.scalars(select(PaymentCredit))
            assert credit.rule_id == rule.id


def test_manual_link_distributes_without_overpaying(client, auth_headers, mailbox):
    """A 3500 transfer covering two registrations owing 1750 each credits
    1750 to each — not the full 3500 to both (design Decision 7)."""
    organizer = auth_headers()
    setup(client, organizer)
    client.patch(
        "/api/tournaments/cup/disciplines/LS",
        json={"slug": "LS", "weapon": "LS", "capacity": 10, "fee": 1750},
        headers=organizer,
    )
    fencer_a, vs_a = enroll(client, auth_headers, "a@example.com", "Adéla")
    fencer_b, vs_b = enroll(client, auth_headers, "b@example.com", "Boris")

    csv = (
        "meta;data\n\n"
        "ID pohybu;Datum;Objem;Měna;VS;KS;SS;Zpráva pro příjemce;Název protiúčtu;Protiúčet\n"
        "77;01.08.2026;3 500,00;CZK;;;;platba za dva;Klubový účet;123\n"
    ).encode()
    client.post(
        "/api/tournaments/cup/payments/import-statement",
        files={"file": ("v.csv", io.BytesIO(csv), "text/csv")},
        headers=organizer,
    )
    transaction_id = unmatched_transaction_id(client, organizer)
    client.post(
        "/api/tournaments/cup/payments/link",
        json={"transaction_id": transaction_id, "vs": [vs_a, vs_b]},
        headers=organizer,
    )

    reg_a = client.get("/api/tournaments/cup/my-registration", headers=fencer_a).json()
    reg_b = client.get("/api/tournaments/cup/my-registration", headers=fencer_b).json()
    assert reg_a["state"] == "paid" and reg_b["state"] == "paid"
    assert reg_a["outstanding_amount"] == "0.00"
    assert reg_b["outstanding_amount"] == "0.00"
    assert reg_a["refund_state"] == "not_applicable"
    assert reg_b["refund_state"] == "not_applicable"


def test_removing_distributed_link_reverts_exact_amounts(client, auth_headers, mailbox):
    organizer = auth_headers()
    setup(client, organizer)  # fee 1000
    fencer_a, vs_a = enroll(client, auth_headers, "a@example.com", "Adéla")
    client.patch(
        "/api/tournaments/cup/disciplines/LS",
        json={"slug": "LS", "weapon": "LS", "capacity": 10, "fee": 2000},
        headers=organizer,
    )
    fencer_b, vs_b = enroll(client, auth_headers, "b@example.com", "Boris")

    csv = (
        "meta;data\n\n"
        "ID pohybu;Datum;Objem;Měna;VS;KS;SS;Zpráva pro příjemce;Název protiúčtu;Protiúčet\n"
        "77;01.08.2026;3 000,00;CZK;;;;platba za dva;Klubový účet;123\n"
    ).encode()
    client.post(
        "/api/tournaments/cup/payments/import-statement",
        files={"file": ("v.csv", io.BytesIO(csv), "text/csv")},
        headers=organizer,
    )
    transaction_id = unmatched_transaction_id(client, organizer)
    rule_id = client.post(
        "/api/tournaments/cup/payments/link",
        json={"transaction_id": transaction_id, "vs": [vs_a, vs_b]},
        headers=organizer,
    ).json()["rule_id"]
    assert state_of(client, fencer_a) == "paid"
    assert state_of(client, fencer_b) == "paid"

    delete = client.delete(f"/api/tournaments/cup/rules/{rule_id}", headers=organizer)
    assert delete.status_code == 204

    reg_a = client.get("/api/tournaments/cup/my-registration", headers=fencer_a).json()
    reg_b = client.get("/api/tournaments/cup/my-registration", headers=fencer_b).json()
    assert reg_a["state"] == "reserved" and reg_b["state"] == "reserved"
    # exactly what was credited comes back off — not more, not less
    assert reg_a["outstanding_amount"] == "1000.00"
    assert reg_b["outstanding_amount"] == "2000.00"


def test_link_validation(client, auth_headers, mailbox):
    organizer = auth_headers()
    setup(client, organizer)
    enroll(client, auth_headers, "a@example.com", "Adéla")
    import_csv(client, organizer)
    transaction_id = unmatched_transaction_id(client, organizer)

    unknown = client.post(
        "/api/tournaments/cup/payments/link",
        json={"transaction_id": transaction_id, "vs": [9999999]},
        headers=organizer,
    )
    assert unknown.status_code == 404

    missing = client.post(
        "/api/tournaments/cup/payments/link",
        json={"transaction_id": 424242, "vs": [1000001]},
        headers=organizer,
    )
    assert missing.status_code == 404


# A pairing has to be undoable, which needs the reader to see which payment and
# which fencer it joined. The rule states neither: it names the transaction by
# an external id — a fingerprint of the row's own content where the bank numbers
# nothing — and the registrations by a symbol that a pairing made by choosing a
# fencer does not have. So the credited table states the payment as the bank
# wrote it beside the fencers it credited, and undoing the pairing is reversing
# that credit (spec `payments-console`).


def credited(client, organizer):
    response = client.get("/api/tournaments/cup/payments/credited", headers=organizer)
    assert response.status_code == 200, response.text
    return response.json()


def test_a_link_states_the_payment_and_the_fencers_it_joins(client, auth_headers, mailbox):
    organizer = auth_headers()
    setup(client, organizer)
    _, vs_a = enroll(client, auth_headers, "a@example.com", "Adéla")
    _, vs_b = enroll(client, auth_headers, "b@example.com", "Boris")
    import_csv(client, organizer)
    transaction_id = unmatched_transaction_id(client, organizer)
    client.post(
        "/api/tournaments/cup/payments/link",
        json={"transaction_id": transaction_id, "vs": [vs_a, vs_b]},
        headers=organizer,
    )

    (payment,) = credited(client, organizer)

    assert [credit["fencer_name"] for credit in payment["credits"]] == ["Adéla", "Boris"]
    assert [credit["vs"] for credit in payment["credits"]] == [vs_a, vs_b]
    # why the money was credited: a pairing somebody made, not a symbol read
    assert payment["origin"] == "payment_link"
    # the bank's own words, so the reader can judge the pairing without leaving
    assert payment["payer_name"] == "Klubový účet"
    assert payment["amount"] == "2000.00"
    assert payment["message"] == "platba za dva"
    assert payment["value_date"] == "2026-08-01"


def test_a_link_made_by_choosing_a_fencer_still_names_them(client, auth_headers, mailbox):
    """The case the queue used to render as an em-dash: no symbol was quoted,
    because the organizer picked the person rather than typing a number."""
    organizer = auth_headers()
    setup(client, organizer)
    enroll(client, auth_headers, "a@example.com", "Adéla")
    import_csv(client, organizer)
    transaction_id = unmatched_transaction_id(client, organizer)
    # the roster the link dialog offers, which is how an organizer picks a
    # person rather than a number
    roster = client.get(
        f"/api/tournaments/cup/payments/transactions/{transaction_id}/roster",
        headers=organizer,
    ).json()
    (candidate,) = roster["fencers"]
    client.post(
        "/api/tournaments/cup/payments/link",
        json={"transaction_id": transaction_id, "registration_ids": [candidate["registration_id"]]},
        headers=organizer,
    )

    (payment,) = credited(client, organizer)

    assert [credit["fencer_name"] for credit in payment["credits"]] == ["Adéla"]
    assert payment["payer_name"] == "Klubový účet"


def test_a_removed_link_leaves_the_credited_table(client, auth_headers, mailbox):
    organizer = auth_headers()
    setup(client, organizer)
    _, vs = enroll(client, auth_headers, "a@example.com", "Adéla")
    import_csv(client, organizer)
    transaction_id = unmatched_transaction_id(client, organizer)
    made = client.post(
        "/api/tournaments/cup/payments/link",
        json={"transaction_id": transaction_id, "vs": [vs]},
        headers=organizer,
    ).json()

    client.delete(f"/api/tournaments/cup/rules/{made['rule_id']}", headers=organizer)

    # withdrawing the pairing reverses the credit it wrote, so the payment
    # leaves the credited table and returns to the uncredited one
    assert credited(client, organizer) == []
    (back,) = client.get("/api/tournaments/cup/payments/uncredited", headers=organizer).json()
    assert back["id"] == transaction_id


def test_the_credited_table_needs_console_access(client, auth_headers):
    organizer = auth_headers()
    setup(client, organizer)
    outsider = auth_headers(email="nobody@example.com", name="Nikdo")

    response = client.get("/api/tournaments/cup/payments/credited", headers=outsider)

    assert response.status_code == 403

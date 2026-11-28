"""A fencer entered by hand on an automatic tournament is a registration at once
(spec registration, A registration entered by hand): placed against capacity like
an in-app submission, carrying a variable symbol, dormant by origin, and sent
nothing of any kind. Import is a manual tournament's road only (spec
table-import)."""

import datetime

import pytest
from sqlalchemy import select

from app import emails, setup
from app.mail import get_mailer
from app.main import app
from app.models import (
    Currency,
    Fencer,
    ImportBatch,
    ManualRow,
    Registration,
    RegistrationDiscipline,
    RegistrationsKeptBy,
    RegistrationState,
    Team,
    Tournament,
)
from tests.conftest import import_statement, set_features
from tests.test_demotion import (
    CollectingMailer,
    admit,
    db_session,
    make_cup,
    settle,
    statement,
)


@pytest.fixture
def mailbox():
    mailer = CollectingMailer()
    app.dependency_overrides[get_mailer] = lambda: mailer
    yield mailer
    app.dependency_overrides.pop(get_mailer, None)


ENTRY = {"name": "Door Fencer", "nationality": "CZ", "email": "door@example.com"}


def enter(client, organizer, disciplines=("LS",), **fields):
    return client.post(
        "/api/tournaments/cup/manual-rows",
        json={**ENTRY, "disciplines": list(disciplines), **fields},
        headers=organizer,
    )


def entered(response) -> Registration:
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["row_id"] is None
    found = db_session().get(Registration, body["registration_id"])
    assert found is not None
    return found


def placements(registration: Registration) -> dict[str, bool]:
    return {e.discipline.slug: e.is_substitute for e in registration.entries}


def test_seated_priced_and_given_a_symbol_in_silence(client, auth_headers, mailbox):
    organizer = auth_headers()
    make_cup(client, organizer, capacities={"LS": 2})
    mailbox.sent.clear()

    registration = entered(enter(client, organizer))

    assert placements(registration) == {"LS": False}
    assert registration.vs is not None
    assert registration.total_amount == 1000
    assert registration.expires_at is None
    assert registration.clocks_dormant and registration.source_row_id is None
    assert setup.dormancy_cause(registration.tournament, registration) == (
        setup.DORMANT_ENTERED_BY_HAND
    )
    fencer = registration.fencer
    assert fencer.password_hash is None
    assert fencer.email == "door@example.com"
    assert mailbox.sent == []


def test_placed_per_discipline_like_a_submission(client, auth_headers, mailbox):
    organizer = auth_headers()
    make_cup(client, organizer, capacities={"LS": 1, "SA": 2})
    enter(client, organizer, email="first@example.com", name="First")

    registration = entered(enter(client, organizer, disciplines=("LS", "SA")))

    assert placements(registration) == {"LS": True, "SA": False}
    assert registration.total_amount == 1000


def test_every_discipline_queued_after_settlement(client, auth_headers, mailbox):
    organizer = auth_headers()
    make_cup(client, organizer, capacities={"LS": 5})
    settle(client, organizer)

    registration = entered(enter(client, organizer))

    assert placements(registration) == {"LS": True}
    assert registration.total_amount == 0


def test_not_demoted_at_settlement(client, auth_headers, mailbox):
    organizer = auth_headers()
    make_cup(client, organizer, capacities={"LS": 5})
    registration = entered(enter(client, organizer))
    mailbox.sent.clear()

    assert settle(client, organizer) == 0

    assert placements(db_session().get(Registration, registration.id)) == {"LS": False}
    assert mailbox.sent == []


def test_promoted_without_a_window_or_a_letter(client, auth_headers, mailbox):
    organizer = auth_headers()
    make_cup(client, organizer, capacities={"LS": 1})
    holder = auth_headers(email="holder@example.com", name="Holder")
    client.post("/api/tournaments/cup/register", json={"disciplines": ["LS"]}, headers=holder)
    registration = entered(enter(client, organizer))
    client.post("/api/tournaments/cup/my-registration/cancel", headers=holder)
    mailbox.sent.clear()

    admit(client, organizer, registration.vs)

    promoted = db_session().get(Registration, registration.id)
    assert promoted is not None
    assert placements(promoted) == {"LS": False}
    assert promoted.total_amount == 1000
    assert promoted.expires_at is None
    assert mailbox.sent == []


def test_a_bank_payment_is_credited_without_a_receipt(client, auth_headers, mailbox):
    organizer = auth_headers()
    make_cup(client, organizer, capacities={"LS": 2})
    registration = entered(enter(client, organizer))
    mailbox.sent.clear()

    result = import_statement(client, organizer, statement(registration.vs))

    assert result["matched"] == 1
    assert db_session().get(Registration, registration.id).settled
    assert mailbox.sent == []


def test_an_address_already_registered_here_is_refused(client, auth_headers, mailbox):
    organizer = auth_headers()
    make_cup(client, organizer, capacities={"LS": 5})
    fencer = auth_headers(email="door@example.com", name="Door Fencer")
    registered = client.post(
        "/api/tournaments/cup/register", json={"disciplines": ["LS"]}, headers=fencer
    ).json()

    response = enter(client, organizer)

    assert response.status_code == 409
    refusal = response.json()["detail"]["already_registered"]
    assert refusal["vs"] == registered["vs"]
    assert len(db_session().scalars(select(Registration)).all()) == 1


def test_an_address_held_elsewhere_stays_with_its_holder(client, auth_headers, mailbox):
    organizer = auth_headers()
    make_cup(client, organizer, capacities={"LS": 5})
    auth_headers(email="door@example.com", name="Someone With An Account")

    registration = entered(enter(client, organizer))

    assert registration.fencer.email is None
    assert registration.fencer.display_name == "Door Fencer"


def test_a_manual_tournament_still_takes_a_source_row(client, auth_headers):
    organizer = auth_headers()
    make_cup(client, organizer, external_registration_url="https://elsewhere.example/e")
    session = db_session()
    tournament = session.scalar(select(Tournament).where(Tournament.slug == "cup"))
    # the mode is fixed at publication; this tournament is made manual the way
    # one that was set so before publishing reads
    tournament.registrations_kept_by = RegistrationsKeptBy.ORGANIZER
    session.commit()

    response = enter(client, organizer)

    assert response.status_code == 201, response.text
    assert response.json()["registration_id"] is None
    assert db_session().scalars(select(ManualRow)).one().name == "Door Fencer"
    assert db_session().scalars(select(Registration)).all() == []


def test_an_import_into_an_automatic_tournament_is_refused(client, auth_headers):
    organizer = auth_headers()
    make_cup(client, organizer)

    response = client.post(
        "/api/tournaments/cup/import",
        files={"file": ("roster.csv", b"Name,Club\nA,B\n", "text/csv")},
        headers=organizer,
    )

    assert response.status_code == 409
    assert response.json()["detail"] == "import_needs_manual_mode"
    assert db_session().scalars(select(ImportBatch)).all() == []


def _hand_entry(dormant_source: str | None) -> tuple[Tournament, Fencer, Registration]:
    """Unsaved models of a registration dormant by origin on a tournament that
    collects — issued for a source row, or entered by hand where it has none."""
    tournament = Tournament(
        slug="cup",
        display_name="Cup",
        date=datetime.date(2099, 12, 5),
        language="cs",
        feature_payments=True,
        local_currency=Currency.CZK,
        bank_account="CZ6508000000192000145399",
        amount_tolerance_percent=0,
        eur_payments_enabled=False,
    )
    fencer = Fencer(display_name="Door Fencer", email="door@example.com", language="cs")
    registration = Registration(
        tournament=tournament,
        fencer=fencer,
        state=RegistrationState.RESERVED,
        registered_at=datetime.datetime(2026, 9, 1, tzinfo=datetime.UTC),
        vs=2601001,
        total_amount=1000,
        clocks_dormant=True,
        source_row_id=dormant_source,
        expires_at=None,
        weapon_rentals=[],
        afterparty=False,
        aftersparring=False,
    )
    registration.entries = [
        RegistrationDiscipline(is_substitute=False, queued_since=registration.registered_at)
    ]
    registration.teams = list[Team]()
    return tournament, fencer, registration


def test_no_letter_of_any_kind_reaches_a_hand_entry():
    """Every letter Squire composes about a registration, asked of a hand entry,
    sends nothing — including the surcharge that reaches an issued one despite
    its dormancy."""
    tournament, fencer, registration = _hand_entry(None)
    mailer = CollectingMailer()
    sends = [
        lambda: emails.send_registration_confirmation(mailer, tournament, fencer, registration),
        lambda: emails.send_amendment_confirmation(mailer, tournament, fencer, registration),
        lambda: emails.send_payment_reminder(mailer, tournament, fencer, registration),
        lambda: emails.send_reservation_expired(mailer, tournament, fencer, registration),
        lambda: emails.send_payment_received(mailer, tournament, fencer, registration),
        lambda: emails.send_partial_payment_received(
            mailer, tournament, fencer, registration, "local"
        ),
        lambda: emails.send_surcharge_due(
            mailer, tournament, fencer, registration, despite_dormancy=True
        ),
        lambda: emails.send_promoted(mailer, tournament, fencer, registration, "Longsword"),
        lambda: emails.send_reservation_reinstated(
            mailer, tournament, fencer, registration, "local", 100000
        ),
        lambda: emails.send_payment_after_expiry(mailer, tournament, fencer, registration),
        lambda: emails.send_demoted(mailer, tournament, fencer, registration, [], []),
        lambda: emails.send_payment_while_queued(mailer, tournament, fencer, registration),
    ]
    for send in sends:
        send()
    assert mailer.sent == []


def test_an_issued_registration_is_still_told_of_a_surcharge():
    tournament, fencer, registration = _hand_entry("imp:row")
    mailer = CollectingMailer()

    assert emails.send_surcharge_due(
        mailer, tournament, fencer, registration, despite_dormancy=True
    )
    assert len(mailer.sent) == 1


def team_cup(client, organizer, *, slots=1):
    """A published cup holding a team discipline of `slots` teams at 3000."""
    make_cup(client, organizer, capacities={"LS": 5})
    response = client.post(
        "/api/tournaments/cup/disciplines",
        json={
            "slug": "LS-T",
            "weapon": "LS",
            "kind": "team",
            "team_min": 2,
            "team_max": 4,
            "capacity": slots,
            "fee": 3000,
        },
        headers=organizer,
    )
    assert response.status_code == 201, response.text


def team_places(registration: Registration) -> dict[str, bool]:
    """Each team by name, and whether it waits."""
    return {team.name: team.waitlisted for team in registration.teams}


def test_a_team_entered_by_hand_is_a_silent_registration(client, auth_headers, mailbox):
    """A team alone makes a registration, seated, at the team fee, with a VS, an
    empty roster and no letter (spec registration, A team entered by hand)."""
    organizer = auth_headers()
    team_cup(client, organizer)
    mailbox.sent.clear()

    registration = entered(
        enter(client, organizer, disciplines=(), teams=[{"slug": "LS-T", "name": "Brno B"}])
    )

    assert team_places(registration) == {"Brno B": False}
    assert registration.teams[0].members == []
    assert registration.entries == []
    assert registration.total_amount == 3000
    assert registration.vs is not None
    # dormant by origin with no source row: the state every letter and the
    # composition reminder skip (test_team_disciplines,
    # test_composition_reminder_skips_a_registration_squire_does_not_write_to)
    assert registration.clocks_dormant
    assert registration.source_row_id is None
    assert mailbox.sent == []


def test_a_team_entered_into_a_full_discipline_waits_uncharged(client, auth_headers, mailbox):
    organizer = auth_headers()
    team_cup(client, organizer, slots=1)
    enter(
        client,
        organizer,
        disciplines=(),
        email="a@example.com",
        name="A",
        teams=[{"slug": "LS-T", "name": "First"}],
    )
    mailbox.sent.clear()

    registration = entered(
        enter(client, organizer, disciplines=(), teams=[{"slug": "LS-T", "name": "Late"}])
    )

    assert team_places(registration) == {"Late": True}
    assert registration.total_amount == 0
    assert mailbox.sent == []


def test_the_team_named_first_takes_the_one_free_place(client, auth_headers, mailbox):
    organizer = auth_headers()
    team_cup(client, organizer, slots=1)

    registration = entered(
        enter(
            client,
            organizer,
            teams=[{"slug": "LS-T", "name": "First"}, {"slug": "LS-T", "name": "Second"}],
        )
    )

    assert team_places(registration) == {"First": False, "Second": True}
    # the fencer's own LS seat and one team fee; the waiting team is not billed
    assert registration.total_amount == 1000 + 3000


def test_a_team_entered_after_settlement_waits(client, auth_headers, mailbox):
    organizer = auth_headers()
    team_cup(client, organizer, slots=4)
    settle(client, organizer)

    registration = entered(
        enter(client, organizer, disciplines=(), teams=[{"slug": "LS-T", "name": "Brno B"}])
    )

    assert team_places(registration) == {"Brno B": True}
    assert registration.total_amount == 0


def test_nothing_entered_is_refused(client, auth_headers, mailbox):
    organizer = auth_headers()
    team_cup(client, organizer)

    response = enter(client, organizer, disciplines=())

    assert response.status_code == 422
    assert response.json()["detail"] == "nothing_selected"
    assert db_session().scalars(select(Registration)).all() == []


def test_a_team_naming_an_individual_discipline_is_refused(client, auth_headers, mailbox):
    organizer = auth_headers()
    team_cup(client, organizer)

    response = enter(client, organizer, disciplines=(), teams=[{"slug": "LS", "name": "Brno B"}])

    assert response.status_code == 422
    assert response.json()["detail"] == {"discipline_not_team_kind": ["LS"]}
    assert db_session().scalars(select(Registration)).all() == []


def test_a_team_posted_to_a_manual_tournament_is_refused(client, auth_headers):
    """A manual row carries no teams (spec etl-console, Strict validation of a
    manual entry)."""
    organizer = auth_headers()
    team_cup(client, organizer)
    session = db_session()
    tournament = session.scalar(select(Tournament).where(Tournament.slug == "cup"))
    tournament.registrations_kept_by = RegistrationsKeptBy.ORGANIZER
    session.commit()

    response = enter(client, organizer, teams=[{"slug": "LS-T", "name": "Brno B"}])

    assert response.status_code == 422
    assert response.json()["detail"] == "teams_not_offered"
    assert db_session().scalars(select(ManualRow)).all() == []


def add_item(client, organizer, name, category, *, max_qty=1, price=100, **fields) -> int:
    """An item of the cup's, with whatever option it declares; its id."""
    set_features(client, organizer, "cup", feature_extras=True)
    response = client.post(
        "/api/tournaments/cup/extra-items",
        json={"name": name, "category": category, "price": price, "max_qty": max_qty, **fields},
        headers=organizer,
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


def test_a_team_entered_by_hand_holds_its_items_by_quantity(client, auth_headers, mailbox):
    """Four sabres, as the form would hold them, priced with the team fee; and
    the team's id comes back so the console can save its members (design
    add-hand-entered-teams D2, D8)."""
    organizer = auth_headers()
    team_cup(client, organizer)
    sabre = add_item(client, organizer, "Sabre", "rental", max_qty=4)

    response = enter(
        client,
        organizer,
        disciplines=(),
        teams=[{"slug": "LS-T", "name": "Brno B"}],
        extras=[{"extra_item_id": sabre, "qty": 4}],
    )
    registration = entered(response)

    assert [(e.item.name, e.qty) for e in registration.extra_selections] == [("Sabre", 4)]
    assert registration.total_amount == 3000 + 4 * 100
    assert response.json()["team_ids"] == [registration.teams[0].id]


def test_an_unanswered_option_is_refused(client, auth_headers, mailbox):
    organizer = auth_headers()
    make_cup(client, organizer, capacities={"LS": 5})
    shirt = add_item(client, organizer, "T-shirt", "merch", option_label="size")

    response = enter(client, organizer, extras=[{"extra_item_id": shirt, "qty": 1}])

    assert response.status_code == 422
    assert response.json()["detail"] == {"option_required": [shirt]}
    assert db_session().scalars(select(Registration)).all() == []


def test_items_by_name_are_refused_where_the_entry_is_a_registration(client, auth_headers, mailbox):
    """One shape per mode, so nothing posted is silently dropped (design
    add-hand-entered-teams D2)."""
    organizer = auth_headers()
    make_cup(client, organizer, capacities={"LS": 5})
    add_item(client, organizer, "longsword", "rental")

    response = enter(client, organizer, weapon_rentals=["longsword"])

    assert response.status_code == 422
    assert response.json()["detail"] == "items_by_name_not_offered"
    assert db_session().scalars(select(Registration)).all() == []


def test_items_by_quantity_are_refused_where_the_entry_is_a_row(client, auth_headers):
    organizer = auth_headers()
    make_cup(client, organizer, capacities={"LS": 5})
    sabre = add_item(client, organizer, "Sabre", "rental")
    session = db_session()
    tournament = session.scalar(select(Tournament).where(Tournament.slug == "cup"))
    tournament.registrations_kept_by = RegistrationsKeptBy.ORGANIZER
    session.commit()

    response = enter(client, organizer, extras=[{"extra_item_id": sabre, "qty": 1}])

    assert response.status_code == 422
    assert response.json()["detail"] == "items_by_quantity_not_offered"
    assert db_session().scalars(select(ManualRow)).all() == []

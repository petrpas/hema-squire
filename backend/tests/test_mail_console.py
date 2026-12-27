"""The Mail phase's reads (spec mail-console)."""

import pytest
from sqlalchemy import select

from app.mail import get_mailer
from app.main import app
from app.models import Fencer, MailRecord, Registration, RegistrationState, Tournament
from tests.api_token_support import bearer, make_token
from tests.conftest import publish, set_features
from tests.test_mail_content import CollectingMailer, db_session

MAIL = "/api/tournaments/cup/mail"


@pytest.fixture
def mailbox():
    mailer = CollectingMailer()
    app.dependency_overrides[get_mailer] = lambda: mailer
    yield mailer
    app.dependency_overrides.pop(get_mailer, None)


def setup(client, organizer, slug="cup", *, manual=False):
    client.post(
        "/api/tournaments",
        json={"slug": slug, "display_name": slug.title(), "date": "2099-12-05"},
        headers=organizer,
    )
    set_features(client, organizer, slug, feature_teams=True)
    for body in (
        {"slug": "LS", "weapon": "LS", "capacity": 10, "fee": 1000},
        {
            "slug": "TEAM",
            "weapon": "LS",
            "kind": "team",
            "team_min": 2,
            "team_max": 3,
            "capacity": 4,
            "fee": 2000,
        },
    ):
        created = client.post(f"/api/tournaments/{slug}/disciplines", json=body, headers=organizer)
        assert created.status_code == 201, created.text
    if manual:
        switched = client.patch(
            f"/api/tournaments/{slug}/registrations-kept-by",
            json={"registrations_kept_by": "organizer"},
            headers=organizer,
        )
        assert switched.status_code == 200, switched.text
        client.patch(
            f"/api/tournaments/{slug}",
            json={"external_registration_url": "https://klub.cz/prihlaska"},
            headers=organizer,
        )
    publish(client, organizer, slug)


def register(client, auth_headers, email, name, slug="cup", **selection):
    headers = auth_headers(email=email, name=name)
    response = client.post(
        f"/api/tournaments/{slug}/register",
        json={"disciplines": ["LS"], **selection},
        headers=headers,
    )
    assert response.status_code == 201, response.text
    return headers


def read(client, headers, url=MAIL) -> dict:
    response = client.get(url, headers=headers)
    assert response.status_code == 200, response.text
    return response.json()


def test_a_fencer_and_their_team_are_one_row_with_one_address(client, auth_headers, mailbox):
    organizer = auth_headers()
    setup(client, organizer)
    wolves = [{"slug": "TEAM", "name": "Vlci"}]
    register(client, auth_headers, "jan@example.com", "Jan", teams=wolves)
    register(
        client,
        auth_headers,
        "eva@example.com",
        "Eva",
        disciplines=[],
        teams=[{"slug": "TEAM", "name": "Lišky"}],
    )

    jan, eva = read(client, organizer)["rows"]

    assert (jan["name"], jan["email"], jan["fights"]) == ("Jan", "jan@example.com", True)
    assert jan["disciplines"] == ["LS"]
    assert jan["teams"] == [{"name": "Vlci", "discipline": "TEAM"}]
    # the holder fights nothing, so the console leads with the team
    assert (eva["name"], eva["fights"], eva["disciplines"]) == ("Eva", False, [])


def test_a_row_states_the_seats_own_address_or_none(client, auth_headers, mailbox):
    organizer = auth_headers()
    setup(client, organizer)
    register(client, auth_headers, "jan@example.com", "Jan")
    register(client, auth_headers, "eva@example.com", "Eva")
    session = db_session()
    jan, eva = session.scalars(select(Registration).order_by(Registration.id))
    jan.contact_email = "klub@example.com"
    eva.fencer.email = None
    session.commit()

    assert [r["email"] for r in read(client, organizer)["rows"]] == ["klub@example.com", None]


def test_a_cancelled_registration_with_messages_stays_after_the_live_ones(
    client, auth_headers, mailbox
):
    organizer = auth_headers()
    setup(client, organizer)
    register(client, auth_headers, "a@example.com", "Anna")
    register(client, auth_headers, "b@example.com", "Bára")
    register(client, auth_headers, "c@example.com", "Cyril")
    register(client, auth_headers, "d@example.com", "Dan")
    session = db_session()
    anna, bara, cyril, _dan = session.scalars(select(Registration).order_by(Registration.id))
    anna.state = RegistrationState.CANCELLED
    bara.state = RegistrationState.EXPIRED
    cyril.state = RegistrationState.CANCELLED
    # nothing was ever written to Cyril, so nothing keeps the row
    for record in session.scalars(select(MailRecord).where(MailRecord.registration_id == cyril.id)):
        record.registration_id = None
    session.commit()

    rows = read(client, organizer)["rows"]

    assert [(r["name"], r["live"]) for r in rows] == [
        ("Dan", True),
        ("Bára", False),
        ("Anna", False),
    ]


def test_messages_are_newest_first_and_name_the_departed(client, auth_headers, mailbox):
    organizer = auth_headers()
    setup(client, organizer)
    register(client, auth_headers, "jan@example.com", "Jan")
    row = read(client, organizer)["rows"][0]
    swapped = client.post(
        "/api/tournaments/cup/rules",
        json={
            "phase": "fencers",
            "kind": "row_substitute",
            "target": row["id"],
            "payload": {"name": "Petr", "email": "petr@example.com"},
        },
        headers=organizer,
    )
    assert swapped.status_code == 201, swapped.text

    data = read(client, organizer)

    [seat] = data["rows"]
    assert (seat["name"], seat["email"]) == ("Petr", "petr@example.com")
    assert [m["recipient"] for m in data["messages"]] == [
        "jan@example.com",  # told their place was taken
        "petr@example.com",
        "jan@example.com",  # the confirmation
    ]
    assert {m["registration_id"] for m in data["messages"]} == {seat["registration_id"]}
    assert all("text" not in m for m in data["messages"])


def test_a_manual_tournament_lists_its_rows(client, auth_headers, mailbox):
    organizer = auth_headers()
    setup(client, organizer, manual=True)
    for entry in ({"name": "Ruka", "email": "ruka@example.com"}, {"name": "Bez Adresy"}):
        made = client.post(
            "/api/tournaments/cup/manual-rows",
            json={"disciplines": ["LS"], **entry},
            headers=organizer,
        )
        assert made.status_code == 201, made.text

    data = read(client, organizer)

    assert [(r["name"], r["email"], r["disciplines"], r["live"]) for r in data["rows"]] == [
        ("Ruka", "ruka@example.com", ["LS"], True),
        ("Bez Adresy", None, ["LS"], True),
    ]
    assert data["messages"] == []


class Refusing:
    def send(self, message):
        raise OSError("mailbox unavailable")


def test_a_refused_message_waits_and_states_the_error(client, auth_headers, mailbox):
    organizer = auth_headers()
    setup(client, organizer)
    app.dependency_overrides[get_mailer] = lambda: Refusing()
    register(client, auth_headers, "jan@example.com", "Jan")

    [message] = read(client, organizer)["messages"]
    assert message["state"] == "waiting"
    assert "mailbox unavailable" in message["last_error"]


def test_a_message_is_read_with_its_text(client, auth_headers, mailbox):
    organizer = auth_headers()
    setup(client, organizer)
    register(client, auth_headers, "jan@example.com", "Jan")
    [listed] = read(client, organizer)["messages"]

    message = read(client, organizer, f"{MAIL}/{listed['id']}")

    assert message["state"] == "sent"
    assert "Jan" in message["text"]
    assert message["attachments"] == []


def test_another_tournaments_message_is_not_found(client, auth_headers, mailbox):
    organizer = auth_headers()
    setup(client, organizer)
    setup(client, organizer, "open")
    register(client, auth_headers, "jan@example.com", "Jan", slug="open")
    foreign = db_session().scalars(select(MailRecord)).one().id

    through_cup = client.get(f"{MAIL}/{foreign}", headers=organizer)
    missing = client.get(f"{MAIL}/{foreign + 1000}", headers=organizer)

    assert through_cup.status_code == missing.status_code == 404
    assert through_cup.json() == missing.json()
    assert read(client, organizer)["messages"] == []


def test_a_stranger_and_a_token_are_refused(client, auth_headers, mailbox):
    organizer = auth_headers()
    setup(client, organizer)
    entrant = register(client, auth_headers, "jan@example.com", "Jan")
    message = db_session().scalars(select(MailRecord)).one().id
    token = bearer(make_token(client, organizer, setup="write", data="write"))

    for url in (MAIL, f"{MAIL}/{message}"):
        assert client.get(url, headers=entrant).status_code == 403
        assert client.get(url, headers=token).status_code == 401
        assert client.get(url).status_code == 401


def test_an_import_clear_leaves_the_message_without_its_registration(client, auth_headers, mailbox):
    """The registration goes with its row; what was sent stays the tournament's."""
    from app import importclear
    from app.models import ImportBatch

    organizer = auth_headers()
    setup(client, organizer)
    register(client, auth_headers, "jan@example.com", "Jan")
    session = db_session()
    registration = session.scalars(select(Registration)).one()
    registration.source_row_id = "imp:abc"
    cup = session.scalars(select(Tournament)).one()
    owner = session.scalars(select(Fencer).where(Fencer.id == cup.owner_id)).one()
    session.add(
        ImportBatch(tournament_id=cup.id, filename="f.csv", uploaded_by=owner.id, row_count=0)
    )
    session.commit()

    importclear.clear_imports(session, cup)

    data = read(client, organizer)
    assert data["rows"] == []
    assert [m["registration_id"] for m in data["messages"]] == [None]

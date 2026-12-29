"""The public entrant rosters (spec public-entrants, public-browsing)."""

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select

from app import matching
from app.db import get_session
from app.main import app
from app.models import (
    Discipline,
    ImportBatch,
    PaymentMode,
    Registration,
    RegistrationsKeptBy,
    Tournament,
)
from tests.conftest import credit_registration, enable_payments, publish, set_fio_token


def db_session():
    return next(app.dependency_overrides[get_session]())


def setup_tournament(client, organizer, *, payments=True, sabre_capacity=1):
    client.post(
        "/api/tournaments",
        json={"slug": "cup", "display_name": "Cup", "date": "2099-12-05"},
        headers=organizer,
    )
    client.patch(
        "/api/tournaments/cup",
        json={"city": "Brno", "organizers": [{"name": "Cup Org", "link": None}]},
        headers=organizer,
    )
    client.post(
        "/api/tournaments/cup/disciplines",
        json={"slug": "LS", "weapon": "LS", "capacity": 10, "fee": 800},
        headers=organizer,
    )
    client.post(
        "/api/tournaments/cup/disciplines",
        json={"slug": "SB", "weapon": "SB", "capacity": sabre_capacity, "fee": 500},
        headers=organizer,
    )
    if payments:
        enable_payments(client, organizer, "cup")
        client.patch(
            "/api/tournaments/cup",
            json={"bank_account": "CZ6508000000192000145399"},
            headers=organizer,
        )
    publish(client, organizer, "cup")


def register(client, headers, disciplines=("LS",), **overrides):
    response = client.post(
        "/api/tournaments/cup/register",
        json={"disciplines": list(disciplines), **overrides},
        headers=headers,
    )
    assert response.status_code in (200, 201), response.text
    return response.json()


def pay(vs):
    session = db_session()
    registration = session.scalar(select(Registration).where(Registration.vs == vs))
    assert registration is not None
    credit_registration(session, registration, registration.total_amount * 100)


def tournament_row(session):
    tournament = session.scalar(select(Tournament).where(Tournament.slug == "cup"))
    assert tournament is not None
    return tournament


def rosters(client):
    response = client.get("/api/tournaments/cup/entrants")
    assert response.status_code == 200, response.text
    return {roster["slug"]: roster for roster in response.json()["rosters"]}


def seated(roster):
    return [(row["number"], row["name"], row["paid"], row["faded"]) for row in roster["seated"]]


# ------------------------------------------------------------- publication


def test_rosters_answer_without_a_credential(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer)
    register(client, auth_headers(email="a@example.com", name="Adéla"))

    anonymous = client.get("/api/tournaments/cup/entrants").json()
    signed_in = client.get(
        "/api/tournaments/cup/entrants", headers=auth_headers(email="z@example.com", name="Z")
    ).json()

    assert anonymous == signed_in
    assert [r["slug"] for r in anonymous["rosters"]] == ["LS", "SB"]


def test_a_cancelled_tournament_names_nobody(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer)
    register(client, auth_headers(email="a@example.com", name="Adéla"))
    session = db_session()
    tournament_row(session).cancelled_at = datetime.now(UTC)
    session.commit()

    response = client.get("/api/tournaments/cup/entrants")

    assert response.status_code == 404
    assert "Adéla" not in response.text


def test_a_draft_is_not_found(client, auth_headers):
    organizer = auth_headers()
    client.post(
        "/api/tournaments",
        json={"slug": "cup", "display_name": "Cup", "date": "2099-12-05"},
        headers=organizer,
    )
    assert client.get("/api/tournaments/cup/entrants").status_code == 404


def test_the_answer_carries_no_contact_or_money(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer)
    vs = register(client, auth_headers(email="a@example.com", name="Adéla"))["vs"]

    text = client.get("/api/tournaments/cup/entrants").text

    assert "a@example.com" not in text
    assert str(vs) not in text
    assert "800" not in text


# ------------------------------------------------------------ the rows


def test_unpaid_entrants_are_shown_faded_after_the_paid(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer)
    register(client, auth_headers(email="a@example.com", name="Adéla"))
    boris = register(client, auth_headers(email="b@example.com", name="Boris"))
    pay(boris["vs"])

    assert seated(rosters(client)["LS"]) == [
        (1, "Boris", "yes", False),
        (2, "Adéla", "no", True),
    ]


def test_the_organizers_correction_and_cancellation_reach_the_roster(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer)
    register(client, auth_headers(email="a@example.com", name="Jan Novak"))
    duplicate = register(client, auth_headers(email="b@example.com", name="Duplicate"))
    rows = {
        row["name"]: row["id"]
        for row in client.get("/api/tournaments/cup/sheet", headers=organizer).json()["rows"]
    }
    response = client.post(
        "/api/tournaments/cup/rules",
        json={
            "phase": "parsing",
            "kind": "field_edit",
            "target": rows["Jan Novak"],
            "payload": {"field": "name", "value": "Jan Novák"},
        },
        headers=organizer,
    )
    assert response.status_code == 201, response.text
    registration = db_session().scalar(
        select(Registration).where(Registration.vs == duplicate["vs"])
    )
    assert registration is not None
    cancelled = client.post(
        f"/api/tournaments/cup/registrations/{registration.id}/cancel", json={}, headers=organizer
    )
    assert cancelled.status_code == 200, cancelled.text

    assert [row["name"] for row in rosters(client)["LS"]["seated"]] == ["Jan Novák"]


def test_a_nationality_is_read_as_a_country_for_its_flag(client, auth_headers):
    """Whatever vocabulary a nationality is written in, the roster reads the
    country once, for the flag; a spelling no country can be read from stands
    as written (spec public-entrants, Nationality is stated as a flag)."""
    organizer = auth_headers()
    setup_tournament(client, organizer)
    register(client, auth_headers(email="a@example.com", name="Adéla"))
    register(client, auth_headers(email="b@example.com", name="Boris"))
    rows = {
        row["name"]: row["id"]
        for row in client.get("/api/tournaments/cup/sheet", headers=organizer).json()["rows"]
    }
    for name, nationality in (("Adéla", "Czech Republic"), ("Boris", "Bohemia")):
        response = client.post(
            "/api/tournaments/cup/rules",
            json={
                "phase": "parsing",
                "kind": "field_edit",
                "target": rows[name],
                "payload": {"field": "nationality", "value": nationality},
            },
            headers=organizer,
        )
        assert response.status_code == 201, response.text

    stated = {
        row["name"]: (row["nationality"], row["country"]) for row in rosters(client)["LS"]["seated"]
    }

    assert stated["Adéla"][1] == "CZ"
    assert stated["Boris"] == ("Bohemia", None)


def lapse_window(vs):
    session = db_session()
    registration = session.scalar(select(Registration).where(Registration.vs == vs))
    assert registration is not None
    registration.expires_at = datetime.now(UTC) - timedelta(hours=1)
    session.commit()


def test_an_expired_reservation_is_gone(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer)
    vs = register(client, auth_headers(email="a@example.com", name="Adéla"))["vs"]
    lapse_window(vs)
    processed = client.post("/api/tournaments/cup/payments/process", headers=organizer)
    assert processed.status_code == 200, processed.text

    assert rosters(client)["LS"]["seated"] == []


def test_a_passed_window_keeps_the_seat_until_the_expiry_pass(client, auth_headers):
    """A seat is free once its registration has stopped being reserved, not
    once its window has passed (spec registration, Capacity and substitutes):
    until the expiry pass has acted the entrant is listed, the seat is counted
    and whoever comes next waits."""
    organizer = auth_headers()
    setup_tournament(client, organizer, sabre_capacity=1)
    adela = register(client, auth_headers(email="a@example.com", name="Adéla"), ("SB",))
    lapse_window(adela["vs"])

    assert [row["name"] for row in rosters(client)["SB"]["seated"]] == ["Adéla"]
    (sabre,) = [
        a for a in client.get("/api/tournaments/cup/availability").json() if a["slug"] == "SB"
    ]
    assert (sabre["entered"], sabre["taken"]) == (1, 1)

    register(client, auth_headers(email="b@example.com", name="Boris"), ("SB",))

    roster = rosters(client)["SB"]
    assert [row["name"] for row in roster["seated"]] == ["Adéla"]
    assert [row["name"] for row in roster["queued"]] == ["Boris"]


def test_a_hand_tick_is_the_only_mark_where_squire_does_not_collect(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer, payments=False)
    adela = register(client, auth_headers(email="a@example.com", name="Adéla"))
    register(client, auth_headers(email="b@example.com", name="Boris"))
    session = db_session()
    registration = session.scalar(select(Registration).where(Registration.vs == adela["vs"]))
    assert registration is not None
    response = client.post(
        f"/api/tournaments/cup/registrations/{registration.id}/settled?settled=true",
        headers=organizer,
    )
    assert response.status_code == 200, response.text

    assert sorted(seated(rosters(client)["LS"])) == [
        (1, "Adéla", "yes", False),
        (2, "Boris", None, False),
    ]


def set_mode(client, organizer, mode, **extra):
    """Put the tournament in `mode` with a seating deadline still to come. A
    deposit holds a seat on a sliding window, so it is offered only where a
    bank feed that arrives by itself is configured (spec tournament-admin)."""
    if mode == "deposit":
        set_fio_token(client, organizer, "cup", "test-feed-token")
    response = client.patch(
        "/api/tournaments/cup",
        json={"payment_mode": mode, "seating_deadline": "2099-11-01", **extra},
        headers=organizer,
    )
    assert response.status_code == 200, response.text


def pass_the_seating_deadline():
    """Move the deadline into the past. It is validated against the
    registration close on write, so a test that wants a passed one sets it
    directly (mirrors tests/test_payment_modes.set_seating_deadline)."""
    session = db_session()
    tournament_row(session).seating_deadline = datetime.now(UTC).date() - timedelta(days=1)
    session.commit()


def test_nothing_is_claimed_before_the_seating_deadline(client, auth_headers):
    """In reservation mode nothing is owed until the seating deadline (spec
    registration, Payment mode), so a roster reading no before then would
    state a failure to pay against somebody nobody has asked."""
    organizer = auth_headers()
    setup_tournament(client, organizer)
    set_mode(client, organizer, "reservation")
    register(client, auth_headers(email="a@example.com", name="Adéla"))
    boris = register(client, auth_headers(email="b@example.com", name="Boris"))
    pay(boris["vs"])

    assert seated(rosters(client)["LS"]) == [
        # paying early is not something the roster hides
        (1, "Boris", "yes", False),
        (2, "Adéla", None, False),
    ]


def test_the_seating_deadline_is_when_the_roster_may_say_no(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer)
    set_mode(client, organizer, "reservation")
    register(client, auth_headers(email="a@example.com", name="Adéla"))
    pass_the_seating_deadline()

    assert seated(rosters(client)["LS"]) == [(1, "Adéla", "no", True)]


def test_an_organizers_early_close_says_no_as_the_deadline_would(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer)
    set_mode(client, organizer, "reservation")
    register(client, auth_headers(email="a@example.com", name="Adéla"))
    session = db_session()
    tournament_row(session).seating_settled_at = datetime.now(UTC)
    session.commit()

    assert seated(rosters(client)["LS"]) == [(1, "Adéla", "no", True)]


def test_a_deposit_paid_carries_no_mark(client, auth_headers):
    """Crediting the deposit closes the payment window and leaves the balance
    owed by the seating deadline (spec payments): a date that has not come."""
    organizer = auth_headers()
    setup_tournament(client, organizer)
    set_mode(client, organizer, "deposit", deposit_amount=200)
    adela = register(client, auth_headers(email="a@example.com", name="Adéla"))

    # the deposit is owed at registration, and a window runs for it
    assert seated(rosters(client)["LS"]) == [(1, "Adéla", "no", True)]

    session = db_session()
    registration = session.scalar(select(Registration).where(Registration.vs == adela["vs"]))
    assert registration is not None
    credit_registration(session, registration, 20000)
    # the application's own discharge, so the test does not imitate it
    matching._apply_deposit_threshold(  # pyright: ignore[reportPrivateUsage]  the public path needs a bank feed; this is the transition under test
        session, tournament_row(session), None, registration, "local", "test"
    )
    session.commit()
    assert registration.expires_at is None

    assert seated(rosters(client)["LS"]) == [(1, "Adéla", None, False)]


# ------------------------------------------------------------ the queue


def test_the_queue_follows_the_line_in_queue_order(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer)
    register(client, auth_headers(email="a@example.com", name="Adéla"), disciplines=("SB",))
    register(client, auth_headers(email="b@example.com", name="Boris"), disciplines=("SB",))
    cyril = auth_headers(email="c@example.com", name="Cyril")
    register(client, cyril, disciplines=("SB",))

    sabre = rosters(client)["SB"]

    assert sabre["line"] is True
    assert [row["name"] for row in sabre["seated"]] == ["Adéla"]
    assert [(row["number"], row["name"]) for row in sabre["queued"]] == [(1, "Boris"), (2, "Cyril")]
    # the number the fencer reads on their own registration
    own = client.get("/api/tournaments/cup/my-registration", headers=cyril).json()
    (entry,) = own["entries"]
    assert entry["queue_position"] == 2


def test_a_queued_row_states_nothing_about_money(client, auth_headers):
    """The registration's settled state covers its seats: on a queued row it
    would claim payment for a placement that is not priced."""
    organizer = auth_headers()
    setup_tournament(client, organizer)
    register(client, auth_headers(email="a@example.com", name="Adéla"), disciplines=("SB",))
    mixed = register(
        client, auth_headers(email="b@example.com", name="Boris"), disciplines=("LS", "SB")
    )
    pay(mixed["vs"])
    register(client, auth_headers(email="c@example.com", name="Cyril"), disciplines=("SB",))

    by_slug = rosters(client)

    assert seated(by_slug["LS"]) == [(1, "Boris", "yes", False)]
    assert [(row["name"], row["paid"], row["faded"]) for row in by_slug["SB"]["queued"]] == [
        ("Boris", None, False),
        ("Cyril", None, False),
    ]


def test_a_conditional_placement_is_marked(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer)
    register(client, auth_headers(email="a@example.com", name="Adéla"), disciplines=("SB",))
    register(
        client,
        auth_headers(email="b@example.com", name="Boris"),
        disciplines=("LS", "SB"),
        condition=["LS", "SB"],
    )

    by_slug = rosters(client)

    (boris,) = by_slug["SB"]["queued"]
    assert boris["conditional"] is True
    # waiting for all of them, he holds no seat in Longsword either
    assert [(row["name"], row["conditional"]) for row in by_slug["LS"]["queued"]] == [
        ("Boris", True)
    ]


def test_manual_mode_shows_no_queue_and_no_line(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer, payments=False)
    register(client, auth_headers(email="a@example.com", name="Adéla"))
    register(client, auth_headers(email="b@example.com", name="Boris"))
    session = db_session()
    tournament = tournament_row(session)
    tournament.registrations_kept_by = RegistrationsKeptBy.ORGANIZER
    # an imported roster may seat beyond capacity
    longsword = session.scalar(
        select(Discipline).where(Discipline.tournament_id == tournament.id, Discipline.slug == "LS")
    )
    assert longsword is not None
    longsword.capacity = 1
    session.commit()

    roster = rosters(client)["LS"]

    assert roster["line"] is False
    assert roster["capacity"] is None
    assert roster["queued"] == []
    assert [(row["number"], row["name"]) for row in roster["seated"]] == [
        (1, "Adéla"),
        (2, "Boris"),
    ]


def test_a_held_tournament_keeps_its_rosters_without_a_queue(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer)
    register(client, auth_headers(email="a@example.com", name="Adéla"), disciplines=("SB",))
    register(client, auth_headers(email="b@example.com", name="Boris"), disciplines=("SB",))
    session = db_session()
    tournament_row(session).date = datetime.now(UTC).date() - timedelta(days=30)
    session.commit()

    sabre = rosters(client)["SB"]

    assert [row["name"] for row in sabre["seated"]] == ["Adéla"]
    assert sabre["queued"] == []
    assert sabre["line"] is False


def test_an_organizer_kept_list_states_when_the_roster_reached_squire(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer, payments=False)
    register(client, auth_headers(email="a@example.com", name="Adéla"))
    assert client.get("/api/tournaments/cup/entrants").json()["as_of"] is None

    session = db_session()
    tournament = tournament_row(session)
    tournament.registrations_kept_by = RegistrationsKeptBy.ORGANIZER
    session.add(
        ImportBatch(
            tournament_id=tournament.id,
            filename="roster.csv",
            uploaded_by=1,
            uploaded_at=datetime(2026, 8, 30, 9, 15, tzinfo=UTC),
            row_count=54,
        )
    )
    session.commit()

    assert client.get("/api/tournaments/cup/entrants").json()["as_of"].startswith("2026-08-30")


# ------------------------------------------------------------ teams


def setup_team_tournament(client, organizer):
    client.post(
        "/api/tournaments",
        json={"slug": "cup", "display_name": "Cup", "date": "2099-12-05"},
        headers=organizer,
    )
    client.patch(
        "/api/tournaments/cup",
        json={"city": "Brno", "organizers": [{"name": "Cup Org", "link": None}]},
        headers=organizer,
    )
    client.post(
        "/api/tournaments/cup/disciplines",
        json={
            "slug": "TM",
            "weapon": "LS",
            "capacity": 1,
            "fee": 3000,
            "kind": "team",
            "team_min": 2,
            "team_max": 4,
        },
        headers=organizer,
    )
    publish(client, organizer, "cup")


def enter_team(client, headers, name):
    return register(client, headers, disciplines=(), teams=[{"slug": "TM", "name": name}])


def test_a_team_is_listed_with_its_members_and_the_waitlist_below(client, auth_headers):
    organizer = auth_headers()
    setup_team_tournament(client, organizer)
    captain = auth_headers(email="a@example.com", name="Adéla")
    team_id = enter_team(client, captain, "Draci")["teams"][0]["id"]
    response = client.put(
        f"/api/tournaments/cup/my-registration/teams/{team_id}/roster",
        json={
            "members": [
                {"name": "Eva", "club": "Klub X", "nationality": "England"},
                {"name": "Filip"},
            ]
        },
        headers=captain,
    )
    assert response.status_code == 200, response.text
    enter_team(client, auth_headers(email="b@example.com", name="Boris"), "Vlci")

    roster = rosters(client)["TM"]

    assert roster["kind"] == "team"
    (draci,) = roster["seated"]
    assert draci["name"] == "Draci"
    assert [(m["name"], m["club"]) for m in draci["members"]] == [
        ("Eva", "Klub X"),
        ("Filip", None),
    ]
    # England is the United Kingdom's flag; a member with no nationality has none
    assert [m["country"] for m in draci["members"]] == ["GB", None]
    (vlci,) = roster["queued"]
    assert (vlci["number"], vlci["name"], vlci["members"], vlci["paid"]) == (1, "Vlci", [], None)


def test_a_seated_team_owing_nothing_yet_carries_no_mark(client, auth_headers):
    """A team's cell states its entering registration under the rules of the
    Paid column (spec public-entrants), so a reservation-mode team discipline
    reads nothing about money until the seating deadline."""
    organizer = auth_headers()
    setup_team_tournament(client, organizer)
    enable_payments(client, organizer, "cup")
    # a priced tournament cannot stay published without an account to pay into
    set_mode(client, organizer, "reservation", bank_account="CZ6508000000192000145399")
    enter_team(client, auth_headers(email="a@example.com", name="Adéla"), "Draci")

    (draci,) = rosters(client)["TM"]["seated"]
    assert (draci["name"], draci["paid"], draci["faded"]) == ("Draci", None, False)

    pass_the_seating_deadline()

    (draci,) = rosters(client)["TM"]["seated"]
    assert (draci["paid"], draci["faded"]) == ("no", True)


# ------------------------------------------------------------ the counts


def test_a_removed_row_is_not_counted_but_keeps_its_seat(client, auth_headers):
    """The count beside the capacity is who the public is shown; the seat a
    row deleted before `organizer-cancels-registration` holds is a separate
    matter (spec public-entrants). Such a deletion can no longer be made, so
    the rule is written as it stood then."""
    from app.models import Rule

    organizer = auth_headers()
    setup_tournament(client, organizer)
    register(client, auth_headers(email="a@example.com", name="Adéla"))
    register(client, auth_headers(email="b@example.com", name="Boris"))
    rows = {
        row["name"]: row["id"]
        for row in client.get("/api/tournaments/cup/sheet", headers=organizer).json()["rows"]
    }
    session = db_session()
    session.add(
        Rule(
            tournament_id=tournament_row(session).id,
            phase="fencers",
            kind="row_delete",
            target=rows["Boris"],
            payload={},
            created_by=1,
        )
    )
    session.commit()

    (longsword,) = [
        a for a in client.get("/api/tournaments/cup/availability").json() if a["slug"] == "LS"
    ]
    assert (longsword["entered"], longsword["taken"]) == (1, 2)
    (card,) = client.get("/api/tournaments/open").json()
    assert {d["slug"]: d["entered"] for d in card["disciplines"]}["LS"] == 1

    restored = client.post(
        "/api/tournaments/cup/rules",
        json={"phase": "parsing", "kind": "row_restore", "target": rows["Boris"], "payload": {}},
        headers=organizer,
    )
    assert restored.status_code == 201, restored.text
    (longsword,) = [
        a for a in client.get("/api/tournaments/cup/availability").json() if a["slug"] == "LS"
    ]
    assert longsword["entered"] == 2


# ------------------------------------------------------------ side events


def add_item(client, organizer, name, category, capacity=None, **fields):
    response = client.post(
        "/api/tournaments/cup/extra-items",
        json={"name": name, "category": category, "price": 300, "capacity": capacity, **fields},
        headers=organizer,
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


def test_seminars_and_other_events_have_rosters_the_afterparty_does_not(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer)
    seminar = add_item(client, organizer, "Seminář Liechtenauer", "seminar")
    add_item(client, organizer, "Afterparty", "afterparty")
    walk = add_item(client, organizer, "Prohlídka hradu", "other_action")
    add_item(client, organizer, "Tričko", "merch")
    register(
        client,
        auth_headers(email="a@example.com", name="Adéla"),
        extras=[{"extra_item_id": seminar}],
    )
    paid = register(
        client,
        auth_headers(email="b@example.com", name="Boris"),
        extras=[{"extra_item_id": seminar}, {"extra_item_id": walk}],
    )
    pay(paid["vs"])

    by_slug = rosters(client)

    # the disciplines first, then the events in the order they were offered
    assert [(r["kind"], r["slug"]) for r in by_slug.values()] == [
        ("individual", "LS"),
        ("individual", "SB"),
        ("event", str(seminar)),
        ("event", str(walk)),
    ]
    assert by_slug[str(seminar)]["name"] == "Seminář Liechtenauer"
    assert seated(by_slug[str(seminar)]) == [(1, "Boris", "yes", False), (2, "Adéla", "no", True)]
    assert [row["name"] for row in by_slug[str(walk)]["seated"]] == ["Boris"]
    assert by_slug[str(seminar)]["line"] is False


def test_an_unlisted_side_event_has_no_roster_and_is_not_mentioned(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer)
    seminar = add_item(client, organizer, "Seminář", "seminar")
    dormitory = add_item(client, organizer, "Ubytovna", "other_action", public_roster=False)
    # listed as far as the flag goes, and still an afterparty
    add_item(client, organizer, "Afterparty", "afterparty", public_roster=True)
    register(
        client,
        auth_headers(email="a@example.com", name="Adéla"),
        extras=[{"extra_item_id": dormitory}],
    )

    by_slug = rosters(client)

    assert list(by_slug) == ["LS", "SB", str(seminar)]
    # still listed where she fences, and nothing there mentions the dormitory
    assert [row["name"] for row in by_slug["LS"]["seated"]] == ["Adéla"]
    assert by_slug[str(seminar)]["seated"] == []
    assert "Ubytovna" not in client.get("/api/tournaments/cup/entrants").text


def test_the_choice_outlives_a_change_of_category_and_can_be_taken_back(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer)
    item = add_item(client, organizer, "Ubytovna", "other_action", public_roster=False)

    def save(**fields):
        response = client.patch(
            f"/api/tournaments/cup/extra-items/{item}",
            json={"name": "Ubytovna", "category": "other_action", "price": 300, **fields},
            headers=organizer,
        )
        assert response.status_code == 200, response.text
        return response.json()["public_roster"]

    assert save(category="other_item", public_roster=False) is False
    assert save(public_roster=False) is False
    assert str(item) not in rosters(client)
    assert save(public_roster=True) is True
    assert str(item) in rosters(client)


@pytest.mark.parametrize(
    ("mode", "paid", "faded"),
    [(PaymentMode.DEPOSIT, "no", True), (PaymentMode.RESERVATION, None, False)],
)
def test_a_side_events_item_is_due_when_its_mode_says(client, auth_headers, mode, paid, faded):
    """An entry holding no seat is asked for no deposit and so owes in full at
    registration; reserved without one, it owes by the seating deadline and its
    roster claims nothing before then (`setup.owing_mode`)."""
    organizer = auth_headers()
    client.post(
        "/api/tournaments",
        json={"slug": "cup", "display_name": "Cup", "date": "2099-12-05"},
        headers=organizer,
    )
    enable_payments(client, organizer, "cup")
    seminar = add_item(client, organizer, "Seminář Liechtenauer", "seminar")
    publish(client, organizer, "cup")
    session = db_session()
    tournament_row(session).payment_mode = mode
    session.commit()
    response = client.post(
        "/api/tournaments/cup/register",
        json={"disciplines": [], "extras": [{"extra_item_id": seminar, "qty": 1}]},
        headers=auth_headers(email="a@example.com", name="Adéla"),
    )
    assert response.status_code == 201, response.text

    assert seated(rosters(client)[str(seminar)]) == [(1, "Adéla", paid, faded)]


def test_a_capped_seminar_draws_its_line_with_nothing_below(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer)
    full = add_item(client, organizer, "Seminář", "seminar", capacity=1)
    filling = add_item(client, organizer, "Workshop", "other_action", capacity=5)
    open_ended = add_item(client, organizer, "Prohlídka", "other_action")
    register(
        client,
        auth_headers(email="a@example.com", name="Adéla"),
        extras=[
            {"extra_item_id": full},
            {"extra_item_id": filling},
            {"extra_item_id": open_ended},
        ],
    )

    by_slug = rosters(client)

    # full and part full alike: the line marks the limit, and an item keeps
    # no queue to list beneath it
    for slug in (str(full), str(filling)):
        assert by_slug[slug]["line"] is True
        assert [row["name"] for row in by_slug[slug]["seated"]] == ["Adéla"]
        assert by_slug[slug]["queued"] == []
    assert by_slug[str(open_ended)]["line"] is False
    # the line states the limit it marks; nothing to state where none is drawn
    assert [by_slug[str(i)]["capacity"] for i in (full, filling, open_ended)] == [1, 5, None]


def test_a_held_record_draws_no_line_for_a_capped_seminar(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer)
    seminar = add_item(client, organizer, "Seminář", "seminar", capacity=1)
    register(
        client,
        auth_headers(email="a@example.com", name="Adéla"),
        extras=[{"extra_item_id": seminar}],
    )
    session = db_session()
    tournament_row(session).date = datetime.now(UTC).date() - timedelta(days=30)
    session.commit()

    roster = rosters(client)[str(seminar)]

    assert [row["name"] for row in roster["seated"]] == ["Adéla"]
    assert roster["line"] is False
    assert roster["capacity"] is None

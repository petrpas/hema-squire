"""Check-in at the desk (spec floor-checkin) and the day's overview (spec
floor-today), through the API."""

from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select

from app.floor import gates
from app.floor.models import FloorPlan, FloorPlanActivity, FloorSnapshotEntrant
from app.models import Registration
from tests.floor.test_floor_roster import db_session, registration_of, save_roster, tournament
from tests.floor.test_floor_setup import BASE, discipline_ids
from tests.test_entrants import enter_team, register, setup_team_tournament, setup_tournament


def desk(client, headers) -> dict:
    response = client.get(f"{BASE}/checkin", headers=headers)
    assert response.status_code == 200, response.text
    return response.json()


def person(body: dict, name: str) -> dict:
    return next(p for p in body["persons"] if p["name"] == name)


def counts(body: dict) -> dict[str, tuple[int, int]]:
    return {d["slug"]: (d["entered"], d["present"]) for d in body["disciplines"]}


def arrive(client, headers, key: str) -> None:
    response = client.post(f"{BASE}/checkin/arrivals", json={"person_key": key}, headers=headers)
    assert response.status_code == 204, response.text


def test_one_tick_for_two_disciplines(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer, sabre_capacity=5)
    register(client, auth_headers(email="a@example.com", name="Adéla"), ("LS", "SB"))

    arrive(client, organizer, person(desk(client, organizer), "Adéla")["key"])
    # a second desk ticking the same person changes nothing
    arrive(client, organizer, person(desk(client, organizer), "Adéla")["key"])

    assert counts(desk(client, organizer)) == {"LS": (1, 1), "SB": (1, 1)}


def test_unpaid_is_shown_not_blocked(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer)
    register(client, auth_headers(email="a@example.com", name="Adéla"))

    arrive(client, organizer, person(desk(client, organizer), "Adéla")["key"])

    adela = person(desk(client, organizer), "Adéla")
    assert adela["arrived"] is True
    assert [e["paid"] for e in adela["entries"]] == [False]


def test_a_withdrawal_does_not_cancel_the_registration(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer, sabre_capacity=5)
    register(client, auth_headers(email="a@example.com", name="Adéla"), ("LS", "SB"))
    before = registration_of("a@example.com")
    snapshot = (before.state, before.total_amount, before.cancelled_at)
    ids = discipline_ids(client, organizer)
    key = person(desk(client, organizer), "Adéla")["key"]

    response = client.post(
        f"{BASE}/checkin/withdrawals", json={"entry_key": f"{key}@{ids['SB']}"}, headers=organizer
    )

    assert response.status_code == 204, response.text
    assert counts(desk(client, organizer))["SB"] == (0, 0)
    after = registration_of("a@example.com")
    assert (after.state, after.total_amount, after.cancelled_at) == snapshot


def team_day(client, auth_headers):
    organizer = auth_headers()
    setup_team_tournament(client, organizer)
    captain = auth_headers(email="a@example.com", name="Adéla")
    team_id = enter_team(client, captain, "Draci")["teams"][0]["id"]
    save_roster(client, captain, team_id, [{"name": "Eva"}, {"name": "Filip"}, {"name": "Gita"}])
    return organizer, f"team:{team_id}"


def team_of(body: dict, key: str) -> dict:
    return next(t for t in body["teams"] if t["key"] == key)


def discipline_of(body: dict, slug: str) -> dict:
    return next(d for d in body["disciplines"] if d["slug"] == slug)


def entry(body: dict, key: str, slug: str) -> dict:
    held = next(p for p in body["persons"] if p["key"] == key)["entries"]
    return next(e for e in held if e["discipline_id"] == discipline_of(body, slug)["id"])


def field(client, headers, team: str, members: list[dict], name: str = "Draci") -> None:
    """The team's lineup for the day, as Data saves it."""
    discipline = team_of(desk(client, headers), team)["discipline_id"]
    saved = client.put(
        f"{BASE}/sheet/{discipline}/teams/{team}",
        json={"name": name, "members": members},
        headers=headers,
    )
    assert saved.status_code == 204, saved.text


def test_out_of_the_lineup_still_among_everybody(client, auth_headers):
    organizer, team = team_day(client, auth_headers)
    lineup = team_of(desk(client, organizer), team)["lineup"]

    field(client, organizer, team, [{"person_key": k} for k in lineup[:2]])
    arrive(client, organizer, lineup[2])

    out = entry(desk(client, organizer), lineup[2], "TM")
    assert (out["fielded"], out["enters"]) == (False, False)
    assert entry(desk(client, organizer), lineup[0], "TM")["fielded"] is True


def test_a_ticked_substitute_counts_toward_the_minimum(client, auth_headers):
    organizer, team = team_day(client, auth_headers)
    lineup = team_of(desk(client, organizer), team)["lineup"]
    field(client, organizer, team, [{"person_key": lineup[0]}, {"person": {"name": "Petr Dvořák"}}])

    arrive(client, organizer, lineup[0])
    arrive(client, organizer, person(desk(client, organizer), "Petr Dvořák")["key"])

    assert team_of(desk(client, organizer), team)["present"] is True


def test_entering_follows_arrival_and_withdrawal(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer, sabre_capacity=5)
    register(client, auth_headers(email="a@example.com", name="Adéla"), ("LS", "SB"))
    key = person(desk(client, organizer), "Adéla")["key"]

    def enters() -> tuple[bool, bool]:
        body = desk(client, organizer)
        return entry(body, key, "LS")["enters"], entry(body, key, "SB")["enters"]

    assert enters() == (False, False)
    arrive(client, organizer, key)
    assert enters() == (True, True)
    sabre = f"{key}@{discipline_ids(client, organizer)['SB']}"
    client.post(f"{BASE}/checkin/withdrawals", json={"entry_key": sabre}, headers=organizer)
    assert enters() == (True, False)
    client.delete(f"{BASE}/checkin/withdrawals/{sabre}", headers=organizer)
    assert enters() == (True, True)


def test_a_closed_discipline_is_entered_by_its_snapshot(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer, sabre_capacity=5)
    for name in ("Early", "Late"):
        register(client, auth_headers(email=f"{name}@example.com", name=name), ("SB",))
    early, late = (person(desk(client, organizer), n)["key"] for n in ("Early", "Late"))
    arrive(client, organizer, early)
    sabre = discipline_ids(client, organizer)["SB"]
    assert client.post(f"{BASE}/checkin/{sabre}/close", headers=organizer).status_code == 204

    arrive(client, organizer, late)
    client.delete(f"{BASE}/checkin/arrivals/{early}", headers=organizer)

    body = desk(client, organizer)
    assert person(body, "Late")["arrived"] is True
    assert entry(body, late, "SB")["enters"] is False
    assert entry(body, early, "SB")["enters"] is True
    assert discipline_of(body, "SB")["n"] == 1


def test_a_closed_team_discipline_is_entered_by_the_frozen_members(client, auth_headers):
    organizer, team = team_day(client, auth_headers)
    body = desk(client, organizer)
    lineup = team_of(body, team)["lineup"]
    for key in lineup[:2]:
        arrive(client, organizer, key)
    discipline = discipline_of(body, "TM")["id"]
    assert client.post(f"{BASE}/checkin/{discipline}/close", headers=organizer).status_code == 204

    arrive(client, organizer, lineup[2])

    body = desk(client, organizer)
    assert [entry(body, k, "TM")["enters"] for k in lineup[:3]] == [True, True, False]


def test_entries_stand_in_setups_order(client, auth_headers):
    organizer = auth_headers()
    setup_team_tournament(client, organizer)
    client.post(
        "/api/tournaments/cup/disciplines",
        json={"slug": "LS", "weapon": "LS", "capacity": 10, "fee": 800},
        headers=organizer,
    )
    captain = auth_headers(email="a@example.com", name="Adéla")
    team_id = register(client, captain, teams=[{"slug": "TM", "name": "Draci"}])["teams"][0]["id"]
    save_roster(client, captain, team_id, [{"name": "Adéla"}, {"name": "Filip"}])

    body = desk(client, organizer)

    order = [d["id"] for d in body["disciplines"]]
    assert [d["slug"] for d in body["disciplines"]] == ["TM", "LS"]
    assert [e["discipline_id"] for e in person(body, "Adéla")["entries"]] == order


def test_teams_and_fencers_are_counted_apart(client, auth_headers):
    organizer, team = team_day(client, auth_headers)
    lineup = team_of(desk(client, organizer), team)["lineup"]
    arrive(client, organizer, lineup[0])

    def figures() -> tuple[int, int, int, int]:
        row = discipline_of(desk(client, organizer), "TM")
        return row["present"], row["entered"], row["persons_arrived"], row["persons_entered"]

    # one of the lineup is here; the team, which needs two, is not
    assert figures() == (0, 1, 1, len(lineup))
    assert team_of(desk(client, organizer), team)["paid"] is False
    client.post(f"{BASE}/checkin/withdrawals", json={"entry_key": team}, headers=organizer)
    assert figures() == (0, 0, 0, 0)


def test_a_team_short_of_its_minimum_is_not_present(client, auth_headers):
    organizer, team = team_day(client, auth_headers)
    lineup = next(t for t in desk(client, organizer)["teams"] if t["key"] == team)["lineup"]
    # the team discipline asks for two; only one arrives
    arrive(client, organizer, lineup[0])

    row = next(t for t in desk(client, organizer)["teams"] if t["key"] == team)

    assert (row["present"], row["short_by"]) == (False, 1)


def closed_sabre(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer, sabre_capacity=5)
    fencers = [auth_headers(email=f"s{n}@example.com", name=f"Sabre {n}") for n in range(3)]
    for headers in fencers:
        register(client, headers, ("SB",))
    for row in desk(client, organizer)["persons"]:
        arrive(client, organizer, row["key"])
    ids = discipline_ids(client, organizer)
    impact = client.get(f"{BASE}/checkin/{ids['SB']}/close", headers=organizer)
    assert impact.status_code == 200, impact.text
    assert impact.json()["n"] == 3
    closed = client.post(f"{BASE}/checkin/{ids['SB']}/close", headers=organizer)
    assert closed.status_code == 204, closed.text
    return organizer, ids, fencers


def test_closing_pins_n_and_freezes_the_list(client, auth_headers):
    organizer, ids, fencers = closed_sabre(client, auth_headers)

    cancelled = client.post("/api/tournaments/cup/my-registration/cancel", headers=fencers[0])
    assert cancelled.status_code == 200, cancelled.text

    sabre = next(d for d in desk(client, organizer)["disciplines"] if d["slug"] == "SB")
    assert (sabre["closed"], sabre["n"]) == (True, 3)
    assert db_session().scalar(select(func.count()).select_from(FloorSnapshotEntrant)) == 3
    (pin,) = client.get(f"{BASE}/plan", headers=organizer).json()["pins"]
    assert (pin["kind"], pin["value"], pin["gate"]) == ("n", {"n": 3}, f"checkin:{ids['SB']}")


def test_reopening_after_the_draw_lists_and_discards_it(client, auth_headers):
    organizer, ids, _ = closed_sabre(client, auth_headers)
    discarded: list[int] = []
    hook = gates.Hook(
        describe=lambda session, tid, d: ["draw"],
        discard=lambda session, tid, d: discarded.append(d),
        refuse=lambda session, tid, d: [],
    )
    gates.register("checkin", hook)
    try:
        preview = client.get(f"{BASE}/checkin/{ids['SB']}/reopen", headers=organizer).json()
        reopened = client.post(f"{BASE}/checkin/{ids['SB']}/reopen", headers=organizer)
    finally:
        gates._hooks["checkin"].remove(hook)  # pyright: ignore[reportPrivateUsage]  # the test's own hook, taken back

    assert preview == {"invalidated": ["n_pin", "snapshot", "draw"], "refusals": []}
    assert reopened.status_code == 204, reopened.text
    assert discarded == [ids["SB"]]
    assert client.get(f"{BASE}/plan", headers=organizer).json()["pins"] == []


def test_reopening_after_a_result_is_refused(client, auth_headers):
    organizer, ids, _ = closed_sabre(client, auth_headers)
    hook = gates.Hook(
        describe=lambda session, tid, d: [],
        discard=lambda session, tid, d: None,
        refuse=lambda session, tid, d: ["SB:pool:1"],
    )
    gates.register("checkin", hook)
    try:
        refused = client.post(f"{BASE}/checkin/{ids['SB']}/reopen", headers=organizer)
    finally:
        gates._hooks["checkin"].remove(hook)  # pyright: ignore[reportPrivateUsage]  # the test's own hook, taken back

    assert refused.status_code == 409
    assert refused.json()["detail"] == {"reason": "results_recorded", "items": ["SB:pool:1"]}


def publish_first_pool_in(minutes: int, discipline_id: int) -> None:
    """A published plan whose one activity starts `minutes` from now."""
    session = db_session()
    tid = tournament(session).id
    now = datetime.now(UTC)
    plan = FloorPlan(tournament_id=tid, version=1, status="published", created_at=now)
    session.add(plan)
    session.flush()
    start = now + timedelta(minutes=minutes)
    session.add(
        FloorPlanActivity(
            plan_id=plan.id,
            activity_id="RP:pool:1",
            discipline_id=discipline_id,
            kind="pool",
            ordinal=1,
            round=0,
            piste_id=1,
            starts_at=start,
            ends_at=start + timedelta(minutes=45),
        )
    )
    session.commit()


def test_open_checkin_before_the_first_pool_waits(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer)
    ids = discipline_ids(client, organizer)
    publish_first_pool_in(25, ids["SB"])

    summary = client.get(f"{BASE}/summary", headers=organizer).json()
    today = client.get(f"{BASE}/today", headers=organizer).json()

    assert summary["badges"]["checkin"] is True
    entry = {"tab": "checkin", "discipline": "SB", "code": "checkin_open", "pools": []}
    assert entry in today["waiting"]


def test_the_matrix_states_each_step(client, auth_headers):
    organizer, _, _ = closed_sabre(client, auth_headers)

    rows = {
        r["slug"]: r["steps"] for r in client.get(f"{BASE}/today", headers=organizer).json()["rows"]
    }

    assert rows["SB"]["checkin"] == "closed"
    assert rows["LS"] == {
        "checkin": "open",
        "pools": "waiting",
        "bracket": "waiting",
        "results": "waiting",
    }


def test_an_unchanged_state_costs_a_304(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer)
    first = client.get(f"{BASE}/today", headers=organizer)
    tag = first.headers["etag"]

    again = client.get(f"{BASE}/today", headers={**organizer, "If-None-Match": tag})
    register(client, auth_headers(email="a@example.com", name="Adéla"))
    desk_first = client.get(f"{BASE}/checkin", headers=organizer)
    changed = client.get(
        f"{BASE}/checkin", headers={**organizer, "If-None-Match": desk_first.headers["etag"]}
    )

    assert again.status_code == 304
    assert changed.status_code == 304
    assert registration_of("a@example.com").id == db_session().scalar(select(Registration.id))

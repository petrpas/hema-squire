"""A team discipline's draw through the API (specs floor-draw, floor-checkin,
floor-planner, floor-plan): members seeded by their own ratings, teammates
spread evenly, and the warning where the pools are too few."""

from sqlalchemy import select

from app.floor import pools as service
from app.floor.adapters.office import setup_facts
from app.floor.datasheet import roster
from app.floor.models import FloorPlan, FloorSnapshotEntrant
from tests.floor.test_floor_checkin import arrive, desk, field, person, team_of
from tests.floor.test_floor_datasheet import cell
from tests.floor.test_floor_plan import choose, publish, state, variants
from tests.floor.test_floor_pools import pools_of
from tests.floor.test_floor_roster import db_session, save_roster, tournament
from tests.floor.test_floor_setup import (
    BASE,
    discipline_ids,
    fmt,
    ok,
    pistes_and_default_day,
    put,
)
from tests.test_entrants import publish as publish_tournament
from tests.test_entrants import register

TEAMS = ("Draci", "Vlci", "Lvi", "Sovy")


def members(team: str, count: int) -> list[dict]:
    """The captain, who bears the team's name, and the rest."""
    return [{"name": team}, *({"name": f"{team} {n}"} for n in range(2, count + 1))]


def entered(client, auth_headers, *, size: int = 3, lo: int = 5, hi: int = 7, names=TEAMS):
    """Four teams with setup complete, and four fencers of Sabre's own."""
    organizer = auth_headers()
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
    for body in (
        {"slug": "TM", "weapon": "LS", "kind": "team", "team_min": 2, "team_max": 4},
        {"slug": "SB", "weapon": "SB"},
    ):
        client.post(
            "/api/tournaments/cup/disciplines",
            json={"capacity": max(10, len(names)), "fee": 800, **body},
            headers=organizer,
        )
    publish_tournament(client, organizer, "cup")
    teams: dict[str, str] = {}
    for name in names:
        captain = auth_headers(email=f"{name}@example.com", name=name)
        found = register(client, captain, (), teams=[{"slug": "TM", "name": name}])
        team_id = found["teams"][0]["id"]
        save_roster(client, captain, team_id, members(name, size))
        teams[name] = f"team:{team_id}"
    for n in range(4):
        register(client, auth_headers(email=f"s{n}@example.com", name=f"Sabre {n}"), ("SB",))
    ids = discipline_ids(client, organizer)
    pistes_and_default_day(client, organizer)
    formats = [
        fmt(ids["TM"], pool_min=lo, pool_max=hi, slot_team_match=20),
        fmt(ids["SB"], pool_min=4, pool_max=4),
    ]
    ok(put(client, organizer, "formats", formats))
    return organizer, ids["TM"], teams


def planned(client, organizer) -> None:
    choose(client, organizer, variants(client, organizer)["variants"][0]["key"])
    ok(publish(client, organizer))


def close(client, organizer, discipline: int) -> None:
    for row in desk(client, organizer)["persons"]:
        arrive(client, organizer, row["key"])
    ok(client.post(f"{BASE}/checkin/{discipline}/close", headers=organizer))


def ready(client, auth_headers, **more):
    organizer, tm, teams = entered(client, auth_headers, **more)
    planned(client, organizer)
    close(client, organizer, tm)
    return organizer, tm, teams


def draw(client, organizer, tm: int):
    return client.post(f"{BASE}/pools/{tm}/draw", headers=organizer)


def frozen(team: str) -> dict[str, dict]:
    row = (
        db_session()
        .scalars(select(FloorSnapshotEntrant).where(FloorSnapshotEntrant.entrant_key == team))
        .one()
    )
    return {member["name"]: dict(member) for member in row.lineup}


# ------------------------------------------------------------ the members' figures


def test_the_snapshot_keeps_a_corrected_rating_and_no_later_change(client, auth_headers):
    organizer, tm, teams = entered(client, auth_headers)
    planned(client, organizer)
    key = person(desk(client, organizer), "Draci 2")["key"]
    ok(cell(client, organizer, f"{key}@{tm}", "rating", 1480))
    # a substitute the office's team does not list is rated on the floor alone
    lineup = team_of(desk(client, organizer), teams["Draci"])["lineup"]
    field(
        client,
        organizer,
        teams["Draci"],
        [{"person_key": k} for k in lineup] + [{"person": {"name": "Náhradník"}}],
    )
    stand_in = person(desk(client, organizer), "Náhradník")["key"]
    ok(cell(client, organizer, f"{stand_in}@{tm}", "rating", 1510))
    close(client, organizer, tm)

    login = client.post(
        "/api/auth/login", json={"email": "Draci@example.com", "password": "correct-horse"}
    )
    captain = {"Authorization": f"Bearer {login.json()['token']}"}
    changed = [{**m, "club": "Jinde"} for m in members("Draci", 3)]
    save_roster(client, captain, int(teams["Draci"].removeprefix("team:")), changed)

    kept = frozen(teams["Draci"])
    assert {name: m["rating"] for name, m in kept.items()} == {
        "Draci": None,
        "Draci 2": 1480,
        "Draci 3": None,
        "Náhradník": 1510,
    }
    assert {m["club"] for m in kept.values()} == {None}
    # the closed sheet states what the snapshot froze
    sheet = client.get(f"{BASE}/sheet/{tm}", headers=organizer).json()
    draci = next(t for t in sheet["teams"] if t["key"] == teams["Draci"])
    assert {m["name"]: (m["rating"], m["club"]) for m in draci["members"]} == {
        name: (m["rating"], None) for name, m in kept.items()
    }


def test_members_are_seeded_by_their_own_ratings_and_the_draw_reproduces(client, auth_headers):
    organizer, tm, _ = entered(client, auth_headers)
    planned(client, organizer)
    keys = {name: person(desk(client, organizer), name)["key"] for name in ("Draci 2", "Vlci 3")}
    ok(cell(client, organizer, f"{keys['Vlci 3']}@{tm}", "rating", 1620))
    ok(cell(client, organizer, f"{keys['Draci 2']}@{tm}", "rating", 1480))
    close(client, organizer, tm)
    session = db_session()
    found = tournament(session)
    discipline = next(d for d in setup_facts(found).disciplines if d.id == tm)

    def drawn() -> list[list[tuple[str, int]]]:
        made = service.make(session, found.id, roster(session, found), discipline, seed=4242)
        return [
            [(m.entrant_key, m.seed) for m in service.members_of(session, pool)]
            for pool in service.pools_of(session, made)
        ]

    first, second = drawn(), drawn()

    assert first == second
    seeds = {key: seed for pool in first for key, seed in pool}
    assert (seeds[keys["Vlci 3"]], seeds[keys["Draci 2"]]) == (1, 2)


# ------------------------------------------------------------ the even spread


def test_two_pools_for_teams_of_three_are_drawn_even_and_warned_of(client, auth_headers):
    organizer, tm, _ = entered(client, auth_headers)
    warning = {"pools": 2, "largest": 3, "most": 2}
    # the variant says so before it is chosen, and does not block publishing
    (variant,) = variants(client, organizer)["variants"]
    assert variant["metrics"]["spread"] == [{"discipline_id": tm, **warning}]
    planned(client, organizer)
    assert state(client, organizer)["published"]["metrics"]["spread"] == [
        {"discipline_id": tm, **warning}
    ]
    close(client, organizer, tm)
    ok(draw(client, organizer, tm))

    found = pools_of(client, organizer, tm)

    assert found["draw"]["spread"] == warning
    for pool in found["draw"]["pools"]:
        names = [found["names"][m["key"]].split()[0] for m in pool["members"]]
        assert [m["team"] for m in pool["members"]] == names
        assert {names.count(team) for team in TEAMS} <= {1, 2}
    ok(client.post(f"{BASE}/pools/{tm}/announce", headers=organizer))
    assert pools_of(client, organizer, tm)["draw"]["spread"] == warning


def test_pools_enough_carry_no_warning(client, auth_headers):
    organizer, tm, _ = ready(client, auth_headers, lo=3, hi=4)
    ok(draw(client, organizer, tm))

    assert pools_of(client, organizer, tm)["draw"]["spread"] is None


def test_a_swap_that_joins_teammates_is_refused_by_name(client, auth_headers):
    organizer, tm, _ = ready(client, auth_headers, lo=4, hi=4)
    ok(draw(client, organizer, tm))
    found = pools_of(client, organizer, tm)
    team_of_key = {
        m["key"]: found["names"][m["key"]].split()[0]
        for pool in found["draw"]["pools"]
        for m in pool["members"]
    }
    # four teams of three in three pools: each pool holds one of every team
    first, second = found["draw"]["pools"][:2]
    a = next(m for m in first["members"] if m["seed"] > 3)
    b = next(
        m
        for m in second["members"]
        if m["seed"] > 3 and team_of_key[m["key"]] != team_of_key[a["key"]]
    )

    refused = client.post(
        f"{BASE}/pools/{tm}/swap", json={"a": a["key"], "b": b["key"]}, headers=organizer
    )

    assert refused.status_code == 409
    assert refused.json()["detail"] == {
        "reason": "team_not_spread",
        "items": sorted([team_of_key[a["key"]], team_of_key[b["key"]]]),
    }
    assert pools_of(client, organizer, tm)["draw"]["pools"] == found["draw"]["pools"]


def test_a_draw_the_waves_make_impossible_names_the_teams(client, auth_headers):
    organizer, tm, teams = ready(client, auth_headers)
    # Sabre runs beside the one wave there is, and one of Draci enters it too
    sabre = discipline_ids(client, organizer)["SB"]
    key = person(desk(client, organizer), "Draci 2")["key"]
    added = client.post(
        f"{BASE}/sheet/{sabre}/entries", json={"person_key": key}, headers=organizer
    )
    assert added.is_success, added.text
    session = db_session()
    plan = session.scalars(select(FloorPlan).where(FloorPlan.status == "published")).one()
    plan.exclusions = [{"a": tm, "b": sabre, "parallel_waves": [1], "shared": 1, "free_places": 0}]
    session.commit()

    refused = draw(client, organizer, tm)

    assert refused.status_code == 409
    assert refused.json()["detail"] == {
        "reason": "teams_not_spread",
        "items": {"teams": ["Draci"], "waves": [1]},
    }
    assert pools_of(client, organizer, tm)["draw"] is None


# ------------------------------------------------------------ the planner


def test_an_announced_draw_keeps_its_count_though_a_lineup_grew(client, auth_headers):
    # teams of two, eight fencers in two pools; then every team fields three
    organizer, tm, teams = entered(client, auth_headers, size=2, lo=3, hi=6)
    client.post(
        f"{BASE}/plan/pins",
        json={"kind": "k", "target": str(tm), "value": {"k": 2}},
        headers=organizer,
    )
    planned(client, organizer)
    ok(
        client.delete(
            f"{BASE}/plan/pins/{state(client, organizer)['pins'][0]['id']}", headers=organizer
        )
    )
    for name, key in teams.items():
        lineup = team_of(desk(client, organizer), key)["lineup"]
        added = [{"person_key": k} for k in lineup] + [{"person": {"name": f"{name} 3"}}]
        field(client, organizer, key, added, name)
    assert state(client, organizer)["pool_counts"][str(tm)] == [3, 4]
    close(client, organizer, tm)
    ok(draw(client, organizer, tm))
    ok(client.post(f"{BASE}/pools/{tm}/announce", headers=organizer))

    found = variants(client, organizer)

    assert found["infeasible"] is None
    assert {
        c["k"] for v in found["variants"] for c in v["choices"] if c["discipline_id"] == tm
    } == {2}
    pins = [(p["kind"], p["gate"]) for p in state(client, organizer)["pins"]]
    assert ("pools", f"draw:{tm}") in pins

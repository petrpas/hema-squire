"""Plan versions, pins, publishing, the difference and re-planning (spec
floor-plan), through the API."""

from datetime import UTC, datetime

from sqlalchemy import select

from app.floor import planning, progress
from app.floor.adapters.office import roster, setup_facts
from app.floor.models import FloorPin, FloorPlan
from tests.floor.test_floor_roster import db_session, tournament
from tests.floor.test_floor_setup import (
    BASE,
    discipline_ids,
    every,
    fmt,
    lane,
    ok,
    piste_ids,
    pistes_and_default_day,
    put,
    put_days,
    put_skeleton,
    read_skeleton,
    scope,
    segment,
)
from tests.test_entrants import register, setup_tournament


def ready(client, auth_headers, *, fencers: int = 10, both: bool = False) -> tuple[dict, dict]:
    """A published tournament with ten Longsword fencers (and in Sabre too,
    where `both`), four pistes and both formats saved."""
    organizer = auth_headers()
    setup_tournament(client, organizer, payments=False, sabre_capacity=10)
    for n in range(fencers):
        disciplines = ("LS", "SB") if both else ("LS",)
        register(client, auth_headers(email=f"f{n}@example.com", name=f"Fencer {n}"), disciplines)
    ids = discipline_ids(client, organizer)
    pistes_and_default_day(client, organizer)
    ok(
        put(
            client,
            organizer,
            "formats",
            [fmt(ids["LS"], pool_min=5, pool_max=5), fmt(ids["SB"], pool_min=5, pool_max=5)],
        )
    )
    return organizer, ids


def variants(client, headers) -> dict:
    response = client.post(f"{BASE}/plan/variants", headers=headers)
    assert response.status_code == 200, response.text
    return response.json()


def choose(client, headers, key: str) -> None:
    ok(client.post(f"{BASE}/plan/choose", json={"key": key}, headers=headers))


def state(client, headers) -> dict:
    response = client.get(f"{BASE}/plan", headers=headers)
    assert response.status_code == 200, response.text
    return response.json()


def publish(client, headers):
    return client.post(f"{BASE}/plan/publish", headers=headers)


def test_choosing_a_variant_makes_it_the_working_version(client, auth_headers):
    organizer, _ = ready(client, auth_headers)
    found = variants(client, organizer)
    assert found["variants"], found
    chosen = found["variants"][-1]

    choose(client, organizer, chosen["key"])

    working = state(client, organizer)["working"]
    assert working["status"] == "working"
    assert working["choices"] == chosen["choices"]
    assert {a["id"] for a in working["activities"]} == {a["id"] for a in chosen["activities"]}


def test_publishing_replaces_the_published_version(client, auth_headers):
    organizer, _ = ready(client, auth_headers)
    key = variants(client, organizer)["variants"][0]["key"]
    for _ in range(3):
        choose(client, organizer, key)
        ok(publish(client, organizer))

    choose(client, organizer, key)
    ok(publish(client, organizer))

    plan = state(client, organizer)
    assert plan["published"]["version"] == 4
    assert plan["history"] == [3, 2, 1]
    assert plan["working"] is None
    summary = client.get(f"{BASE}/summary", headers=organizer).json()
    assert summary["plan_published"] is True


def test_the_skeleton_set_in_setup_holds(client, auth_headers):
    organizer, ids = ready(client, auth_headers)
    scope(client, organizer, multi_day=True)
    pistes = piste_ids(client, organizer)
    ok(
        put_days(
            client,
            organizer,
            [
                {
                    "date": "2099-12-05",
                    "start": "09:00",
                    "end": "19:00",
                    "segments": [segment("Šavle", lane(pistes, every(ids["SB"])))],
                },
                {
                    "date": "2099-12-06",
                    "start": "09:00",
                    "end": "19:00",
                    "segments": [segment("Dlouhý meč", lane(pistes, every(ids["LS"])))],
                },
            ],
        )
    )
    for kind in ("day", "sequence"):
        refused = client.post(
            f"{BASE}/plan/pins",
            json={"kind": kind, "target": str(ids["LS"]), "value": {"day": "2099-12-06"}},
            headers=organizer,
        )
        assert refused.status_code == 422

    found = variants(client, organizer)["variants"]

    assert found
    for variant in found:
        days = {a["day"] for a in variant["activities"] if a["discipline_id"] == ids["LS"]}
        assert days == {"2099-12-06"}
        names = [s["name"] for s in variant["metrics"]["segments"]]
        assert names == ["Šavle", "Dlouhý meč"]


def test_a_plan_without_a_schedule_has_pool_counts_only(client, auth_headers):
    organizer, ids = ready(client, auth_headers)
    ok(put(client, organizer, "scope", {"plan_schedule": False}))

    found = variants(client, organizer)["variants"]

    assert found
    (choice,) = [c for c in found[0]["choices"] if c["discipline_id"] == ids["LS"]]
    assert (choice["k"], choice["sizes"]) == (2, [5, 5])
    assert found[0]["activities"] == []
    choose(client, organizer, found[0]["key"])
    working = state(client, organizer)["working"]
    assert working["activities"] == []
    assert publish(client, organizer).status_code == 204


def test_a_gates_pin_is_not_removed_from_the_plan_tab(client, auth_headers):
    organizer, ids = ready(client, auth_headers)
    session = db_session()
    pin = FloorPin(
        tournament_id=tournament(session).id,
        kind="k",
        target=str(ids["LS"]),
        value={"k": 2},
        gate="checkin",
        created_at=datetime.now(UTC),
        created_by=None,
    )
    session.add(pin)
    session.commit()

    (listed,) = state(client, organizer)["pins"]
    refused = client.delete(f"{BASE}/plan/pins/{pin.id}", headers=organizer)

    assert listed["gate"] == "checkin"
    assert refused.status_code == 409
    assert refused.json()["detail"] == "pin_from_gate"


def test_an_obstacle_blocks_publication(client, auth_headers):
    # the same ten fence both; everything runs at once, so nobody fits outside
    organizer, ids = ready(client, auth_headers, both=True)
    found = variants(client, organizer)
    choose(client, organizer, found["variants"][0]["key"])

    refused = publish(client, organizer)

    assert refused.status_code == 409
    detail = refused.json()["detail"]
    pair = sorted((ids["LS"], ids["SB"]))
    assert detail["obstacles"] == [f"shortage:{pair[0]}:{pair[1]}"]
    assert state(client, organizer)["obstacles"] == detail["obstacles"]


def test_the_gate_counts_a_shortage_as_the_planner_does(client, auth_headers):
    # Longsword's pools run beside Sabre's elimination alone: one side only
    organizer, ids = ready(client, auth_headers, both=True)
    pistes = piste_ids(client, organizer)
    ls, sb = ids["LS"], ids["SB"]
    ok(
        put_days(
            client,
            organizer,
            [
                {
                    "date": "2099-12-05",
                    "start": "09:00",
                    "end": "19:00",
                    "segments": [
                        segment("Šavle", lane(pistes[:2], [(sb, "pools")])),
                        segment(
                            "Souběh",
                            lane(pistes[:2], [(ls, "pools")], name="A"),
                            lane(pistes[2:], [(sb, "elim"), (sb, "finals")], name="B"),
                        ),
                        segment("Dlouhý meč", lane(pistes[:2], [(ls, "elim"), (ls, "finals")])),
                    ],
                }
            ],
        )
    )
    first = variants(client, organizer)["variants"][0]
    choose(client, organizer, first["key"])

    refused = publish(client, organizer)

    assert [(e["a"], e["b"]) for e in first["exclusions"]] == [(ls, sb)]
    assert first["metrics"]["shortage"] == 10
    assert refused.status_code == 409
    assert refused.json()["detail"]["obstacles"] == [f"shortage:{min(ls, sb)}:{max(ls, sb)}"]


def test_a_moved_pool_is_stated(client, auth_headers):
    organizer, ids = ready(client, auth_headers)
    choose(client, organizer, variants(client, organizer)["variants"][0]["key"])
    ok(publish(client, organizer))
    before = next(
        a for a in state(client, organizer)["published"]["activities"] if a["id"] == "LS:pool:1"
    )
    pistes = client.get(f"{BASE}/setup", headers=organizer).json()["pistes"]
    other = next(p["id"] for p in pistes if p["id"] != before["piste_id"])
    pinned = client.post(
        f"{BASE}/plan/pins",
        json={
            "kind": "place",
            "target": "LS:pool:1",
            "value": {"piste": other, "day": "2099-12-05", "start": "10:40"},
        },
        headers=organizer,
    )
    assert pinned.status_code == 201, pinned.text

    choose(client, organizer, variants(client, organizer)["variants"][0]["key"])

    moved = [c for c in state(client, organizer)["diff"] if c["activity"] == "LS:pool:1"]
    assert moved == [
        {
            "activity": "LS:pool:1",
            "kind": "moved",
            "before": [before["piste_id"], "2099-12-05", before["start"]],
            "after": [other, "2099-12-05", "10:40"],
        }
    ]


def test_replanning_freezes_the_past(client, auth_headers):
    organizer, _ = ready(client, auth_headers)
    choose(client, organizer, variants(client, organizer)["variants"][0]["key"])
    ok(publish(client, organizer))
    published = {a["id"]: a for a in state(client, organizer)["published"]["activities"]}

    def source(session, tid, now):
        return {"LS:pool:2"}

    progress.register(source)
    try:
        response = client.post(f"{BASE}/plan/replan", headers=organizer)
    finally:
        progress._sources.remove(source)  # pyright: ignore[reportPrivateUsage]  # the test's own registration, taken back

    assert response.status_code == 200, response.text
    working = {a["id"]: a for a in state(client, organizer)["working"]["activities"]}
    kept = working["LS:pool:2"]
    assert (kept["piste_id"], kept["start"]) == (
        published["LS:pool:2"]["piste_id"],
        published["LS:pool:2"]["start"],
    )
    rows = db_session().scalars(select(FloorPlan.status)).all()
    assert sorted(rows) == ["published", "working"]


def test_a_replan_knows_the_published_pistes(client, auth_headers):
    organizer, _ = ready(client, auth_headers)
    choose(client, organizer, variants(client, organizer)["variants"][0]["key"])
    ok(publish(client, organizer))
    published = {
        a["id"]: a["piste_id"] for a in state(client, organizer)["published"]["activities"]
    }

    def source(session, tid, now):
        return {"LS:pool:2"}

    session = db_session()
    found = tournament(session)
    facts, everyone = setup_facts(found), roster(session, found)
    progress.register(source)
    try:
        again = planning.build(session, facts, everyone, replan_at=datetime.now(UTC)).problem
    finally:
        progress._sources.remove(source)  # pyright: ignore[reportPrivateUsage]  # the test's own registration, taken back

    # what has started is frozen; the rest is known by its published piste
    del published["LS:pool:2"]
    assert dict(again.standing) == published
    assert planning.build(session, facts, everyone).problem.standing == ()


def test_the_planner_refuses_an_incomplete_setup(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer)

    response = client.post(f"{BASE}/plan/variants", headers=organizer)

    assert response.status_code == 409
    assert response.json()["detail"]["reason"] == "setup_incomplete"


def test_an_unlisted_item_blocks_publication(client, auth_headers):
    organizer, ids = ready(client, auth_headers)
    choose(client, organizer, variants(client, organizer)["variants"][0]["key"])
    (stored,) = read_skeleton(client, organizer)["days"]
    elim = next(s for s in stored["segments"] if s["name"] == "Eliminace a finále")
    (whole,) = elim["lanes"]
    whole["items"] = [
        i for i in whole["items"] if (i["discipline_id"], i["item"]) != (ids["SB"], "finals")
    ]
    ok(put_skeleton(client, organizer, [{"date": stored["date"], "segments": stored["segments"]}]))

    refused = publish(client, organizer)

    assert refused.status_code == 409
    assert f"item:{ids['SB']}:finals" in refused.json()["detail"]["obstacles"]


def test_replanning_freezes_a_started_segment(client, auth_headers):
    organizer, _ = ready(client, auth_headers)
    choose(client, organizer, variants(client, organizer)["variants"][0]["key"])
    ok(publish(client, organizer))
    published = next(
        s
        for s in state(client, organizer)["published"]["metrics"]["segments"]
        if s["name"] == "Skupiny"
    )
    # the segment would now start at eleven, had it not started
    (stored,) = read_skeleton(client, organizer)["days"]
    for s in stored["segments"]:
        if s["name"] == "Skupiny":
            s |= {"window_start": "11:00", "window_end": "19:00"}
    ok(put_skeleton(client, organizer, [{"date": stored["date"], "segments": stored["segments"]}]))

    def source(session, tid, now):
        return {"LS:pool:1"}

    progress.register(source)
    try:
        response = client.post(f"{BASE}/plan/replan", headers=organizer)
    finally:
        progress._sources.remove(source)  # pyright: ignore[reportPrivateUsage]  # the test's own registration, taken back

    assert response.status_code == 200, response.text
    working = next(
        s
        for s in state(client, organizer)["working"]["metrics"]["segments"]
        if s["name"] == "Skupiny"
    )
    # the default's 45 minutes of weapon check and 30 of opening from 09:00
    assert working["start"] == published["start"] == "10:15"


# ------------------------------------------------------------ asking with the skeleton
# (spec floor-plan, The skeleton is edited on the Plan tab; design add-plan-workbench D2)


def ask(client, headers, skeleton: list[dict], k: dict[int, int] | None = None):
    body = {"skeleton": {"days": skeleton, "k": k or {}}}
    return client.post(f"{BASE}/plan/variants", json=body, headers=headers)


def as_sent(days: list[dict]) -> list[dict]:
    return [{"date": d["date"], "segments": d["segments"]} for d in days]


def test_asking_saves_the_skeleton_then_plans(client, auth_headers):
    organizer, _ = ready(client, auth_headers)
    days = read_skeleton(client, organizer)["days"]
    pools = next(s for s in days[0]["segments"] if s["name"] == "Skupiny")
    pools["max"] = 120

    response = ask(client, organizer, as_sent(days))

    assert response.status_code == 200, response.text
    assert response.json()["variants"]
    stored = next(
        s for s in read_skeleton(client, organizer)["days"][0]["segments"] if s["name"] == "Skupiny"
    )
    assert stored["max"] == 120
    for variant in response.json()["variants"]:
        planned = next(s for s in variant["metrics"]["segments"] if s["name"] == "Skupiny")
        assert planned["segment_id"] == stored["id"]


def test_a_refused_skeleton_stores_and_plans_nothing(client, auth_headers):
    organizer, _ = ready(client, auth_headers)
    before = read_skeleton(client, organizer)["days"]
    days = read_skeleton(client, organizer)["days"]
    lunch = next(s for s in days[0]["segments"] if s["name"] == "Oběd")
    lunch |= {"window_start": "18:30", "window_end": "19:30"}

    response = ask(client, organizer, as_sent(days))

    assert response.status_code == 422
    fields = {(e["field"], e["code"]) for e in response.json()["detail"]["errors"]}
    assert fields == {("0.segments.3.window_start", "window_outside_day")}
    assert read_skeleton(client, organizer)["days"] == before


def test_an_incomplete_skeleton_is_stored_and_not_planned(client, auth_headers):
    organizer, ids = ready(client, auth_headers)
    days = read_skeleton(client, organizer)["days"]
    elim = next(s for s in days[0]["segments"] if s["name"] == "Eliminace a finále")
    (whole,) = elim["lanes"]
    whole["items"] = [i for i in whole["items"] if i["discipline_id"] != ids["SB"]]

    response = ask(client, organizer, as_sent(days))

    assert response.status_code == 409
    assert response.json()["detail"]["reason"] == "skeleton_incomplete"
    assert f"item:{ids['SB']}:finals" in response.json()["detail"]["missing"]
    assert read_skeleton(client, organizer)["stored"] is True
    # the Plan tab still opens, naming the codes for its rows
    plan = state(client, organizer)
    assert plan["setup_missing"] == []
    assert f"item:{ids['SB']}:elim" in plan["skeleton_missing"]
    badges = client.get(f"{BASE}/summary", headers=organizer).json()["badges"]
    assert (badges["setup"], badges["plan"]) == (False, True)


def test_an_empty_fencing_segment_takes_no_time(client, auth_headers):
    organizer, _ = ready(client, auth_headers)
    pistes = piste_ids(client, organizer)
    days = read_skeleton(client, organizer)["days"]
    segments = days[0]["segments"]
    # a second pools segment with the pistes and nothing ticked
    segments.insert(3, segment("Skupiny 2", lane(pistes, [])))

    response = ask(client, organizer, as_sent(days))

    assert response.status_code == 200, response.text
    stored = read_skeleton(client, organizer)["days"][0]["segments"]
    empty = next(s for s in stored if s["name"] == "Skupiny 2")
    assert [p["piste_id"] for p in empty["lanes"][0]["pistes"]] == pistes
    assert empty["lanes"][0]["items"] == []
    for variant in response.json()["variants"]:
        planned = next(s for s in variant["metrics"]["segments"] if s["name"] == "Skupiny 2")
        assert planned["start"] == planned["end"]
        assert (planned["shortfall"], planned["surplus"]) == (0, 0)


def test_a_fixed_length_too_short_is_answered_with_its_minutes(client, auth_headers):
    organizer, ids = ready(client, auth_headers)
    pistes = piste_ids(client, organizer)
    days = read_skeleton(client, organizer)["days"]
    listed = lane(pistes, every(ids["LS"], ids["SB"]))

    days[0]["segments"] = [segment("Šerm", listed, fixed=30)]
    fixed = ask(client, organizer, as_sent(days)).json()["infeasible"]
    days[0]["segments"] = [segment("Šerm", listed, max=30)]
    most = ask(client, organizer, as_sent(days)).json()["infeasible"]

    assert (fixed["reason"], fixed["detail"], fixed["fixed"]) == ("overrun", "fixed", 30)
    assert fixed["subject"]["segment"] == "Šerm"
    assert fixed["minutes"] > 0
    # the same content, held by a maximum: no fixed length to state
    assert (most["detail"], most["fixed"]) == ("max", None)
    assert most["minutes"] == fixed["minutes"]


# ------------------------------------------------------------ k pins in Kostra's draft
# (spec floor-plan, Decisions are pinned and unpinned; design move-pins-to-skeleton D1-D2)


def test_a_k_in_the_draft_is_pinned_with_the_skeleton(client, auth_headers):
    organizer, ids = ready(client, auth_headers)
    days = as_sent(read_skeleton(client, organizer)["days"])

    response = ask(client, organizer, days, k={ids["LS"]: 1})

    assert response.status_code == 200, response.text
    assert read_skeleton(client, organizer)["k"] == {str(ids["LS"]): 1}
    for variant in response.json()["variants"]:
        (choice,) = [c for c in variant["choices"] if c["discipline_id"] == ids["LS"]]
        assert choice["k"] == 1


def test_a_discipline_left_out_of_the_draft_is_unpinned(client, auth_headers):
    organizer, ids = ready(client, auth_headers)
    days = as_sent(read_skeleton(client, organizer)["days"])
    ok(put_skeleton(client, organizer, days, k={ids["LS"]: 2}))

    ok(put_skeleton(client, organizer, days))

    assert read_skeleton(client, organizer)["k"] == {}
    assert state(client, organizer)["pins"] == []


def test_a_gates_pin_survives_a_draft_save(client, auth_headers):
    organizer, ids = ready(client, auth_headers)
    session = db_session()
    session.add(
        FloorPin(
            tournament_id=tournament(session).id,
            kind="n",
            target=str(ids["LS"]),
            value={"n": 10},
            gate="checkin",
            created_at=datetime.now(UTC),
            created_by=None,
        )
    )
    session.commit()
    days = as_sent(read_skeleton(client, organizer)["days"])

    ok(put_skeleton(client, organizer, days, k={ids["LS"]: 2}))
    ok(put_skeleton(client, organizer, days))

    (kept,) = state(client, organizer)["pins"]
    assert (kept["kind"], kept["gate"]) == ("n", "checkin")


def test_a_refused_draft_stores_neither_skeleton_nor_pin(client, auth_headers):
    organizer, ids = ready(client, auth_headers)
    before = read_skeleton(client, organizer)
    days = as_sent(read_skeleton(client, organizer)["days"])
    lunch = next(s for s in days[0]["segments"] if s["name"] == "Oběd")
    lunch |= {"window_start": "18:30", "window_end": "19:30"}

    response = ask(client, organizer, days, k={ids["LS"]: 2, 999999: 3})

    assert response.status_code == 422
    fields = {(e["field"], e["code"]) for e in response.json()["detail"]["errors"]}
    assert fields == {
        ("0.segments.3.window_start", "window_outside_day"),
        ("k.999999", "unknown_discipline"),
    }
    assert read_skeleton(client, organizer) == before


def test_a_bad_k_alone_refuses_the_draft(client, auth_headers):
    organizer, ids = ready(client, auth_headers)
    days = read_skeleton(client, organizer)["days"]
    pools = next(s for s in days[0]["segments"] if s["name"] == "Skupiny")
    pools["max"] = 120

    response = put_skeleton(client, organizer, as_sent(days), k={ids["LS"]: 0})

    assert response.status_code == 422
    assert response.json()["detail"]["errors"] == [{"field": f"k.{ids['LS']}", "code": "invalid"}]
    stored = next(
        s for s in read_skeleton(client, organizer)["days"][0]["segments"] if s["name"] == "Skupiny"
    )
    assert stored["max"] != 120

"""Swapping in an unannounced draw, whole pools and fencers, taking swaps back,
and the pools' numbers (spec floor-draw), through the API."""

from datetime import timedelta

from sqlalchemy import select

from app.floor.models import FloorPlan, FloorPlanActivity, FloorPool
from tests.floor.test_floor_checkin import arrive, desk, person
from tests.floor.test_floor_datasheet import cell
from tests.floor.test_floor_plan import choose, publish, ready, variants
from tests.floor.test_floor_pools import planned, pools_of
from tests.floor.test_floor_roster import db_session
from tests.floor.test_floor_setup import BASE, ok, put, scope

CLUBS = ("Duelanti", "Digladior", "Rohlenka")
# over ten fencers three are German, whom no draw spreads evenly over two pools:
# the nationality score is above zero whatever the seed
NATIONALITIES = ("CZ", "DE", "PL", "CZ")


def published(session) -> FloorPlan:
    return session.scalars(select(FloorPlan).where(FloorPlan.status == "published")).one()


def planned_rows(session, discipline: int) -> list[FloorPlanActivity]:
    return list(
        session.scalars(
            select(FloorPlanActivity)
            .where(
                FloorPlanActivity.plan_id == published(session).id,
                FloorPlanActivity.discipline_id == discipline,
                FloorPlanActivity.kind == "pool",
            )
            .order_by(FloorPlanActivity.ordinal)
        )
    )


def drawn(client, auth_headers, *, waves: int = 2, parallel: tuple[int, ...] = (), beside=()):
    """Ten fencers of three clubs and three nationalities in two pools, one
    after the other on one piste (or side by side in one wave), drawn. The
    fencers named in `beside` also fence Sabre, which runs beside `parallel`."""
    organizer, ls = planned(client, auth_headers, close_checkin=False)
    keys = {p["name"]: p["key"] for p in desk(client, organizer)["persons"]}
    for n in range(10):
        key = keys[f"Fencer {n}"]
        ok(cell(client, organizer, key, "club", CLUBS[n % 3]))
        ok(cell(client, organizer, key, "nationality", NATIONALITIES[n % 4]))
    session = db_session()
    first, second = planned_rows(session, ls)
    if waves == 2:
        assert first.ends_at is not None
        second.piste_id = first.piste_id
        second.starts_at = first.ends_at
        second.ends_at = first.ends_at + timedelta(hours=1)
    disciplines = client.get(f"{BASE}/setup", headers=organizer).json()["disciplines"]
    sabre = next(d["id"] for d in disciplines if d["slug"] == "SB")
    if parallel:
        published(session).exclusions = [
            {
                "a": ls,
                "b": sabre,
                "parallel_waves": list(parallel),
                "shared": len(beside),
                "free_places": 0,
            }
        ]
    session.commit()
    for name in beside:
        entered = client.post(
            f"{BASE}/sheet/{sabre}/entries", json={"person_key": keys[name]}, headers=organizer
        )
        assert entered.is_success, entered.text
    ok(client.post(f"{BASE}/checkin/{ls}/close", headers=organizer))
    ok(client.post(f"{BASE}/pools/{ls}/draw", headers=organizer))
    return organizer, ls


def post(client, organizer, ls: int, action: str, body: dict | None = None):
    return client.post(f"{BASE}/pools/{ls}/{action}", json=body, headers=organizer)


def members(draw: dict) -> dict[int, list[str]]:
    return {p["number"]: [m["key"] for m in p["members"]] for p in draw["pools"]}


def places(draw: dict) -> list[tuple]:
    return [(p["number"], p["wave"], p["piste_id"], p["planned_start"]) for p in draw["pools"]]


# ------------------------------------------------------------ two pools


def test_two_pools_exchange_their_fencers_and_keep_their_places(client, auth_headers):
    organizer, ls = drawn(client, auth_headers)
    before = pools_of(client, organizer, ls)["draw"]
    assert [p["wave"] for p in before["pools"]] == [1, 2]

    ok(post(client, organizer, ls, "swap-pools", {"a": 1, "b": 2}))

    after = pools_of(client, organizer, ls)["draw"]
    assert members(after) == {1: members(before)[2], 2: members(before)[1]}
    assert places(after) == places(before)
    assert before["score"]["club"] > 0 and before["score"]["nationality"] > 0
    for part in ("snake", "club", "nationality"):
        assert after["score"][part] == before["score"][part]
    # what is announced is what stands: each pool's bouts are its new fencers'
    ok(post(client, organizer, ls, "announce"))
    for pool in pools_of(client, organizer, ls)["draw"]["pools"]:
        fencing = {key for b in pool["bouts"] for key in (b["a"], b["b"])}
        assert fencing == set(members(after)[pool["number"]])


def test_a_pool_swap_is_refused_naming_who_may_not_change_waves(client, auth_headers):
    organizer, ls = drawn(client, auth_headers, parallel=(2,), beside=("Fencer 3", "Fencer 6"))
    before = pools_of(client, organizer, ls)["draw"]

    refused = post(client, organizer, ls, "swap-pools", {"a": 2, "b": 1})

    assert refused.status_code == 409
    assert refused.json()["detail"] == {"reason": "pool_wave", "items": ["Fencer 3", "Fencer 6"]}
    assert pools_of(client, organizer, ls)["draw"] == before


def test_a_pool_swap_within_one_wave_is_never_refused(client, auth_headers):
    # the one wave there is runs beside Sabre, so Fencer 3 breaks it either way
    organizer, ls = drawn(client, auth_headers, waves=1, parallel=(1,), beside=("Fencer 3",))
    before = pools_of(client, organizer, ls)["draw"]
    assert before["score"]["wave"] > 0

    ok(post(client, organizer, ls, "swap-pools", {"a": 1, "b": 2}))

    after = pools_of(client, organizer, ls)["draw"]
    assert members(after)[1] == members(before)[2]
    assert after["score"] == before["score"]


def test_without_a_schedule_only_fencers_swap(client, auth_headers):
    organizer, ids = ready(client, auth_headers)
    scope(client, organizer, plan_schedule=False)
    choose(client, organizer, variants(client, organizer)["variants"][0]["key"])
    ok(publish(client, organizer))
    for row in desk(client, organizer)["persons"]:
        arrive(client, organizer, row["key"])
    ls = ids["LS"]
    ok(client.post(f"{BASE}/checkin/{ls}/close", headers=organizer))
    ok(post(client, organizer, ls, "draw"))
    seeds = {
        m["seed"]: m["key"]
        for p in pools_of(client, organizer, ls)["draw"]["pools"]
        for m in p["members"]
    }

    refused = post(client, organizer, ls, "swap-pools", {"a": 1, "b": 2})

    assert (refused.status_code, refused.json()["detail"]) == (409, "no_schedule")
    ok(post(client, organizer, ls, "swap", {"a": seeds[9], "b": seeds[10]}))


# ------------------------------------------------------------ taking swaps back


def test_every_swap_is_taken_back_though_the_weights_changed(client, auth_headers):
    organizer, ls = drawn(client, auth_headers)
    before = pools_of(client, organizer, ls)["draw"]
    seeds = {m["seed"]: m["key"] for p in before["pools"] for m in p["members"]}
    assert before["altered"] is False

    ok(post(client, organizer, ls, "swap", {"a": seeds[9], "b": seeds[10]}))
    ok(post(client, organizer, ls, "swap-pools", {"a": 1, "b": 2}))
    ok(post(client, organizer, ls, "swap", {"a": seeds[3], "b": seeds[4]}))
    swapped = pools_of(client, organizer, ls)["draw"]
    ok(put(client, organizer, "preferences", {"club_weight": 99, "pool_size": "smaller"}))
    ok(post(client, organizer, ls, "reset"))

    assert swapped["altered"] is True
    # beside the score as drawn, not the one before the last swap
    assert swapped["drawn_score"] == before["score"]
    assert pools_of(client, organizer, ls)["draw"] == before


def test_swaps_undone_by_hand_leave_nothing_to_take_back(client, auth_headers):
    organizer, ls = drawn(client, auth_headers)
    for expected in (True, False):
        ok(post(client, organizer, ls, "swap-pools", {"a": 1, "b": 2}))
        assert pools_of(client, organizer, ls)["draw"]["altered"] is expected


def test_an_announced_draw_takes_no_swap_back(client, auth_headers):
    organizer, ls = drawn(client, auth_headers)
    ok(post(client, organizer, ls, "swap-pools", {"a": 1, "b": 2}))
    ok(post(client, organizer, ls, "announce"))

    for action, body in (("reset", None), ("swap-pools", {"a": 1, "b": 2})):
        refused = post(client, organizer, ls, action, body)
        assert (refused.status_code, refused.json()["detail"]) == (409, "draw_announced")


# ------------------------------------------------------------ what a tile states


def test_the_view_states_each_fencer(client, auth_headers):
    organizer, ls = drawn(client, auth_headers)
    key = person(desk(client, organizer), "Fencer 2")["key"]

    shown = [m for p in pools_of(client, organizer, ls)["draw"]["pools"] for m in p["members"]]

    found = next(m for m in shown if m["key"] == key)
    assert (found["club"], found["nationality"], found["team"]) == ("Rohlenka", "PL", None)


# ------------------------------------------------------------ the numbers


def test_twelve_pools_carry_the_plan_s_numbers(client, auth_headers):
    organizer, ls = planned(client, auth_headers)
    session = db_session()
    first, second = planned_rows(session, ls)
    assert first.starts_at is not None and first.piste_id is not None
    piste, start = first.piste_id, first.starts_at
    prefix = first.activity_id.rsplit(":", 1)[0]
    session.delete(first)
    session.delete(second)
    session.flush()
    # three pistes, four waves, numbered by the plan in no order of time
    for number in range(1, 13):
        at = (number * 5) % 12
        session.add(
            FloorPlanActivity(
                plan_id=published(session).id,
                activity_id=f"{prefix}:{number}",
                discipline_id=ls,
                kind="pool",
                ordinal=number,
                round=0,
                piste_id=piste + at % 3,
                starts_at=start + timedelta(hours=at // 3),
                ends_at=start + timedelta(hours=at // 3 + 1),
                final=False,
                size=3,
            )
        )
    session.commit()

    ok(post(client, organizer, ls, "draw"))

    session.expire_all()
    plan = {r.activity_id: r for r in planned_rows(session, ls)}
    pools = session.scalars(select(FloorPool)).all()
    assert len(pools) == 12
    for pool in pools:
        place = plan[pool.activity_id or ""]
        assert (pool.number, pool.piste_id, pool.planned_start) == (
            place.ordinal,
            place.piste_id,
            place.starts_at,
        )
    # the snake follows time, and among equal starts the number as a number
    by_snake = sorted(pools, key=lambda p: p.snake)
    assert [p.snake for p in by_snake] == list(range(12))
    assert [(p.wave, p.number) for p in by_snake] == sorted((p.wave, p.number) for p in pools)

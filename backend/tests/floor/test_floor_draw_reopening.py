"""Reopening an announced draw (spec floor-draw, Announcing the draw is a
gate), through the API. Ten Longsword fencers in two pools of five."""

from tests.floor.test_floor_checkin import desk
from tests.floor.test_floor_draw_swaps import members, places, post
from tests.floor.test_floor_plan import choose, publish, variants
from tests.floor.test_floor_pools import drawn, pools_of, record
from tests.floor.test_floor_setup import BASE, ok
from tests.floor.test_floor_stopped import close, mark


def preview(client, headers, discipline: int) -> dict:
    response = client.get(f"{BASE}/pools/{discipline}/reopen", headers=headers)
    assert response.status_code == 200, response.text
    return response.json()


def checkin_closed(client, headers, discipline: int) -> bool:
    listed = desk(client, headers)["disciplines"]
    return next(d["closed"] for d in listed if d["id"] == discipline)


def test_the_preview_lists_the_marks_only_where_there_are_any(client, auth_headers):
    organizer, ls = drawn(client, auth_headers)
    key = pools_of(client, organizer, ls)["draw"]["pools"][0]["members"][0]["key"]

    without = preview(client, organizer, ls)
    ok(mark(client, organizer, ls, key))
    with_one = preview(client, organizer, ls)

    always = ["sheets", "pools_pin", "itineraries"]
    assert without == {"invalidated": always, "refusals": []}
    assert with_one == {"invalidated": [*always, "stopped"], "refusals": []}
    # asking reopens nothing
    assert pools_of(client, organizer, ls)["draw"]["announced_at"] is not None


def test_a_result_refuses_reopening_and_stays(client, auth_headers):
    organizer, ls = drawn(client, auth_headers)
    pool = pools_of(client, organizer, ls)["draw"]["pools"][1]
    ok(record(client, organizer, pool["bouts"][0]))
    before = pools_of(client, organizer, ls)

    refused = post(client, organizer, ls, "reopen")

    assert refused.status_code == 409
    assert refused.json()["detail"] == {
        "reason": "bouts_recorded",
        "items": [f"{pool['number']}:1"],
    }
    assert pools_of(client, organizer, ls) == before


def test_pools_closed_without_a_result_refuse_reopening(client, auth_headers):
    organizer, ls = drawn(client, auth_headers)
    # one fencer of each pool continues, so every bout waits for nobody
    for pool in pools_of(client, organizer, ls)["draw"]["pools"]:
        for member in pool["members"][1:]:
            ok(mark(client, organizer, ls, member["key"]))
    ok(close(client, organizer, ls))
    before = pools_of(client, organizer, ls)
    assert before["state"] == "closed"

    refused = post(client, organizer, ls, "reopen")

    assert (refused.status_code, refused.json()["detail"]) == (409, "pools_closed")
    assert pools_of(client, organizer, ls) == before
    ok(client.post(f"{BASE}/pools/{ls}/reopen-pools", headers=organizer))
    ok(post(client, organizer, ls, "reopen"))


def test_one_fencer_is_moved_after_the_announcement(client, auth_headers):
    organizer, ls = drawn(client, auth_headers)
    announced = pools_of(client, organizer, ls)["draw"]
    choose(client, organizer, variants(client, organizer)["variants"][0]["key"])
    ok(publish(client, organizer))

    ok(post(client, organizer, ls, "reopen"))

    reopened = pools_of(client, organizer, ls)
    assert reopened["state"] == "waiting"
    assert members(reopened["draw"]) == members(announced)
    assert places(reopened["draw"]) == places(announced)
    assert checkin_closed(client, organizer, ls)

    # the lowest seeds of the two pools, so nobody else changes places
    first, second = (p["number"] for p in announced["pools"])
    a, b = members(announced)[first][-1], members(announced)[second][-1]
    ok(post(client, organizer, ls, "swap", {"a": a, "b": b}))
    ok(post(client, organizer, ls, "announce"))

    again = pools_of(client, organizer, ls)["draw"]
    assert members(again) == {
        first: [*members(announced)[first][:-1], b],
        second: [*members(announced)[second][:-1], a],
    }
    assert places(again) == places(announced)
    for pool in again["pools"]:
        fencing = {key for bout in pool["bouts"] for key in (bout["a"], bout["b"])}
        assert fencing == set(members(again)[pool["number"]])
    assert checkin_closed(client, organizer, ls)

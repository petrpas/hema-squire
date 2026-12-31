""" "Nepokračuje" through the API (specs floor-pools, floor-bracket): what the
mark does to the pools' state, the ranking and who advances. Ten Longsword
fencers in two pools of five."""

from sqlalchemy import select

from app.floor.models import FloorFormat, FloorStoppedEntrant
from tests.floor.test_floor_bracket import taking_over, view
from tests.floor.test_floor_pools import drawn, finish, pools_of, record
from tests.floor.test_floor_roster import db_session
from tests.floor.test_floor_setup import BASE, ok
from tests.floor.test_floor_team_draw import draw, ready


def mark(client, headers, discipline: int, key: str):
    return client.put(f"{BASE}/pools/{discipline}/stopped/{key}", headers=headers)


def unmark(client, headers, discipline: int, key: str):
    return client.delete(f"{BASE}/pools/{discipline}/stopped/{key}", headers=headers)


def ranked(client, headers, discipline: int) -> list[str]:
    return [r["key"] for r in pools_of(client, headers, discipline)["standings"]["ranking"]]


def seeds(client, headers, discipline: int) -> list[str]:
    """Who the proposed bracket holds, by seed."""
    matches = view(client, headers, discipline)["proposal"]["matches"]
    sides = [match[side] for match in matches for side in "ab" if match[side]["key"]]
    return [side["key"] for side in sorted(sides, key=lambda side: side["seed"])]


def close(client, headers, discipline: int):
    return client.post(f"{BASE}/pools/{discipline}/close", headers=headers)


def injured(client, auth_headers):
    """Everything is recorded but the last two bouts of one fencer."""
    organizer, ls = drawn(client, auth_headers)
    pools = pools_of(client, organizer, ls)["draw"]["pools"]
    key = pools[0]["members"][0]["key"]
    theirs = [b for b in pools[0]["bouts"] if key in (b["a"], b["b"])]
    for pool in pools:
        for bout in pool["bouts"]:
            if bout not in theirs[2:]:
                won = bout["b"] != key
                ok(record(client, organizer, bout, 5 if won else 1, 1 if won else 5))
    return organizer, ls, key


def test_marking_completes_a_pool_and_taking_it_back_reopens_it(client, auth_headers):
    organizer, ls, key = injured(client, auth_headers)
    assert pools_of(client, organizer, ls)["state"] == "running"
    assert key not in ranked(client, organizer, ls)

    ok(mark(client, organizer, ls, key))
    marked = pools_of(client, organizer, ls)
    ok(unmark(client, organizer, ls, key))
    back = pools_of(client, organizer, ls)

    assert (marked["state"], marked["stopped"], marked["advance"]) == ("complete", [key], 9)
    # both victories still count, and nothing is missing
    last = marked["standings"]["ranking"][-1]
    assert (last["key"], last["v"], last["m"]) == (key, 2, 2)
    assert marked["standings"]["warnings"] == []
    assert (back["state"], back["stopped"]) == ("running", [])
    # with two bouts to fence again, they are no longer ranked
    assert key not in [r["key"] for r in back["standings"]["ranking"]]


def test_a_late_result_of_a_marked_fencer_is_recorded(client, auth_headers):
    organizer, ls, key = injured(client, auth_headers)
    ok(mark(client, organizer, ls, key))
    late = next(
        b
        for p in pools_of(client, organizer, ls)["draw"]["pools"]
        for b in p["bouts"]
        if b["score_a"] is None
    )

    ok(record(client, organizer, late))

    assert pools_of(client, organizer, ls)["standings"]["ranking"][-1]["m"] == 3


def test_closed_pools_refuse_the_mark_and_keep_the_ones_they_have(client, auth_headers):
    organizer, ls = drawn(client, auth_headers)
    finish(client, organizer, ls)
    first, second = ranked(client, organizer, ls)[:2]
    ok(mark(client, organizer, ls, first))
    ok(close(client, organizer, ls))

    refused = [mark(client, organizer, ls, second), unmark(client, organizer, ls, first)]
    ok(client.post(f"{BASE}/pools/{ls}/reopen-pools", headers=organizer))

    assert [(r.status_code, r.json()["detail"]) for r in refused] == [(409, "pools_closed")] * 2
    assert pools_of(client, organizer, ls)["stopped"] == [first]


def test_the_mark_needs_an_announced_draw_and_someone_in_it(client, auth_headers):
    organizer, ls = drawn(client, auth_headers, announce=False)
    key = pools_of(client, organizer, ls)["draw"]["pools"][0]["members"][0]["key"]

    early = mark(client, organizer, ls, key)
    ok(client.post(f"{BASE}/pools/{ls}/announce", headers=organizer))
    stranger = mark(client, organizer, ls, "reg:999999")

    assert (early.status_code, early.json()["detail"]) == (409, "draw_not_announced")
    assert (stranger.status_code, stranger.json()["detail"]) == (404, "entrant_not_found")


def test_reopening_the_draw_discards_the_marks(client, auth_headers):
    organizer, ls = drawn(client, auth_headers)
    key = pools_of(client, organizer, ls)["draw"]["pools"][0]["members"][0]["key"]
    ok(mark(client, organizer, ls, key))

    ok(client.post(f"{BASE}/pools/{ls}/reopen", headers=organizer))

    assert db_session().scalars(select(FloorStoppedEntrant)).all() == []


# ------------------------------------------------------------ who advances


def test_the_next_fencer_advances(client, auth_headers):
    organizer, ls = drawn(client, auth_headers)
    session = db_session()
    session.scalars(select(FloorFormat).where(FloorFormat.discipline_id == ls)).one().advance = 4
    session.commit()
    finish(client, organizer, ls)
    order = ranked(client, organizer, ls)

    ok(mark(client, organizer, ls, order[1]))
    ok(close(client, organizer, ls))

    assert pools_of(client, organizer, ls)["advance"] == 4
    assert seeds(client, organizer, ls) == [order[0], *order[2:5]]


def test_the_next_team_advances_in_the_order_shown_before_closing(client, auth_headers):
    organizer, tm, teams = ready(client, auth_headers)
    ok(draw(client, organizer, tm))
    ok(client.post(f"{BASE}/pools/{tm}/announce", headers=organizer))
    finish(client, organizer, tm)
    first = pools_of(client, organizer, tm)["teams"][0]["key"]

    ok(mark(client, organizer, tm, first))
    shown = pools_of(client, organizer, tm)
    ok(close(client, organizer, tm))

    order = [t["key"] for t in shown["teams"]]
    assert set(order) == set(teams.values())
    assert (order[-1], shown["advance"]) == (first, 3)
    assert seeds(client, organizer, tm) == order[:3]
    # a figure is the average of the places it states, two for teams of two at least
    place = {key: at for at, key in enumerate(ranked(client, organizer, tm), start=1)}
    for team in shown["teams"]:
        assert len(team["places"]) == 2
        assert team["figure"] == sum(team["places"]) / 2
        # the best two places of its own members
        assert team["places"] == sorted(place[m] for m in team["members"])[:2]
    # the members' own ranking knows nothing of a team's mark
    assert first not in place


def test_a_member_who_stopped_counts_with_their_last_place(client, auth_headers):
    organizer, tm, _ = ready(client, auth_headers)
    ok(draw(client, organizer, tm))
    ok(client.post(f"{BASE}/pools/{tm}/announce", headers=organizer))
    finish(client, organizer, tm)
    best = ranked(client, organizer, tm)[0]

    ok(mark(client, organizer, tm, best))
    body = pools_of(client, organizer, tm)

    assert body["standings"]["ranking"][-1]["key"] == best
    assert body["advance"] == 4


def test_who_stopped_in_the_source_does_not_advance_in_the_target(client, auth_headers):
    organizer, ids = taking_over(client, auth_headers)
    source, target = ids["LS"], ids["SB"]
    finish(client, organizer, source)
    order = ranked(client, organizer, source)

    ok(mark(client, organizer, source, order[0]))
    ok(close(client, organizer, source))

    advancing = seeds(client, organizer, target)
    # nine who continue, and the late one who fenced no Longsword pool
    assert advancing[:9] == order[1:]
    assert order[0] not in advancing and len(advancing) == 10

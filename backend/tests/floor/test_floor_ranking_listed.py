"""Who the ranking lists while results are missing (spec floor-pools, The
ranking tab lists who has finished; design rank-only-who-has-finished)."""

from tests.floor.test_floor_pools import drawn, finish, pools_of, record
from tests.floor.test_floor_setup import BASE, ok
from tests.floor.test_floor_stopped import close, injured, mark
from tests.floor.test_floor_team_draw import draw, ready


def listed(body: dict) -> list[str]:
    return [row["key"] for row in body["standings"]["ranking"]]


def members(pool: dict) -> set[str]:
    return {m["key"] for m in pool["members"]}


def fence(client, headers, pool: dict) -> None:
    for n, bout in enumerate(pool["bouts"]):
        ok(record(client, headers, bout, 5, n % 5))


def test_only_who_has_finished_is_ranked_and_the_whole_discipline_advances(client, auth_headers):
    organizer, ls = drawn(client, auth_headers)
    before = pools_of(client, organizer, ls)
    first, second = before["draw"]["pools"]

    fence(client, organizer, first)
    # one victory, the best V/M there can be, and bouts still to fence
    ok(record(client, organizer, second["bouts"][0], 5, 0))
    running = pools_of(client, organizer, ls)
    for bout in second["bouts"][1:]:
        ok(record(client, organizer, bout))
    complete = pools_of(client, organizer, ls)
    ok(close(client, organizer, ls))
    closed = pools_of(client, organizer, ls)

    assert listed(before) == []
    assert set(before["waiting"]["fencers"]) == members(first) | members(second)
    assert set(listed(running)) == members(first)
    assert set(running["waiting"]["fencers"]) == members(second)
    assert set(listed(complete)) == members(first) | members(second)
    nobody = {"fencers": [], "teams": []}
    assert complete["waiting"] == closed["waiting"] == nobody
    assert [b["advance"] for b in (before, running, complete, closed)] == [10] * 4


def test_a_marked_fencer_is_ranked_last_with_bouts_missing(client, auth_headers):
    organizer, ls, key = injured(client, auth_headers)
    before = pools_of(client, organizer, ls)

    ok(mark(client, organizer, ls, key))
    after = pools_of(client, organizer, ls)

    # the injured fencer and the two opponents they have not met
    assert key in before["waiting"]["fencers"] and len(before["waiting"]["fencers"]) == 3
    assert key not in listed(before)
    assert after["waiting"]["fencers"] == []
    assert listed(after)[-1] == key and len(listed(after)) == 10


def test_a_team_is_ranked_by_the_places_its_members_table_shows(client, auth_headers):
    """Teams of two at least, of three members each: with one pool fenced, only
    a team with two members in it is ranked."""
    organizer, tm, teams = ready(client, auth_headers)
    ok(draw(client, organizer, tm))
    ok(client.post(f"{BASE}/pools/{tm}/announce", headers=organizer))
    first, second = pools_of(client, organizer, tm)["draw"]["pools"]
    fence(client, organizer, first)
    lineups = {
        teams[name]: {
            k
            for k, shown in pools_of(client, organizer, tm)["names"].items()
            if shown == name or shown.startswith(f"{name} ")
        }
        for name in teams
    }
    enough = {team for team, who in lineups.items() if len(who & members(first)) >= 2}
    # a third member of a ranked team leads on their one bout so far
    leader = next(iter(lineups[min(enough)] & members(second)))
    bout = next(b for b in second["bouts"] if leader in (b["a"], b["b"]))
    won = bout["a"] == leader
    ok(record(client, organizer, bout, 5 if won else 0, 0 if won else 5))

    running = pools_of(client, organizer, tm)

    assert 0 < len(enough) < len(teams)
    assert {t["key"] for t in running["teams"]} == enough
    assert set(running["waiting"]["teams"]) == set(teams.values()) - enough
    place = {key: at for at, key in enumerate(listed(running), start=1)}
    assert leader not in place
    for team in running["teams"]:
        assert team["places"] == sorted(place[m] for m in team["members"] if m in place)[:2]
        assert team["figure"] == sum(team["places"]) / 2
    # every team will advance, ranked yet or not
    assert running["advance"] == len(teams)


def test_complete_pools_of_teams_have_nobody_waiting(client, auth_headers):
    organizer, tm, teams = ready(client, auth_headers)
    ok(draw(client, organizer, tm))
    ok(client.post(f"{BASE}/pools/{tm}/announce", headers=organizer))
    finish(client, organizer, tm)

    body = pools_of(client, organizer, tm)

    assert body["waiting"] == {"fencers": [], "teams": []}
    assert {t["key"] for t in body["teams"]} == set(teams.values())

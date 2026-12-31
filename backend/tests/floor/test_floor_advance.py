"""How many advance (specs floor-pools, How many advance can be changed until
the pools are closed; floor-bracket, Team disciplines eliminate teams), through
the API."""

import pytest
from sqlalchemy import select

from app.floor import sheets
from app.floor.models import FloorFormat
from app.floor.sheets import RankingSection
from tests.floor.test_floor_bracket import open_bouts, taking_over, view
from tests.floor.test_floor_bracket import record as record_bout
from tests.floor.test_floor_plan import variants
from tests.floor.test_floor_pools import drawn, finish, pools_of
from tests.floor.test_floor_roster import db_session
from tests.floor.test_floor_setup import BASE, ok, read
from tests.floor.test_floor_stopped import close, mark, seeds
from tests.floor.test_floor_team_draw import draw, ready

MANY = tuple(f"Team{n}" for n in range(1, 19))


@pytest.fixture
def printed(monkeypatch) -> list[RankingSection]:
    """What the last print of the ranking states, without typesetting it."""
    seen: list[RankingSection] = []

    def fake(tournament, found, *, face):
        seen[:] = found
        return b"%PDF"

    monkeypatch.setattr(sheets, "ranking_sheet", fake)
    return seen


def print_ranking(client, headers, discipline: int) -> None:
    response = client.get(f"{BASE}/pools/{discipline}/ranking.pdf", headers=headers)
    assert response.status_code == 200, response.text


def set_count(client, headers, discipline: int, count: int):
    return client.put(
        f"{BASE}/pools/{discipline}/advance", json={"advance": count}, headers=headers
    )


def in_setup(client, headers) -> dict[int, int | None]:
    return {f["discipline_id"]: f["advance"] for f in read(client, headers)["formats"]}


def refusal(response) -> tuple[int, str, dict]:
    (error,) = response.json()["detail"]["errors"]
    return response.status_code, error["code"], error["params"]


def standing(client, headers, discipline: int) -> list[tuple[int, str]]:
    listed = client.get(f"{BASE}/results", headers=headers).json()
    (rows,) = [r["standing"] for r in listed if r["discipline_id"] == discipline]
    return [(row["place"], row["key"]) for row in rows]


def test_the_first_16_of_18_teams_advance(client, auth_headers, printed):
    organizer, tm, _ = ready(client, auth_headers, names=MANY)
    ok(draw(client, organizer, tm))
    ok(client.post(f"{BASE}/pools/{tm}/announce", headers=organizer))
    finish(client, organizer, tm)
    everyone = pools_of(client, organizer, tm)

    ok(set_count(client, organizer, tm, 16))
    first = pools_of(client, organizer, tm)
    print_ranking(client, organizer, tm)
    ok(close(client, organizer, tm))

    order = [team["key"] for team in first["teams"]]
    assert (everyone["advance"], everyone["most"], len(order)) == (18, 18, 18)
    assert (first["advance"], first["most"]) == (16, 18)
    assert printed[0].advance == 16
    assert seeds(client, organizer, tm) == order[:16]
    ok(client.post(f"{BASE}/bracket/{tm}/confirm", headers=organizer))
    body = view(client, organizer, tm)
    assert (body["bracket"]["size"], body["bracket"]["advancing"]) == (16, 16)
    while waiting := open_bouts(body):
        response = record_bout(client, organizer, tm, waiting[0], 45, 30)
        assert response.status_code == 200, response.text
        body = response.json()
    # those left out stand below the bracket, in the pools' order
    assert standing(client, organizer, tm)[16:] == [(17, order[16]), (18, order[17])]


def test_all_teams_advance_where_the_format_says_all(client, auth_headers):
    organizer, tm, teams = ready(client, auth_headers)
    ok(draw(client, organizer, tm))
    ok(client.post(f"{BASE}/pools/{tm}/announce", headers=organizer))
    finish(client, organizer, tm)
    ok(close(client, organizer, tm))

    assert in_setup(client, organizer)[tm] is None
    assert len(seeds(client, organizer, tm)) == len(teams) == 4


def test_the_count_is_the_formats(client, auth_headers):
    organizer, ls = drawn(client, auth_headers)
    before = in_setup(client, organizer)
    plan = variants(client, organizer)["variants"][0]

    ok(set_count(client, organizer, ls, 4))

    assert in_setup(client, organizer) == {**before, ls: 4}
    # nothing is planned again by itself, and the next plan counts with it
    shorter = variants(client, organizer)["variants"][0]
    day = "2099-12-05"
    assert shorter["metrics"]["last_end"][day] < plan["metrics"]["last_end"][day]


def test_a_count_out_of_bounds_is_refused(client, auth_headers):
    organizer, ls = drawn(client, auth_headers)
    finish(client, organizer, ls)
    first = pools_of(client, organizer, ls)["standings"]["ranking"][0]["key"]
    ok(mark(client, organizer, ls, first))

    assert pools_of(client, organizer, ls)["most"] == 9
    assert refusal(set_count(client, organizer, ls, 1)) == (422, "out_of_range", {"min": 2})
    assert refusal(set_count(client, organizer, ls, 10)) == (422, "out_of_range", {"max": 9})
    assert refusal(set_count(client, organizer, ls, 129)) == (422, "out_of_range", {"max": 128})
    ok(set_count(client, organizer, ls, 9))


def test_the_count_holds_from_the_announcement_to_the_closing(client, auth_headers):
    organizer, ls = drawn(client, auth_headers, announce=False)
    early = set_count(client, organizer, ls, 4)
    ok(client.post(f"{BASE}/pools/{ls}/announce", headers=organizer))
    finish(client, organizer, ls)
    ok(close(client, organizer, ls))

    late = set_count(client, organizer, ls, 4)
    ok(client.post(f"{BASE}/pools/{ls}/reopen-pools", headers=organizer))

    assert (early.status_code, early.json()["detail"]) == (409, "draw_not_announced")
    assert (late.status_code, late.json()["detail"]) == (409, "pools_closed")
    ok(set_count(client, organizer, ls, 4))


# ------------------------------------------------------------ shared pools


def test_a_target_has_a_count_of_its_own(client, auth_headers, printed):
    organizer, ids = taking_over(client, auth_headers)
    source, target = ids["LS"], ids["SB"]
    finish(client, organizer, source)
    stopped = pools_of(client, organizer, source)["standings"]["ranking"][0]["key"]
    ok(mark(client, organizer, source, stopped))
    (listed,) = pools_of(client, organizer, source)["taken_by"]
    print_ranking(client, organizer, source)

    assert (listed["discipline_id"], listed["total"]) == (target, 11)
    assert listed["advance"] == listed["most"] == printed[1].advance == 10
    assert listed["name"] == printed[1].discipline

    # its own entrants bound it, one of whom does not continue
    assert refusal(set_count(client, organizer, target, 11)) == (422, "out_of_range", {"max": 10})
    ok(set_count(client, organizer, target, 4))
    after = pools_of(client, organizer, source)
    print_ranking(client, organizer, source)

    assert (after["advance"], after["taken_by"][0]["advance"]) == (9, 4)
    assert [section.advance for section in printed] == [9, 4]
    assert in_setup(client, organizer) == {source: None, target: 4}
    ok(close(client, organizer, source))
    assert len(seeds(client, organizer, target)) == 4
    refused = set_count(client, organizer, target, 8)
    assert (refused.status_code, refused.json()["detail"]) == (409, "pools_closed")


def test_a_target_nobody_is_entered_in_is_not_listed(client, auth_headers):
    organizer, ls = drawn(client, auth_headers)
    session = db_session()
    row = session.scalars(select(FloorFormat).where(FloorFormat.discipline_id != ls)).one()
    row.takes_pools_from = ls
    session.commit()

    assert pools_of(client, organizer, ls)["taken_by"] == []
    refused = set_count(client, organizer, row.discipline_id, 2)
    assert refusal(refused) == (422, "out_of_range", {"max": 0})

"""The draw, the pools and their sheets (specs floor-draw, floor-pools),
through the API."""

import pytest
from sqlalchemy import select, update

from app.floor import sheets
from app.floor.engine.pool_order import order
from app.floor.models import FloorFormat, FloorPool
from tests.floor.test_floor_checkin import desk
from tests.floor.test_floor_plan import choose, publish, ready, state, variants
from tests.floor.test_floor_roster import db_session
from tests.floor.test_floor_setup import BASE, ok, put, put_skeleton, read_skeleton
from tests.floor.test_floor_sheets import pdf_pages


def planned(client, auth_headers, *, close_checkin: bool = True, schedule: bool = True):
    """Ten Longsword fencers in two pools of five on a published plan, all
    arrived; check-in closed where asked."""
    organizer, ids = ready(client, auth_headers)
    if not schedule:
        ok(put(client, organizer, "scope", {"plan_schedule": False}))
    choose(client, organizer, variants(client, organizer)["variants"][0]["key"])
    ok(publish(client, organizer))
    for row in desk(client, organizer)["persons"]:
        ok(
            client.post(
                f"{BASE}/checkin/arrivals", json={"person_key": row["key"]}, headers=organizer
            )
        )
    if close_checkin:
        ok(client.post(f"{BASE}/checkin/{ids['LS']}/close", headers=organizer))
    return organizer, ids["LS"]


def pools_of(client, headers, discipline: int) -> dict:
    response = client.get(f"{BASE}/pools/{discipline}", headers=headers)
    assert response.status_code == 200, response.text
    return response.json()


def drawn(client, auth_headers, *, announce: bool = True, schedule: bool = True):
    organizer, ls = planned(client, auth_headers, schedule=schedule)
    ok(client.post(f"{BASE}/pools/{ls}/draw", headers=organizer))
    if announce:
        ok(client.post(f"{BASE}/pools/{ls}/announce", headers=organizer))
    return organizer, ls


def record(client, headers, bout: dict, a: int = 5, b: int = 3):
    return client.put(
        f"{BASE}/pools/bouts/{bout['id']}",
        json={
            "score_a": a,
            "score_b": b,
            "outcome_a": "win" if a > b else "loss",
            "outcome_b": "loss" if a > b else "win",
            "version": bout["version"],
        },
        headers=headers,
    )


def test_publishing_a_new_plan_discards_an_unannounced_draw(client, auth_headers):
    organizer, ls = drawn(client, auth_headers, announce=False)
    assert pools_of(client, organizer, ls)["draw"] is not None

    choose(client, organizer, variants(client, organizer)["variants"][0]["key"])
    ok(publish(client, organizer))

    assert pools_of(client, organizer, ls)["draw"] is None
    assert db_session().scalars(select(FloorPool)).all() == []


def test_publishing_a_new_plan_keeps_an_announced_draw(client, auth_headers):
    organizer, ls = drawn(client, auth_headers)
    before = pools_of(client, organizer, ls)["draw"]

    choose(client, organizer, variants(client, organizer)["variants"][0]["key"])
    ok(publish(client, organizer))

    assert pools_of(client, organizer, ls)["draw"] == before


def test_the_draw_needs_a_closed_checkin(client, auth_headers):
    organizer, ls = planned(client, auth_headers, close_checkin=False)

    refused = client.post(f"{BASE}/pools/{ls}/draw", headers=organizer)

    assert refused.status_code == 409
    assert refused.json()["detail"] == "checkin_open"


def test_the_draw_reproduces_from_its_seed(client, auth_headers):
    from app.floor import pools as service
    from app.floor.adapters.office import roster, setup_facts
    from tests.floor.test_floor_roster import tournament

    organizer, ls = planned(client, auth_headers)
    session = db_session()
    found = tournament(session)
    discipline = next(d for d in setup_facts(found).disciplines if d.id == ls)
    members = []
    for _ in range(2):
        draw = service.make(session, found.id, roster(session, found), discipline, seed=4242)
        members.append(
            [
                [m.entrant_key for m in service.members_of(session, p)]
                for p in service.pools_of(session, draw)
            ]
        )

    assert members[0] == members[1]


def test_a_swap_shows_its_cost_and_a_first_seed_may_move(client, auth_headers):
    organizer, ls = drawn(client, auth_headers, announce=False)
    draw = pools_of(client, organizer, ls)["draw"]
    seeds = {m["seed"]: m["key"] for p in draw["pools"] for m in p["members"]}

    heads = client.post(
        f"{BASE}/pools/{ls}/swap", json={"a": seeds[1], "b": seeds[2]}, headers=organizer
    )
    moved = pools_of(client, organizer, ls)["draw"]
    swapped = client.post(
        f"{BASE}/pools/{ls}/swap", json={"a": seeds[9], "b": seeds[10]}, headers=organizer
    )

    assert heads.status_code == 204, heads.text
    assert [p["members"][0]["seed"] for p in moved["pools"]] == [2, 1]
    assert moved["score"]["snake"] > draw["score"]["snake"]
    assert swapped.status_code == 204, swapped.text
    after = pools_of(client, organizer, ls)["draw"]
    assert after["drawn_score"] == draw["score"]
    assert set(after["score"]) == {"snake", "club", "nationality", "wave", "total"}


def test_a_pool_lists_its_bouts_in_the_template_order(client, auth_headers):
    organizer, ls = drawn(client, auth_headers)

    pool = pools_of(client, organizer, ls)["draw"]["pools"][0]

    keys = [m["key"] for m in pool["members"]]
    assert [(keys.index(b["a"]) + 1, keys.index(b["b"]) + 1) for b in pool["bouts"]] == list(
        order(5)
    )


def test_a_whole_sheet_is_transcribed_and_the_matrix_follows(client, auth_headers):
    organizer, ls = drawn(client, auth_headers)
    body = pools_of(client, organizer, ls)
    first, second = body["draw"]["pools"]
    assert body["state"] == "running"

    one = record(client, organizer, first["bouts"][0])
    assert one.status_code == 204, one.text
    today = {
        r["discipline_id"]: r for r in client.get(f"{BASE}/today", headers=organizer).json()["rows"]
    }
    assert today[ls]["steps"]["pools"] == "running"

    for pool in (first, second):
        sheet = [
            {
                "id": b["id"],
                "score_a": 5,
                "score_b": n % 5,
                "outcome_a": "win",
                "outcome_b": "loss",
                "version": b["version"],
            }
            for n, b in enumerate(pool["bouts"])
            if b is not first["bouts"][0]
        ]
        ok(client.put(f"{BASE}/pools/{ls}/sheet", json={"bouts": sheet}, headers=organizer))

    assert pools_of(client, organizer, ls)["state"] == "complete"


def test_a_stale_version_is_refused(client, auth_headers):
    organizer, ls = drawn(client, auth_headers)
    bout = pools_of(client, organizer, ls)["draw"]["pools"][0]["bouts"][0]
    ok(record(client, organizer, bout))

    stale = record(client, organizer, bout, 1, 5)

    assert stale.status_code == 409
    assert stale.json()["detail"] == "stale_version"


def finish(client, organizer, ls) -> None:
    for pool in pools_of(client, organizer, ls)["draw"]["pools"]:
        for n, bout in enumerate(pool["bouts"]):
            ok(record(client, organizer, bout, 5, n % 5))


def test_who_advances_is_shown_before_closing(client, auth_headers):
    organizer, ls = drawn(client, auth_headers)
    finish(client, organizer, ls)

    before = pools_of(client, organizer, ls)
    ok(client.post(f"{BASE}/pools/{ls}/close", headers=organizer))
    after = pools_of(client, organizer, ls)

    # the format advances all
    assert (before["state"], before["advance"]) == ("complete", 10)
    assert after["state"] == "closed"
    assert after["standings"]["ranking"] == before["standings"]["ranking"]


def test_complete_pools_wait_to_be_closed(client, auth_headers):
    organizer, ls = drawn(client, auth_headers)

    def waiting() -> tuple[bool, bool]:
        summary = client.get(f"{BASE}/summary", headers=organizer).json()
        listed = client.get(f"{BASE}/today", headers=organizer).json()["waiting"]
        entry = {"tab": "ranking", "discipline": "LS", "code": "pools_open", "pools": []}
        return summary["badges"]["ranking"], entry in listed

    assert waiting() == (False, False)
    finish(client, organizer, ls)
    assert waiting() == (True, True)
    ok(client.post(f"{BASE}/pools/{ls}/close", headers=organizer))
    assert waiting() == (False, False)


def test_a_recorded_bout_freezes_its_pool_for_a_replan(client, auth_headers):
    organizer, ls = drawn(client, auth_headers)
    pool = pools_of(client, organizer, ls)["draw"]["pools"][1]
    ok(record(client, organizer, pool["bouts"][0]))
    # the pools would now start at eleven, had this one not started
    (stored,) = read_skeleton(client, organizer)["days"]
    for segment in stored["segments"]:
        if segment["name"] == "Skupiny":
            segment |= {"window_start": "11:00", "window_end": "19:00"}
    ok(put_skeleton(client, organizer, [{"date": stored["date"], "segments": stored["segments"]}]))

    response = client.post(f"{BASE}/plan/replan", headers=organizer)

    assert response.status_code == 200, response.text
    plans = state(client, organizer)
    before, after = (
        next(a for a in plans[version]["activities"] if a["id"] == f"LS:pool:{pool['number']}")
        for version in ("published", "working")
    )
    assert before["start"] < "11:00"
    assert (after["piste_id"], after["start"]) == (before["piste_id"], before["start"])


def test_reopening_checkin_discards_the_draw_but_not_over_results(client, auth_headers):
    organizer, ls = drawn(client, auth_headers)
    preview = client.get(f"{BASE}/checkin/{ls}/reopen", headers=organizer).json()
    assert "draw" in preview["invalidated"]

    bout = pools_of(client, organizer, ls)["draw"]["pools"][0]["bouts"][0]
    ok(record(client, organizer, bout))
    refused = client.post(f"{BASE}/checkin/{ls}/reopen", headers=organizer)

    assert refused.status_code == 409
    assert refused.json()["detail"]["reason"] == "results_recorded"


def test_closed_pools_take_no_result(client, auth_headers):
    organizer, ls = drawn(client, auth_headers)
    finish(client, organizer, ls)
    ok(client.post(f"{BASE}/pools/{ls}/close", headers=organizer))
    bout = pools_of(client, organizer, ls)["draw"]["pools"][0]["bouts"][0]

    refused = record(client, organizer, bout, 5, 4)

    assert refused.status_code == 409
    assert refused.json()["detail"] == "pools_closed"


# ------------------------------------------------------------ the sheets


@pytest.fixture
def printed(monkeypatch) -> list[sheets.PoolSheet]:
    """What the endpoint hands the template, without typesetting it."""
    seen: list[sheets.PoolSheet] = []

    def fake(found, *, roster, face):
        seen.extend(found)
        return b"%PDF"

    monkeypatch.setattr(sheets, "pool_sheets", fake)
    return seen


def test_the_pool_sheets_print_as_one_pdf(client, auth_headers):
    organizer, ls = drawn(client, auth_headers)

    response = client.get(f"{BASE}/pools/{ls}/sheets", headers=organizer)

    assert response.status_code == 200, response.text
    assert response.headers["content-type"] == "application/pdf"
    # the pools for the wall, then two pools of five, a page each
    assert pdf_pages(response.content) == 3


def test_the_sheets_state_the_consoles_bouts_by_pool_number(client, auth_headers, printed):
    organizer, ls = drawn(client, auth_headers)
    body = pools_of(client, organizer, ls)
    names = body["names"]

    ok_pdf = client.get(f"{BASE}/pools/{ls}/sheets", headers=organizer)

    assert ok_pdf.status_code == 200, ok_pdf.text
    assert [s.number for s in printed] == [1, 2]
    for sheet, pool in zip(printed, body["draw"]["pools"], strict=True):
        assert sheet.number == pool["number"]
        assert sheet.fencers == [names[m["key"]] for m in pool["members"]]
        assert [(b.number, b.left, b.right) for b in sheet.bouts] == [
            (b["ordinal"], names[b["a"]], names[b["b"]]) for b in pool["bouts"]
        ]
        assert sheet.piste is not None and sheet.start is not None


def test_a_single_sheet_is_the_same_one(client, auth_headers, printed):
    organizer, ls = drawn(client, auth_headers)

    client.get(f"{BASE}/pools/{ls}/sheets", headers=organizer)
    client.get(f"{BASE}/pools/{ls}/sheets/2", headers=organizer)
    missing = client.get(f"{BASE}/pools/{ls}/sheets/3", headers=organizer)

    assert printed[2:] == [printed[1]]
    assert missing.status_code == 404


def test_the_sheets_are_refused_before_the_announcement(client, auth_headers):
    organizer, ls = drawn(client, auth_headers, announce=False)

    refused = client.get(f"{BASE}/pools/{ls}/sheets", headers=organizer)

    assert refused.status_code == 409
    assert refused.json()["detail"] == "draw_not_announced"


def test_without_a_schedule_no_piste_or_start_is_stated(client, auth_headers, printed):
    organizer, ls = drawn(client, auth_headers, schedule=False)

    response = client.get(f"{BASE}/pools/{ls}/sheets", headers=organizer)

    assert response.status_code == 200, response.text
    assert printed and all(s.piste is None and s.start is None for s in printed)


def test_the_point_target_is_on_every_sheet(client, auth_headers, printed):
    organizer, ls = drawn(client, auth_headers)
    session = db_session()
    session.execute(
        update(FloorFormat).where(FloorFormat.discipline_id == ls).values(points_pool=7)
    )
    session.commit()

    client.get(f"{BASE}/pools/{ls}/sheets", headers=organizer)

    assert [s.points for s in printed] == [7, 7]


def test_a_lost_sheet_prints_without_the_pools_for_the_wall(client, auth_headers):
    organizer, ls = drawn(client, auth_headers)

    response = client.get(f"{BASE}/pools/{ls}/sheets/1", headers=organizer)

    assert response.status_code == 200, response.text
    assert pdf_pages(response.content) == 1

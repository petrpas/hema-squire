"""The elimination (spec floor-bracket), through the API. Ten Longsword
fencers fence two pools of five, all advance into a bracket of sixteen with
six byes."""

from sqlalchemy import select

from app.floor.models import FloorFormat
from app.models import Discipline
from tests.floor.test_floor_pools import drawn, finish, pools_of
from tests.floor.test_floor_roster import db_session
from tests.floor.test_floor_setup import BASE, ok


def closed_pools(client, auth_headers, *, third: bool = False):
    organizer, ls = drawn(client, auth_headers)
    finish(client, organizer, ls)
    if third:
        session = db_session()
        row = session.scalars(select(FloorFormat).where(FloorFormat.discipline_id == ls)).one()
        row.third_place = True
        session.commit()
    ok(client.post(f"{BASE}/pools/{ls}/close", headers=organizer))
    return organizer, ls


def view(client, headers, ls: int) -> dict:
    response = client.get(f"{BASE}/bracket/{ls}", headers=headers)
    assert response.status_code == 200, response.text
    return response.json()


def confirmed(client, auth_headers, *, third: bool = False):
    organizer, ls = closed_pools(client, auth_headers, third=third)
    ok(client.post(f"{BASE}/bracket/{ls}/confirm", headers=organizer))
    return organizer, ls


def record(client, headers, ls: int, bout: dict, a: int = 15, b: int = 9, **extra):
    body = {
        "score_a": a,
        "score_b": b,
        "outcome_a": "win" if a > b else "loss",
        "outcome_b": "loss" if a > b else "win",
        "version": bout["version"],
        **extra,
    }
    return client.put(f"{BASE}/bracket/{ls}/bouts/{bout['id']}", json=body, headers=headers)


def stored(response) -> dict:
    """The bracket as it stands once the result is saved."""
    assert response.status_code == 200, response.text
    return response.json()


def bouts(body: dict) -> dict[tuple[int, int], dict]:
    """The bouts whose two sides are known, by round and position: the match,
    its result, and its sides' keys."""
    return {
        (m["round"], m["position"]): m | m["bout"] | {"a": m["a"]["key"], "b": m["b"]["key"]}
        for m in body["bracket"]["matches"]
        if m["bout"] is not None
    }


def match(body: dict, round_: int, position: int) -> dict:
    (found,) = [
        m for m in body["bracket"]["matches"] if (m["round"], m["position"]) == (round_, position)
    ]
    return found


def side_fed_by(body: dict, bout: dict) -> dict:
    """Where the bout's winner stands in the next round."""
    fed = match(body, bout["round"] + 1, bout["position"] // 2)
    return fed["ab"[bout["position"] % 2]]


def open_bouts(body: dict) -> list[dict]:
    return [b for b in bouts(body).values() if b["outcome_a"] is None]


def test_the_bracket_waits_for_the_pools(client, auth_headers):
    organizer, ls = drawn(client, auth_headers)
    finish(client, organizer, ls)

    body = view(client, organizer, ls)
    refused = client.post(f"{BASE}/bracket/{ls}/confirm", headers=organizer)

    assert (body["pools_closed"], body["proposal"]) == (False, None)
    assert refused.status_code == 409 and refused.json()["detail"] == "pools_open"


def test_the_proposal_seeds_the_ranking_with_byes_to_the_top(client, auth_headers):
    organizer, ls = closed_pools(client, auth_headers)

    proposal = view(client, organizer, ls)["proposal"]

    assert (proposal["size"], proposal["advancing"]) == (16, 10)
    first = [m for m in proposal["matches"] if m["round"] == 0]
    assert [(m["a"]["seed"], m["b"]["seed"]) for m in first] == [(8, 9), (7, 10)]
    assert [m["number"] for m in first] == [1, 2]
    # the six with a bye stand in the second round from the start
    second = [m[side]["seed"] for m in proposal["matches"] if m["round"] == 1 for side in "ab"]
    assert sorted(seed for seed in second if seed is not None) == [1, 2, 3, 4, 5, 6]


def test_confirming_moves_nobody(client, auth_headers):
    organizer, ls = closed_pools(client, auth_headers, third=True)
    proposal = view(client, organizer, ls)["proposal"]

    ok(client.post(f"{BASE}/bracket/{ls}/confirm", headers=organizer))

    confirmed = view(client, organizer, ls)["bracket"]
    assert [m | {"bout": None} for m in confirmed["matches"]] == proposal["matches"]
    assert len(proposal["matches"]) == 10 and proposal["matches"][-1]["third"]
    # the third-place bout was asked for after the plan was made
    assert all(m["piste_id"] and m["starts_at"] for m in proposal["matches"][:-1])
    # a bout can be recorded once both its fencers are known
    known = [m["a"]["key"] and m["b"]["key"] for m in confirmed["matches"]]
    assert [m["bout"] is not None for m in confirmed["matches"]] == [bool(k) for k in known]


def test_a_winner_advances(client, auth_headers):
    organizer, ls = confirmed(client, auth_headers)
    body = view(client, organizer, ls)
    first = open_bouts(body)[0]

    stored(record(client, organizer, ls, first))

    side = side_fed_by(view(client, organizer, ls), first)
    assert (side["key"], side["waits"]) == (first["a"], None)


def test_a_correction_that_would_orphan_a_later_result_is_refused(client, auth_headers):
    organizer, ls = confirmed(client, auth_headers)
    first = open_bouts(view(client, organizer, ls))[0]
    stored(record(client, organizer, ls, first))
    later = next(
        b
        for b in open_bouts(view(client, organizer, ls))
        if b["round"] == 1 and b["position"] == first["position"] // 2
    )
    stored(record(client, organizer, ls, later))
    first_now = bouts(view(client, organizer, ls))[(0, first["position"])]

    refused = record(client, organizer, ls, first_now, 3, 15)

    assert refused.status_code == 409
    assert refused.json()["detail"]["reason"] == "next_recorded"
    assert refused.json()["detail"]["items"] == [f"r2:{later['position'] + 1}"]


def test_a_draw_is_refused_and_a_walkover_needs_its_note(client, auth_headers):
    organizer, ls = confirmed(client, auth_headers)
    bout = open_bouts(view(client, organizer, ls))[0]

    drawn_bout = client.put(
        f"{BASE}/bracket/{ls}/bouts/{bout['id']}",
        json={"score_a": 5, "score_b": 5, "outcome_a": "draw", "outcome_b": "draw", "version": 0},
        headers=organizer,
    )
    bare = client.put(
        f"{BASE}/bracket/{ls}/bouts/{bout['id']}",
        json={"score_a": 0, "score_b": 0, "outcome_a": "no", "outcome_b": "win", "version": 0},
        headers=organizer,
    )
    walkover = client.put(
        f"{BASE}/bracket/{ls}/bouts/{bout['id']}",
        json={
            "score_a": 0,
            "score_b": 0,
            "outcome_a": "no",
            "outcome_b": "win",
            "note": "medical",
            "version": 0,
        },
        headers=organizer,
    )

    assert drawn_bout.json()["detail"] == "draw_refused"
    assert bare.json()["detail"] == "walkover_note"
    assert walkover.status_code == 200, walkover.text
    body = view(client, organizer, ls)
    assert side_fed_by(body, bout)["key"] == bout["b"]
    # not fenced, so it has no score
    assert match(body, 0, bout["position"])["bout"]["score_a"] is None


def test_the_bracket_closes_after_the_final_and_the_third_place(client, auth_headers):
    organizer, ls = confirmed(client, auth_headers, third=True)

    for _ in range(20):
        body = view(client, organizer, ls)
        pending = open_bouts(body)
        if not pending:
            break
        stored(record(client, organizer, ls, pending[0], 45, 38))

    body = view(client, organizer, ls)
    third = [m["bout"] for m in body["bracket"]["matches"] if m["third"]]
    today = {
        r["discipline_id"]: r for r in client.get(f"{BASE}/today", headers=organizer).json()["rows"]
    }
    assert body["state"] == "closed"
    assert len(third) == 1 and (third[0]["score_a"], third[0]["score_b"]) == (45, 38)
    assert today[ls]["steps"]["bracket"] == "closed"


def test_reopening_the_pools_is_refused_once_the_bracket_has_a_result(client, auth_headers):
    organizer, ls = confirmed(client, auth_headers)
    stored(record(client, organizer, ls, open_bouts(view(client, organizer, ls))[0]))

    refused = client.post(f"{BASE}/pools/{ls}/reopen-pools", headers=organizer)

    assert refused.status_code == 409
    assert refused.json()["detail"]["reason"] == "results_recorded"
    assert pools_of(client, organizer, ls)["state"] == "closed"


def test_a_printed_bracket_shows_results_so_far(client, auth_headers):
    organizer, ls = confirmed(client, auth_headers)
    stored(record(client, organizer, ls, open_bouts(view(client, organizer, ls))[0]))

    response = client.get(f"{BASE}/bracket/{ls}/sheet", headers=organizer)

    assert response.status_code == 200, response.text
    assert response.content.startswith(b"%PDF")


def taking_over(client, auth_headers, *, only_in_source: str | None = None):
    """A second longsword discipline takes over Longsword's pools, which are
    announced; an eleventh fencer enters the second one alone. The fencer named
    `only_in_source` withdraws from the second one."""
    from tests.floor.test_floor_checkin import desk
    from tests.floor.test_floor_plan import choose, publish, ready, variants
    from tests.test_entrants import register

    organizer, ids = ready(client, auth_headers, both=True)
    session = db_session()
    second = session.get(Discipline, ids["SB"])
    assert second is not None
    # the second discipline fences the same weapon, and has room for one more
    second.weapon = "LS"
    second.capacity = 12
    session.commit()
    register(client, auth_headers(email="late@example.com", name="Late Comer"), ("SB",))
    sabre = session.scalars(select(FloorFormat).where(FloorFormat.discipline_id == ids["SB"])).one()
    sabre.takes_pools_from = ids["LS"]
    session.commit()
    choose(client, organizer, variants(client, organizer)["variants"][0]["key"])
    ok(publish(client, organizer))
    for row in desk(client, organizer)["persons"]:
        ok(
            client.post(
                f"{BASE}/checkin/arrivals", json={"person_key": row["key"]}, headers=organizer
            )
        )
        if row["name"] == only_in_source:
            entry = {"entry_key": f"{row['key']}@{ids['SB']}"}
            ok(client.post(f"{BASE}/checkin/withdrawals", json=entry, headers=organizer))
    for discipline in (ids["LS"], ids["SB"]):
        ok(client.post(f"{BASE}/checkin/{discipline}/close", headers=organizer))
    refused = client.post(f"{BASE}/pools/{ids['SB']}/draw", headers=organizer)
    assert refused.status_code == 409 and refused.json()["detail"] == "taken_over"
    waiting = client.post(f"{BASE}/bracket/{ids['SB']}/confirm", headers=organizer)
    assert waiting.json()["detail"] == "source_pools_open"
    ok(client.post(f"{BASE}/pools/{ids['LS']}/draw", headers=organizer))
    ok(client.post(f"{BASE}/pools/{ids['LS']}/announce", headers=organizer))
    return organizer, ids


def test_a_discipline_that_takes_over_seeds_from_its_source(client, auth_headers):
    """The ten placed fencers seed it, and an eleventh who fenced no Longsword
    pool goes below them, named."""
    organizer, ids = taking_over(client, auth_headers)
    finish(client, organizer, ids["LS"])
    ok(client.post(f"{BASE}/pools/{ids['LS']}/close", headers=organizer))

    body = view(client, organizer, ids["SB"])
    today = client.get(f"{BASE}/today", headers=organizer).json()

    proposal = body["proposal"]
    assert (proposal["advancing"], body["source"]) == (11, ids["LS"])
    (late,) = proposal["unplaced"]
    assert body["names"][late] == "Late Comer"
    seeds = {m[side]["key"]: m[side]["seed"] for m in proposal["matches"] for side in "ab"}
    assert seeds[late] == 11
    (row,) = [r for r in today["rows"] if r["discipline_id"] == ids["SB"]]
    assert (row["steps"]["pools"], row["takes_pools_from"]) == ("taken_over", ids["LS"])

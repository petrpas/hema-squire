"""Recording, correcting and deleting an elimination result (spec
floor-bracket, Elimination bouts advance their winner), through the API. Ten
fencers advance into a bracket of sixteen: two first-round bouts, then the
quarterfinals."""

from datetime import UTC, datetime

from sqlalchemy import select

from app.floor import bracket as service
from app.floor.adapters.office import setup_facts
from app.floor.models import FloorBout, FloorFormat, FloorPoolRanking
from tests.floor.test_floor_bracket import (
    bouts,
    closed_pools,
    confirmed,
    match,
    open_bouts,
    side_fed_by,
    stored,
    view,
)
from tests.floor.test_floor_checkin import desk
from tests.floor.test_floor_officials import assignments, official, planned, seats
from tests.floor.test_floor_plan import choose, publish, variants
from tests.floor.test_floor_pools import finish
from tests.floor.test_floor_roster import db_session, tournament
from tests.floor.test_floor_setup import BASE, ok, put, scope

QUARTERFINALS, SEMIFINALS, FINALS = 1, 2, 3


def won_by(client, headers, ls: int, bout: dict, side: str, **extra):
    """The bout won by `side`, without a score unless one is given."""
    body = {
        "outcome_a": "win" if side == "a" else "loss",
        "outcome_b": "loss" if side == "a" else "win",
        "version": bout["version"],
        **extra,
    }
    return client.put(f"{BASE}/bracket/{ls}/bouts/{bout['id']}", json=body, headers=headers)


def delete(client, headers, ls: int, bout: dict):
    return client.delete(
        f"{BASE}/bracket/{ls}/bouts/{bout['id']}/result",
        params={"version": bout["version"]},
        headers=headers,
    )


def play(client, headers, ls: int, *, before: int) -> dict:
    """Side a wins every bout of the rounds before `before`."""
    body = view(client, headers, ls)
    while pending := [b for b in open_bouts(body) if b["round"] < before]:
        response = won_by(client, headers, ls, pending[0], "a")
        assert response.status_code == 200, response.text
        body = response.json()
    return body


def test_a_result_is_a_winner_with_or_without_a_score(client, auth_headers):
    organizer, ls = confirmed(client, auth_headers)
    first, second = open_bouts(view(client, organizer, ls))[:2]

    alone = won_by(client, organizer, ls, first, "a", score_a=5)
    large = won_by(client, organizer, ls, first, "a", score_a=1000, score_b=4)
    bare = won_by(client, organizer, ls, first, "a")
    # injured in the lead: the other one goes on
    against = won_by(client, organizer, ls, second, "b", score_a=125, score_b=3)

    assert alone.status_code == large.status_code == 422
    assert alone.json()["detail"]["errors"] == [
        {"field": "score_b", "code": "required", "params": {}}
    ]
    # the answer is the bracket as it now stands
    assert bare.status_code == 200, bare.text
    assert side_fed_by(bare.json(), first)["key"] == first["a"]
    body = view(client, organizer, ls)
    assert against.json() == body and body["state"] == "running"
    kept = match(body, 0, second["position"])["bout"]
    assert (kept["score_a"], kept["score_b"]) == (125, 3)
    assert side_fed_by(body, second)["key"] == second["b"]


def test_a_score_added_later_leaves_the_next_round_alone(client, auth_headers):
    organizer, ls = confirmed(client, auth_headers)
    body = play(client, organizer, ls, before=FINALS)
    quarter, semi = bouts(body)[(QUARTERFINALS, 0)], bouts(body)[(SEMIFINALS, 0)]

    added = won_by(client, organizer, ls, quarter, "a", score_a=7, score_b=4)

    assert added.status_code == 200, added.text
    after = bouts(added.json())
    assert after[(QUARTERFINALS, 0)]["score_a"] == 7
    assert after[(SEMIFINALS, 0)] == semi
    # the final, won without a score, closes the bracket and is exported so
    done = play(client, organizer, ls, before=FINALS + 1)
    exported = client.get(f"{BASE}/results/{ls}/csv", headers=organizer).text.splitlines()
    assert done["state"] == "closed"
    (final,) = [line for line in exported if line.startswith("round 4,")]
    assert final.endswith(",,,win,loss,")


def test_a_result_typed_for_a_replaced_fencer_is_refused(client, auth_headers):
    organizer, ls = confirmed(client, auth_headers)
    body = play(client, organizer, ls, before=SEMIFINALS)
    quarter, typed = bouts(body)[(QUARTERFINALS, 0)], bouts(body)[(SEMIFINALS, 0)]

    corrected = won_by(client, organizer, ls, quarter, "b").json()
    refused = won_by(client, organizer, ls, typed, "a")

    assert refused.status_code == 409 and refused.json()["detail"] == "stale_version"
    semi = bouts(corrected)[(SEMIFINALS, 0)]
    assert (semi["a"], semi["b"]) == (quarter["b"], typed["b"])

    # also where the bout went with the deleted result and came back
    quarter = bouts(corrected)[(QUARTERFINALS, 0)]
    emptied = delete(client, organizer, ls, quarter).json()
    again = won_by(client, organizer, ls, bouts(emptied)[(QUARTERFINALS, 0)], "a").json()
    back = bouts(again)[(SEMIFINALS, 0)]
    assert back["a"] == quarter["a"]
    late = won_by(client, organizer, ls, {"id": back["id"], "version": semi["version"]}, "b")
    assert late.status_code == 409 and late.json()["detail"] == "stale_version"


def test_a_deleted_result_waits_again(client, auth_headers):
    organizer, ls = confirmed(client, auth_headers, third=True)
    body = play(client, organizer, ls, before=FINALS)
    quarter, semi = bouts(body)[(QUARTERFINALS, 0)], bouts(body)[(SEMIFINALS, 0)]
    assert (FINALS, 0) in bouts(body) and (FINALS, 1) in bouts(body)

    fed = delete(client, organizer, ls, quarter)
    stale = delete(client, organizer, ls, {**semi, "version": semi["version"] + 1})
    after = delete(client, organizer, ls, semi).json()

    assert fed.status_code == 409 and fed.json()["detail"] == {
        "reason": "next_recorded",
        "items": ["r3:1"],
    }
    assert stale.status_code == 409 and stale.json()["detail"] == "stale_version"
    # the semifinal takes the third-place bout with it
    assert bouts(after)[(SEMIFINALS, 0)]["outcome_a"] is None
    assert (FINALS, 0) not in bouts(after) and (FINALS, 1) not in bouts(after)
    waits = {"round": SEMIFINALS, "number": 1}
    assert match(after, FINALS, 0)["a"]["waits"] == {**waits, "loser": False}
    assert match(after, FINALS, 1)["a"]["waits"] == {**waits, "loser": True}
    # the other semifinal's fencers stay where they are
    assert match(after, FINALS, 0)["b"]["key"] and match(after, FINALS, 1)["b"]["key"]
    nothing = delete(client, organizer, ls, bouts(after)[(SEMIFINALS, 0)])
    assert nothing.json()["detail"] == "not_recorded"

    # a closed bracket opens
    closed = play(client, organizer, ls, before=FINALS + 1)
    opened = delete(client, organizer, ls, bouts(closed)[(FINALS, 1)]).json()
    assert (closed["state"], opened["state"]) == ("closed", "running")
    assert opened["bracket"]["closed_at"] is None


def test_a_mistake_deleted_does_not_lock_the_advancement(client, auth_headers):
    organizer, ls = confirmed(client, auth_headers)
    first = open_bouts(view(client, organizer, ls))[0]
    recorded = won_by(client, organizer, ls, first, "a").json()
    locked = client.post(f"{BASE}/bracket/{ls}/reopen", headers=organizer)

    body = delete(client, organizer, ls, bouts(recorded)[(0, first["position"])]).json()

    assert locked.status_code == 409
    assert body["state"] == "seeded"
    ok(client.post(f"{BASE}/bracket/{ls}/reopen", headers=organizer))
    assert view(client, organizer, ls)["bracket"] is None


def test_a_defeat_taken_back_keeps_the_official_off_again(client, auth_headers):
    organizer, ids = planned(client, auth_headers)
    ls = ids["LS"]
    scope(client, organizer, plan_officials=True, fencing_referees=True)
    everyone = [row["key"] for row in desk(client, organizer)["persons"]]
    # every Longsword fencer referees too, so whoever loses is an official
    crew = [official(f"Fencer {i}", ids, person_key=key) for i, key in enumerate(everyone)]
    ok(put(client, organizer, "officials", [*crew, official("Eva", ids)]))
    choose(client, organizer, variants(client, organizer)["variants"][0]["key"])
    ok(publish(client, organizer))
    for key in everyone:
        ok(client.post(f"{BASE}/checkin/arrivals", json={"person_key": key}, headers=organizer))
    for step in (f"checkin/{ls}/close", f"pools/{ls}/draw", f"pools/{ls}/announce"):
        ok(client.post(f"{BASE}/{step}", headers=organizer))
    finish(client, organizer, ls)
    for step in (f"pools/{ls}/close", f"bracket/{ls}/confirm"):
        ok(client.post(f"{BASE}/{step}", headers=organizer))

    def in_the_elimination() -> list[dict]:
        return [
            s
            for s in seats(assignments(client, organizer))
            if s["block"]["discipline_id"] == ls and s["block"]["stage"] == "elim"
        ]

    def seat(key: str):
        """The organizer puts the fencer on the elimination's last block."""
        (person,) = [o["id"] for o in stored_crew if o["person_key"] == key]
        return client.put(
            f"{BASE}/officials/seats/{in_the_elimination()[-1]['id']}",
            json={"official_id": person},
            headers=organizer,
        )

    stored_crew = client.get(f"{BASE}/setup", headers=organizer).json()["officials"]
    body = view(client, organizer, ls)
    first = open_bouts(body)[0]
    beaten = stored(won_by(client, organizer, ls, first, "a"))
    assert seat(first["a"]).json()["detail"] == "fencing"
    ok(seat(first["b"]))
    name = body["names"][first["b"]]
    assert name in {s["name"] for s in in_the_elimination()}

    stored(delete(client, organizer, ls, bouts(beaten)[(0, first["position"])]))

    assert name not in {s["name"] for s in in_the_elimination()}


def test_at_most_128_advance(client, auth_headers):
    organizer, ls = closed_pools(client, auth_headers)
    session = db_session()
    found = tournament(session)
    for place in range(11, 141):
        session.add(
            FloorPoolRanking(
                tournament_id=found.id,
                discipline_id=ls,
                entrant_key=f"ghost:{place}",
                place=place,
                stats={"v": 0, "m": 0, "vm": 0, "ts": 0, "tr": 0, "ind": 0},
            )
        )
    fmt = session.scalars(select(FloorFormat).where(FloorFormat.discipline_id == ls)).one()
    fmt.third_place = False
    session.commit()
    pools = client.get(f"{BASE}/pools/{ls}", headers=organizer).json()

    ok(client.post(f"{BASE}/bracket/{ls}/confirm", headers=organizer))

    body = view(client, organizer, ls)["bracket"]
    assert pools["advance"] == 128
    assert (body["size"], body["advancing"], len(body["matches"])) == (128, 128, 127)
    # through the service: 127 requests would say no more
    discipline = next(d for d in setup_facts(found).disciplines if d.id == ls)
    row = service.bracket_of(session, found.id, ls)
    assert row is not None
    while pending := session.scalars(
        select(FloorBout).where(FloorBout.bracket_id == row.id, FloorBout.recorded_at.is_(None))
    ).all():
        for bout in pending:
            result = service.Result(None, None, "win", "loss")
            now = datetime.now(UTC)
            service.record(
                session, found.id, bout.id, result, bout.version, "test", now, discipline
            )
    session.commit()
    listed = client.get(f"{BASE}/results", headers=organizer).json()
    (standing,) = [r["standing"] for r in listed if r["discipline_id"] == ls]
    assert len(standing) == 140
    assert [(r["place"], r["key"]) for r in standing[128:]] == [
        (place, f"ghost:{place}") for place in range(129, 141)
    ]

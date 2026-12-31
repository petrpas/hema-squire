"""An elimination bout's own place in the plan (spec floor-bracket), and who a
discipline that takes over lists below its bracket (spec floor-results),
through the API. Ten fencers advance into a bracket of sixteen, so
quarterfinals 2 and 4 are known from the start and 1 and 3 are not."""

from datetime import UTC, datetime
from zoneinfo import ZoneInfo

from sqlalchemy import select

from app.floor import progress
from app.floor.models import FloorFormat, FloorPlan, FloorPlanActivity, FloorPoolRanking
from tests.floor import test_floor_bracket
from tests.floor.test_floor_bracket import confirmed, open_bouts, record, stored, taking_over, view
from tests.floor.test_floor_pools import finish
from tests.floor.test_floor_roster import db_session, tournament
from tests.floor.test_floor_setup import BASE, ok, piste_ids

QUARTERFINALS = 1


def planned(ls: int) -> dict[str, FloorPlanActivity]:
    rows = db_session().scalars(
        select(FloorPlanActivity)
        .join(FloorPlan, FloorPlan.id == FloorPlanActivity.plan_id)
        .where(
            FloorPlan.status == "published",
            FloorPlanActivity.discipline_id == ls,
            FloorPlanActivity.kind == "bout",
        )
    )
    return {row.activity_id: row for row in rows}


def bouts(client, headers, ls: int) -> dict[tuple[int, int], dict]:
    return test_floor_bracket.bouts(view(client, headers, ls))


def started() -> set[str]:
    session = db_session()
    found = progress.started(session, tournament(session).id, datetime.now(UTC))
    return {activity for activity in found if ":pool:" not in activity}


def assert_quarterfinals_stand_in_their_places(found: dict, plan: dict) -> None:
    for (round_, position), bout in found.items():
        if round_ == QUARTERFINALS:
            place = plan[f"LS:r2:{position + 1}"]
            assert bout["piste_id"] == place.piste_id
            assert datetime.fromisoformat(bout["starts_at"]) == place.starts_at


def test_the_last_quarterfinal_has_its_own_piste_when_it_is_first(client, auth_headers):
    organizer, ls = confirmed(client, auth_headers)
    plan = planned(ls)
    assert plan["LS:r2:4"].piste_id != plan["LS:r2:1"].piste_id
    first = bouts(client, organizer, ls)
    assert sorted(p for r, p in first if r == QUARTERFINALS) == [1, 3]

    stored(record(client, organizer, ls, first[(QUARTERFINALS, 3)]))
    assert_quarterfinals_stand_in_their_places(bouts(client, organizer, ls), plan)

    for bout in (first[key] for key in first if key[0] == 0):
        stored(record(client, organizer, ls, bout))
    after = bouts(client, organizer, ls)
    assert sorted(p for r, p in after if r == QUARTERFINALS) == [0, 1, 2, 3]
    assert_quarterfinals_stand_in_their_places(after, plan)


def test_a_started_bout_keeps_its_id_as_its_round_fills(client, auth_headers):
    organizer, ls = confirmed(client, auth_headers)
    first = bouts(client, organizer, ls)
    stored(record(client, organizer, ls, first[(QUARTERFINALS, 3)]))

    before = started()
    for bout in (first[key] for key in first if key[0] == 0):
        stored(record(client, organizer, ls, bout))

    assert before == {"LS:r2:4"}
    assert started() == {"LS:r2:4", "LS:r1:1", "LS:r1:2"}


def test_a_plan_published_later_moves_the_bouts(client, auth_headers):
    organizer, ls = confirmed(client, auth_headers)
    before = bouts(client, organizer, ls)[(QUARTERFINALS, 3)]["piste_id"]
    session = db_session()
    current = session.scalars(select(FloorPlan).where(FloorPlan.status == "published")).one()
    other = next(p for p in piste_ids(client, organizer) if p != before)
    # the next version: the same plan, but quarterfinal 4 is on another piste
    version = FloorPlan(
        tournament_id=current.tournament_id,
        version=current.version + 1,
        status="published",
        created_at=datetime.now(UTC),
    )
    current.status = "history"
    session.add(version)
    session.flush()
    for row in session.scalars(
        select(FloorPlanActivity).where(FloorPlanActivity.plan_id == current.id)
    ).all():
        session.add(
            FloorPlanActivity(
                plan_id=version.id,
                activity_id=row.activity_id,
                discipline_id=row.discipline_id,
                kind=row.kind,
                ordinal=row.ordinal,
                round=row.round,
                piste_id=other if row.activity_id == "LS:r2:4" else row.piste_id,
                starts_at=row.starts_at,
                ends_at=row.ends_at,
            )
        )
    session.commit()

    assert bouts(client, organizer, ls)[(QUARTERFINALS, 3)]["piste_id"] == other


def test_the_itinerary_states_the_bouts_planned_start(client, auth_headers):
    organizer, ls = confirmed(client, auth_headers)
    body = view(client, organizer, ls)
    (last,) = [b for b in open_bouts(body) if (b["round"], b["position"]) == (QUARTERFINALS, 3)]
    number = body["names"][last["a"]].removeprefix("Fencer ")
    login = client.post(
        "/api/auth/login", json={"email": f"f{number}@example.com", "password": "correct-horse"}
    )
    fencer = {"Authorization": f"Bearer {login.json()['token']}"}
    place = planned(ls)["LS:r2:4"]
    session = db_session()
    zone = ZoneInfo(tournament(session).timezone)
    assert place.starts_at is not None
    starts = place.starts_at.replace(tzinfo=UTC).astimezone(zone)

    items = client.get("/api/tournaments/cup/floor/public/itinerary", headers=fencer).json()

    (bout,) = [i for i in items if i["kind"] == "bout"]
    assert (bout["day"], bout["start"]) == (starts.date().isoformat(), starts.strftime("%H:%M"))
    assert bout["number"] == 2 and bout["piste"]


def test_a_discipline_that_takes_over_lists_all_its_own_entrants(client, auth_headers):
    organizer, ids = taking_over(client, auth_headers, only_in_source="Fencer 3")
    finish(client, organizer, ids["LS"])
    ok(client.post(f"{BASE}/pools/{ids['LS']}/close", headers=organizer))
    session = db_session()
    fmt = session.scalars(select(FloorFormat).where(FloorFormat.discipline_id == ids["SB"])).one()
    fmt.advance = 4
    session.commit()
    ok(client.post(f"{BASE}/bracket/{ids['SB']}/confirm", headers=organizer))
    while pending := open_bouts(view(client, organizer, ids["SB"])):
        stored(record(client, organizer, ids["SB"], pending[0]))

    listed = client.get(f"{BASE}/results", headers=organizer).json()

    (standing,) = [r["standing"] for r in listed if r["discipline_id"] == ids["SB"]]
    source = db_session().scalars(
        select(FloorPoolRanking.entrant_key)
        .where(FloorPoolRanking.discipline_id == ids["LS"])
        .order_by(FloorPoolRanking.place)
    )
    names = view(client, organizer, ids["SB"])["names"]
    own = [names[key] for key in source if names[key] != "Fencer 3"]
    assert len(own) == 9
    # four advanced, the rest follow in the source's order, the unplaced last
    assert {row["name"] for row in standing[:4]} == set(own[:4])
    assert [(row["place"], row["name"]) for row in standing[4:]] == list(
        enumerate([*own[4:], "Late Comer"], start=5)
    )

"""From the sent photo to the organizer's check, through the API (spec
floor-sheet-photo; design read-sheet-photo D5, D7 to D9)."""

import json
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from pydantic_ai.models.test import TestModel
from sqlalchemy import select, update
from sqlalchemy.orm import sessionmaker

from app.config import settings
from app.floor import readings, sheetkey
from app.floor.models import FloorBout, FloorSheetReading
from app.floor.sheetreading import Printed
from app.main import app
from app.ratelimit import limiter
from tests.floor.sheet_photos import encoded, rendered
from tests.floor.test_floor_pools import drawn, pools_of, record
from tests.floor.test_floor_roster import db_session, tournament
from tests.floor.test_floor_setup import BASE, ok
from tests.floor.test_floor_sheet_photo import announced, key_of, sheet_with

SHEET = "/api/floor/sheet"

Scores = dict[int, tuple[int | None, int | None]]


class Hall:
    """A discipline's two pools, photos of their sheets, and the readings
    started and not carried out yet."""

    def __init__(self, client, organizer, ls: int) -> None:
        self.client, self.organizer, self.ls = client, organizer, ls
        self.started: list[tuple[str, bytes, Printed]] = []
        draw, pools = announced(db_session())
        self.keys = [key_of(pool, draw) for pool in pools]

    def photo(self, pool: int) -> bytes:
        link = sheetkey.link(self.keys[pool - 1])
        return encoded(rendered(sheet_with(link), width=1000)[0])

    def send(self, pool: int = 1, photo: bytes | None = None, client=None):
        return (client or self.client).post(
            SHEET,
            content=self.photo(pool) if photo is None else photo,
            headers={"X-Floor-Sheet-Key": self.keys[pool - 1]},
        )

    def look(self, pool: int = 1):
        return self.client.get(SHEET, headers={"X-Floor-Sheet-Key": self.keys[pool - 1]})

    def finish(self, monkeypatch, scores: Scores | None = None, *, at: int = -1) -> None:
        """Carry out a started reading: 5:3 but where stated otherwise."""
        token, jpeg, sheet = self.started.pop(at)
        given = scores or {}
        rows = [
            {
                "number": bout.number,
                "left": sheet.fencers[bout.a - 1],
                "right": sheet.fencers[bout.b - 1],
                "score_left": given.get(bout.number, (5, 3))[0],
                "score_right": given.get(bout.number, (5, 3))[1],
                "unsure": False,
                "note": None,
            }
            for bout in sheet.bouts
        ]
        model = TestModel(custom_output_args={"bouts": rows, "table": []})
        monkeypatch.setattr(readings, "get_model", lambda: model)
        readings.read_now(token, jpeg, sheet)

    def view(self) -> dict:
        return pools_of(self.client, self.organizer, self.ls)

    def pool(self, number: int = 1) -> dict:
        return self.view()["draw"]["pools"][number - 1]

    def confirm(self, pool: dict):
        """Save the form of a pool as it was opened, filled in as read."""
        bouts = [
            {
                "id": bout["id"],
                "score_a": read["score_a"],
                "score_b": read["score_b"],
                "outcome_a": "win" if read["score_a"] > read["score_b"] else "loss",
                "outcome_b": "loss" if read["score_a"] > read["score_b"] else "win",
                "version": bout["version"],
            }
            for read, bout in zip(pool["reading"]["bouts"], pool["bouts"], strict=True)
            if read["score_a"] is not None and read["score_b"] is not None
        ]
        return self.client.put(
            f"{BASE}/pools/{self.ls}/sheet",
            json={"bouts": bouts, "reading": pool["reading"]["token"]},
            headers=self.organizer,
        )


@pytest.fixture
def hall(client, auth_headers, engine, monkeypatch) -> Hall:
    organizer, ls = drawn(client, auth_headers)
    found = Hall(client, organizer, ls)
    monkeypatch.setattr(readings, "SessionLocal", sessionmaker(bind=engine))
    monkeypatch.setattr(readings, "read_behind", lambda *work: found.started.append(work))
    return found


def scores(pool: dict) -> list[tuple[int | None, int | None]]:
    return [(b["score_a"], b["score_b"]) for b in pool["bouts"]]


NOTHING = [(None, None)] * 10


# ------------------------------------------------------------ the volunteer


def test_the_code_tells_the_pool_and_nothing_of_who_fences_or_how(hall, monkeypatch):
    sent = hall.send()
    hall.finish(monkeypatch)
    looked = hall.look()

    assert (sent.status_code, sent.content) == (204, b"")
    assert set(looked.json()) == {"tournament", "language", "discipline", "pool", "closed"}
    assert (looked.json()["pool"], looked.json()["closed"]) == (1, False)
    for name in hall.view()["names"].values():
        assert name not in looked.text


def test_a_code_no_longer_valid_is_refused_whatever_is_asked(hall):
    ok(hall.client.post(f"{BASE}/pools/{hall.ls}/reopen", headers=hall.organizer))

    for answer in (hall.look(), hall.send(), hall.client.get(SHEET)):
        assert (answer.status_code, answer.json()["detail"]) == (410, "sheet_not_valid")


def test_closed_pools_take_no_photo_in(hall):
    for pool in hall.view()["draw"]["pools"]:
        for bout in pool["bouts"]:
            ok(record(hall.client, hall.organizer, bout))
    ok(hall.client.post(f"{BASE}/pools/{hall.ls}/close", headers=hall.organizer))

    refused = hall.send()

    assert hall.look().json()["closed"] is True
    assert (refused.status_code, refused.json()["detail"]) == (409, "pools_closed")
    assert hall.started == []


def test_another_pools_sheet_is_refused_by_its_name_and_nothing_is_read(hall):
    refused = hall.send(1, photo=hall.photo(2))

    discipline = hall.look().json()["discipline"]
    assert refused.status_code == 409
    assert refused.json()["detail"] == {
        "reason": "photo_other_pool",
        "items": {"discipline": discipline, "pool": 2},
    }
    assert hall.started == []
    assert hall.pool()["reading"] is None


def test_a_photo_heavier_than_allowed_is_refused(hall):
    refused = hall.send(photo=b"x" * (10 * 1024 * 1024 + 1))

    assert refused.json()["detail"] == "photo_too_large"


def test_sending_is_limited_by_address_and_by_pool(hall, monkeypatch):
    photo = hall.photo(1)
    monkeypatch.setattr(settings, "rate_limit_enabled", True)
    monkeypatch.setattr(limiter, "enabled", True)
    limiter.reset()
    readings.reset_limits()

    def from_address(n: int) -> TestClient:
        return TestClient(app, client=(f"203.0.113.{n}", 40000))

    try:
        first = [hall.send(photo=photo, client=from_address(1)).status_code for _ in range(11)]
        # another phone at the same pool is not held back by the first one's haste
        others = [
            hall.send(photo=photo, client=from_address(2 + n // 10)).status_code for n in range(20)
        ]
        over = hall.send(photo=photo, client=from_address(9))
        other_pool = hall.send(2, client=from_address(9))
    finally:
        limiter.reset()
        readings.reset_limits()

    assert first == [204] * 10 + [429]
    assert others == [204] * 20
    assert (over.status_code, over.json()["detail"]) == (429, "photo_day_limit")
    assert other_pool.status_code == 204


# ------------------------------------------------------------ the reading


def test_a_newer_photo_wins_over_an_older_one_still_being_read(hall, monkeypatch):
    hall.send()
    hall.send()

    hall.finish(monkeypatch, {1: (1, 5)}, at=0)
    assert hall.pool()["reading"]["state"] == "reading"
    hall.finish(monkeypatch, {1: (5, 4)})

    reading = hall.pool()["reading"]
    assert reading["state"] == "ready"
    assert (reading["bouts"][0]["score_a"], reading["bouts"][0]["score_b"]) == (5, 4)


def test_a_reading_that_fails_or_never_ends_says_so(hall, monkeypatch):
    hall.send(1)
    hall.send(2)
    # no model is configured in the suite: the call fails
    readings.read_now(*hall.started.pop(0))
    session = db_session()
    later = session.scalars(select(FloorSheetReading.sent_at)).all()[-1] - timedelta(minutes=4)
    session.execute(
        update(FloorSheetReading).where(FloorSheetReading.state == "reading").values(sent_at=later)
    )
    session.commit()

    assert [hall.pool(n)["reading"]["state"] for n in (1, 2)] == ["failed", "failed"]
    # and neither waits on the organizer as something to check
    assert waiting(hall) == []


def test_neither_the_photo_nor_a_name_is_stored(hall, monkeypatch):
    hall.send()
    hall.finish(monkeypatch)

    (stored,) = db_session().scalars(select(FloorSheetReading)).all()
    kept = json.dumps(stored.bouts, ensure_ascii=False)
    assert all(name not in kept for name in hall.view()["names"].values())
    assert set(stored.bouts[0]) == {"number", "score_a", "score_b", "note", "doubts"}


def test_reopening_the_draw_discards_its_readings(hall, monkeypatch):
    hall.send()
    hall.finish(monkeypatch)

    ok(hall.client.post(f"{BASE}/pools/{hall.ls}/reopen", headers=hall.organizer))
    ok(hall.client.post(f"{BASE}/pools/{hall.ls}/announce", headers=hall.organizer))

    assert hall.pool()["reading"] is None


# ------------------------------------------------------------ the check


def waiting(hall: Hall) -> list[dict]:
    answer = hall.client.get(f"{BASE}/today", headers=hall.organizer)
    return [item for item in answer.json()["waiting"] if item["tab"] == "pool-results"]


def badged(hall: Hall) -> bool:
    answer = hall.client.get(f"{BASE}/summary", headers=hall.organizer)
    return answer.json()["badges"]["pool-results"]


def test_a_reading_changes_nothing_until_it_is_confirmed(hall, monkeypatch):
    before = hall.view()["standings"]
    hall.send()
    hall.finish(monkeypatch, {2: (None, 4)})

    opened = hall.pool()
    assert scores(opened) == NOTHING
    assert hall.view()["standings"] == before

    ok(hall.confirm(opened))

    after = hall.pool()
    # the bout read by half stays without a result
    assert scores(after) == [(5, 3), (None, None), *[(5, 3)] * 8]
    assert after["reading"] is None
    confirming = tournament(db_session()).owner_id
    assert after["bouts"][0]["recorded_by"] == f"user:{confirming}"


def test_a_bout_changed_meanwhile_leaves_the_reading_unrecorded(hall, monkeypatch):
    hall.send()
    hall.finish(monkeypatch)
    opened = hall.pool()
    ok(record(hall.client, hall.organizer, opened["bouts"][1], 2, 5))

    refused = hall.confirm(opened)

    assert (refused.status_code, refused.json()["detail"]) == (409, "stale_version")
    now = hall.pool()
    assert scores(now) == [(None, None), (2, 5), *[(None, None)] * 8]
    # it still waits for its check
    assert now["reading"]["token"] == opened["reading"]["token"]


def test_a_form_opened_over_an_older_photo_records_and_discards_nothing(hall, monkeypatch):
    hall.send()
    hall.finish(monkeypatch)
    opened = hall.pool()
    hall.send()
    older = opened["reading"]["token"]

    confirmed = hall.confirm(opened)
    discarded = hall.client.delete(
        f"{BASE}/pools/{hall.ls}/readings/{older}", headers=hall.organizer
    )

    for refused in (confirmed, discarded):
        assert (refused.status_code, refused.json()["detail"]) == (409, "stale_reading")
    assert scores(hall.pool()) == NOTHING
    assert hall.pool()["reading"]["state"] == "reading"


def test_discarding_leaves_the_results_as_they_were(hall, monkeypatch):
    ok(record(hall.client, hall.organizer, hall.pool()["bouts"][0], 4, 5))
    hall.send()
    hall.finish(monkeypatch)
    token = hall.pool()["reading"]["token"]

    ok(hall.client.delete(f"{BASE}/pools/{hall.ls}/readings/{token}", headers=hall.organizer))

    assert hall.pool()["reading"] is None
    assert scores(hall.pool()) == [(4, 5), *[(None, None)] * 9]


def test_a_reading_to_check_badges_the_tab_and_waits_on_the_overview(hall, monkeypatch):
    hall.send(2)
    assert (badged(hall), waiting(hall)) == (False, [])

    hall.finish(monkeypatch)
    assert badged(hall)
    assert waiting(hall) == [
        {"tab": "pool-results", "discipline": "LS", "code": "readings_open", "pools": [2]}
    ]

    ok(hall.confirm(hall.pool(2)))
    assert (badged(hall), waiting(hall)) == (False, [])


def test_a_corrected_sheet_photographed_again_waits_for_its_check(hall, monkeypatch):
    hall.send()
    hall.finish(monkeypatch)
    ok(hall.confirm(hall.pool()))
    hall.send()
    hall.finish(monkeypatch, {9: (3, 5)})

    opened = hall.pool()
    assert waiting(hall)[0]["pools"] == [1]
    assert scores(opened)[8] == (5, 3)
    ok(hall.confirm(opened))
    assert scores(hall.pool())[8] == (3, 5)
    assert db_session().scalars(select(FloorBout.version)).all().count(2) == 10

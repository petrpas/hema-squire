"""Weapon check by headcount in the default skeleton (spec floor-day-skeleton,
A day's default skeleton follows its frame; owner decision 2026-11-28),
through the API. Persons are walk-ins added on the Data sheet."""

from tests.floor.test_floor_setup import (
    BASE,
    day,
    discipline_ids,
    ok,
    pistes_and_default_day,
    put,
    read_skeleton,
    scope,
)
from tests.test_entrants import setup_tournament

CHECK = "Kontrola zbraní a registrace"


def walk_ins(client, headers, discipline_id: int, count: int, prefix: str) -> list[str]:
    """`count` new persons entered in one discipline; their person keys."""
    keys = []
    for n in range(count):
        added = client.post(
            f"{BASE}/sheet/{discipline_id}/entries",
            json={"person": {"name": f"{prefix} {n}"}},
            headers=headers,
        )
        assert added.status_code == 201, added.text
        keys.append(added.json()["key"])
    return keys


def also_in(client, headers, discipline_id: int, keys: list[str]) -> None:
    for key in keys:
        added = client.post(
            f"{BASE}/sheet/{discipline_id}/entries", json={"person_key": key}, headers=headers
        )
        assert added.status_code == 201, added.text


def offered(client, headers) -> list[list[tuple[str, int | None]]]:
    """Each day's offered segments as (name, fixed)."""
    return [
        [(s["name"], s["fixed"]) for s in d["segments"]]
        for d in read_skeleton(client, headers)["days"]
    ]


def tournament_with(client, auth_headers, longsword: int, sabre: int = 0, shared: int = 0):
    organizer = auth_headers()
    setup_tournament(client, organizer)
    ids = discipline_ids(client, organizer)
    keys = walk_ins(client, organizer, ids["LS"], longsword, "Long")
    walk_ins(client, organizer, ids["SB"], sabre - shared, "Sabre")
    also_in(client, organizer, ids["SB"], keys[:shared])
    return organizer, ids, keys


def test_a_small_day_checks_in_45_minutes(client, auth_headers):
    organizer, _, _ = tournament_with(client, auth_headers, 38)

    (segments,) = offered(client, organizer)

    assert segments[:2] == [(CHECK, 45), ("Zahájení turnaje", 30)]


def test_a_large_day_checks_in_60_minutes(client, auth_headers):
    organizer, _, _ = tournament_with(client, auth_headers, 41)

    (segments,) = offered(client, organizer)

    assert segments[0] == (CHECK, 60)


def test_forty_is_still_a_small_day_and_the_withdrawn_are_not_counted(client, auth_headers):
    organizer, ids, keys = tournament_with(client, auth_headers, 41)
    withdrawn = client.post(
        f"{BASE}/checkin/withdrawals",
        json={"entry_key": f"{keys[0]}@{ids['LS']}"},
        headers=organizer,
    )
    assert withdrawn.status_code in (200, 201, 204), withdrawn.text

    (segments,) = offered(client, organizer)

    assert segments[0] == (CHECK, 45)


def test_a_person_in_two_disciplines_is_counted_once(client, auth_headers):
    # 30 + 15 entries are 45, but 6 persons fence both: 39 persons
    organizer, _, _ = tournament_with(client, auth_headers, 30, sabre=15, shared=6)

    (segments,) = offered(client, organizer)

    assert segments[0] == (CHECK, 45)


def test_only_the_day_offered_with_items_is_counted(client, auth_headers):
    organizer, _, _ = tournament_with(client, auth_headers, 60)
    scope(client, organizer, multi_day=True)
    ok(put(client, organizer, "days", [day(), day("2099-12-06")]))

    saturday, sunday = offered(client, organizer)

    assert (saturday[0], sunday[0]) == ((CHECK, 60), (CHECK, 45))


def test_a_stored_length_is_kept_as_the_roster_grows(client, auth_headers):
    organizer, ids, _ = tournament_with(client, auth_headers, 38)
    pistes_and_default_day(client, organizer)
    assert read_skeleton(client, organizer)["stored"] is True

    walk_ins(client, organizer, ids["LS"], 12, "Late")

    (segments,) = offered(client, organizer)
    assert segments[0] == (CHECK, 45)

"""Exercises the actual `floor_0011` revision against a throwaway sqlite file
(design add-day-skeleton D9): stored days become skeletons that plan as they
did, and what the skeleton replaces goes."""

import json
import sqlite3
from pathlib import Path

import pytest

from tests.floor.test_floor_setup_migration import _run_alembic


@pytest.fixture(scope="module")
def _template(tmp_path_factory) -> Path:
    db_path = tmp_path_factory.mktemp("floor_skeleton") / "floor_skeleton.sqlite"
    result = _run_alembic("upgrade", "floor_0010", db_path=db_path)
    assert result.returncode == 0, result.stderr
    conn = sqlite3.connect(db_path)
    # tournament 1: one day with a lunch break, four pistes serving both
    # tournament 2: two days, finals at the end of the tournament, Sabre on
    # its own two pistes, both on the first day with a sequence pin there
    for did, tid, slug, ordinal in (
        (1, 1, "LS", 1),
        (2, 1, "SB", 2),
        (3, 2, "LS", 1),
        (4, 2, "SB", 2),
    ):
        conn.execute(
            "INSERT INTO disciplines (id, tournament_id, slug, name, capacity, kind, weapon, "
            "gender, material, ordinal) VALUES (?, ?, ?, ?, 10, 'individual', ?, 'open', "
            "'steel', ?)",
            (did, tid, slug, slug, slug, ordinal),
        )
    conn.execute(
        'INSERT INTO floor_days (id, tournament_id, date, start, "end", breaks) VALUES '
        "(1, 1, '2099-12-05', '09:00:00', '19:00:00', '[[\"12:00\", \"13:00\"]]'), "
        "(2, 2, '2099-12-05', '09:00:00', '19:00:00', '[]'), "
        "(3, 2, '2099-12-06', '09:00:00', '18:00:00', '[]')"
    )
    conn.execute(
        "INSERT INTO floor_pistes (id, tournament_id, name, ordinal) VALUES "
        "(1, 1, 'A', 1), (2, 1, 'B', 2), (3, 1, 'C', 3), (4, 1, 'D', 4), "
        "(5, 2, 'A', 1), (6, 2, 'B', 2), (7, 2, 'C', 3), (8, 2, 'D', 4)"
    )
    for piste in (1, 2, 3, 4):
        for discipline in (1, 2):
            conn.execute(
                "INSERT INTO floor_piste_disciplines VALUES (?, ?, 0)", (piste, discipline)
            )
    for piste, discipline in ((5, 3), (6, 3), (7, 4), (8, 4)):
        conn.execute("INSERT INTO floor_piste_disciplines VALUES (?, ?, 0)", (piste, discipline))
    conn.execute("INSERT INTO floor_discipline_days VALUES (3, 2), (4, 2)")
    conn.execute(
        "INSERT INTO floor_settings (tournament_id, params, plan_schedule, multi_day, "
        "plan_officials) VALUES (1, ?, 1, 0, 0), (2, ?, 1, 1, 0)",
        (
            json.dumps({"finals": "elimination", "min_rest_minutes": 15}),
            json.dumps({"finals": "tournament"}),
        ),
    )
    conn.execute(
        "INSERT INTO floor_pins (id, tournament_id, kind, target, value, created_at) "
        "VALUES (1, 2, 'sequence', '4,3', ?, '2099-01-01 00:00:00')",
        (json.dumps({"day": "2099-12-05", "disciplines": [4, 3]}),),
    )
    conn.commit()
    conn.close()
    result = _run_alembic("upgrade", "floor_0011", db_path=db_path)
    assert result.returncode == 0, result.stderr
    return db_path


@pytest.fixture
def migrated(_template, migration_db_copy) -> sqlite3.Connection:
    return sqlite3.connect(migration_db_copy(_template))


def _skeleton(conn: sqlite3.Connection, day_id: int) -> list[tuple]:
    """(name, fixed, window, [(lane pistes, items)]) per segment, in order."""
    out = []
    for sid, name, fixed, w0, w1 in conn.execute(
        "SELECT id, name, fixed_min, window_start, window_end FROM floor_segments "
        "WHERE day_id = ? ORDER BY ordinal",
        (day_id,),
    ):
        lanes = []
        for (lid,) in conn.execute(
            "SELECT id FROM floor_segment_lanes WHERE segment_id = ? ORDER BY ordinal", (sid,)
        ):
            pistes = sorted(
                p
                for (p,) in conn.execute(
                    "SELECT piste_id FROM floor_lane_pistes WHERE lane_id = ?", (lid,)
                )
            )
            items = sorted(
                conn.execute(
                    "SELECT discipline_id, item FROM floor_lane_items WHERE lane_id = ?", (lid,)
                ).fetchall()
            )
            lanes.append((pistes, items))
        window = (w0[:5], w1[:5]) if w0 is not None else None
        out.append((name, fixed, window, lanes))
    return out


def test_a_stored_day_becomes_a_skeleton(migrated):
    every = sorted((d, i) for d in (1, 2) for i in ("elim", "finals", "pools"))

    assert _skeleton(migrated, 1) == [
        ("Turnaj 1", 180, ("09:00", "12:00"), [([1, 2, 3, 4], every)]),
        ("Přestávka", 60, ("12:00", "13:00"), []),
        ("Turnaj 2", None, ("13:00", "19:00"), [([1, 2, 3, 4], every)]),
    ]


def test_finals_at_the_end_of_the_tournament_close_the_last_day(migrated):
    sunday = _skeleton(migrated, 3)

    assert [s[0] for s in sunday] == ["Turnaj", "Finále"]
    finale = sunday[-1][3]
    assert sorted(item for _, items in finale for item in items) == [(3, "finals"), (4, "finals")]
    # Longsword and Sabre were served by disjoint pistes: a lane each
    assert sorted(pistes for pistes, _ in finale) == [[5, 6], [7, 8]]


def test_a_sequence_pin_becomes_the_segment_order(migrated):
    saturday = _skeleton(migrated, 2)

    assert [s[0] for s in saturday] == ["SB", "LS"]
    assert saturday[0][3] == [([7, 8], [(4, "elim"), (4, "pools")])]
    assert not migrated.execute("SELECT 1 FROM floor_pins WHERE kind = 'sequence'").fetchall()


def test_what_the_skeleton_replaces_goes(migrated):
    tables = {r[0] for r in migrated.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert "floor_piste_disciplines" not in tables
    assert "floor_discipline_days" not in tables
    columns = {r[1] for r in migrated.execute("PRAGMA table_info(floor_days)")}
    assert "breaks" not in columns
    params = json.loads(
        migrated.execute("SELECT params FROM floor_settings WHERE tournament_id = 1").fetchone()[0]
    )
    assert params == {"min_rest_minutes": 15}


def test_the_downgrade_runs(_template, migration_db_copy):
    copy = migration_db_copy(_template)
    result = _run_alembic("downgrade", "floor_0010", db_path=copy)
    assert result.returncode == 0, result.stderr

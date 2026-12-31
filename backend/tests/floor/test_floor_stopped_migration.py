"""Exercises the actual `floor_0020` revision against a throwaway sqlite file
(change split-pool-results, Migration Plan)."""

import sqlite3

import pytest

from tests.floor.test_floor_ring_keys_migration import tables
from tests.floor.test_floor_setup_refresh_migration import _alembic

MARK = (
    "INSERT INTO floor_stopped_entrants (tournament_id, discipline_id, entrant_key, marked_at)"
    " VALUES (1, 1, 'reg:1', '2026-12-31 10:00:00')"
)


def test_the_marks_come_once_per_entrant_and_a_downgrade_drops_them(tmp_path):
    db = tmp_path / "floor20.sqlite"
    _alembic("upgrade", "floor_0019", db_path=db)
    before = tables(db)

    _alembic("upgrade", "floor_0020", db_path=db)
    with sqlite3.connect(db) as conn:
        conn.execute(MARK)
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(MARK)

    _alembic("downgrade", "floor_0019", db_path=db)
    assert tables(db) == before

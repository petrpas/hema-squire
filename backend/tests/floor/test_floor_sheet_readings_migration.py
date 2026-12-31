"""Exercises the actual `floor_0021` revision against a throwaway sqlite file
(change read-sheet-photo, Migration Plan)."""

import sqlite3

import pytest

from tests.floor.test_floor_ring_keys_migration import tables
from tests.floor.test_floor_setup_refresh_migration import _alembic

READING = (
    "INSERT INTO floor_sheet_readings (pool_id, token, state, sent_at, bouts)"
    " VALUES (1, 'a', 'reading', '2026-12-31 10:00:00', '[]')"
)


def test_a_pool_holds_one_reading_and_a_downgrade_drops_them(tmp_path):
    db = tmp_path / "floor21.sqlite"
    _alembic("upgrade", "floor_0020", db_path=db)
    before = tables(db)

    _alembic("upgrade", "floor_0021", db_path=db)
    with sqlite3.connect(db) as conn:
        conn.execute(READING)
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(READING)

    _alembic("downgrade", "floor_0020", db_path=db)
    assert tables(db) == before

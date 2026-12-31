"""Exercises the actual `floor_0019` revision against a throwaway sqlite file
(change print-pool-sheets, Migration Plan): the piste keys go, and a downgrade
brings their table back empty."""

import sqlite3

from tests.floor.test_floor_setup_refresh_migration import _alembic


def tables(db_path) -> set[str]:
    with sqlite3.connect(db_path) as conn:
        return {row[0] for row in conn.execute("SELECT name FROM sqlite_master")}


def test_the_keys_go_and_a_downgrade_restores_the_table_empty(tmp_path):
    db = tmp_path / "floor19.sqlite"
    _alembic("upgrade", "floor_0018", db_path=db)
    with sqlite3.connect(db) as conn:
        conn.execute(
            "INSERT INTO floor_ring_keys (tournament_id, piste_id, key_hash, issued_at)"
            " VALUES (1, 1, 'h', '2026-12-05 10:00:00')"
        )
    before = tables(db)

    _alembic("upgrade", "floor_0019", db_path=db)
    assert "floor_ring_keys" not in tables(db)

    _alembic("downgrade", "floor_0018", db_path=db)
    assert tables(db) == before
    with sqlite3.connect(db) as conn:
        assert conn.execute("SELECT * FROM floor_ring_keys").fetchall() == []

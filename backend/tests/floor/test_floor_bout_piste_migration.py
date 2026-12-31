"""Exercises the actual `floor_0022` revision against a throwaway sqlite file
(change fix-bracket-pistes-and-standing, design D4): the stored piste goes, the
bouts stay, and a downgrade brings the column back empty."""

import sqlite3

from tests.floor.test_floor_setup_refresh_migration import _alembic


def columns(db_path) -> set[str]:
    with sqlite3.connect(db_path) as conn:
        return {row[1] for row in conn.execute("PRAGMA table_info(floor_bouts)")}


def test_the_piste_goes_and_a_downgrade_restores_it_empty(tmp_path):
    db = tmp_path / "floor22.sqlite"
    _alembic("upgrade", "floor_0021", db_path=db)
    before = columns(db)
    with sqlite3.connect(db) as conn:
        conn.execute(
            "INSERT INTO floor_bouts (id, tournament_id, discipline_id, round, position,"
            " piste_id, ordinal, a_key, b_key, score_a, score_b, version)"
            " VALUES (1, 1, 1, 1, 3, 7, 4, 'reg:1', 'reg:2', 15, 9, 1)"
        )

    _alembic("upgrade", "floor_0022", db_path=db)
    assert columns(db) == before - {"piste_id"}
    kept = "SELECT id, round, position, a_key, b_key, score_a, score_b, version FROM floor_bouts"
    with sqlite3.connect(db) as conn:
        assert conn.execute(kept).fetchall() == [(1, 1, 3, "reg:1", "reg:2", 15, 9, 1)]

    _alembic("downgrade", "floor_0021", db_path=db)
    assert columns(db) == before
    with sqlite3.connect(db) as conn:
        assert conn.execute("SELECT id, piste_id FROM floor_bouts").fetchall() == [(1, None)]

"""Exercises the actual `floor_0018` revision against a throwaway sqlite file
(change rework-floor-draw-screen, Migration Plan): an announced draw counts as
drawn as it stands, and an unannounced one goes."""

import json
import sqlite3
from pathlib import Path

import pytest

from tests.floor.test_floor_setup_refresh_migration import _alembic


@pytest.fixture(scope="module")
def template(tmp_path_factory) -> Path:
    db_path = tmp_path_factory.mktemp("floor18") / "template.sqlite"
    _alembic("upgrade", "floor_0017", db_path=db_path)
    return db_path


@pytest.fixture
def db(template, migration_db_copy) -> Path:
    db_path = migration_db_copy(template)
    score = json.dumps({"snake": 2.0, "total": 12.0})
    earlier = json.dumps({"snake": 1.0, "total": 5.0})
    # foreign keys are not enforced by sqlite3 here, so no parent rows are needed
    with sqlite3.connect(db_path) as conn:
        conn.executemany(
            "INSERT INTO floor_draws (id, tournament_id, discipline_id, seed, weights, score,"
            " previous_score, announced_at) VALUES (?, 1, ?, 7, '{}', ?, ?, ?)",
            [
                (1, 10, score, earlier, "2026-12-05 10:00:00"),
                (2, 11, score, None, None),
            ],
        )
        conn.executemany(
            "INSERT INTO floor_pools (id, draw_id, number, wave) VALUES (?, ?, ?, ?)",
            [(1, 1, 2, 1), (2, 1, 1, 1), (3, 2, 1, 1)],
        )
        conn.executemany(
            "INSERT INTO floor_pool_members (pool_id, entrant_key, ordinal, seed)"
            " VALUES (?, ?, ?, ?)",
            [
                (1, "reg:3", 2, 3),
                (1, "reg:2", 1, 2),
                (2, "reg:1", 1, 1),
                (2, "reg:4", 2, 4),
                (3, "reg:1", 1, 1),
            ],
        )
    return db_path


def test_an_announced_draw_is_kept_as_drawn_and_an_unannounced_one_goes(db):
    _alembic("upgrade", "floor_0018", db_path=db)

    with sqlite3.connect(db) as conn:
        draws = conn.execute("SELECT id, drawn, score, drawn_score FROM floor_draws").fetchall()
        snakes = dict(conn.execute("SELECT number, snake FROM floor_pools").fetchall())
        pool_ids = {row[0] for row in conn.execute("SELECT pool_id FROM floor_pool_members")}

    ((draw_id, drawn, score, drawn_score),) = draws
    assert draw_id == 1
    assert json.loads(drawn) == [
        {
            "number": 1,
            "snake": 0,
            "members": [{"key": "reg:1", "seed": 1}, {"key": "reg:4", "seed": 4}],
        },
        {
            "number": 2,
            "snake": 1,
            "members": [{"key": "reg:2", "seed": 2}, {"key": "reg:3", "seed": 3}],
        },
    ]
    # the score of the pools kept as drawn, not the one before the last swap
    assert json.loads(drawn_score) == json.loads(score)
    assert snakes == {1: 0, 2: 1}
    assert pool_ids == {1, 2}


def test_downgrade_restores_the_columns(db):
    _alembic("upgrade", "floor_0018", db_path=db)
    _alembic("downgrade", "floor_0017", db_path=db)

    with sqlite3.connect(db) as conn:
        draws = {row[1] for row in conn.execute("PRAGMA table_info(floor_draws)")}
        pools = {row[1] for row in conn.execute("PRAGMA table_info(floor_pools)")}

    assert "previous_score" in draws and not {"drawn", "drawn_score"} & draws
    assert "snake" not in pools

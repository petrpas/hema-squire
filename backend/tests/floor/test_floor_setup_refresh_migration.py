"""Exercises the actual `floor_0015` revision against a throwaway sqlite file
(change refresh-floor-setup, design D2): main moves from the person to each
discipline they serve, a finals row is main, and "Šermující rozhodčí" is on
only where some official already has a link."""

import os
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest

BACKEND_DIR = Path(__file__).resolve().parent.parent.parent


def _alembic(*args: str, db_path: Path) -> None:
    env = {**os.environ, "HEMA_SQUIRE_DATABASE_URL": f"sqlite:///{db_path}"}
    result = subprocess.run(
        [sys.executable, "-m", "alembic", *args],
        cwd=BACKEND_DIR,
        env=env,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr


@pytest.fixture(scope="module")
def template(tmp_path_factory) -> Path:
    db_path = tmp_path_factory.mktemp("floor15") / "template.sqlite"
    _alembic("upgrade", "floor_0014", db_path=db_path)
    return db_path


@pytest.fixture
def db(template, migration_db_copy) -> Path:
    db_path = migration_db_copy(template)
    # foreign keys are not enforced by sqlite3 here, so no parent rows are needed
    with sqlite3.connect(db_path) as conn:
        conn.executemany(
            "INSERT INTO floor_settings (tournament_id, params, plan_schedule, multi_day,"
            " plan_officials) VALUES (?, '{}', 1, 0, 1)",
            [(1,), (2,)],
        )
        conn.executemany(
            "INSERT INTO floor_officials (id, tournament_id, name, person_key, main, ordinal)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            [
                (1, 1, "Eva", None, 1, 1),
                (2, 1, "Petr", "p:7", 0, 2),
                (3, 2, "Karel", None, 1, 1),
            ],
        )
        conn.executemany(
            "INSERT INTO floor_official_disciplines (official_id, discipline_id, reserve, finals)"
            " VALUES (?, ?, ?, ?)",
            [(1, 10, 0, 0), (1, 11, 1, 0), (2, 10, 0, 0), (2, 11, 0, 1), (3, 10, 0, 0)],
        )
    return db_path


def test_main_moves_to_each_discipline_and_fencing_follows_links(db):
    _alembic("upgrade", "floor_0015", db_path=db)

    with sqlite3.connect(db) as conn:
        main = dict(
            ((o, d), bool(m))
            for o, d, m in conn.execute(
                "SELECT official_id, discipline_id, main FROM floor_official_disciplines"
            )
        )
        fencing = dict(
            conn.execute("SELECT tournament_id, fencing_referees FROM floor_settings").fetchall()
        )
        columns = {row[1] for row in conn.execute("PRAGMA table_info(floor_officials)")}

    # Eva's main reaches her reserve row too; Petr is side, except where finálový
    assert main == {(1, 10): True, (1, 11): True, (2, 10): False, (2, 11): True, (3, 10): True}
    assert fencing == {1: 1, 2: 0}
    assert "main" not in columns


def test_downgrade_restores_main_anywhere(db):
    _alembic("upgrade", "floor_0015", db_path=db)
    _alembic("downgrade", "floor_0014", db_path=db)

    with sqlite3.connect(db) as conn:
        main = dict(conn.execute("SELECT id, main FROM floor_officials").fetchall())

    assert main == {1: 1, 2: 1, 3: 1}

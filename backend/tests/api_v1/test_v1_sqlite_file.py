"""A v1 write does not deadlock SQLite through the loopback (design
add-public-api-v1 D2, Risks).

The rest of the suite runs on one in-memory connection shared by every
session, which cannot show lock contention at all. Production runs a file
database in WAL mode with a connection per session, where a v1 request still
holding its session's write while the console route behind it writes would
wait out `busy_timeout` and fail with `database is locked`. This module runs
on such a file.
"""

import time

import pytest
from sqlalchemy import create_engine

from app.db import Base, apply_sqlite_pragmas
from tests.api_v1.v1_support import V1, add_discipline, create, v1_token


@pytest.fixture
def engine(tmp_path):
    """A file database with a pool, as production has, in place of the suite's
    shared in-memory connection; `client` is built on it."""
    engine = create_engine(
        f"sqlite:///{tmp_path / 'squire.db'}", connect_args={"check_same_thread": False}
    )
    apply_sqlite_pragmas(engine)
    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


def test_v1_writes_go_through_on_a_file_database(client, auth_headers):
    organizer = auth_headers()
    # the token's first use writes its last-use moment in the v1 request's own
    # session, before the console route writes in another
    token = v1_token(client, organizer)
    started = time.monotonic()

    create(client, token)
    add_discipline(client, token)
    patched = client.patch(f"{V1}/tournaments/cup", json={"city": "Brno"}, headers=token)

    assert patched.status_code == 200, patched.text
    assert patched.json()["city"] == "Brno"
    # well inside SQLite's five-second busy timeout: nothing waited on a lock
    assert time.monotonic() - started < 4

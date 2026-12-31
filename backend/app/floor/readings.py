"""What was read from the photos of the pool sheets, from the sent photo to the
organizer's check (spec floor-sheet-photo; design read-sheet-photo D5, D7, D8).

A reading records nothing. It waits beside the pool until an organizer confirms
it with the sheet's save, or discards it.
"""

import logging
import secrets
import threading
from collections.abc import Mapping
from datetime import UTC, datetime, timedelta

from limits import parse
from limits.storage import MemoryStorage
from limits.strategies import MovingWindowRateLimiter
from sqlalchemy import ColumnElement, delete, select, update
from sqlalchemy.orm import Session

from app.config import settings
from app.db import SessionLocal
from app.floor import sheetreading
from app.floor.adapters.office import get_model
from app.floor.models import FloorDraw, FloorPool, FloorSheetReading, ReadingBout
from app.floor.pools import Refused

logger = logging.getLogger(__name__)

# past this a reading is not coming: the process restarted, or the model hangs
ABANDONED = timedelta(minutes=3)

# what one pool's sheet may cost in a day (design read-sheet-photo D9)
_PER_POOL = parse("30/day")
_storage = MemoryStorage()
_window = MovingWindowRateLimiter(_storage)


def reset_limits() -> None:
    """Forget every count; for tests, whose pool ids repeat between them."""
    _storage.reset()


def state_of(reading: FloorSheetReading, now: datetime) -> str:
    """reading | ready | failed."""
    sent_at = reading.sent_at
    if sent_at.tzinfo is None:
        sent_at = sent_at.replace(tzinfo=UTC)
    if reading.state == "reading" and now - sent_at > ABANDONED:
        return "failed"
    return reading.state


def start(session: Session, pool: FloorPool, now: datetime) -> str:
    """Take a photo in: the pool's reading is this one from now on, whatever
    stood there. Its token comes back."""
    if settings.rate_limit_enabled and not _window.hit(_PER_POOL, "sheet", str(pool.id)):
        raise Refused("photo_day_limit")
    token = secrets.token_urlsafe(16)
    fresh = {"token": token, "state": "reading", "sent_at": now, "bouts": []}
    # the update takes SQLite's write lock even where it finds no row, so two
    # photos sent at once do not both insert
    replaced = session.execute(
        update(FloorSheetReading)
        .where(FloorSheetReading.pool_id == pool.id)
        .values(fresh)
        .returning(FloorSheetReading.id)
    ).first()
    if replaced is None:
        session.add(FloorSheetReading(pool_id=pool.id, **fresh))
    session.flush()
    return token


def read_now(token: str, jpeg: bytes, sheet: sheetreading.Printed) -> None:
    """Read the photo and store what was read, or that it failed. The row is
    written only while it is still this photo's."""
    bouts: list[ReadingBout] = []
    state = "failed"
    try:
        answer = sheetreading.ask(get_model(), jpeg).output
        bouts = [_stored(bout) for bout in sheetreading.judge(answer, sheet)]
        state = "ready"
    except Exception as error:
        # whatever failed, the sheet is typed in from the paper. No traceback:
        # a rejected answer's would log the names the model read
        logger.warning("a pool sheet's photo was not read: %s: %s", type(error).__name__, error)
    with SessionLocal() as session:
        session.execute(
            update(FloorSheetReading)
            .where(FloorSheetReading.token == token)
            .values(state=state, bouts=bouts)
        )
        session.commit()


def read_behind(token: str, jpeg: bytes, sheet: sheetreading.Printed) -> None:
    """`read_now` behind the request that took the photo in, which lives in
    that thread's memory and nowhere else. A daemon thread: a restart does not
    wait for the model, and the reading shows as failed after `ABANDONED`."""
    threading.Thread(target=read_now, args=(token, jpeg, sheet), daemon=True).start()


def _stored(bout: sheetreading.BoutReading) -> ReadingBout:
    return {
        "number": bout.number,
        "score_a": bout.score_a,
        "score_b": bout.score_b,
        "note": bout.note,
        "doubts": [
            {"code": d.code, "score_a": d.score_a, "score_b": d.score_b} for d in bout.doubts
        ],
    }


def of(session: Session, draw: FloorDraw) -> dict[int, FloorSheetReading]:
    """The draw's readings by pool id; none once its pools are closed, when
    nothing can be recorded from them."""
    if draw.closed_at is not None:
        return {}
    found = session.scalars(
        select(FloorSheetReading)
        .join(FloorPool, FloorPool.id == FloorSheetReading.pool_id)
        .where(FloorPool.draw_id == draw.id)
    )
    return {reading.pool_id: reading for reading in found}


def to_check(session: Session, tid: int) -> dict[int, list[int]]:
    """The numbers of the pools whose reading waits for an organizer, by
    discipline."""
    rows = session.execute(
        select(FloorDraw.discipline_id, FloorPool.number)
        .join(FloorPool, FloorPool.draw_id == FloorDraw.id)
        .join(FloorSheetReading, FloorSheetReading.pool_id == FloorPool.id)
        .where(
            FloorDraw.tournament_id == tid,
            FloorDraw.closed_at.is_(None),
            FloorSheetReading.state == "ready",
        )
        .order_by(FloorPool.number)
    )
    found: dict[int, list[int]] = {}
    for discipline, number in rows:
        found.setdefault(discipline, []).append(number)
    return found


def view(reading: FloorSheetReading | None, now: datetime) -> Mapping[str, object] | None:
    """The reading as the console shows it beside its pool."""
    if reading is None:
        return None
    return {
        "token": reading.token,
        "state": state_of(reading, now),
        "sent_at": reading.sent_at,
        "bouts": reading.bouts,
    }


def settle(session: Session, draw: FloorDraw, token: str) -> None:
    """The reading was confirmed: it goes, with the save that recorded it."""
    _remove(session, draw, token, FloorSheetReading.state == "ready")


def discard(session: Session, draw: FloorDraw, token: str) -> None:
    """Throw a reading away, or the note that one failed. The results stay as
    they are."""
    _remove(session, draw, token)


def _remove(session: Session, draw: FloorDraw, token: str, *further: ColumnElement[bool]) -> None:
    """One that a newer photo replaced, or that somebody settled, is refused:
    what the organizer has in front of them is not what waits."""
    gone = session.execute(
        delete(FloorSheetReading)
        .where(
            FloorSheetReading.token == token,
            FloorSheetReading.pool_id.in_(select(FloorPool.id).where(FloorPool.draw_id == draw.id)),
            *further,
        )
        .returning(FloorSheetReading.id)
        .execution_options(synchronize_session=False)
    ).first()
    if gone is None:
        raise Refused("stale_reading")

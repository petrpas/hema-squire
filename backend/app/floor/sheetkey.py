"""The key of a pool sheet's code (spec floor-sheet-photo, Each pool sheet
carries its pool's code; design read-sheet-photo D1, D2).

Derived, not stored, as `app/managekey.py` derives a guest's: printing a sheet
again gives the same code, and since the moment the draw was announced is in
the MAC, reopening the draw kills every code of it. Rotating
`settings.secret_key` kills them all.
"""

import base64
import hashlib
import hmac
import re
from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.config import settings
from app.floor.models import FloorDraw, FloorPool

PATH = "/floor/sheet"

# 22 base64 characters: 132 bits of the MAC. Longer ones would make the
# printed code denser
_MAC_LENGTH = 22
# the id bounded to what the column holds, so that no key reaches the database
# as a number it refuses
_KEY = re.compile(rf"([1-9][0-9]{{0,8}})\.([A-Za-z0-9_-]{{{_MAC_LENGTH}}})")


def _mac(pool_id: int, announced_at: datetime | None) -> str:
    # SQLite gives a stored moment back naive
    if announced_at is not None and announced_at.tzinfo is None:
        announced_at = announced_at.replace(tzinfo=UTC)
    moment = announced_at.astimezone(UTC).isoformat() if announced_at is not None else ""
    digest = hmac.new(
        settings.secret_key.encode(), f"sheet|{pool_id}|{moment}".encode(), hashlib.sha256
    ).digest()
    return base64.urlsafe_b64encode(digest).decode()[:_MAC_LENGTH]


def key_for(pool: FloorPool, draw: FloorDraw) -> str | None:
    """The pool's key, or None before its draw is announced."""
    if draw.announced_at is None:
        return None
    return f"{pool.id}.{_mac(pool.id, draw.announced_at)}"


def resolve(session: Session, key: str) -> tuple[FloorPool, FloorDraw] | None:
    """The pool a key names and its draw, where the key is the present one.

    A malformed key, a wrong one, one of a pool that is gone and one from
    before the draw was reopened all come back as None, so that no refusal
    tells which pools exist."""
    matched = _KEY.fullmatch(key)
    if matched is None:
        return None
    pool_id, mac = int(matched[1]), matched[2]
    pool = session.get(FloorPool, pool_id)
    draw = session.get(FloorDraw, pool.draw_id) if pool is not None else None
    announced_at = draw.announced_at if draw is not None else None
    # compared even where there is nothing to compare against, so the answer
    # takes the same time either way
    if not hmac.compare_digest(_mac(pool_id, announced_at), mac):
        return None
    if pool is None or draw is None or announced_at is None:
        return None
    return pool, draw


def link(key: str) -> str:
    """What the printed code opens. The key stands in the fragment, so it
    reaches no server log and no referrer."""
    return f"{settings.public_base_url}{PATH}#{key}"


def key_in(text: str) -> str | None:
    """The key in a scanned code's text; None for a code that is no sheet's."""
    head, found, key = text.partition(f"{PATH}#")
    return key if found and head else None

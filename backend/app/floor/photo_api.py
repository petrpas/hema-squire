"""What the code on a pool sheet opens (spec floor-sheet-photo, The code takes
photos in and nothing else).

No account stands behind these two routes, only the sheet's key. They answer
with the tournament, the discipline and the number of the pool, take a photo in,
and never tell a name, a bout or a result.
"""

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from pydantic import BaseModel
from sqlalchemy import select

from app.floor import people, photo, pools, readings, sheetkey, sheetreading
from app.floor.adapters.office import (
    SessionDep,
    Tournament,
    limiter,
    setup_facts,
    tournament_by_id,
)
from app.floor.datasheet import roster
from app.floor.models import FloorDraw, FloorFormat, FloorPool

router = APIRouter(prefix="/api/floor/sheet", tags=["floor"])


@dataclass(frozen=True)
class Scanned:
    """The pool whose sheet was scanned."""

    tournament: Tournament
    draw: FloorDraw
    pool: FloorPool


class SheetPoolOut(BaseModel):
    tournament: str
    # the tournament's communication language, which the page is written in for
    # a volunteer without an account
    language: str
    discipline: str
    pool: int
    # the discipline's pools are closed, and no photo is taken in any more
    closed: bool


# in a header, so that the key reaches no access log (design read-sheet-photo D2)
def _scanned(
    session: SessionDep,
    key: Annotated[str, Header(alias="X-Floor-Sheet-Key", max_length=200)] = "",
) -> Scanned:
    """Every key that does not work is refused alike."""
    found = sheetkey.resolve(session, key)
    tournament = tournament_by_id(session, found[1].tournament_id) if found else None
    if found is None or tournament is None:
        raise HTTPException(status_code=410, detail="sheet_not_valid")
    pool, draw = found
    return Scanned(tournament, draw, pool)


ScannedDep = Annotated[Scanned, Depends(_scanned)]


async def _photo(request: Request, _: ScannedDep) -> bytes:
    """The request's body, read into memory and no further than a photo may
    weigh. Not a form's file, which the framework would write to disk."""
    body = bytearray()
    async for chunk in request.stream():
        body += chunk
        if len(body) > photo.MAX_BYTES:
            raise HTTPException(status_code=409, detail="photo_too_large")
    return bytes(body)


def _discipline_name(tournament: Tournament, discipline_id: int) -> str:
    names = {d.id: d.name for d in setup_facts(tournament).disciplines}
    return names.get(discipline_id, "")


@router.get("", response_model=SheetPoolOut)
@limiter.limit("30/minute")
def floor_sheet_pool(request: Request, scanned: ScannedDep) -> SheetPoolOut:
    """Which pool the scanned sheet is."""
    return SheetPoolOut(
        tournament=scanned.tournament.display_name,
        language=scanned.tournament.language,
        discipline=_discipline_name(scanned.tournament, scanned.draw.discipline_id),
        pool=scanned.pool.number,
        closed=scanned.draw.closed_at is not None,
    )


@router.post("", status_code=204)
@limiter.limit("10/minute")
def floor_sheet_photo(
    request: Request,
    scanned: ScannedDep,
    raw: Annotated[bytes, Depends(_photo)],
    session: SessionDep,
) -> None:
    """Take a photo of the sheet in. It is checked before the answer, while the
    volunteer still holds the paper, and read after it."""
    tournament, draw, pool = scanned.tournament, scanned.draw, scanned.pool
    if draw.closed_at is not None:
        raise HTTPException(status_code=409, detail="pools_closed")
    try:
        prepared = photo.prepare(raw)
        photo.check(session, prepared, pool, draw)
        token = readings.start(session, pool, datetime.now(UTC))
    except pools.Refused as error:
        raise _refused(error, tournament) from None
    names = people.persons(session, tournament.id, roster(session, tournament))
    points = session.scalar(
        select(FloorFormat.points_pool).where(FloorFormat.discipline_id == draw.discipline_id)
    )
    sheet = sheetreading.printed(session, pool, {k: p.name for k, p in names.items()}, points)
    session.commit()
    readings.read_behind(token, photo.jpeg(prepared), sheet)


def _refused(error: pools.Refused, tournament: Tournament) -> HTTPException:
    if error.code == "photo_day_limit":
        return HTTPException(status_code=429, detail=error.code)
    if isinstance(error.detail, dict):
        # the pool the photo shows, by the name the volunteer reads on it
        shown = {
            "discipline": _discipline_name(tournament, error.detail["discipline_id"]),
            "pool": error.detail["number"],
        }
        return HTTPException(status_code=409, detail={"reason": error.code, "items": shown})
    return HTTPException(status_code=409, detail=error.code)

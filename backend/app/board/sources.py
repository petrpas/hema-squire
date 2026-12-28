"""Loading a discipline's standing source (design add-board D3, D6, D7)."""

from datetime import UTC, datetime
from typing import Any

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.board import store
from app.board.standing import person_key
from app.models import BoardSource, Discipline, DisciplineKind, Fencer, Tournament

OFFICE = "office"
TABLE = "table"
FENCING_TIME = "fencing_time"


def take_roster(
    session: Session, tournament: Tournament, discipline: Discipline
) -> list[dict[str, Any]]:
    """The discipline's seated entries as the public roster lists them: live
    registrations, no queue, no cancelled or expired, teams with members. Every
    row unplaced. The one place Board reads Office (design add-board D3)."""
    from app import entrants  # Office's; imported here so nothing else in Board can lean on it

    roster = next(
        (r for r in entrants.rosters(session, tournament) if r.slug == discipline.slug), None
    )
    if roster is None:
        return []
    rows: list[dict[str, Any]] = []
    for seat in roster.seated:
        if isinstance(seat, entrants.TeamRow):
            rows.append(
                {
                    "ref": f"roster:{seat.number}",
                    "place": None,
                    "name": seat.name,
                    "club": None,
                    "nationality": None,
                    "hr_id": None,
                    "members": [
                        {"name": m.name, "club": m.club, "nationality": m.nationality}
                        for m in seat.members
                    ],
                }
            )
        else:
            rows.append(
                {
                    "ref": f"roster:{seat.number}",
                    "place": None,
                    "name": seat.name,
                    "club": seat.club,
                    "nationality": seat.nationality,
                    "hr_id": seat.hr_id,
                    "members": None,
                }
            )
    return rows


def refuse_same_person(rows: list[dict[str, Any]], team: bool) -> None:
    seen: dict[str, str] = {}
    for row in rows:
        key = person_key(str(row.get("name") or ""), team)
        if key in seen:
            raise HTTPException(
                status_code=422,
                detail={"code": "same_person_twice", "names": [seen[key], row.get("name")]},
            )
        seen[key] = str(row.get("name"))


def replacing(session: Session, tournament: Tournament, discipline: Discipline) -> dict[str, Any]:
    """What loading a new source would cost: the hand order dropped, and
    whether the public sees the change at once (spec board-sources, A new
    source drops the hand order and keeps the person corrections)."""
    current = store.current_sources(session, tournament).get(discipline.id)
    return {
        "has_source": current is not None,
        "order_rules": len(store.order_rules(session, tournament, discipline.slug))
        if current is not None
        else 0,
        "published": bool(store.live_publication(session, tournament, discipline.id)),
    }


def load(
    session: Session,
    tournament: Tournament,
    discipline: Discipline,
    actor: Fencer,
    kind: str,
    label: str,
    rows: list[dict[str, Any]],
    roles: dict[str, Any] | None = None,
) -> BoardSource:
    """Make `rows` the discipline's current source in one act: the old one
    superseded, its hand order dropped and journaled, person rules kept."""
    refuse_same_person(rows, discipline.kind is DisciplineKind.TEAM)
    current = store.current_sources(session, tournament).get(discipline.id)
    if current is not None:
        current.superseded_at = datetime.now(UTC)
        store.drop_order(session, tournament, discipline.slug, actor)
    source = BoardSource(
        tournament_id=tournament.id,
        discipline_id=discipline.id,
        layer=store.STANDING,
        kind=kind,
        label=label[:200],
        rows=rows,
        roles=roles or {},
        loaded_by=actor.id,
    )
    session.add(source)
    session.commit()
    return source

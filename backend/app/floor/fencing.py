"""Where the officials who fence do so (spec floor-officials, Hard constraints
are never broken; spec floor-planner, Referees who fence; design
add-referee-planning D4).

For each person: the disciplines they entered, the pool each announced draw
put them in, and the eliminations they are out of — beaten in a bout, or not
seeded into a confirmed bracket. Read straight from floor tables, so the
planner and the assignment can both use it without importing each other.
"""

from collections.abc import Iterable
from dataclasses import dataclass, field

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.floor import people
from app.floor.models import (
    FloorBout,
    FloorBracket,
    FloorBracketSlot,
    FloorDraw,
    FloorPool,
    FloorPoolMember,
)
from app.floor.roster import FloorDiscipline, Roster


@dataclass(frozen=True)
class Fencing:
    fences: frozenset[int] = frozenset()
    # discipline -> the pool activity id they were drawn into
    pool: dict[int, str] = field(default_factory=dict)
    out: frozenset[int] = frozenset()


def loser(bout: FloorBout) -> str | None:
    if bout.recorded_at is None:
        return None
    a_wins = bout.outcome_a == "win" or bout.outcome_b == "no"
    return bout.b_key if a_wins else bout.a_key


def _loser_of(bout: FloorBout | None) -> str | None:
    return loser(bout) if bout is not None else None


def of(
    session: Session,
    tid: int,
    roster: Roster,
    disciplines: Iterable[FloorDiscipline],
    persons: Iterable[str],
) -> dict[str, Fencing]:
    wanted = set(persons)
    fences: dict[str, set[int]] = {p: set() for p in wanted}
    pools: dict[str, dict[int, str]] = {p: {} for p in wanted}
    out: dict[str, set[int]] = {p: set() for p in wanted}
    if not wanted:
        return {}
    for discipline in disciplines:
        # the entrant key a person fences under: their own, or their team's
        under: dict[str, str] = {}
        for e in people.entrants(session, tid, roster, discipline):
            for p in wanted:
                if e.key == p or p in e.members:
                    under[p] = e.key
        if not under:
            continue
        for p in under:
            fences[p].add(discipline.id)
        draw = session.scalar(
            select(FloorDraw).where(
                FloorDraw.tournament_id == tid, FloorDraw.discipline_id == discipline.id
            )
        )
        if draw is not None and draw.announced_at is not None:
            for activity, key in session.execute(
                select(FloorPool.activity_id, FloorPoolMember.entrant_key)
                .join(FloorPoolMember, FloorPoolMember.pool_id == FloorPool.id)
                .where(FloorPool.draw_id == draw.id)
            ).tuples():
                for p, entrant in under.items():
                    if activity is not None and key in (p, entrant):
                        pools[p][discipline.id] = activity
        bracket = session.scalar(
            select(FloorBracket).where(
                FloorBracket.tournament_id == tid, FloorBracket.discipline_id == discipline.id
            )
        )
        if bracket is None:
            continue
        seeded = set(
            session.scalars(
                select(FloorBracketSlot.entrant_key).where(
                    FloorBracketSlot.bracket_id == bracket.id,
                    FloorBracketSlot.round == 0,
                    FloorBracketSlot.entrant_key.is_not(None),
                )
            )
        )
        bouts = list(session.scalars(select(FloorBout).where(FloorBout.bracket_id == bracket.id)))
        last = max(bracket.size.bit_length() - 2, 0)
        third = next((b for b in bouts if b.round == last and b.position == 1), None)
        beaten: set[str] = set()
        for bout in bouts:
            beaten_key = loser(bout)
            if beaten_key is None:
                continue
            # a semifinal's loser still fences for third place
            if bracket.third_place and bout.round == last - 1 and _loser_of(third) != beaten_key:
                continue
            beaten.add(beaten_key)
        for p, entrant in under.items():
            if entrant not in seeded or entrant in beaten:
                out[p].add(discipline.id)
    return {
        p: Fencing(frozenset(fences[p]), dict(pools[p]), frozenset(out[p]))
        for p in wanted
        if fences[p]
    }

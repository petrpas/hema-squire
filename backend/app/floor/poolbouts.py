"""Pool bouts: recording, standings, the close gate and progress
(spec floor-pools; design add-floor-pools D3, D6)."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.floor import gates, people, progress, steps
from app.floor.engine import pool_stats
from app.floor.models import FloorBout, FloorPool, FloorPoolRanking, FloorStoppedEntrant
from app.floor.pools import Refused, bouts_of, draw_of, members_of, pools_of, stopped
from app.floor.roster import FloorDiscipline, Roster

OUTCOMES = ("win", "loss", "draw", "no")


@dataclass(frozen=True)
class Result:
    score_a: int
    score_b: int
    outcome_a: str
    outcome_b: str
    note: str | None = None


def record(
    session: Session,
    tid: int,
    bout_id: int,
    result: Result,
    version: int,
    by: str,
    now: datetime,
) -> FloorBout:
    """Record or correct a bout. `version` is the one the writer read; a stale
    one is refused, and the writer reads again."""
    bout = session.get(FloorBout, bout_id)
    if bout is None or bout.tournament_id != tid or bout.pool_id is None:
        raise Refused("bout_not_found")
    draw = draw_of(session, tid, bout.discipline_id)
    if draw is None or draw.announced_at is None:
        raise Refused("draw_not_announced")
    if draw.closed_at is not None:
        raise Refused("pools_closed")
    if bout.version != version:
        raise Refused("stale_version")
    if result.outcome_a not in OUTCOMES or result.outcome_b not in OUTCOMES:
        raise Refused("invalid_outcome")
    if result.outcome_a == result.outcome_b and result.outcome_a in ("win", "loss"):
        raise Refused("both_" + result.outcome_a)
    bout.score_a = result.score_a
    bout.score_b = result.score_b
    bout.outcome_a = result.outcome_a
    bout.outcome_b = result.outcome_b
    bout.note = result.note or None
    bout.recorded_at = now
    bout.recorded_by = by
    bout.version += 1
    session.flush()
    return bout


def _outcome(stored: str | None) -> pool_stats.Outcome:
    return stored if stored in ("win", "draw", "no") else "loss"


def as_results(bouts: Sequence[FloorBout]) -> list[pool_stats.BoutResult]:
    return [
        pool_stats.BoutResult(
            a=b.a_key,
            b=b.b_key,
            score_a=b.score_a or 0,
            score_b=b.score_b or 0,
            outcome_a=_outcome(b.outcome_a),
            outcome_b=_outcome(b.outcome_b),
            note=b.note,
        )
        for b in bouts
        if b.recorded_at is not None
    ]


def _waits(bout: FloorBout, gone: set[str]) -> bool:
    """Whether the bout waits for its result: not once one of its fencers is
    marked as not continuing (spec floor-pools, The pools have four states)."""
    return bout.recorded_at is None and bout.a_key not in gone and bout.b_key not in gone


def awaited(session: Session, tid: int, discipline: int) -> set[str]:
    """The fencers some bout is still waited for of. Nobody once the pools are
    complete (spec floor-pools, The ranking tab lists who has finished)."""
    gone = stopped(session, tid, discipline)
    return {
        key
        for bout in bouts_of(session, tid, discipline)
        if _waits(bout, gone)
        for key in (bout.a_key, bout.b_key)
    }


def state(session: Session, tid: int, discipline: int) -> str:
    """waiting | running | complete | closed (spec floor-pools)."""
    draw = draw_of(session, tid, discipline)
    if draw is None or draw.announced_at is None:
        return "waiting"
    if draw.closed_at is not None:
        return "closed"
    bouts = bouts_of(session, tid, discipline)
    gone = stopped(session, tid, discipline)
    if bouts and not any(_waits(b, gone) for b in bouts):
        return "complete"
    return "running"


def standings(session: Session, tid: int, discipline: int) -> dict[str, list[dict[str, object]]]:
    """Each pool's standings and warnings, and the overall ranking: the frozen
    one once the pools are closed."""
    draw = draw_of(session, tid, discipline)
    if draw is None:
        return {"pools": [], "ranking": [], "warnings": []}
    bouts = bouts_of(session, tid, discipline)
    gone = stopped(session, tid, discipline)
    pools = pools_of(session, draw)
    composition = [
        (
            p.number,
            [
                pool_stats.Ranked(m.entrant_key, m.seed, m.entrant_key in gone)
                for m in members_of(session, p)
            ],
        )
        for p in pools
    ]
    out_pools: list[dict[str, object]] = []
    for pool, (number, entrants) in zip(pools, composition, strict=True):
        mine = as_results([b for b in bouts if b.pool_id == pool.id])
        out_pools.append(
            {
                "number": number,
                "stats": [_stats_json(s) for s in pool_stats.compute(entrants, mine)],
            }
        )
    everyone = [entrant for _, entrants in composition for entrant in entrants]
    found: list[dict[str, object]] = (
        [{"key": row.entrant_key, **row.stats} for row in ranking(session, tid, discipline)]
        if draw.closed_at is not None
        else [_stats_json(s) for s in pool_stats.compute(everyone, as_results(bouts))]
    )
    warnings: list[dict[str, object]] = [
        {
            "pool": w.pool,
            "code": w.code,
            "subject": w.subject,
            "expected": w.expected,
            "found": w.found,
        }
        for w in pool_stats.check(composition, as_results(bouts))
        # a pool not yet fenced is not inconsistent; it is pending
        if not (w.code == "no_results")
    ]
    return {"pools": out_pools, "ranking": found, "warnings": warnings}


def _stats_json(stats: pool_stats.Stats) -> dict[str, object]:
    return {
        "key": stats.key,
        "v": stats.v,
        "m": stats.m,
        "vm": round(stats.vm, 4),
        "ts": stats.ts,
        "tr": stats.tr,
        "ind": stats.ind,
    }


# ------------------------------------------------------------ "Nepokračuje"
# (spec floor-pools, An entrant may be marked as not continuing)


def _markable(
    session: Session, tid: int, roster: Roster, discipline: FloorDiscipline, key: str
) -> None:
    """Refuse a mark outside running and complete pools, or on somebody who is
    in neither the discipline's pools nor its teams."""
    draw = draw_of(session, tid, discipline.id)
    if draw is None or draw.announced_at is None:
        raise Refused("draw_not_announced")
    if draw.closed_at is not None:
        raise Refused("pools_closed")
    known = {m.entrant_key for p in pools_of(session, draw) for m in members_of(session, p)}
    if discipline.kind == "team":
        known.update(e.key for e in people.entrants(session, tid, roster, discipline))
    if key not in known:
        raise Refused("entrant_not_found")


def stop(
    session: Session,
    tid: int,
    roster: Roster,
    discipline: FloorDiscipline,
    key: str,
    by: int | None,
    now: datetime,
) -> None:
    """Mark a person or a team as not continuing. Their results stay."""
    _markable(session, tid, roster, discipline, key)
    if key in stopped(session, tid, discipline.id):
        return
    session.add(
        FloorStoppedEntrant(
            tournament_id=tid,
            discipline_id=discipline.id,
            entrant_key=key,
            marked_at=now,
            marked_by=by,
        )
    )
    session.flush()


def resume(
    session: Session, tid: int, roster: Roster, discipline: FloorDiscipline, key: str
) -> None:
    """Take the mark back: the place returns, and the missing bouts wait again."""
    _markable(session, tid, roster, discipline, key)
    session.execute(
        delete(FloorStoppedEntrant).where(
            FloorStoppedEntrant.tournament_id == tid,
            FloorStoppedEntrant.discipline_id == discipline.id,
            FloorStoppedEntrant.entrant_key == key,
        )
    )
    session.flush()


# ------------------------------------------------------------ the gate


def close(session: Session, tid: int, discipline: int, by: int | None, now: datetime) -> None:
    if state(session, tid, discipline) != "complete":
        raise Refused("pools_incomplete")
    draw = draw_of(session, tid, discipline)
    if draw is None:
        raise Refused("no_draw")
    for place, row in enumerate(standings(session, tid, discipline)["ranking"], start=1):
        session.add(
            FloorPoolRanking(
                tournament_id=tid,
                discipline_id=discipline,
                entrant_key=str(row["key"]),
                place=place,
                stats={k: v for k, v in row.items() if k != "key"},
            )
        )
    draw.closed_at = now
    draw.closed_by = by
    session.flush()


def reopen(session: Session, tid: int, discipline: int) -> None:
    draw = draw_of(session, tid, discipline)
    if draw is None or draw.closed_at is None:
        raise Refused("pools_open")
    refusing = gates.refusals(session, "pools", tid, discipline)
    if refusing:
        raise Refused("results_recorded", refusing)
    gates.discard(session, "pools", tid, discipline)
    session.execute(
        delete(FloorPoolRanking).where(
            FloorPoolRanking.tournament_id == tid, FloorPoolRanking.discipline_id == discipline
        )
    )
    draw.closed_at = None
    draw.closed_by = None
    session.flush()


def ranking(session: Session, tid: int, discipline: int) -> list[FloorPoolRanking]:
    """The frozen ranking, best first; empty until the pools close."""
    return list(
        session.scalars(
            select(FloorPoolRanking)
            .where(
                FloorPoolRanking.tournament_id == tid, FloorPoolRanking.discipline_id == discipline
            )
            .order_by(FloorPoolRanking.place)
        )
    )


# ------------------------------------------------------------ registrations


def _started_pools(session: Session, tid: int, now: datetime) -> set[str]:
    """Activity ids of pools whose first bout is recorded."""
    found: set[str] = set()
    rows = session.execute(
        select(FloorPool.activity_id)
        .join(FloorBout, FloorBout.pool_id == FloorPool.id)
        .where(FloorBout.tournament_id == tid, FloorBout.recorded_at.is_not(None))
    ).scalars()
    for activity in rows:
        if activity is not None:
            found.add(activity)
    return found


progress.register(_started_pools)
steps.register("pools", state)

"""The draw and its gate (spec floor-draw; design add-floor-pools D2, D3).

A discipline's pools are drawn from its check-in snapshot over the published
plan's pools and waves, with the adopted solver. Before the draw is
announced the organizer may swap and redraw; announcing freezes it, writes
its bouts in sheet order and pins its pools for the planner.
"""

import random
import secrets
from collections import Counter
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.floor import gates, people, planning, setup
from app.floor.engine import draw as engine
from app.floor.engine import structure
from app.floor.engine.model import Activity
from app.floor.engine.pool_order import order
from app.floor.engine.variants import waves
from app.floor.models import (
    DrawnPool,
    FloorBout,
    FloorDraw,
    FloorFormat,
    FloorOfficial,
    FloorPin,
    FloorPlanActivity,
    FloorPool,
    FloorPoolMember,
    FloorPoolRanking,
    FloorSettings,
    FloorSheetReading,
    FloorStoppedEntrant,
)
from app.floor.roster import FloorDiscipline, Roster

GATE = "draw"


class Refused(Exception):
    def __init__(self, code: str, detail: object = None) -> None:
        self.code = code
        self.detail = detail
        super().__init__(code)


def gate_name(discipline: int) -> str:
    return f"{GATE}:{discipline}"


def draw_of(session: Session, tid: int, discipline: int) -> FloorDraw | None:
    return session.scalar(
        select(FloorDraw).where(
            FloorDraw.tournament_id == tid, FloorDraw.discipline_id == discipline
        )
    )


def pools_of(session: Session, draw: FloorDraw) -> list[FloorPool]:
    return list(
        session.scalars(
            select(FloorPool).where(FloorPool.draw_id == draw.id).order_by(FloorPool.number)
        )
    )


def members_of(session: Session, pool: FloorPool) -> list[FloorPoolMember]:
    return list(
        session.scalars(
            select(FloorPoolMember)
            .where(FloorPoolMember.pool_id == pool.id)
            .order_by(FloorPoolMember.ordinal)
        )
    )


def bouts_of(session: Session, tid: int, discipline: int) -> list[FloorBout]:
    return list(
        session.scalars(
            select(FloorBout)
            .where(
                FloorBout.tournament_id == tid,
                FloorBout.discipline_id == discipline,
                FloorBout.pool_id.is_not(None),
            )
            .order_by(FloorBout.pool_id, FloorBout.ordinal)
        )
    )


def stopped(session: Session, tid: int, discipline: int) -> set[str]:
    """The keys marked "Nepokračuje": persons', and in a team discipline
    teams' too (design split-pool-results D4)."""
    return set(
        session.scalars(
            select(FloorStoppedEntrant.entrant_key).where(
                FloorStoppedEntrant.tournament_id == tid,
                FloorStoppedEntrant.discipline_id == discipline,
            )
        )
    )


def _forget_stopped(session: Session, tid: int, discipline: int) -> None:
    session.execute(
        delete(FloorStoppedEntrant).where(
            FloorStoppedEntrant.tournament_id == tid,
            FloorStoppedEntrant.discipline_id == discipline,
        )
    )


# ------------------------------------------------------------ inputs


@dataclass(frozen=True)
class PlannedPool:
    activity_id: str
    # the pool's number in the plan, which Rozvrh shows
    ordinal: int
    wave: int
    # None for a pool of a plan made without a schedule
    piste: int | None
    start: datetime | None


def planned_pools(session: Session, tid: int, discipline: int) -> list[PlannedPool]:
    """The published plan's pools of the discipline, by wave, start and number."""
    current = planning.published(session, tid)
    if current is None:
        return []
    rows = session.scalars(
        select(FloorPlanActivity).where(
            FloorPlanActivity.plan_id == current.id,
            FloorPlanActivity.discipline_id == discipline,
            FloorPlanActivity.kind == "pool",
        )
    ).all()
    placed = [r for r in rows if r.piste_id is not None and r.starts_at and r.ends_at]
    if len(placed) < len(rows):
        # without a schedule there are no waves: every pool is wave 1
        unplaced = sorted(rows, key=lambda r: r.ordinal)
        return [PlannedPool(r.activity_id, r.ordinal, 1, r.piste_id, r.starts_at) for r in unplaced]
    activities = [
        Activity(
            id=r.activity_id,
            discipline=discipline,
            kind="pool",
            ordinal=r.ordinal,
            round=0,
            piste=r.piste_id or 0,
            day=0,
            start=int(r.starts_at.timestamp() // 60) if r.starts_at else 0,
            end=int(r.ends_at.timestamp() // 60) if r.ends_at else 0,
        )
        for r in placed
    ]
    wave_of = waves(activities, discipline)
    by_id = {r.activity_id: r for r in placed}
    found = [
        PlannedPool(a.id, a.ordinal, wave_of[a.id], a.piste, by_id[a.id].starts_at)
        for a in activities
    ]
    return sorted(found, key=lambda p: (p.wave, p.start.timestamp() if p.start else 0, p.ordinal))


def _parallel(session: Session, tid: int, discipline: int) -> tuple[set[int], set[int]]:
    """The plan's parallel waves of this discipline (1-based), and the other
    disciplines they run beside."""
    current = planning.published(session, tid)
    parallel: set[int] = set()
    beside: set[int] = set()
    for entry in current.exclusions if current is not None else []:
        if int(str(entry["a"])) != discipline:
            continue
        waves_listed = entry.get("parallel_waves")
        if isinstance(waves_listed, list):
            parallel.update(int(str(w)) for w in waves_listed)
            beside.add(int(str(entry["b"])))
    return parallel, beside


def _fence_waves(
    session: Session, tid: int, discipline: int, wave_numbers: list[int]
) -> dict[str, tuple[int, ...]]:
    """Person key → the 0-based wave the published plan gives an official who
    fences the discipline (spec floor-draw, Wave constraint)."""
    current = planning.published(session, tid)
    found = current.metrics.get("fence_waves") if current is not None else None
    if not isinstance(found, list):
        return {}
    wanted: dict[int, int] = {}
    for entry in found:
        if not isinstance(entry, dict) or entry.get("discipline_id") != discipline:
            continue
        official, wave = entry.get("official_id"), entry.get("wave")
        if isinstance(official, int) and isinstance(wave, int) and wave in wave_numbers:
            wanted[official] = wave_numbers.index(wave)
    # with no fencing referees, no link is read (spec floor-setup)
    if not wanted or not setup.read_scope(session, tid).fencing_referees:
        return {}
    return {
        row.person_key: (wanted[row.id],)
        for row in session.scalars(select(FloorOfficial).where(FloorOfficial.id.in_(wanted)))
        if row.person_key
    }


def participants(
    session: Session, tid: int, roster: Roster, discipline: FloorDiscipline
) -> list[people.Entrant]:
    """Who fences the pools: the snapshot's entrants, or for a team
    discipline the arrived members of its present teams (spec floor-draw)."""
    found = people.entrants(session, tid, roster, discipline)
    if discipline.kind != "team":
        return found
    known = people.persons(session, tid, roster)
    return [
        people.Entrant(
            key=member.key,
            kind="person",
            name=member.name,
            club=member.club,
            nationality=member.nationality,
            hr_id=member.hr_id,
            rating=member.rating,
            rank=member.rank,
            paid=True,
            team=team.key,
        )
        for team in found
        # a snapshot taken before the figures were kept names its members alone
        for member in team.lineup or people.fielded(team.members, known, {})
    ]


def seeded(entrants: list[people.Entrant], seed: int) -> list[people.Entrant]:
    """Rated first by rating, rank breaking ties; the unrated after, in an
    order the stored seed fixes (spec floor-draw, Seeds come from the snapshot)."""
    rated = sorted(
        (e for e in entrants if e.rating is not None),
        key=lambda e: people.seeding_key(e.rating, e.rank, e.key),
    )
    unrated = sorted((e for e in entrants if e.rating is None), key=lambda e: e.key)
    # deterministic on purpose: the stored seed must reproduce the draw, and
    # the seed itself comes from `secrets`
    random.Random(seed).shuffle(unrated)  # noqa: S311
    return rated + unrated


def _weights(session: Session, tid: int) -> engine.Weights:
    """The draw weights, from the plan's preferences (spec floor-draw)."""
    row = session.get(FloorSettings, tid)
    params = row.params if row is not None else {}
    club = params.get("club_weight", 10)
    nationality = params.get("nationality_weight", 3)
    return engine.Weights(
        club=float(club) if isinstance(club, int | float) else 10.0,
        nationality=float(nationality) if isinstance(nationality, int | float) else 3.0,
    )


# ------------------------------------------------------------ drawing


def _solve(
    session: Session, tid: int, roster: Roster, discipline: FloorDiscipline, seed: int
) -> tuple[list[list[engine.PoolFencer]], engine.Score, list[PlannedPool], engine.Weights]:
    planned = planned_pools(session, tid, discipline.id)
    if not planned:
        raise Refused("plan_not_published")
    entrants = seeded(participants(session, tid, roster, discipline), seed)
    if len(entrants) < 2:
        raise Refused("too_few")
    parallel, beside = _parallel(session, tid, discipline.id)
    in_beside: set[str] = set()
    for other in roster.disciplines:
        if other.id in beside:
            for e in participants(session, tid, roster, other):
                in_beside.add(e.key)
    wave_numbers = sorted({p.wave for p in planned})
    config = engine.PoolConfig(
        num_pools=len(planned),
        waves=tuple(wave_numbers.index(p.wave) for p in planned),
        parallel_waves=tuple(i for i, w in enumerate(wave_numbers) if w in parallel),
    )
    fence = _fence_waves(session, tid, discipline.id, wave_numbers)
    fencers = [
        engine.PoolFencer(
            key=e.key,
            seed=index,
            nationality=e.nationality,
            club=e.club,
            other_disciplines=("parallel",) if e.key in in_beside else (),
            waves=fence.get(e.key),
            team=e.team,
        )
        for index, e in enumerate(entrants, start=1)
    ]
    weights = _weights(session, tid)
    try:
        pools, score = engine.solve(fencers, config, weights)
    except engine.NoEvenDraw as refusal:
        raise Refused(
            "teams_not_spread",
            {
                "teams": _team_names(session, tid, roster, discipline, refusal.teams),
                "waves": [wave_numbers[wave] for wave in refusal.waves],
            },
        ) from None
    return pools, score, planned, weights


def _team_names(
    session: Session,
    tid: int,
    roster: Roster,
    discipline: FloorDiscipline,
    keys: tuple[str, ...],
) -> list[str]:
    names = {e.key: e.name for e in people.entrants(session, tid, roster, discipline)}
    return sorted(names.get(key, key) for key in keys)


def together(
    session: Session, tid: int, roster: Roster, discipline: FloorDiscipline, draw: FloorDraw
) -> structure.Together | None:
    """The drawn teams that cannot be kept apart, which the draw warns of."""
    sizes = Counter(e.team for e in participants(session, tid, roster, discipline) if e.team)
    return structure.together(len(pools_of(session, draw)), max(sizes.values(), default=0))


def _score_json(score: engine.Score) -> dict[str, float]:
    return {
        "snake": round(score.snake_deviation, 6),
        "club": round(score.club, 6),
        "nationality": round(score.nationality, 6),
        "wave": round(score.wave, 6),
        "total": round(score.total, 6),
    }


def make(
    session: Session, tid: int, roster: Roster, discipline: FloorDiscipline, seed: int | None = None
) -> FloorDraw:
    """Draw the discipline's pools, replacing an unannounced draw."""
    taken = session.scalar(
        select(FloorFormat.takes_pools_from).where(FloorFormat.discipline_id == discipline.id)
    )
    if taken is not None:
        # it fences no pools of its own (spec floor-draw)
        raise Refused("taken_over")
    if people.snapshot(session, tid, discipline.id) is None:
        raise Refused("checkin_open")
    existing = draw_of(session, tid, discipline.id)
    if existing is not None and existing.announced_at is not None:
        raise Refused("draw_announced")
    drawn_seed = seed if seed is not None else secrets.randbits(62)
    pools, score, planned, weights = _solve(session, tid, roster, discipline, drawn_seed)
    if existing is not None:
        _delete_pools(session, existing)
        session.delete(existing)
        session.flush()
    row = FloorDraw(
        tournament_id=tid,
        discipline_id=discipline.id,
        seed=drawn_seed,
        weights={"club": weights.club, "nationality": weights.nationality},
        score=_score_json(score),
        drawn_score=_score_json(score),
    )
    session.add(row)
    session.flush()
    for snake, (fencers, plan) in enumerate(zip(pools, planned, strict=True)):
        pool = FloorPool(
            draw_id=row.id,
            number=plan.ordinal,
            wave=plan.wave,
            snake=snake,
            activity_id=plan.activity_id,
            piste_id=plan.piste,
            planned_start=plan.start,
        )
        session.add(pool)
        session.flush()
        _fill(session, pool, [(f.key, f.seed) for f in fencers])
    row.drawn = _layout(session, row)
    session.flush()
    return row


def _fill(session: Session, pool: FloorPool, members: list[tuple[str, int]]) -> None:
    """Put the fencers, each with their seed, in the pool in seed order, in
    place of those who stand there."""
    session.execute(delete(FloorPoolMember).where(FloorPoolMember.pool_id == pool.id))
    for ordinal, (key, seed) in enumerate(sorted(members, key=lambda m: m[1]), start=1):
        session.add(FloorPoolMember(pool_id=pool.id, entrant_key=key, ordinal=ordinal, seed=seed))
    session.flush()


def _layout(session: Session, draw: FloorDraw) -> list[DrawnPool]:
    return [
        {
            "number": pool.number,
            "snake": pool.snake,
            "members": [{"key": m.entrant_key, "seed": m.seed} for m in members_of(session, pool)],
        }
        for pool in pools_of(session, draw)
    ]


def altered(session: Session, draw: FloorDraw) -> bool:
    """Whether the pools differ from those drawn; swaps undone by hand leave
    nothing to take back."""
    return _layout(session, draw) != draw.drawn


def _delete_pools(session: Session, draw: FloorDraw) -> None:
    pool_ids = [p.id for p in pools_of(session, draw)]
    if pool_ids:
        session.execute(delete(FloorSheetReading).where(FloorSheetReading.pool_id.in_(pool_ids)))
        session.execute(delete(FloorBout).where(FloorBout.pool_id.in_(pool_ids)))
        session.execute(delete(FloorPoolMember).where(FloorPoolMember.pool_id.in_(pool_ids)))
        session.execute(delete(FloorPool).where(FloorPool.id.in_(pool_ids)))


def _assignment(
    session: Session, draw: FloorDraw, discipline: FloorDiscipline, tid: int, roster: Roster
) -> tuple[list[list[engine.PoolFencer]], engine.PoolConfig, list[FloorPool]]:
    """The pools as the engine reads them, by their fencers' place in the snake."""
    pools = sorted(pools_of(session, draw), key=lambda p: p.snake)
    entrants = {e.key: e for e in participants(session, tid, roster, discipline)}
    parallel, beside = _parallel(session, tid, discipline.id)
    in_beside: set[str] = set()
    for other in roster.disciplines:
        if other.id in beside:
            in_beside.update(e.key for e in participants(session, tid, roster, other))
    wave_numbers = sorted({p.wave for p in pools})
    config = engine.PoolConfig(
        num_pools=len(pools),
        waves=tuple(wave_numbers.index(p.wave) for p in pools),
        parallel_waves=tuple(i for i, w in enumerate(wave_numbers) if w in parallel),
    )
    fence = _fence_waves(session, tid, discipline.id, wave_numbers)
    assignment = [
        [
            engine.PoolFencer(
                key=m.entrant_key,
                seed=m.seed,
                nationality=entrants[m.entrant_key].nationality
                if m.entrant_key in entrants
                else None,
                club=entrants[m.entrant_key].club if m.entrant_key in entrants else None,
                other_disciplines=("parallel",) if m.entrant_key in in_beside else (),
                waves=fence.get(m.entrant_key),
                team=entrants[m.entrant_key].team if m.entrant_key in entrants else None,
            )
            for m in members_of(session, pool)
        ]
        for pool in pools
    ]
    return assignment, config, pools


def swap(
    session: Session, tid: int, roster: Roster, discipline: FloorDiscipline, a: str, b: str
) -> FloorDraw:
    """Swap two fencers of an unannounced draw, a pool's first seed as any
    other; the score is recomputed."""
    draw = _adjustable(session, tid, discipline.id)
    assignment, config, pools = _assignment(session, draw, discipline, tid, roster)
    where: dict[str, tuple[int, int]] = {}
    for p, fencers in enumerate(assignment):
        for i, f in enumerate(fencers):
            where[f.key] = (p, i)
    if a not in where or b not in where:
        raise Refused("not_in_draw")
    (pa, ia), (pb, ib) = where[a], where[b]
    fa, fb = assignment[pa][ia], assignment[pb][ib]
    if config.barred(fa, pb) or config.barred(fb, pa):
        raise Refused("wave")
    uneven = engine.Spread(assignment).broken_by(fa, pa, fb, pb)
    if uneven:
        raise Refused("team_not_spread", _team_names(session, tid, roster, discipline, uneven))
    assignment[pa][ia], assignment[pb][ib] = fb, fa
    for p in {pa, pb}:
        _fill(session, pools[p], [(f.key, f.seed) for f in assignment[p]])
    _rescore(session, tid, roster, discipline, draw)
    return draw


def _adjustable(session: Session, tid: int, discipline: int) -> FloorDraw:
    draw = draw_of(session, tid, discipline)
    if draw is None:
        raise Refused("no_draw")
    if draw.announced_at is not None:
        raise Refused("draw_announced")
    return draw


def _rescore(
    session: Session, tid: int, roster: Roster, discipline: FloorDiscipline, draw: FloorDraw
) -> None:
    """Score the pools as they stand, with the weights they were drawn with."""
    assignment, config, _ = _assignment(session, draw, discipline, tid, roster)
    weights = engine.Weights(
        club=float(draw.weights.get("club", 10.0)),
        nationality=float(draw.weights.get("nationality", 3.0)),
    )
    draw.score = _score_json(engine.score(assignment, weights, config))
    session.flush()


def swap_pools(
    session: Session, tid: int, roster: Roster, discipline: FloorDiscipline, a: int, b: int
) -> FloorDraw:
    """Exchange all the fencers of two pools, given by number, and with them
    their places in the snake; the number, wave, piste and start stay (spec
    floor-draw, Two pools swap their fencers)."""
    draw = _adjustable(session, tid, discipline.id)
    assignment, config, pools = _assignment(session, draw, discipline, tid, roster)
    at = {pool.number: index for index, pool in enumerate(pools)}
    if a not in at or b not in at:
        raise Refused("pool_not_found")
    ia, ib = at[a], at[b]
    first, second = pools[ia], pools[ib]
    if first.piste_id is None or second.piste_id is None:
        # without a schedule a pool has no place to exchange
        raise Refused("no_schedule")
    # within one wave nobody's wave changes, so nobody can be kept out
    if first.wave != second.wave:
        barred = {f.key for f in assignment[ia] if config.barred(f, ib)}
        barred |= {f.key for f in assignment[ib] if config.barred(f, ia)}
        if barred:
            entrants = participants(session, tid, roster, discipline)
            raise Refused("pool_wave", sorted(e.name for e in entrants if e.key in barred))
    first.snake, second.snake = second.snake, first.snake
    _fill(session, first, [(f.key, f.seed) for f in assignment[ib]])
    _fill(session, second, [(f.key, f.seed) for f in assignment[ia]])
    _rescore(session, tid, roster, discipline, draw)
    return draw


def reset(session: Session, tid: int, discipline: int) -> FloorDraw:
    """Take every swap back: the pools and the score as they were drawn (spec
    floor-draw, Swaps can be taken back)."""
    draw = _adjustable(session, tid, discipline)
    at = {pool.number: pool for pool in pools_of(session, draw)}
    for drawn in draw.drawn:
        pool = at[drawn["number"]]
        pool.snake = drawn["snake"]
        _fill(session, pool, [(m["key"], m["seed"]) for m in drawn["members"]])
    draw.score = dict(draw.drawn_score)
    session.flush()
    return draw


def shown(
    session: Session, tid: int, roster: Roster, discipline: FloorDiscipline, draw: FloorDraw
) -> dict[int, list[dict[str, object]]]:
    """Each pool's members by its number, with what a fencer's tile states
    (design rework-floor-draw-screen D6)."""
    facts = {e.key: e for e in participants(session, tid, roster, discipline)}
    teams = {e.key: e.name for e in people.entrants(session, tid, roster, discipline)}
    out: dict[int, list[dict[str, object]]] = {}
    for pool in pools_of(session, draw):
        out[pool.number] = []
        for member in members_of(session, pool):
            entrant = facts.get(member.entrant_key)
            out[pool.number].append(
                {
                    "key": member.entrant_key,
                    "seed": member.seed,
                    "club": entrant.club if entrant else None,
                    "nationality": entrant.nationality if entrant else None,
                    "team": teams.get(entrant.team) if entrant and entrant.team else None,
                }
            )
    return out


def announce(
    session: Session, tid: int, discipline: FloorDiscipline, by: int | None, now: datetime
) -> None:
    """Freeze the draw, write its bouts in sheet order, pin its pools."""
    if people.snapshot(session, tid, discipline.id) is None:
        raise Refused("checkin_open")
    draw = draw_of(session, tid, discipline.id)
    if draw is None:
        raise Refused("no_draw")
    if draw.announced_at is not None:
        raise Refused("draw_announced")
    pools = pools_of(session, draw)
    for pool in pools:
        members = members_of(session, pool)
        for ordinal, (left, right) in enumerate(order(len(members)), start=1):
            session.add(
                FloorBout(
                    tournament_id=tid,
                    discipline_id=discipline.id,
                    pool_id=pool.id,
                    ordinal=ordinal,
                    a_key=members[left - 1].entrant_key,
                    b_key=members[right - 1].entrant_key,
                    version=0,
                )
            )
    draw.announced_at = now
    draw.announced_by = by
    session.add(
        FloorPin(
            tournament_id=tid,
            kind="pools",
            target=str(discipline.id),
            value={"pools": len(pools)},
            gate=gate_name(discipline.id),
            created_at=now,
            created_by=by,
        )
    )
    session.flush()


def recorded(session: Session, tid: int, discipline: int) -> list[str]:
    """The discipline's bouts that carry a result, named for a refusal."""
    out: list[str] = []
    pools = {}
    draw = draw_of(session, tid, discipline)
    if draw is not None:
        pools = {p.id: p.number for p in pools_of(session, draw)}
    for bout in bouts_of(session, tid, discipline):
        if bout.recorded_at is not None and bout.pool_id is not None:
            out.append(f"{pools.get(bout.pool_id, '?')}:{bout.ordinal}")
    return out


def reopen_preview(session: Session, tid: int, discipline: int) -> dict[str, list[str]]:
    """What reopening cancels, the marks only where there are any, and the
    recorded bouts that refuse it (spec floor-draw)."""
    invalidated = ["sheets", "pools_pin", "itineraries"]
    if stopped(session, tid, discipline):
        invalidated.append("stopped")
    return {"invalidated": invalidated, "refusals": recorded(session, tid, discipline)}


def reopen(session: Session, tid: int, discipline: int) -> None:
    """Unannounce: the bouts, what was read from photos of their sheets, the
    marks and the pin go, the pools stay to adjust."""
    draw = draw_of(session, tid, discipline)
    if draw is None or draw.announced_at is None:
        raise Refused("draw_not_announced")
    refusing = recorded(session, tid, discipline)
    if refusing:
        raise Refused("bouts_recorded", refusing)
    if draw.closed_at is not None:
        # closed without any result; reopened on `ranking` first
        raise Refused("pools_closed")
    pool_ids = [p.id for p in pools_of(session, draw)]
    session.execute(delete(FloorSheetReading).where(FloorSheetReading.pool_id.in_(pool_ids)))
    session.execute(delete(FloorBout).where(FloorBout.pool_id.in_(pool_ids)))
    _forget_stopped(session, tid, discipline)
    session.execute(
        delete(FloorPin).where(
            FloorPin.tournament_id == tid, FloorPin.gate == gate_name(discipline)
        )
    )
    draw.announced_at = None
    draw.announced_by = None
    session.flush()


def discard(session: Session, tid: int, discipline: int) -> None:
    """Reopening check-in throws the draw away, unannounced or not."""
    draw = draw_of(session, tid, discipline)
    if draw is None:
        return
    _delete_pools(session, draw)
    _forget_stopped(session, tid, discipline)
    session.execute(
        delete(FloorPoolRanking).where(
            FloorPoolRanking.tournament_id == tid, FloorPoolRanking.discipline_id == discipline
        )
    )
    session.execute(
        delete(FloorPin).where(
            FloorPin.tournament_id == tid, FloorPin.gate == gate_name(discipline)
        )
    )
    session.delete(draw)
    session.flush()


gates.register(
    "checkin",
    gates.Hook(
        describe=lambda session, tid, d: ["draw"] if draw_of(session, tid, d) is not None else [],
        discard=discard,
        refuse=recorded,
    ),
)

"""The elimination (spec floor-bracket; design add-floor-bracket D2–D4).

Proposed from the closed pool ranking, frozen by "Potvrdit postup". A
recorded bout places its winner in the next round in the same transaction;
a correction that would change a winner is refused once the bout it fed is
recorded. The bracket closes when its final, and third-place bout, are in.
"""

import hashlib
from collections import Counter
from collections.abc import Callable, Iterable, Mapping, Sequence, Set
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.floor import fencing, gates, people, planning, poolbouts, progress, sheets, steps
from app.floor.engine import bracket as engine
from app.floor.engine.structure import advancing
from app.floor.models import (
    FloorBout,
    FloorBracket,
    FloorBracketSlot,
    FloorFormat,
    FloorPlanActivity,
)
from app.floor.pools import Refused, draw_of, stopped
from app.floor.roster import FloorDiscipline, Roster

GATE = "bracket"
THIRD = 1


@dataclass(frozen=True)
class Result:
    """An elimination bout's result: the outcomes say who won, and the scores
    are stated for both sides or for neither."""

    score_a: int | None
    score_b: int | None
    outcome_a: str
    outcome_b: str
    note: str | None = None


def bracket_of(session: Session, tid: int, discipline: int) -> FloorBracket | None:
    return session.scalar(
        select(FloorBracket).where(
            FloorBracket.tournament_id == tid, FloorBracket.discipline_id == discipline
        )
    )


def slots_of(session: Session, bracket: FloorBracket) -> dict[tuple[int, int], FloorBracketSlot]:
    return {
        (s.round, s.position): s
        for s in session.scalars(
            select(FloorBracketSlot).where(FloorBracketSlot.bracket_id == bracket.id)
        )
    }


def bouts_of(session: Session, bracket: FloorBracket) -> list[FloorBout]:
    return list(
        session.scalars(
            select(FloorBout)
            .where(FloorBout.bracket_id == bracket.id)
            .order_by(FloorBout.round, FloorBout.position)
        )
    )


# ------------------------------------------------------------ who, in what order


def source_of(session: Session, discipline: int) -> int | None:
    """The discipline whose pool results this one takes over, if any (spec
    floor-setup, A discipline may take over another discipline's pool
    results)."""
    return session.scalar(
        select(FloorFormat.takes_pools_from).where(FloorFormat.discipline_id == discipline)
    )


def _lot(tid: int, discipline: int, key: str) -> str:
    """A fixed lot: the same order every time it is asked, so what the
    confirmation shows is what it stores."""
    return hashlib.sha256(f"{tid}:{discipline}:{key}".encode()).hexdigest()


def team_order(
    discipline: FloorDiscipline,
    teams: Sequence[people.Entrant],
    place: Mapping[str, int],
    gone: Set[str],
) -> list[engine.TeamFigure]:
    """The teams in the order that seeds them, from their members' places: the
    frozen ones here, the present ones on `ranking` (design split-pool-results
    D6). A team with fewer than k placed members has no figure and is left
    out."""
    figures = (
        engine.team_figure(
            team.key, [place[m] for m in team.members if m in place], discipline.team_min or 1
        )
        for team in teams
    )
    return engine.seed_teams([f for f in figures if f is not None], gone)


def seeded(
    session: Session,
    tid: int,
    roster: Roster,
    discipline: FloorDiscipline,
    place: Mapping[str, int] | None = None,
) -> tuple[list[str], list[str]]:
    """Entrant keys in seed order from the pool ranking, and those among them
    seeded without a place. The ranking is the frozen one, unless the pools'
    `place`s are given: the print asks before the pools close.

    Persons are ranked by place, teams by the average place of their best k
    members. Those who stopped are among them, last: the final standing lists
    them too. A discipline that takes over reads its source's ranking, and
    whoever it does not place goes below every placed entrant (spec
    floor-bracket, A discipline that takes over seeds from its source)."""
    source = source_of(session, discipline.id)
    if place is None:
        ranking = poolbouts.ranking(session, tid, source or discipline.id)
        place = {row.entrant_key: row.place for row in ranking}
    if source is None and discipline.kind != "team":
        return sorted(place, key=place.__getitem__), []
    found = people.entrants(session, tid, roster, discipline)
    if discipline.kind != "team":
        placed = sorted((e for e in found if e.key in place), key=lambda e: place[e.key])
        unplaced = sorted(
            (e for e in found if e.key not in place),
            key=lambda e: (
                e.rating is None,
                -(e.rating or 0.0),
                _lot(tid, discipline.id, e.key),
            ),
        )
        return [e.key for e in placed] + [e.key for e in unplaced], [e.key for e in unplaced]
    gone = stopped(session, tid, source or discipline.id)
    ordered = [f.key for f in team_order(discipline, found, place, gone)]
    short: list[tuple[float, str, str]] = []
    for team in found:
        if source is not None and team.key not in ordered:
            places = [place[m] for m in team.members if m in place]
            average = sum(places) / len(places) if places else float("inf")
            short.append((average, _lot(tid, discipline.id, team.key), team.key))
    below = [key for _, _, key in sorted(short)]
    return ordered + below, below


def seeded_entrants(
    session: Session, tid: int, roster: Roster, discipline: FloorDiscipline
) -> list[str]:
    return seeded(session, tid, roster, discipline)[0]


def advance_count(session: Session, discipline: FloorDiscipline, continuing: int) -> int:
    """How many of those who continue advance by the format, persons or teams;
    never more than the largest bracket holds."""
    fmt = session.scalar(select(FloorFormat).where(FloorFormat.discipline_id == discipline.id))
    return advancing(continuing, fmt.advance if fmt is not None else None)


def _seeded_bracket(
    session: Session, tid: int, roster: Roster, discipline: FloorDiscipline
) -> tuple[list[str], FloorBracket]:
    """Who advances, in seed order, and their bracket, not stored: what the
    proposal shows and the confirmation freezes."""
    source = source_of(session, discipline.id)
    draw = draw_of(session, tid, source or discipline.id)
    if draw is None or draw.closed_at is None:
        raise Refused("source_pools_open" if source is not None else "pools_open")
    # who stopped does not advance; for a discipline that takes over, in its source
    gone = stopped(session, tid, source or discipline.id)
    keys = [k for k in seeded_entrants(session, tid, roster, discipline) if k not in gone]
    fmt = session.scalar(select(FloorFormat).where(FloorFormat.discipline_id == discipline.id))
    count = advance_count(session, discipline, len(keys))
    if count < 2:
        raise Refused("too_few")
    size = 2
    while size < count:
        size *= 2
    return keys[:count], FloorBracket(
        tournament_id=tid,
        discipline_id=discipline.id,
        size=size,
        advancing=count,
        third_place=fmt is not None and fmt.third_place and engine.has_third(count),
    )


def propose(
    session: Session, tid: int, roster: Roster, discipline: FloorDiscipline
) -> dict[str, object]:
    """The seeded bracket before it is confirmed: its size, who advances and
    its bouts."""
    keys, bracket = _seeded_bracket(session, tid, roster, discipline)
    _, unplaced = seeded(session, tid, roster, discipline)
    return {
        "size": bracket.size,
        "advancing": bracket.advancing,
        "third_place": bracket.third_place,
        # seeded without a place in the source's ranking, named before confirming
        "unplaced": [key for key in unplaced if key in keys],
        "matches": _matches(session, bracket, dict(enumerate(keys, start=1)), []),
    }


def confirmed_matches(session: Session, bracket: FloorBracket) -> list[dict[str, object]]:
    """The confirmed bracket's bouts, with the results so far."""
    return _matches(session, bracket, _seeds(session, bracket), bouts_of(session, bracket))


def _seeds(session: Session, bracket: FloorBracket) -> dict[int, str]:
    """The confirmed bracket's entrants by seed."""
    return {
        slot.seed: slot.entrant_key
        for (round_, _), slot in slots_of(session, bracket).items()
        if round_ == 0 and slot.seed is not None and slot.entrant_key is not None
    }


def _entrant(
    of: engine.Side,
    seeds: Mapping[int, str],
    held: Mapping[tuple[int | None, int | None], FloorBout],
) -> str | None:
    """Who stands on the side; None while the bout it waits for is open."""
    if not isinstance(of, engine.Feed):
        return seeds.get(of)
    bout = held.get((of.round, of.position))
    return _loser(bout) if of.loser else _winner(bout)


def printed(session: Session, bracket: FloorBracket, name: Callable[[str], str]) -> sheets.Bracket:
    """The confirmed bracket as its sheet states it, with the results so far
    (design print-bracket-by-sixteen D4)."""
    seeds = _seeds(session, bracket)
    held = {(b.round, b.position): b for b in bouts_of(session, bracket)}

    def named(key: str | None) -> str | None:
        return name(key) if key is not None else None

    bouts: dict[tuple[int, int], sheets.BracketBout] = {}
    for match in engine.matches(bracket.size, bracket.advancing, third_place=bracket.third_place):
        at = (match.round, match.position)
        bout = held.get(at)
        bouts[at] = sheets.BracketBout(
            a=named(_entrant(match.a, seeds, held)),
            b=named(_entrant(match.b, seeds, held)),
            score_a=bout.score_a if bout is not None else None,
            score_b=bout.score_b if bout is not None else None,
            winner=named(_winner(bout)),
        )
    return sheets.Bracket(
        size=bracket.size,
        advancing=bracket.advancing,
        third_place=bracket.third_place,
        seeds={seed: name(key) for seed, key in seeds.items()},
        bouts=bouts,
    )


def _matches(
    session: Session,
    bracket: FloorBracket,
    seeds: Mapping[int, str],
    bouts: Sequence[FloorBout],
) -> list[dict[str, object]]:
    """Every bout of the bracket, its two sides, its planned place and its
    result; the same for a proposal and for the bracket confirmed from it
    (design rework-floor-bracket-screen D1)."""
    shape = engine.matches(bracket.size, bracket.advancing, third_place=bracket.third_place)
    numbers = {(m.round, m.position): m.number for m in shape}
    held = {(b.round, b.position): b for b in bouts}
    seed_of = {key: seed for seed, key in seeds.items()}
    places = planned_places(session, bracket)

    def side(of: engine.Side) -> dict[str, object]:
        if not isinstance(of, engine.Feed):
            return {"key": seeds.get(of), "seed": of, "waits": None}
        key = _entrant(of, seeds, held)
        if key is not None:
            return {"key": key, "seed": seed_of.get(key), "waits": None}
        waits = {
            "round": of.round,
            "number": numbers[(of.round, of.position)],
            "loser": of.loser,
        }
        return {"key": None, "seed": None, "waits": waits}

    out: list[dict[str, object]] = []
    for match in shape:
        bout = held.get((match.round, match.position))
        place = places.get((match.round, match.position))
        out.append(
            {
                "round": match.round,
                "position": match.position,
                "number": match.number,
                "third": match.third,
                "a": side(match.a),
                "b": side(match.b),
                "piste_id": place.piste_id if place is not None else None,
                "starts_at": place.starts_at if place is not None else None,
                # there is one once both sides are known
                "bout": None
                if bout is None
                else {
                    "id": bout.id,
                    "version": bout.version,
                    "score_a": bout.score_a,
                    "score_b": bout.score_b,
                    # null until the bout is recorded
                    "outcome_a": bout.outcome_a,
                    "outcome_b": bout.outcome_b,
                    "note": bout.note,
                },
            }
        )
    return out


# ------------------------------------------------------------ the gate


def planned_places(
    session: Session, bracket: FloorBracket
) -> dict[tuple[int, int], FloorPlanActivity]:
    """The published plan's activity for each place in the bracket, by (round,
    position); a place the plan holds nothing for is left out. Read, never
    stored, so the bouts follow whichever plan is published (design
    fix-bracket-pistes-and-standing D4)."""
    current = planning.published(session, bracket.tournament_id)
    if current is None:
        return {}
    rows = {
        (row.round, row.ordinal): row
        for row in session.scalars(
            select(FloorPlanActivity).where(
                FloorPlanActivity.plan_id == current.id,
                FloorPlanActivity.discipline_id == bracket.discipline_id,
                FloorPlanActivity.kind == "bout",
            )
        )
    }
    held = Counter(round_ for round_, _ in rows)
    planned = [held[round_] for round_ in range(1, max(held, default=0) + 1)]
    last = engine.rounds(bracket.size) - 1
    places = [(r, p) for r in range(last + 1) for p in range(bracket.size // 2 ** (r + 1))]
    if bracket.third_place:
        places.append((last, THIRD))
    out: dict[tuple[int, int], FloorPlanActivity] = {}
    for round_, position in places:
        place = engine.planned_place(bracket.size, bracket.advancing, planned, round_, position)
        if place is not None and place in rows:
            out[(round_, position)] = rows[place]
    return out


def confirm(
    session: Session,
    tid: int,
    roster: Roster,
    discipline: FloorDiscipline,
    by: int | None,
    now: datetime,
) -> FloorBracket:
    """ "Potvrdit postup": freeze the seeded bracket, pass the byes through,
    and write the first bouts."""
    if bracket_of(session, tid, discipline.id) is not None:
        raise Refused("bracket_confirmed")
    keys, row = _seeded_bracket(session, tid, roster, discipline)
    row.confirmed_at = now
    row.confirmed_by = by
    session.add(row)
    session.flush()
    for slot in engine.first_round(row.size, row.advancing):
        session.add(
            FloorBracketSlot(
                bracket_id=row.id,
                round=0,
                position=slot.position,
                entrant_key=keys[slot.seed - 1] if slot.seed is not None else None,
                seed=slot.seed,
                bye=slot.seed is None,
            )
        )
    session.flush()
    slots = slots_of(session, row)
    # a bye's opponent goes straight through
    for match in range(row.size // 2):
        a, b = slots[(0, 2 * match)], slots[(0, 2 * match + 1)]
        if a.bye or b.bye:
            through = b if a.bye else a
            _put(session, row, 1, match, through.entrant_key, through.seed)
    _write_bouts(session, row, discipline)
    return row


def _put(
    session: Session,
    bracket: FloorBracket,
    round_: int,
    position: int,
    key: str | None,
    seed: int | None,
) -> None:
    slot = slots_of(session, bracket).get((round_, position))
    if slot is None:
        session.add(
            FloorBracketSlot(
                bracket_id=bracket.id, round=round_, position=position, entrant_key=key, seed=seed
            )
        )
    else:
        slot.entrant_key = key
        slot.seed = seed
    session.flush()


def _write_bouts(session: Session, bracket: FloorBracket, discipline: FloorDiscipline) -> None:
    """A bout for every match whose two slots are filled and that has none;
    an unrecorded bout follows a slot that changed."""
    slots = slots_of(session, bracket)
    existing = {(b.round, b.position): b for b in bouts_of(session, bracket)}
    version = _next_version(existing.values())
    last = engine.rounds(bracket.size) - 1
    for round_ in range(last + 1):
        for match in range(bracket.size // 2 ** (round_ + 1)):
            a = slots.get((round_, 2 * match))
            b = slots.get((round_, 2 * match + 1))
            if a is None or b is None or a.bye or b.bye or not a.entrant_key or not b.entrant_key:
                continue
            _bout(
                session,
                bracket,
                discipline,
                existing,
                version,
                round_,
                match,
                a.entrant_key,
                b.entrant_key,
            )
    if bracket.third_place and last >= 1:
        first, second = (_loser(existing.get((last - 1, m))) for m in (0, 1))
        if first and second:
            _bout(session, bracket, discipline, existing, version, last, THIRD, first, second)
    session.flush()


def _bout(
    session: Session,
    bracket: FloorBracket,
    discipline: FloorDiscipline,
    existing: dict[tuple[int | None, int | None], FloorBout],
    version: int,
    round_: int,
    position: int,
    a: str,
    b: str,
) -> None:
    bout = existing.get((round_, position))
    if bout is None:
        bout = FloorBout(
            tournament_id=bracket.tournament_id,
            discipline_id=discipline.id,
            bracket_id=bracket.id,
            round=round_,
            position=position,
            ordinal=position + 1,
            a_key=a,
            b_key=b,
            version=version,
        )
        session.add(bout)
        existing[(round_, position)] = bout
    elif bout.recorded_at is None and (bout.a_key, bout.b_key) != (a, b):
        # what was typed for the fencer who is replaced is refused (design
        # rework-floor-bracket-screen D9)
        bout.a_key, bout.b_key = a, b
        bout.version = version


def _next_version(bouts: Iterable[FloorBout]) -> int:
    """Above every version the bracket has had. A bout deleted with the result
    that fed it may come back under the same id with other fencers, and what
    was typed for the former ones must not fit it."""
    return max((b.version for b in bouts), default=-1) + 1


def _winner(bout: FloorBout | None) -> str | None:
    if bout is None or bout.recorded_at is None:
        return None
    a_wins = bout.outcome_a == "win" or bout.outcome_b == "no"
    return bout.a_key if a_wins else bout.b_key


def _loser(bout: FloorBout | None) -> str | None:
    return fencing.loser(bout) if bout is not None else None


# ------------------------------------------------------------ recording


def _bout_of(
    session: Session, tid: int, discipline: FloorDiscipline, bout_id: int, version: int
) -> tuple[FloorBracket, FloorBout]:
    """The discipline's elimination bout, as the writer read it."""
    bout = session.get(FloorBout, bout_id)
    if bout is None or bout.tournament_id != tid or bout.discipline_id != discipline.id:
        raise Refused("bout_not_found")
    bracket = session.get(FloorBracket, bout.bracket_id) if bout.bracket_id is not None else None
    if bracket is None:
        raise Refused("bout_not_found")
    if bout.version != version:
        raise Refused("stale_version")
    return bracket, bout


def record(
    session: Session,
    tid: int,
    bout_id: int,
    result: Result,
    version: int,
    by: str,
    now: datetime,
    discipline: FloorDiscipline,
) -> set[str]:
    """Record or correct a bout, its winner advancing. Answers whom it put out
    of the elimination or let back into it."""
    bracket, bout = _bout_of(session, tid, discipline, bout_id, version)
    if "draw" in (result.outcome_a, result.outcome_b):
        raise Refused("draw_refused")
    no_a, no_b = result.outcome_a == "no", result.outcome_b == "no"
    if no_a and no_b:
        raise Refused("draw_refused")
    if (no_a or no_b) and not result.note:
        raise Refused("walkover_note")
    wins_a = result.outcome_a == "win" or no_b
    wins_b = result.outcome_b == "win" or no_a
    if wins_a == wins_b:
        raise Refused("winner_required")
    new_winner = bout.a_key if wins_a else bout.b_key
    old_winner, old_loser = _winner(bout), _loser(bout)
    if old_winner is not None and old_winner != new_winner:
        fed = _fed(session, bracket, bout)
        if fed:
            raise Refused("next_recorded", fed)
    fenced = not (no_a or no_b)
    bout.score_a = result.score_a if fenced else None
    bout.score_b = result.score_b if fenced else None
    bout.outcome_a, bout.outcome_b = result.outcome_a, result.outcome_b
    bout.note = result.note or None
    bout.recorded_at, bout.recorded_by = now, by
    bout.version += 1
    session.flush()
    last = engine.rounds(bracket.size) - 1
    if bout.round is not None and bout.position is not None and bout.round < last:
        seed = slots_of(session, bracket).get(
            (bout.round, 2 * bout.position if new_winner == bout.a_key else 2 * bout.position + 1)
        )
        _put(
            session,
            bracket,
            bout.round + 1,
            bout.position,
            new_winner,
            seed.seed if seed else None,
        )
    _write_bouts(session, bracket, discipline)
    _close_if_done(session, bracket, now)
    return {key for key in (old_loser, _loser(bout)) if key is not None}


def delete_result(
    session: Session,
    tid: int,
    bout_id: int,
    version: int,
    now: datetime,
    discipline: FloorDiscipline,
) -> set[str]:
    """Take a bout's result back: its winner leaves the next round, and the
    unrecorded bouts it fed wait for it again (design
    rework-floor-bracket-screen D8). Answers whom it let back in."""
    bracket, bout = _bout_of(session, tid, discipline, bout_id, version)
    loser = _loser(bout)
    if loser is None:
        raise Refused("not_recorded")
    fed = _fed(session, bracket, bout)
    if fed:
        raise Refused("next_recorded", fed)
    bout.score_a = bout.score_b = None
    bout.outcome_a = bout.outcome_b = None
    bout.note = None
    bout.recorded_at = bout.recorded_by = None
    # above the bouts deleted below, whose versions the next ones must pass
    bout.version = _next_version(bouts_of(session, bracket))
    last = engine.rounds(bracket.size) - 1
    if bout.round is not None and bout.position is not None and bout.round < last:
        _put(session, bracket, bout.round + 1, bout.position, None, None)
        for other in _fed_bouts(session, bracket, bout):
            session.delete(other)
    session.flush()
    _close_if_done(session, bracket, now)
    return {loser}


def _fed_bouts(session: Session, bracket: FloorBracket, bout: FloorBout) -> list[FloorBout]:
    """The bouts this one's result feeds, recorded or not: the next round's,
    and the third place for a semifinal."""
    if bout.round is None or bout.position is None:
        return []
    last = engine.rounds(bracket.size) - 1
    into = {(bout.round + 1, engine.feeds(bout.position))}
    if bout.round == last - 1:
        into.add((last, THIRD))
    return [b for b in bouts_of(session, bracket) if (b.round, b.position) in into]


def _fed(session: Session, bracket: FloorBracket, bout: FloorBout) -> list[str]:
    """Those among them with a result, by the codes the refusal names."""
    last = engine.rounds(bracket.size) - 1
    return [
        "third"
        if (other.round, other.position) == (last, THIRD)
        else f"r{(other.round or 0) + 1}:{(other.position or 0) + 1}"
        for other in _fed_bouts(session, bracket, bout)
        if other.recorded_at is not None
    ]


def _close_if_done(session: Session, bracket: FloorBracket, now: datetime) -> None:
    last = engine.rounds(bracket.size) - 1
    bouts = {(b.round, b.position): b for b in bouts_of(session, bracket)}
    final = bouts.get((last, 0))
    third = bouts.get((last, THIRD))
    done = (
        final is not None
        and final.recorded_at is not None
        and (not bracket.third_place or (third is not None and third.recorded_at is not None))
    )
    bracket.closed_at = now if done else None
    session.flush()


def state(session: Session, tid: int, discipline: int) -> str:
    """waiting | seeded | running | closed (spec floor-bracket)."""
    bracket = bracket_of(session, tid, discipline)
    if bracket is None:
        return "waiting"
    if bracket.closed_at is not None:
        return "closed"
    if any(b.recorded_at is not None for b in bouts_of(session, bracket)):
        return "running"
    return "seeded"


def recorded(session: Session, tid: int, discipline: int) -> list[str]:
    bracket = bracket_of(session, tid, discipline)
    if bracket is None:
        return []
    return [
        f"r{(b.round or 0) + 1}:{(b.position or 0) + 1}"
        for b in bouts_of(session, bracket)
        if b.recorded_at is not None
    ]


def discard(session: Session, tid: int, discipline: int) -> None:
    bracket = bracket_of(session, tid, discipline)
    if bracket is None:
        return
    session.execute(delete(FloorBout).where(FloorBout.bracket_id == bracket.id))
    session.execute(delete(FloorBracketSlot).where(FloorBracketSlot.bracket_id == bracket.id))
    session.delete(bracket)
    session.flush()


def reopen(session: Session, tid: int, discipline: int) -> None:
    """Unconfirm the advancement; refused once any bout has a result."""
    if bracket_of(session, tid, discipline) is None:
        raise Refused("bracket_not_confirmed")
    refusing = recorded(session, tid, discipline)
    if refusing:
        raise Refused("results_recorded", refusing)
    discard(session, tid, discipline)


def _started(session: Session, tid: int, now: datetime) -> set[str]:
    """The published plan's ids of the bouts that have a result."""
    found: set[str] = set()
    for bracket in session.scalars(select(FloorBracket).where(FloorBracket.tournament_id == tid)):
        places = planned_places(session, bracket)
        for bout in bouts_of(session, bracket):
            place = places.get((bout.round or 0, bout.position or 0))
            if bout.recorded_at is not None and place is not None:
                found.add(place.activity_id)
    return found


gates.register(
    "pools",
    gates.Hook(
        describe=lambda session, tid, d: ["bracket"] if bracket_of(session, tid, d) else [],
        discard=discard,
        refuse=recorded,
    ),
)


def _targets(session: Session, tid: int, source: int) -> list[int]:
    """Disciplines that take over this one's pool results."""
    return list(
        session.scalars(
            select(FloorFormat.discipline_id).where(
                FloorFormat.tournament_id == tid, FloorFormat.takes_pools_from == source
            )
        )
    )


def _discard_targets(session: Session, tid: int, source: int) -> None:
    for target in _targets(session, tid, source):
        discard(session, tid, target)


# reopening a source's pools reaches the brackets seeded from them
gates.register(
    "pools",
    gates.Hook(
        describe=lambda session, tid, d: [
            "bracket" for t in _targets(session, tid, d) if bracket_of(session, tid, t)
        ],
        discard=_discard_targets,
        refuse=lambda session, tid, d: [
            code for t in _targets(session, tid, d) for code in recorded(session, tid, t)
        ],
    ),
)
progress.register(_started)
steps.register("bracket", state)

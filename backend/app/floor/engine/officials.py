"""Referees on blocks (spec floor-officials; design add-floor-officials D1,
design rework-floor-setup D8, design add-referee-planning D3).

A block is one piste's run of one discipline's consecutive activities of one
stage. Each block wants its stage's referees per bout; its first place is the
main place, which only a main referee may hold. Places are filled pins first,
then the planned seats that still keep the hard rules, then the
lowest-penalty feasible official in block start order, then pairwise swaps
while they lower the total. Hard constraints are never broken; a place that
cannot be filled stays empty and is stated.

The penalties rank: a regular before a reserve; on a side place a side
referee before a main one; the planned seat; then club conflicts, load and
piste changes. The planner ranks by the same tiers (`order`).
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field

from app.floor.engine.model import Activity, Stage

CLUB = 100
PISTE_CHANGE = 10
# a main referee on a side place, used there only where no side referee can be
MAIN_ON_SIDE = 100_000
# a place not held by the official the published plan put there
PLANNED_LOST = 10_000
# a reserve official, used only where no regular one can be
RESERVE = 1_000_000
# an official on a finals block who is not that discipline's finals referee
NOT_FINALS = 300_000
# how much a finals referee's minutes weigh in the least-loaded choice: they
# are spared during the day (design add-finals-pistes-referees D4)
FINALS_SPARE = 2
MAX_SWAPS = 200
# every place is a referee's; the role is kept for the stored seat's shape
Role = str
REFEREE = "referee"


@dataclass(frozen=True)
class Block:
    key: str
    discipline: int
    piste: int
    day: int
    start: int
    end: int
    # referees the block wants
    needs: int
    activities: tuple[str, ...]
    stage: Stage = "pool"
    # clubs of the fencers in the block's pools, once the draw is announced
    clubs: frozenset[str] = frozenset()
    # a block of the final and the third-place bout
    final: bool = False


@dataclass(frozen=True)
class Official:
    id: int
    # every discipline served, regular or reserve
    disciplines: frozenset[int]
    days: frozenset[int]
    # the disciplines among them served only as reserve
    reserve: frozenset[int] = frozenset()
    # the disciplines where they may hold the main place
    main: frozenset[int] = frozenset()
    club: str | None = None
    # (day, start, end) the official fences
    blocked: tuple[tuple[int, int, int], ...] = ()
    # disciplines they are the finals referee of
    finals: frozenset[int] = frozenset()


@dataclass(frozen=True)
class Pin:
    block: str
    role: Role
    slot: int
    official: int


@dataclass(frozen=True)
class Seat:
    block: str
    role: Role
    slot: int
    official: int | None
    pinned: bool = False


@dataclass(frozen=True)
class Result:
    seats: tuple[Seat, ...]
    # (official, block) where the official shares a club with a fencer of the block
    conflicts: tuple[tuple[int, str], ...] = field(default_factory=tuple)
    # (block, slot, official, rule) of each planned seat the hard rules took away
    lost: tuple[tuple[str, int, int, str], ...] = field(default_factory=tuple)

    @property
    def unfilled(self) -> tuple[Seat, ...]:
        return tuple(s for s in self.seats if s.official is None)


def blocks(
    activities: Sequence[Activity],
    pause: dict[int, int],
    needs: dict[tuple[int, Stage], int],
    planned: Mapping[str, tuple[int | None, ...]] | None = None,
    *,
    rotate: bool = False,
) -> list[Block]:
    """One piste's consecutive activities of one discipline and one stage, a
    gap of at most the discipline's pause between pools between them. Where
    the plan seated officials, a run also splits where they change: at a
    planned handover (spec floor-officials, Officials are assigned to blocks).
    With `rotate`, every pool is a block of its own (design
    add-referee-rotation D5)."""
    out: list[Block] = []
    ordered = sorted(activities, key=lambda a: (a.day, a.piste, a.start, a.id))
    current: list[Activity] = []

    def stage(activity: Activity) -> Stage:
        return "pool" if activity.kind == "pool" else "elim"

    def flush() -> None:
        if not current:
            return
        first = current[0]
        out.append(
            Block(
                key=f"{first.piste}:{first.id}",
                discipline=first.discipline,
                piste=first.piste,
                day=first.day,
                start=first.start,
                end=max(a.end for a in current),
                needs=needs.get((first.discipline, stage(first)), 0),
                activities=tuple(a.id for a in current),
                stage=stage(first),
                final=first.final,
            )
        )
        current.clear()

    for activity in ordered:
        if current:
            last = current[-1]
            same = (
                last.day == activity.day
                and last.piste == activity.piste
                and last.discipline == activity.discipline
                and stage(last) == stage(activity)
                and last.final == activity.final
                and activity.start - max(a.end for a in current)
                <= pause.get(activity.discipline, 0)
                and (planned is None or planned.get(last.id, ()) == planned.get(activity.id, ()))
                and not (rotate and stage(activity) == "pool")
            )
            if not same:
                flush()
        current.append(activity)
    flush()
    return sorted(out, key=lambda b: (b.day, b.start, b.piste, b.key))


def _overlap(a: Block, day: int, start: int, end: int) -> bool:
    return a.day == day and a.start < end and start < a.end


def hard_ok(
    official: Official,
    block: Block,
    role: str,
    taken: Sequence[Block],
    slot: int | None = None,
) -> str | None:
    """None where the official may sit there; otherwise the broken rule.
    `slot` 0 is the main place, which only a main referee of the block's
    discipline may hold."""
    if block.day not in official.days:
        return "unavailable"
    if block.discipline not in official.disciplines:
        return "not_qualified"
    # main is per discipline: judged once they serve it at all
    if slot == 0 and block.discipline not in official.main:
        return "not_main"
    if any(
        _overlap(other, block.day, block.start, block.end)
        for other in taken
        if other.key != block.key
    ):
        return "double_booked"
    if any(_overlap(block, day, start, end) for day, start, end in official.blocked):
        return "fencing"
    return None


def order(
    reserve: bool,
    main: bool,
    slot: int,
    minutes: int,
    ordinal: int,
    *,
    elsewhere: bool = False,
    spared: bool = False,
    fresh: int = 0,
) -> tuple[int, ...]:
    """The planner's order among officials who may take a place: a regular
    before a reserve; on a finals block the discipline's finals referee
    before any other (`elsewhere` is the official who is not); on a side
    place a side referee before a main one; then, where pools rotate, the
    one free the longest (`fresh`, minutes); then the least loaded so far, a
    finals referee's minutes counting `FINALS_SPARE` times; then the order in
    Setup (design add-referee-planning D3, design add-finals-pistes-referees
    D4, design add-referee-rotation D2)."""
    weight = FINALS_SPARE if spared else 1
    return (
        int(reserve),
        int(elsewhere),
        int(slot > 0 and main),
        -fresh,
        minutes * weight,
        ordinal,
    )


def _rank(official: Official, block: Block, slot: int) -> int:
    """The tiers above every soft penalty: reserve last, then on a finals
    block anyone but the discipline's finals referee, then a main referee kept
    off a side place."""
    reserve = RESERVE if block.discipline in official.reserve else 0
    elsewhere = NOT_FINALS if block.final and block.discipline not in official.finals else 0
    side = MAIN_ON_SIDE if slot > 0 and block.discipline in official.main else 0
    return reserve + elsewhere + side


def _penalty(official: Official, block: Block, taken: Sequence[Block], slot: int = 1) -> int:
    club = CLUB if official.club and official.club in block.clubs else 0
    load = sum(b.end - b.start for b in taken) * (FINALS_SPARE if official.finals else 1)
    same_day = [b for b in taken if b.day == block.day and b.end <= block.start]
    previous = max(same_day, key=lambda b: b.end, default=None)
    change = PISTE_CHANGE if previous is not None and previous.piste != block.piste else 0
    return _rank(official, block, slot) + club + change + load


def assign(
    block_list: Sequence[Block],
    officials: Sequence[Official],
    pins: Sequence[Pin],
    planned: Mapping[tuple[str, int], int] | None = None,
) -> Result:
    """`planned` is the published plan's seats by (block, slot): the starting
    assignment, kept wherever the hard rules allow (spec floor-officials, The
    assignment starts from the plan)."""
    by_key = {b.key: b for b in block_list}
    people = {o.id: o for o in officials}
    taken: dict[int, list[Block]] = {o.id: [] for o in officials}
    seats: dict[tuple[str, str, int], Seat] = {}
    start = dict(planned or {})

    for pin in pins:
        block = by_key.get(pin.block)
        official = people.get(pin.official)
        if block is None or official is None:
            continue
        if hard_ok(official, block, pin.role, taken[official.id], pin.slot) is not None:
            continue
        seats[(pin.block, pin.role, pin.slot)] = Seat(
            pin.block, pin.role, pin.slot, pin.official, True
        )
        taken[official.id].append(block)

    lost: list[tuple[str, int, int, str]] = []
    for (key, slot), official_id in sorted(start.items()):
        block = by_key.get(key)
        official = people.get(official_id)
        if block is None or slot >= block.needs or (key, REFEREE, slot) in seats:
            continue
        if official is None:
            lost.append((key, slot, official_id, "unavailable"))
            continue
        rule = hard_ok(official, block, REFEREE, taken[official.id], slot)
        if rule is None and block in taken[official.id]:
            rule = "double_booked"
        if rule is not None:
            lost.append((key, slot, official_id, rule))
            continue
        seats[(key, REFEREE, slot)] = Seat(key, REFEREE, slot, official_id)
        taken[official.id].append(block)

    role = REFEREE
    for block in block_list:
        for slot in range(block.needs):
            if (block.key, role, slot) in seats:
                continue
            candidates = [
                (_penalty(o, block, taken[o.id], slot), o.id)
                for o in officials
                if hard_ok(o, block, role, taken[o.id], slot) is None and block not in taken[o.id]
            ]
            if not candidates:
                seats[(block.key, role, slot)] = Seat(block.key, role, slot, None)
                continue
            _, chosen = min(candidates)
            seats[(block.key, role, slot)] = Seat(block.key, role, slot, chosen)
            taken[chosen].append(block)

    _improve(seats, by_key, people, taken, start)
    ordered = sorted(
        seats.values(),
        key=lambda s: (
            by_key[s.block].day,
            by_key[s.block].start,
            by_key[s.block].piste,
            s.role,
            s.slot,
        ),
    )
    conflicts = tuple(
        (s.official, s.block)
        for s in ordered
        if s.official is not None
        and people[s.official].club
        and people[s.official].club in by_key[s.block].clubs
    )
    return Result(seats=tuple(ordered), conflicts=conflicts, lost=tuple(lost))


def _total(
    seats: dict[tuple[str, str, int], Seat],
    by_key: dict[str, Block],
    people: dict[int, Official],
    planned: Mapping[tuple[str, int], int],
) -> int:
    total = 0
    loads: dict[int, int] = {}
    for seat in seats.values():
        if seat.official is None:
            continue
        block = by_key[seat.block]
        official = people[seat.official]
        total += _rank(official, block, seat.slot)
        wanted = planned.get((seat.block, seat.slot))
        if wanted is not None and wanted != seat.official:
            total += PLANNED_LOST
        if official.club and official.club in block.clubs:
            total += CLUB
        weight = FINALS_SPARE if official.finals else 1
        loads[seat.official] = loads.get(seat.official, 0) + (block.end - block.start) * weight
    # an even load: the sum of squares grows with imbalance
    total += sum(minutes * minutes for minutes in loads.values()) // 60
    return total


def _improve(
    seats: dict[tuple[str, str, int], Seat],
    by_key: dict[str, Block],
    people: dict[int, Official],
    taken: dict[int, list[Block]],
    planned: Mapping[tuple[str, int], int],
) -> None:
    """Swap two officials' seats while the total penalty drops."""
    for _ in range(MAX_SWAPS):
        best: tuple[int, tuple[str, str, int], tuple[str, str, int]] | None = None
        current = _total(seats, by_key, people, planned)
        keys = sorted(k for k, s in seats.items() if s.official is not None and not s.pinned)
        for i, ka in enumerate(keys):
            for kb in keys[i + 1 :]:
                a, b = seats[ka], seats[kb]
                if a.official is None or b.official is None or a.official == b.official:
                    continue
                if not _swappable(a, b, by_key, people, taken):
                    continue
                trial = dict(seats)
                trial[ka] = Seat(a.block, a.role, a.slot, b.official)
                trial[kb] = Seat(b.block, b.role, b.slot, a.official)
                gain = current - _total(trial, by_key, people, planned)
                if gain > 0 and (best is None or gain > best[0]):
                    best = (gain, ka, kb)
        if best is None:
            return
        _, ka, kb = best
        a, b = seats[ka], seats[kb]
        if a.official is None or b.official is None:
            return
        taken[a.official].remove(by_key[a.block])
        taken[b.official].remove(by_key[b.block])
        taken[a.official].append(by_key[b.block])
        taken[b.official].append(by_key[a.block])
        seats[ka] = Seat(a.block, a.role, a.slot, b.official)
        seats[kb] = Seat(b.block, b.role, b.slot, a.official)


def _swappable(
    a: Seat,
    b: Seat,
    by_key: dict[str, Block],
    people: dict[int, Official],
    taken: dict[int, list[Block]],
) -> bool:
    if a.official is None or b.official is None:
        return False
    oa, ob = people[a.official], people[b.official]
    block_a, block_b = by_key[a.block], by_key[b.block]
    rest_a = [x for x in taken[oa.id] if x.key != block_a.key]
    rest_b = [x for x in taken[ob.id] if x.key != block_b.key]
    return (
        hard_ok(oa, block_b, b.role, rest_a, b.slot) is None
        and hard_ok(ob, block_a, a.role, rest_b, a.slot) is None
        and block_b not in rest_a
        and block_a not in rest_b
    )

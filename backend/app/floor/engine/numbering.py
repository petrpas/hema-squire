"""The pools' numbers, given once they are placed (spec floor-planner, Pools
are numbered by wave). Pools are placed where a piste is free, so the number a
pool was placed under says nothing of its wave: the first wave's pools are
numbered first, and the draw seeds them in that order."""

from collections.abc import Mapping, Sequence, Set
from dataclasses import replace

from app.floor.engine.model import Activity, Referee


def renumbered(
    pools: Sequence[Activity],
    wave_of: Mapping[str, int],
    piste_order: Mapping[int, int],
    kept: Set[str],
) -> dict[str, Activity]:
    """One discipline's pools by the id they were placed under, each with its
    new id and number: by wave, then start, then the pistes in Setup's order.
    Those in `kept` keep theirs, and the rest share the numbers left."""
    moving = sorted(
        (a for a in pools if a.id not in kept),
        key=lambda a: (wave_of[a.id], a.day, a.start, piste_order.get(a.piste, 0), a.ordinal),
    )
    numbers = sorted((a.ordinal, a.id) for a in moving)
    out = {a.id: a for a in pools if a.id in kept}
    for a, (number, new_id) in zip(moving, numbers, strict=True):
        out[a.id] = replace(a, id=new_id, ordinal=number)
    return out


def keeps_fencers_free(
    pools: Mapping[str, Activity],
    officials: Sequence[Referee],
    discipline: int,
    seated: Mapping[int, Sequence[Activity]],
) -> bool:
    """Whether every official who is drawn in one of these pools still holds
    no place while the pool of that number runs."""
    by_new_id = {a.id: a for a in pools.values()}
    for r in officials:
        for d, pool in r.pool:
            own = by_new_id.get(pool) if d == discipline else None
            if own is not None and any(
                a.day == own.day and a.start < own.end and own.start < a.end
                for a in seated.get(r.id, ())
            ):
                return False
    return True

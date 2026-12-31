"""The elimination's shape (spec floor-bracket; design add-floor-bracket D1, D3).

The standard seeding order, the one the adopted `hema-agent` elimination
templates place seeds in: start from [1, 2] and, to double, replace each
seed s with (s, size + 1 − s). Seeds 1 and 2 meet only in the final.
"""

from collections.abc import Sequence, Set
from dataclasses import dataclass


def seed_order(size: int) -> list[int]:
    """Seeds in first-round slot order for a bracket of `size` (a power of two)."""
    if size < 2 or size & (size - 1):
        raise ValueError("a bracket's size is a power of two of at least 2")
    order = [1, 2]
    while len(order) < size:
        doubled = len(order) * 2
        order = [seed for s in order for seed in (s, doubled + 1 - s)]
    return order


@dataclass(frozen=True)
class Slot:
    position: int
    # None where the slot is a bye
    seed: int | None


def first_round(size: int, advancing: int) -> list[Slot]:
    """The first round's slots: seeds above `advancing` are byes, so the top
    size − advancing seeds meet nobody and go through."""
    return [
        Slot(position=i, seed=s if s <= advancing else None) for i, s in enumerate(seed_order(size))
    ]


def rounds(size: int) -> int:
    return size.bit_length() - 1


def feeds(match: int) -> int:
    """The next round's bout a match's winner fences in: match m's winner
    takes slot m of the next round, which bout m // 2 holds."""
    return match // 2


def planned_place(
    size: int, advancing: int, planned: Sequence[int], round_: int, position: int
) -> tuple[int, int] | None:
    """The planned round (1 the first) and number in it of the bout at
    `round_` (0 the first) and `position`; None where the plan holds none for
    it, and for a bye. `planned` is the plan's bouts per round, first round
    first, the third-place bout counted with the final as its number 2.

    The rounds are matched from the final back, so a plan made for another
    bracket size still gives the quarterfinals the quarterfinals' places
    (design fix-bracket-pistes-and-standing D1-D3)."""
    index = len(planned) - (rounds(size) - round_)
    if index < 0:
        return None
    number = position + 1
    if round_ == 0:
        slots = first_round(size, advancing)
        fenced = [
            slots[2 * m].seed is not None and slots[2 * m + 1].seed is not None
            for m in range(size // 2)
        ]
        if not fenced[position]:
            return None
        if planned[index] < len(fenced):
            # the planned round has byes, and numbers only what is fenced
            number = sum(fenced[: position + 1])
    return (index + 1, number) if number <= planned[index] else None


@dataclass(frozen=True)
class TeamFigure:
    key: str
    # the average place of the best k members; lower seeds higher
    figure: float
    # the places it was computed from, the best first
    places: tuple[int, ...]


def team_figure(key: str, places: Sequence[int], k: int) -> TeamFigure | None:
    """A team's seeding figure from its members' overall pool places (owner
    decision 2026-11-16): the average of its best k. A team with fewer than k
    placed members has none."""
    best = sorted(places)[:k]
    if len(best) < k or k < 1:
        return None
    return TeamFigure(key=key, figure=sum(best) / k, places=tuple(best))


def seed_teams(figures: Sequence[TeamFigure], stopped: Set[str] = frozenset()) -> list[TeamFigure]:
    """Teams in seed order: those that stopped last, then the lower figure
    first, the best single member place breaking a tie, the key keeping it
    deterministic."""
    return sorted(figures, key=lambda f: (f.key in stopped, f.figure, f.places[0], f.key))

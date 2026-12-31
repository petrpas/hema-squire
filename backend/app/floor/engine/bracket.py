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


@dataclass(frozen=True)
class Feed:
    """A side that waits for another bout: for its winner, or its loser."""

    round: int
    position: int
    loser: bool = False


# a seed that stands there from the start, or the bout it waits for
Side = int | Feed


@dataclass(frozen=True)
class Match:
    # 0 the first round
    round: int
    # among the round's places, those with a bye counted too
    position: int
    # among the bouts fenced in the round, as the plan and the paper count
    number: int
    third: bool
    a: Side
    b: Side


def has_third(advancing: int) -> bool:
    """Whether there can be a third-place bout: three who advance have one
    semifinal, and its loser is third."""
    return advancing >= 4


def matches(size: int, advancing: int, *, third_place: bool) -> list[Match]:
    """Every bout of the bracket, by round and then by number, the third-place
    bout last. A first-round pair with a bye is no bout: its seed is a side of
    the second round (design rework-floor-bracket-screen D1)."""
    seeds = [slot.seed for slot in first_round(size, advancing)]
    last = rounds(size) - 1
    out: list[Match] = []
    # who comes out of each place of the round before
    coming: list[Side] = []
    for position in range(size // 2):
        a, b = seeds[2 * position], seeds[2 * position + 1]
        if a is not None and b is not None:
            out.append(Match(0, position, len(out) + 1, False, a, b))
            coming.append(Feed(0, position))
            continue
        through = a if a is not None else b
        if through is None:
            raise ValueError("more than half of the places are byes")
        coming.append(through)
    for round_ in range(1, last + 1):
        held = range(size // 2 ** (round_ + 1))
        out += [Match(round_, p, p + 1, False, coming[2 * p], coming[2 * p + 1]) for p in held]
        coming = [Feed(round_, p) for p in held]
    if third_place and has_third(advancing):
        a, b = Feed(last - 1, 0, loser=True), Feed(last - 1, 1, loser=True)
        out.append(Match(last, 1, 2, True, a, b))
    return out


# the first-round places of one part: the piece of paper one piste fences
PART = 16


@dataclass(frozen=True)
class Page:
    """One page of the printed bracket: a subtree whose first column is the
    round `first` and has `places` places, two for each bout."""

    # 1 the first part; None for the whole bracket and for the rounds after the parts
    part: int | None
    # how many parts the bracket has, 0 where it is one page
    parts: int
    first: int
    places: int
    matches: tuple[Match, ...]


def pages(size: int, found: Sequence[Match]) -> list[Page]:
    """The bracket's matches divided into printed pages: up to sixteen places on
    one, a larger bracket by sixteen neighbouring first-round places and then
    the rounds that follow, with the third place (design
    print-bracket-by-sixteen D1)."""
    if size <= PART:
        return [Page(None, 0, 0, size, tuple(found))]
    parts, depth = size // PART, rounds(PART)

    def part_of(match: Match) -> int:
        # a part's places halve with every round
        return match.position // (PART // 2 ** (match.round + 1))

    out = [
        Page(
            part + 1,
            parts,
            0,
            PART,
            tuple(m for m in found if m.round < depth and part_of(m) == part),
        )
        for part in range(parts)
    ]
    following = tuple(m for m in found if m.round >= depth)
    return [*out, Page(None, parts, depth, parts, following)]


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

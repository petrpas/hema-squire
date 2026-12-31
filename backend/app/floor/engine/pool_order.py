"""The bout order of a pool, by its size.

Sizes 4–8 are the orders of the owner's sheet templates, as (left, right)
positions from 1. A format's range also allows 3, 9 and 10, which the
templates do not cover; those are a round-robin by the circle method,
deterministic, each pair once. From 5 fencers up nobody has two bouts running.

The announcement writes the bouts in this order, and the printed sheet lists
the bouts so written (design print-pool-sheets D2).
"""

TEMPLATES: dict[int, tuple[tuple[int, int], ...]] = {
    4: ((4, 1), (3, 2), (4, 2), (1, 3), (3, 4), (2, 1)),
    5: ((4, 2), (3, 5), (4, 1), (2, 5), (1, 3), (5, 4), (2, 3), (5, 1), (3, 4), (1, 2)),
    6: (
        (6, 1), (5, 2), (4, 3), (6, 2), (1, 3), (5, 4), (6, 3), (2, 4),
        (1, 5), (4, 6), (3, 5), (2, 1), (5, 6), (4, 1), (3, 2),
    ),
    7: (
        (7, 2), (6, 3), (5, 4), (1, 3), (7, 4), (6, 5), (2, 4), (1, 5), (7, 6), (3, 5), (2, 6),
        (1, 7), (4, 6), (3, 7), (2, 1), (5, 7), (4, 1), (3, 2), (6, 1), (5, 2), (4, 3),
    ),
    8: (
        (8, 1), (7, 2), (6, 3), (5, 4), (8, 2), (1, 3), (7, 4), (6, 5), (8, 3), (2, 4),
        (1, 5), (7, 6), (8, 4), (3, 5), (2, 6), (1, 7), (8, 5), (4, 6), (3, 7), (2, 1),
        (8, 6), (5, 7), (4, 1), (3, 2), (8, 7), (6, 1), (5, 2), (4, 3),
    ),
}  # fmt: skip


def _circle(size: int) -> tuple[tuple[int, int], ...]:
    """A round-robin by the circle method: position 1 fixed, the rest rotating."""
    players = list(range(1, size + 1)) + ([0] if size % 2 else [])
    count = len(players)
    out: list[tuple[int, int]] = []
    for _ in range(count - 1):
        for i in range(count // 2):
            a, b = players[i], players[count - 1 - i]
            if a and b:
                out.append((a, b))
        players = [players[0], players[-1], *players[1:-1]]
    return tuple(out)


def order(size: int) -> tuple[tuple[int, int], ...]:
    """The bouts of a pool of `size`, in sheet order."""
    if size in TEMPLATES:
        return TEMPLATES[size]
    if 2 <= size <= 10:
        return _circle(size)
    raise ValueError(f"no bout order for a pool of {size}")

"""The even spread of teams over pools (spec floor-draw, A team is spread
evenly over the pools; design draw-teams-apart D1–D3).

A team's numbers in any two pools differ by at most one, so with m members in
k pools each pool holds ⌊m/k⌋ or ⌈m/k⌉ of them. Fencers are positions here,
in seed order, and pools are numbers: the draw's own types stay in `draw`.
"""

from collections import Counter
from collections.abc import Callable, Sequence

from app.floor.engine.flow import Flow

# (fencer, pool) -> whether the wave constraint keeps the fencer out of it
Barred = Callable[[int, int], bool]


def bounds(members: int, pools: int) -> tuple[int, int]:
    """The least and the most of `members` a pool may hold."""
    return members // pools, -(-members // pools)


def squads(teams: Sequence[str | None], pools: int) -> list[tuple[str, int] | None]:
    """Each fencer's squad: their team cut into groups of one per pool, in
    seed order. Squads with no two members in one pool are an even spread."""
    seen: Counter[str] = Counter()
    out: list[tuple[str, int] | None] = []
    for team in teams:
        if team is None:
            out.append(None)
            continue
        out.append((team, seen[team] // pools))
        seen[team] += 1
    return out


def recolour(
    squad_of: Sequence[tuple[str, int] | None],
    placed: Sequence[int],
    pools: int,
    barred: Barred,
    rank: Callable[[int], int],
) -> list[int]:
    """The placement with no two of a squad in one pool, every window of
    `pools` fencers still one to a pool.

    Windows and squads are the two sides of a bipartite graph, a fencer is an
    edge and their pool its colour. No side has more than `pools` edges, so a
    proper colouring exists (König), and each path flipped between two pools
    leaves one clash fewer. Of the paths that would do, the one taken puts the
    fewest fencers where they are barred, then moves the fewest of the
    strongest: `rank` is 0 for those who should move last.
    """
    out = list(placed)
    order = [s for s in dict.fromkeys(squad_of) if s is not None]
    while True:
        at_window = {(i // pools, pool): i for i, pool in enumerate(out)}
        at_squad: dict[tuple[tuple[str, int], int], list[int]] = {}
        for i, squad in enumerate(squad_of):
            if squad is not None:
                at_squad.setdefault((squad, out[i]), []).append(i)
        clash = next(
            (
                (squad, pool)
                for squad in order
                for pool in range(pools)
                if len(at_squad.get((squad, pool), ())) > 1
            ),
            None,
        )
        if clash is None:
            return out
        squad, full = clash
        options: list[tuple[tuple[int, ...], list[int], int]] = []
        for first in at_squad[clash]:
            for free in range(pools):
                if (squad, free) in at_squad:
                    continue
                path = _path(first, full, free, pools, squad_of, at_window, at_squad)
                options.append((_harm(path, out, full, free, barred, rank), path, free))
        _, path, free = min(options, key=lambda option: (option[0], option[1], option[2]))
        for i in path:
            out[i] = free if out[i] == full else full


def _path(
    first: int,
    full: int,
    free: int,
    pools: int,
    squad_of: Sequence[tuple[str, int] | None],
    at_window: dict[tuple[int, int], int],
    at_squad: dict[tuple[tuple[str, int], int], list[int]],
) -> list[int]:
    """The fencers who change pools when `first` goes from `full` to `free`:
    whoever holds `free` in their window comes back to `full`, a squadmate
    they would meet there goes to `free`, and so on. A window is entered by
    its one fencer in `full`, so none is entered twice and the path ends."""
    path = [first]
    taken = {first}
    here = first
    while True:
        other = at_window.get((here // pools, free))
        if other is None:
            return path
        path.append(other)
        squad = squad_of[other]
        if squad is None:
            return path
        mate = next((i for i in at_squad.get((squad, full), ()) if i not in taken), None)
        if mate is None:
            return path
        path.append(mate)
        taken.add(mate)
        here = mate


def _harm(
    path: Sequence[int],
    placed: Sequence[int],
    full: int,
    free: int,
    barred: Barred,
    rank: Callable[[int], int],
) -> tuple[int, ...]:
    into_barred = sum(1 for i in path if barred(i, free if placed[i] == full else full))
    moved = Counter(rank(i) for i in path)
    return (into_barred, *(moved[r] for r in range(4)))


def place(
    teams: Sequence[str | None],
    placed: Sequence[int],
    pools: int,
    barred: Barred,
    price: Callable[[int], int],
) -> list[int] | None:
    """A placement that is even for every team, keeps everyone out of the
    pools barred to them and fills the pools evenly, moving the cheapest
    fencers it can from where they were placed. None proves there is none.

    A flow from fencers through (team, pool) to pools. The lower bounds are
    arcs that pay more than every move together costs: a flow that leaves one
    of them unfilled means that no flow fills them all.
    """
    count = len(teams)
    size = Counter(team for team in teams if team is not None)
    must = -(sum(price(i) for i in range(count)) + 1)
    flow = Flow()
    source = flow.node()
    fencers = [flow.node() for _ in range(count)]
    cells = {(team, pool): flow.node() for team in size for pool in range(pools)}
    columns = [flow.node() for _ in range(pools)]
    sink = flow.node()

    moves: list[tuple[int, int, int]] = []
    for i, team in enumerate(teams):
        flow.arc(source, fencers[i], 1)
        for pool in range(pools):
            if barred(i, pool):
                continue
            to = columns[pool] if team is None else cells[(team, pool)]
            cost = 0 if placed[i] == pool else price(i)
            moves.append((i, pool, flow.arc(fencers[i], to, 1, cost)))

    needed: list[tuple[int, int]] = []

    def bounded(start: int, end: int, members: int) -> None:
        least, most = bounds(members, pools)
        if least > 0:
            needed.append((flow.arc(start, end, least, must), least))
        if most > least:
            flow.arc(start, end, most - least)

    for (team, pool), cell in cells.items():
        bounded(cell, columns[pool], size[team])
    for column in columns:
        bounded(column, sink, count)

    if flow.send(source, sink, count) < count:
        return None
    if any(flow.sent(arc) < least for arc, least in needed):
        return None
    out = list(placed)
    for i, pool, arc in moves:
        if flow.sent(arc):
            out[i] = pool
    return out


def unspreadable(teams: Sequence[str | None], pools: int, barred: Barred) -> tuple[str, ...]:
    """The teams to name where `place` found nothing: those the wave
    constraint alone keeps from being spread, or else a smallest set of teams
    that cannot be spread together."""
    names = [team for team in dict.fromkeys(teams) if team is not None]

    def possible(who: Sequence[int], kept: set[str]) -> bool:
        found = place(
            [team if (team := teams[i]) in kept else None for i in who],
            [0] * len(who),
            pools,
            lambda i, pool: barred(who[i], pool),
            lambda i: 0,
        )
        return found is not None

    everyone = range(len(teams))
    alone = tuple(
        name for name in names if not possible([i for i in everyone if teams[i] == name], {name})
    )
    if alone:
        return alone
    kept = set(names)
    for name in names:
        if not possible(everyone, kept - {name}):
            kept.remove(name)
    if kept:
        return tuple(name for name in names if name in kept)
    # the waves alone leave too few places: whoever is barred from any pool
    return tuple(
        name
        for name in names
        if any(teams[i] == name and any(barred(i, p) for p in range(pools)) for i in everyone)
    )

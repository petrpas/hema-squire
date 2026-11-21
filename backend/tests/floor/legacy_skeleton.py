"""A pre-skeleton day, as plain data, translated to the skeleton by the rules
the migration follows (spec floor-setup, Days stored before the skeleton;
design add-day-skeleton D9). Used to check the new scheduler against what
the old one placed."""

from app.floor.engine.model import (
    Day,
    DisciplineFacts,
    Format,
    Item,
    Lane,
    Params,
    Piste,
    Problem,
    Segment,
)

ITEMS: tuple[Item, ...] = ("pools", "elim", "finals")


def _lanes(
    on_day: list[int],
    pistes: list[dict],
    listed: dict[int, tuple[Item, ...]],
) -> tuple[Lane, ...]:
    """Disciplines served by the same pistes form a lane; lanes only where
    the groups' pistes are disjoint, else one lane on the union."""
    groups: dict[tuple[tuple[int, ...], tuple[int, ...]], list[int]] = {}
    for d in on_day:
        regular = tuple(p["id"] for p in pistes if d in p["regular"])
        reserve = tuple(p["id"] for p in pistes if d in p["reserve"])
        groups.setdefault((regular, reserve), []).append(d)
    keys = list(groups)
    used = [set(r) | set(s) for r, s in keys]
    disjoint = all(
        not (used[i] & used[j]) for i in range(len(used)) for j in range(i + 1, len(used))
    )

    def listing(ds: list[int]) -> frozenset[tuple[int, Item]]:
        return frozenset((d, item) for d in ds for item in listed.get(d, ()))

    if disjoint:
        return tuple(
            Lane(pistes=regular, reserve=reserve, items=listing(ds))
            for (regular, reserve), ds in groups.items()
            if listing(ds)
        )
    regular = tuple(sorted({p for r, _ in keys for p in r}))
    reserve = tuple(sorted({p for _, s in keys for p in s} - set(regular)))
    return (Lane(pistes=regular, reserve=reserve, items=listing(on_day)),)


def translate(spec: dict) -> Problem:
    disciplines = tuple(
        DisciplineFacts(
            id=d["id"],
            key=d["key"],
            kind="individual",
            n_pool=d["n"],
            n_bracket=d["n"],
            format=Format(**d["format"]),
            takes_from=d["takes_from"],
        )
        for d in spec["disciplines"]
    )
    finals = spec["finals"]
    last_day = len(spec["days"]) - 1
    sequence = {day: order for day, order in spec["sequence"]}
    next_id = iter(range(1, 1000))
    days: list[Day] = []
    for index, d in enumerate(spec["days"]):
        on_day = [x["id"] for x in spec["disciplines"] if x["day"] == index]
        kept: tuple[Item, ...] = ITEMS if finals == "elimination" else ("pools", "elim")
        segments: list[Segment] = []
        edges = [d["start"], *[t for b in d["breaks"] for t in b], d["end"]]
        stretches = list(zip(edges[::2], edges[1::2], strict=True))
        for number, (a, b) in enumerate(stretches):
            last = number == len(stretches) - 1
            groups = [[x] for x in sequence[index]] if index in sequence else [on_day]
            for group in groups:
                lanes = _lanes(group, spec["pistes"], {x: kept for x in group})
                segments.append(
                    Segment(
                        id=next(next_id),
                        lanes=lanes,
                        fixed=None if last else b - a,
                        window=(a, b),
                    )
                )
            if not last:
                gap = d["breaks"][number]
                segments.append(
                    Segment(id=next(next_id), fixed=gap[1] - gap[0], window=(gap[0], gap[1]))
                )
        with_finals = (
            on_day
            if finals == "day"
            else [x["id"] for x in spec["disciplines"]]
            if finals == "tournament" and index == last_day
            else []
        )
        if with_finals:
            lanes = _lanes(with_finals, spec["pistes"], {x: ("finals",) for x in with_finals})
            segments.append(Segment(id=next(next_id), lanes=lanes))
        days.append(Day(index=index, start=d["start"], end=d["end"], segments=tuple(segments)))
    return Problem(
        days=tuple(days),
        pistes=tuple(Piste(id=p["id"], ordinal=p["id"]) for p in spec["pistes"]),
        disciplines=disciplines,
        params=Params(slack=0),
    )

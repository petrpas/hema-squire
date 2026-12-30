"""Builders for the planner engine's tests: a Problem in a few lines."""

from dataclasses import replace

from app.floor.engine.model import (
    Day,
    DisciplineFacts,
    Format,
    Item,
    Lane,
    Params,
    Pin,
    Piste,
    Problem,
    Referee,
    Segment,
)

ITEMS: tuple[Item, ...] = ("pools", "elim", "finals")


def fmt(
    lo: int = 5,
    hi: int = 7,
    *,
    advance: int | None = None,
    third: bool = False,
    referees: tuple[int, int] = (1, 1),
    pool_bout: int = 4,
    elim_bout: int = 6,
    pause: int = 5,
    team_match: int | None = None,
) -> Format:
    return Format(
        pool_min=lo,
        pool_max=hi,
        advance=advance,
        third_place=third,
        referees=referees,
        slot_pool_bout=pool_bout,
        slot_elim_bout=elim_bout,
        pause=pause,
        slot_team_match=team_match,
    )


def discipline(
    id: int,
    n: int,
    *,
    key: str | None = None,
    format: Format | None = None,
    takes_from: int | None = None,
) -> DisciplineFacts:
    return DisciplineFacts(
        id=id,
        key=key or f"D{id}",
        kind="individual",
        n_pool=n,
        n_bracket=n,
        format=format or fmt(),
        takes_from=takes_from,
    )


def team_discipline(
    id: int, teams: int, members: int, *, format: Format | None = None
) -> DisciplineFacts:
    """`teams` teams of `members` each."""
    return DisciplineFacts(
        id=id,
        key=f"T{id}",
        kind="team",
        n_pool=teams * members,
        n_bracket=teams,
        format=format or fmt(team_match=20),
        largest_team=members,
    )


def minutes(clock: str) -> int:
    hours, mins = clock.split(":")
    return int(hours) * 60 + int(mins)


def items(*disciplines: int, only: tuple[Item, ...] = ITEMS) -> frozenset[tuple[int, Item]]:
    return frozenset((d, item) for d in disciplines for item in only)


def lane(
    pistes: tuple[int, ...],
    listed: frozenset[tuple[int, Item]],
    *,
    reserve: tuple[int, ...] = (),
) -> Lane:
    return Lane(pistes=pistes, reserve=reserve, items=listed)


def segment(
    id: int,
    *lanes: Lane,
    fixed: str | None = None,
    min: str | None = None,
    max: str | None = None,
    window: tuple[str, str] | None = None,
) -> Segment:
    """Durations as "H:MM", windows as clock times."""
    return Segment(
        id=id,
        lanes=lanes,
        fixed=minutes(fixed) if fixed else None,
        min=minutes(min) if min else 0,
        max=minutes(max) if max else None,
        window=(minutes(window[0]), minutes(window[1])) if window else None,
    )


def crew(
    count: int,
    *,
    mains: int | None = None,
    days: tuple[int, ...] = (0,),
    serves: tuple[int, ...] = tuple(range(1, 50)),
    reserve: tuple[int, ...] = (),
    first: int = 1,
    finals: tuple[int, ...] = (),
) -> tuple[Referee, ...]:
    """`count` officials serving every discipline a test names, the first
    `mains` of them main referees (all, unless said)."""
    lead = count if mains is None else mains
    return tuple(
        Referee(
            id=first + n,
            ordinal=first + n,
            days=frozenset(days),
            serves=frozenset(serves),
            reserve=frozenset(reserve),
            main=frozenset(serves) | frozenset(reserve) if n < lead else frozenset(),
            finals=frozenset(finals),
        )
        for n in range(count)
    )


def day(index: int = 0, start: str = "09:00", end: str = "19:00", *segments: Segment) -> Day:
    return Day(index=index, start=minutes(start), end=minutes(end), segments=segments)


def problem(
    *disciplines: DisciplineFacts,
    days: tuple[Day, ...] | None = None,
    on: dict[int, int] | None = None,
    piste_count: int = 4,
    reserve: int = 0,
    shared: tuple[tuple[int, int, int], ...] = (),
    officials: tuple[Referee, ...] = (),
    pins: tuple[Pin, ...] = (),
    params: Params | None = None,
    schedule: bool = True,
    finals: tuple[int, ...] = (),
) -> Problem:
    """A day stated without segments gets the default skeleton: one segment
    with no bounds, holding every item of the disciplines `on` it (all on
    day 0 unless said) on the first `piste_count - reserve` pistes, the rest
    as reserve."""
    on = on or {}
    regular = tuple(range(1, piste_count - reserve + 1))
    spare = tuple(range(piste_count - reserve + 1, piste_count + 1))
    filled: list[Day] = []
    for d in days or (day(),):
        if d.segments:
            filled.append(d)
            continue
        here = tuple(x.id for x in disciplines if on.get(x.id, 0) == d.index)
        default = Segment(
            id=100 + d.index,
            lanes=(Lane(pistes=regular, reserve=spare, items=items(*here)),),
        )
        filled.append(replace(d, segments=(default,)))
    return Problem(
        days=tuple(filled),
        pistes=tuple(Piste(id=n, ordinal=n, finals=n in finals) for n in range(1, piste_count + 1)),
        disciplines=disciplines,
        shared=shared,
        officials=officials,
        pins=pins,
        params=params or Params(),
        schedule=schedule,
    )

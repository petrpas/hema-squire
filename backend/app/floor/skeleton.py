"""The day skeleton, edited on the Plan tab (spec floor-day-skeleton; design
add-day-skeleton D1, D8, add-plan-workbench D1, D3): read, offered by
default, validated, saved, and what it leaves incomplete.

A day's segments are rows in order; each has one lane or more, and a lane its
pistes and items. An undivided segment is one unnamed lane. A segment with
neither items nor pistes is a ceremony or a break and keeps no lanes; one
with pistes and nothing ticked yet keeps its lanes and takes no time.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date, time

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.floor.models import (
    FloorDay,
    FloorLaneItem,
    FloorLanePiste,
    FloorPiste,
    FloorSegment,
    FloorSegmentLane,
)
from app.floor.schemas import (
    LaneIO,
    LaneItemIO,
    LanePisteIO,
    SegmentIO,
    SkeletonItem,
)

ITEMS: tuple[SkeletonItem, ...] = ("pools", "elim", "finals")
# the default skeleton's lunch (spec floor-day-skeleton)
LUNCH_WINDOW = ("11:00", "16:00")
LUNCH_MINUTES = 60
# weapon check: at most CHECK_HEADCOUNT persons that day get CHECK_SMALL
# minutes, more get CHECK_LARGE (owner decision 2026-11-28)
CHECK_HEADCOUNT = 40
CHECK_SMALL = 45
CHECK_LARGE = 60


@dataclass(frozen=True)
class LaneView:
    name: str | None
    # piste ids in display order
    regular: tuple[int, ...]
    reserve: tuple[int, ...]
    items: frozenset[tuple[int, SkeletonItem]]


@dataclass(frozen=True)
class SegmentView:
    id: int
    day_id: int
    ordinal: int
    name: str
    fixed: int | None
    min: int | None
    max: int | None
    window: tuple[time, time] | None
    lanes: tuple[LaneView, ...]

    @property
    def has_items(self) -> bool:
        return any(lane.items for lane in self.lanes)


def items_of(discipline_id: int, takes_from: int | None) -> tuple[SkeletonItem, ...]:
    """A discipline's items: one that takes over has no pools."""
    return ITEMS[1:] if takes_from is not None else ITEMS


def _clock(value: time) -> str:
    return value.strftime("%H:%M")


def _minutes(clock: str) -> int:
    hours, mins = clock.split(":")
    return int(hours) * 60 + int(mins)


# ------------------------------------------------------------ reading


def read(session: Session, day_ids: Sequence[int]) -> dict[int, tuple[SegmentView, ...]]:
    """Each day's segments in order."""
    if not day_ids:
        return {}
    segments = list(
        session.scalars(
            select(FloorSegment)
            .where(FloorSegment.day_id.in_(day_ids))
            .order_by(FloorSegment.day_id, FloorSegment.ordinal)
        )
    )
    lanes = list(
        session.scalars(
            select(FloorSegmentLane)
            .where(FloorSegmentLane.segment_id.in_([s.id for s in segments]))
            .order_by(FloorSegmentLane.segment_id, FloorSegmentLane.ordinal)
        )
    )
    lane_ids = [lane.id for lane in lanes]
    pistes: dict[int, list[tuple[int, bool]]] = {}
    for lane_id, piste_id, reserve in session.execute(
        select(FloorLanePiste.lane_id, FloorLanePiste.piste_id, FloorLanePiste.reserve)
        .join(FloorPiste, FloorPiste.id == FloorLanePiste.piste_id)
        .where(FloorLanePiste.lane_id.in_(lane_ids))
        .order_by(FloorPiste.ordinal)
    ).tuples():
        pistes.setdefault(lane_id, []).append((piste_id, reserve))
    items: dict[int, set[tuple[int, SkeletonItem]]] = {}
    for row in session.scalars(select(FloorLaneItem).where(FloorLaneItem.lane_id.in_(lane_ids))):
        item = _item(row.item)
        if item is not None:
            items.setdefault(row.lane_id, set()).add((row.discipline_id, item))
    by_segment: dict[int, list[LaneView]] = {}
    for lane in lanes:
        held = pistes.get(lane.id, [])
        by_segment.setdefault(lane.segment_id, []).append(
            LaneView(
                name=lane.name,
                regular=tuple(p for p, reserve in held if not reserve),
                reserve=tuple(p for p, reserve in held if reserve),
                items=frozenset(items.get(lane.id, set())),
            )
        )
    out: dict[int, list[SegmentView]] = {day_id: [] for day_id in day_ids}
    for s in segments:
        window = (
            (s.window_start, s.window_end)
            if s.window_start is not None and s.window_end is not None
            else None
        )
        out[s.day_id].append(
            SegmentView(
                id=s.id,
                day_id=s.day_id,
                ordinal=s.ordinal,
                name=s.name,
                fixed=s.fixed_min,
                min=s.min_min,
                max=s.max_min,
                window=window,
                lanes=tuple(by_segment.get(s.id, [])),
            )
        )
    return {day_id: tuple(found) for day_id, found in out.items()}


def _item(value: str) -> SkeletonItem | None:
    for item in ITEMS:
        if item == value:
            return item
    return None


def to_io(segment: SegmentView) -> SegmentIO:
    return SegmentIO(
        id=segment.id,
        name=segment.name,
        fixed=segment.fixed,
        min=segment.min,
        max=segment.max,
        window_start=_clock(segment.window[0]) if segment.window else None,
        window_end=_clock(segment.window[1]) if segment.window else None,
        lanes=[
            LaneIO(
                name=lane.name,
                pistes=[LanePisteIO(piste_id=p) for p in lane.regular]
                + [LanePisteIO(piste_id=p, reserve=True) for p in lane.reserve],
                items=[
                    LaneItemIO(discipline_id=d, item=item)
                    for d, item in sorted(lane.items, key=lambda x: (x[0], ITEMS.index(x[1])))
                ],
            )
            for lane in segment.lanes
        ],
    )


def check_minutes(headcount: int) -> int:
    """ "Kontrola zbraní a registrace" by the day's headcount (spec
    floor-day-skeleton, Weapon check by headcount)."""
    return CHECK_LARGE if headcount > CHECK_HEADCOUNT else CHECK_SMALL


def default_day(
    pistes: Sequence[int],
    disciplines: Sequence[tuple[int, int | None]],
    *,
    with_items: bool,
    day_start: str,
    day_end: str,
    headcount: int = 0,
) -> list[SegmentIO]:
    """The seven segments offered to a day without a stored skeleton (spec
    floor-day-skeleton, A day's default skeleton follows its frame). Every
    piste is regular in both fencing segments; `with_items` ticks every
    discipline's items in them, and `headcount` is how many persons fence in
    those. Names are Czech literals, the organizer's to rename. Oběd's window
    is kept inside the day, and left out where the day leaves it no hour."""

    def fencing(name: str, wanted: tuple[SkeletonItem, ...]) -> SegmentIO:
        listed = [
            LaneItemIO(discipline_id=d, item=item)
            for d, takes in disciplines
            for item in items_of(d, takes)
            if item in wanted
        ]
        return SegmentIO(
            name=name,
            lanes=[
                LaneIO(
                    pistes=[LanePisteIO(piste_id=p) for p in pistes],
                    items=listed if with_items else [],
                )
            ],
        )

    lunch_from = max(_minutes(LUNCH_WINDOW[0]), _minutes(day_start))
    lunch_to = min(_minutes(LUNCH_WINDOW[1]), _minutes(day_end))
    lunch = (
        SegmentIO(
            name="Oběd",
            fixed=LUNCH_MINUTES,
            window_start=_from_minutes(lunch_from),
            window_end=_from_minutes(lunch_to),
        )
        if lunch_to - lunch_from >= LUNCH_MINUTES
        else SegmentIO(name="Oběd", fixed=LUNCH_MINUTES)
    )
    return [
        SegmentIO(name="Kontrola zbraní a registrace", fixed=check_minutes(headcount)),
        SegmentIO(name="Zahájení turnaje", fixed=30),
        fencing("Skupiny", ("pools",)),
        lunch,
        fencing("Eliminace a finále", ("elim", "finals")),
        SegmentIO(name="Vyhlášení", fixed=30),
        SegmentIO(name="Závěr turnaje", fixed=30),
    ]


def _from_minutes(value: int) -> str:
    return f"{value // 60:02d}:{value % 60:02d}"


# ------------------------------------------------------------ validation


def _keeps_lanes(segment: SegmentIO) -> bool:
    """A fencing segment: items ticked, or pistes chosen with nothing ticked
    yet (design add-plan-workbench D3). Neither is a ceremony or a break."""
    return any(lane.items or lane.pistes for lane in segment.lanes)


def errors(
    prefix: str,
    day_start: str,
    day_end: str,
    segments: Sequence[SegmentIO],
    known_pistes: set[int],
    takes_from: Mapping[int, int | None],
    own_segments: set[int],
) -> list[dict]:
    """What is refused in one day's skeleton (spec floor-day-skeleton, The
    skeleton is validated where it is saved)."""
    out: list[dict] = []
    start, end = _minutes(day_start), _minutes(day_end)
    for j, segment in enumerate(segments):
        at = f"{prefix}.segments.{j}"
        if segment.id is not None and segment.id not in own_segments:
            out.append({"field": f"{at}.id", "code": "not_found"})
        if segment.fixed is not None and (segment.min is not None or segment.max is not None):
            out.append({"field": f"{at}.fixed", "code": "fixed_and_range"})
        if segment.min is not None and segment.max is not None and segment.min > segment.max:
            out.append({"field": f"{at}.max", "code": "min_above_max"})
        lower = segment.fixed or segment.min or 0
        if (segment.window_start is None) != (segment.window_end is None):
            out.append({"field": f"{at}.window_end", "code": "window_incomplete"})
        elif segment.window_start is not None and segment.window_end is not None:
            w0, w1 = _minutes(segment.window_start), _minutes(segment.window_end)
            if w0 >= w1:
                out.append({"field": f"{at}.window_end", "code": "end_not_after_start"})
            elif w0 < start or w1 > end:
                out.append({"field": f"{at}.window_start", "code": "window_outside_day"})
            elif w1 - w0 < lower:
                out.append({"field": f"{at}.window_end", "code": "window_too_short"})
        if not _keeps_lanes(segment):
            # a ceremony or a break: nothing fences in it, so it needs a length
            if segment.fixed is None and segment.min is None:
                out.append({"field": f"{at}.fixed", "code": "length_required"})
            continue
        if len(segment.lanes) == 1 and segment.lanes[0].name:
            out.append({"field": f"{at}.lanes.0.name", "code": "single_lane"})
        seen: dict[int, int] = {}
        for k, lane in enumerate(segment.lanes):
            here = f"{at}.lanes.{k}"
            if len(segment.lanes) > 1 and not lane.name:
                out.append({"field": f"{here}.name", "code": "required"})
            if lane.items and not any(not p.reserve for p in lane.pistes):
                out.append({"field": f"{here}.pistes", "code": "no_piste"})
            for m, piste in enumerate(lane.pistes):
                if piste.piste_id not in known_pistes:
                    out.append({"field": f"{here}.pistes.{m}", "code": "unknown_piste"})
                elif piste.piste_id in seen:
                    code = "shared_piste" if seen[piste.piste_id] != k else "duplicate"
                    out.append({"field": f"{here}.pistes.{m}", "code": code})
                seen.setdefault(piste.piste_id, k)
            listed: set[tuple[int, str]] = set()
            for m, item in enumerate(lane.items):
                field = f"{here}.items.{m}"
                if item.discipline_id not in takes_from:
                    out.append({"field": field, "code": "unknown_discipline"})
                elif item.item == "pools" and takes_from[item.discipline_id] is not None:
                    out.append({"field": field, "code": "takes_over"})
                elif (item.discipline_id, item.item) in listed:
                    out.append({"field": field, "code": "duplicate"})
                listed.add((item.discipline_id, item.item))
    return out


# ------------------------------------------------------------ writing


def write(
    session: Session,
    day: FloorDay,
    segments: Sequence[SegmentIO],
    stored: Mapping[int, FloorSegment],
) -> None:
    """Write a day's segments in order. A segment sent with its id keeps it,
    so a plan's record of it still finds it; its lanes are written afresh.
    Segments no day keeps are the caller's to delete first."""
    for ordinal, segment in enumerate(segments, start=1):
        found = stored.get(segment.id) if segment.id is not None else None
        row = found or FloorSegment()
        row.day_id = day.id
        row.ordinal = ordinal
        row.name = segment.name
        row.fixed_min = segment.fixed
        row.min_min = segment.min
        row.max_min = segment.max
        row.window_start = (
            time.fromisoformat(segment.window_start) if segment.window_start else None
        )
        row.window_end = time.fromisoformat(segment.window_end) if segment.window_end else None
        session.add(row)
        session.flush()
        session.execute(delete(FloorSegmentLane).where(FloorSegmentLane.segment_id == row.id))
        if not _keeps_lanes(segment):
            continue
        for number, lane in enumerate(segment.lanes, start=1):
            lane_row = FloorSegmentLane(
                segment_id=row.id,
                ordinal=number,
                name=lane.name if len(segment.lanes) > 1 else None,
            )
            session.add(lane_row)
            session.flush()
            for piste in {p.piste_id: p for p in lane.pistes}.values():
                session.add(
                    FloorLanePiste(
                        lane_id=lane_row.id, piste_id=piste.piste_id, reserve=piste.reserve
                    )
                )
            for d, item in {(i.discipline_id, i.item) for i in lane.items}:
                session.add(FloorLaneItem(lane_id=lane_row.id, discipline_id=d, item=item))
    session.flush()


def stored_segments(session: Session, tid: int) -> dict[int, FloorSegment]:
    return {
        row.id: row
        for row in session.scalars(
            select(FloorSegment)
            .join(FloorDay, FloorDay.id == FloorSegment.day_id)
            .where(FloorDay.tournament_id == tid)
        )
    }


# ------------------------------------------------------------ what it leaves open


@dataclass(frozen=True, order=True)
class Position:
    """Where a segment stands: day, then skeleton order."""

    day: int
    ordinal: int


def listings(
    days: Sequence[tuple[int, Sequence[SegmentView]]],
) -> dict[tuple[int, SkeletonItem], list[Position]]:
    """Each item's listings, in day and skeleton order. `days` is (day
    index, its segments)."""
    out: dict[tuple[int, SkeletonItem], list[Position]] = {}
    for index, segments in days:
        for segment in segments:
            for lane in segment.lanes:
                for listed in lane.items:
                    out.setdefault(listed, []).append(Position(index, segment.ordinal))
    return out


def missing(
    days: Sequence[tuple[int, Sequence[SegmentView]]],
    disciplines: Sequence[int],
    takes_from: Mapping[int, int | None],
) -> list[str]:
    """An item listed nowhere, an item whose last listing precedes the first
    listing of what it follows, and a lane with items but no regular piste."""
    found = listings(days)
    out: list[str] = []
    for d in disciplines:
        source = takes_from.get(d)
        for item in items_of(d, source):
            if not found.get((d, item)):
                out.append(f"item:{d}:{item}")
        follows: dict[SkeletonItem, tuple[int, SkeletonItem]] = {
            "elim": (source, "pools") if source is not None else (d, "pools"),
            "finals": (d, "elim"),
        }
        for item, before in follows.items():
            mine, theirs = found.get((d, item)), found.get(before)
            if mine and theirs and mine[-1] < theirs[0]:
                out.append(f"order:{d}:{item}")
    for _, segments in days:
        for segment in segments:
            if any(lane.items and not lane.regular for lane in segment.lanes):
                out.append(f"pistes:{segment.id}")
    return out


def held(days: Mapping[int, Sequence[SegmentView]]) -> dict[int, frozenset[int]]:
    """Discipline id → the day ids whose skeleton lists one of its items."""
    out: dict[int, set[int]] = {}
    for day_id, segments in days.items():
        for segment in segments:
            for lane in segment.lanes:
                for d, _ in lane.items:
                    out.setdefault(d, set()).add(day_id)
    return {d: frozenset(found) for d, found in out.items()}


def piste_uses(session: Session, tid: int) -> dict[int, list[tuple[date, str, str | None, bool]]]:
    """Piste id → where it is used: (date, segment, lane, reserve)."""
    rows = session.execute(
        select(
            FloorLanePiste.piste_id,
            FloorDay.date,
            FloorSegment.name,
            FloorSegmentLane.name,
            FloorLanePiste.reserve,
        )
        .join(FloorSegmentLane, FloorSegmentLane.id == FloorLanePiste.lane_id)
        .join(FloorSegment, FloorSegment.id == FloorSegmentLane.segment_id)
        .join(FloorDay, FloorDay.id == FloorSegment.day_id)
        .where(FloorDay.tournament_id == tid)
        .order_by(FloorDay.date, FloorSegment.ordinal, FloorSegmentLane.ordinal)
    ).tuples()
    out: dict[int, list[tuple[date, str, str | None, bool]]] = {}
    for piste_id, when, segment, lane, reserve in rows:
        out.setdefault(piste_id, []).append((when, segment, lane, reserve))
    return out

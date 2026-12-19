"""Board's replay: sources + rules → standings and persons (design add-board D4, D5).

A pure function of its inputs, as Office's replay is. Nothing here reads the
database; `load` in `app.board.store` gathers what it needs.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from app.hr_index import fold, name_key

# rule kinds, both under phase `board`
PERSON_FIELD = "board_person_field"
ORDER = "board_order"
KINDS = (PERSON_FIELD, ORDER)

PERSON_FIELDS = ("name", "club", "nationality", "hr_id")
ORDER_OPS = ("place", "share", "unplace", "add")

# a team's key lives apart from people's, so a team named like a person is not them
TEAM_PREFIX = "team:"


def person_key(name: str, team: bool = False) -> str:
    """The name folded, its words sorted: "Novák Jan" and "Jan Novák" are one
    person (design add-board D4). Computed from a source's name, never from a
    corrected one."""
    key = " ".join(name_key(name))
    return f"{TEAM_PREFIX}{key}" if team else key


def order_target(slug: str, key: str) -> str:
    return f"{slug}:{key}"


def split_order_target(target: str) -> tuple[str, str]:
    slug, _, key = target.partition(":")
    return slug, key


@dataclass(frozen=True)
class RuleView:
    """What replay needs of a rule: no session, no ORM."""

    id: int
    kind: str
    target: str
    payload: dict[str, Any]


@dataclass
class Entry:
    key: str
    source_name: str
    name: str
    club: str | None
    nationality: str | None
    hr_id: int | None
    members: list[dict[str, Any]] | None
    shares: bool = False
    place: int | None = None
    # the `add` rule that brought the row, where a hand brought it
    added_by: int | None = None


@dataclass
class DisciplineStanding:
    slug: str
    team: bool
    has_source: bool
    placed: list[Entry] = field(default_factory=list)
    unplaced: list[Entry] = field(default_factory=list)
    order_rules: int = 0


@dataclass
class Person:
    key: str
    team: bool
    source_names: list[str]
    disciplines: list[str]
    # per field, every value the person's rows carry after the rules; more
    # than one where sources disagree and no rule settled it
    values: dict[str, list[Any]]
    corrected: list[str]


@dataclass
class Board:
    standings: dict[str, DisciplineStanding]
    persons: list[Person]
    orphaned: list[RuleView]


def _entry(row: Mapping[str, Any], team: bool) -> Entry:
    name = str(row.get("name") or "")
    return Entry(
        key=person_key(name, team),
        source_name=name,
        name=name,
        club=row.get("club") or None,
        nationality=row.get("nationality") or None,
        hr_id=row.get("hr_id"),
        members=row.get("members"),
    )


def _seed(rows: Sequence[Mapping[str, Any]], team: bool) -> tuple[list[Entry], list[Entry]]:
    """A source's rows as a placed list and an unplaced set: equal places
    share, a place-less row is unplaced (design add-board D5)."""
    placed: list[tuple[int, int, Entry]] = []
    unplaced: list[Entry] = []
    for index, row in enumerate(rows):
        entry = _entry(row, team)
        place = row.get("place")
        if isinstance(place, int):
            placed.append((place, index, entry))
        else:
            unplaced.append(entry)
    placed.sort(key=lambda item: (item[0], item[1]))
    ordered: list[Entry] = []
    previous: int | None = None
    for place, _index, entry in placed:
        entry.shares = previous is not None and place == previous
        ordered.append(entry)
        previous = place
    return ordered, unplaced


def _take(standing: DisciplineStanding, key: str) -> Entry | None:
    """Remove a row wherever it stands. A row heading a shared place hands the
    head to the row after it, which otherwise would share the place above."""
    for index, entry in enumerate(standing.placed):
        if entry.key == key:
            standing.placed.pop(index)
            if not entry.shares and index < len(standing.placed):
                standing.placed[index].shares = False
            return entry
    for index, entry in enumerate(standing.unplaced):
        if entry.key == key:
            return standing.unplaced.pop(index)
    return None


def _apply_order(standing: DisciplineStanding, rule: RuleView, key: str) -> None:
    op = rule.payload.get("op")
    if op == "add":
        if any(e.key == key for e in (*standing.placed, *standing.unplaced)):
            return  # the source has them now; the hand-added row is inert
        entry = _entry(rule.payload, standing.team)
        entry.added_by = rule.id
        standing.unplaced.append(entry)
        return
    if op == "place":
        entry = _take(standing, key)
        if entry is None:
            return
        position = int(rule.payload.get("position", len(standing.placed) + 1))
        index = max(0, min(position - 1, len(standing.placed)))
        entry.shares = False
        # dropped into a shared place, it breaks the sharing there rather
        # than joining it: the row after it starts a place of its own
        if index < len(standing.placed):
            standing.placed[index].shares = False
        standing.placed.insert(index, entry)
        return
    if op == "share":
        for index, entry in enumerate(standing.placed):
            if entry.key == key:
                entry.shares = bool(rule.payload.get("on")) and index > 0
        return
    if op == "unplace":
        entry = _take(standing, key)
        if entry is not None:
            entry.shares = False
            standing.unplaced.append(entry)


def _apply_person(entry: Entry, payload: dict[str, Any]) -> None:
    name = payload.get("field")
    value = payload.get("value")
    if name == "hr_id":
        entry.hr_id = value if isinstance(value, int) else None
        hr_name = payload.get("hr_name")
        if entry.hr_id is not None and isinstance(hr_name, str) and hr_name:
            entry.name = hr_name
    elif name == "name":
        entry.name = str(value or "") or entry.source_name
    elif name == "club":
        entry.club = value or None
    elif name == "nationality":
        entry.nationality = value or None


def number(placed: list[Entry]) -> None:
    """Standard competition ranking: 1, 2, 3, 3, 5."""
    for index, entry in enumerate(placed):
        previous = placed[index - 1].place if index > 0 else None
        entry.place = previous if entry.shares and previous is not None else index + 1


def sort_key(entry: Entry) -> str:
    return fold(entry.name)


def replay(
    sources: Mapping[str, Sequence[Mapping[str, Any]] | None],
    teams: Mapping[str, bool],
    rules: list[RuleView],
) -> Board:
    """`sources` maps every discipline slug, in the tournament's order, to the
    rows of its current source, or None where it has none. Rules are Board's
    live ones in creation order."""
    standings: dict[str, DisciplineStanding] = {}
    for slug, rows in sources.items():
        team = teams.get(slug, False)
        standing = DisciplineStanding(slug=slug, team=team, has_source=rows is not None)
        standing.placed, standing.unplaced = _seed(rows or [], team)
        standings[slug] = standing

    person_rules: list[RuleView] = []
    for rule in rules:
        if rule.kind == PERSON_FIELD:
            person_rules.append(rule)
            continue
        if rule.kind != ORDER:
            continue
        slug, key = split_order_target(rule.target)
        standing = standings.get(slug)
        if standing is None:
            continue
        standing.order_rules += 1
        _apply_order(standing, rule, key)

    by_key: dict[str, list[tuple[str, Entry]]] = {}
    for slug, standing in standings.items():
        for entry in (*standing.placed, *standing.unplaced):
            by_key.setdefault(entry.key, []).append((slug, entry))

    corrected: dict[str, list[str]] = {}
    orphaned: list[RuleView] = []
    for rule in person_rules:
        rows = by_key.get(rule.target)
        if not rows:
            orphaned.append(rule)
            continue
        for _slug, entry in rows:
            _apply_person(entry, rule.payload)
        fields = corrected.setdefault(rule.target, [])
        name = str(rule.payload.get("field"))
        if name not in fields:
            fields.append(name)
        if name == "hr_id" and "name" not in fields and rule.payload.get("hr_name"):
            fields.append("name")

    for standing in standings.values():
        number(standing.placed)
        standing.unplaced.sort(key=sort_key)

    persons: list[Person] = []
    for key, rows in by_key.items():
        values: dict[str, list[Any]] = {name: [] for name in PERSON_FIELDS}
        names: list[str] = []
        for _slug, entry in rows:
            for name in PERSON_FIELDS:
                value = getattr(entry, name)
                if value not in values[name]:
                    values[name].append(value)
            if entry.source_name not in names:
                names.append(entry.source_name)
        persons.append(
            Person(
                key=key,
                team=key.startswith(TEAM_PREFIX),
                source_names=names,
                disciplines=[slug for slug, _entry in rows],
                values=values,
                corrected=corrected.get(key, []),
            )
        )
    persons.sort(key=lambda person: fold(str(person.values["name"][0] or "")))
    return Board(standings=standings, persons=persons, orphaned=orphaned)

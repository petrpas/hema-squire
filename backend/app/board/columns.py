"""Recognising an uploaded standing's columns by what they hold (design add-board D7).

No LLM. A column's content decides its role; its heading only breaks a tie
between roles the content fits equally, so a column of country codes headed
"Klub" is still nationality. The organizer confirms or corrects the guess in a
preview before anything is stored.
"""

import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Literal

from fastapi import HTTPException

from app.board.standing import person_key
from app.hr_index import country_code, fold

Role = Literal["place", "name", "first_name", "last_name", "club", "nationality", "hr_id", "ignore"]
ROLES: tuple[Role, ...] = (
    "place",
    "name",
    "first_name",
    "last_name",
    "club",
    "nationality",
    "hr_id",
    "ignore",
)

# A whole number may arrive as "3.0": an XLSX cell holds a number as a float
# (a Google Sheet exports every one so) and `importer.read_table` passes it on
# as its str(). It is read here rather than there, because Office's import and
# the bank statements fingerprint those strings.
_WHOLE = r"(\d{1,%d})(?:\.0+)?"
# "3", "3.", "3=", "3.0" — a place as tables write one
_PLACE = re.compile(r"^\s*" + _WHOLE % 4 + r"\s*[.=]?\s*$")
_INT = re.compile(r"^\s*" + _WHOLE % 7 + r"\s*$")

# folded heading words, consulted only to break a tie
_HINTS: dict[str, tuple[str, ...]] = {
    "place": ("misto", "poradi", "place", "rank", "platz", "pos", "umisteni", "#"),
    "name": ("jmeno", "name", "sermir", "fencer", "fighter", "ucastnik", "participant"),
    "first_name": ("krestni", "first", "given", "vorname"),
    "last_name": ("prijmeni", "last", "surname", "nachname", "family"),
    "club": ("klub", "club", "verein", "oddil", "skola", "school", "tym", "team"),
    "nationality": ("zeme", "stat", "narodnost", "country", "nation", "land", "nat"),
    "hr_id": ("hr", "hemaratings", "rating"),
}

# words a club's name tends to carry and a person's does not
_CLUB_WORDS = (
    "hema",
    "club",
    "klub",
    "serm",
    "fencing",
    "fecht",
    "schola",
    "school",
    "skola",
    "academy",
    "akademie",
    "sword",
    "gilde",
    "verein",
    "sala",
    "z.s",
    "o.s",
    "team",
    "historic",
)


@dataclass
class Column:
    header: str
    role: Role
    samples: list[str]


def _hint(header: str, role: str) -> bool:
    folded = fold(header)
    words = re.split(r"[^a-z0-9#]+", folded)
    return any(hint in words or (len(hint) > 3 and hint in folded) for hint in _HINTS[role])


def _values(rows: list[dict[str, str]], header: str) -> list[str]:
    return [row.get(header, "").strip() for row in rows]


def _share(values: list[str], test) -> float:
    filled = [v for v in values if v]
    return sum(1 for v in filled if test(v)) / len(filled) if filled else 0.0


def _unique(values: list[str]) -> float:
    filled = [fold(v) for v in values if v]
    return len(set(filled)) / len(filled) if filled else 0.0


def _place_like(values: list[str], count: int) -> bool:
    if _share(values, lambda v: _PLACE.match(v) is not None) < 0.9:
        return False
    numbers = [int(m.group(1)) for v in values if (m := _PLACE.match(v))]
    if not numbers or min(numbers) > 2 or max(numbers) > count:
        return False
    rises = sum(1 for a, b in zip(numbers, numbers[1:], strict=False) if b >= a)
    return rises >= 0.9 * max(1, len(numbers) - 1)


def _clubby(values: list[str]) -> float:
    return _share(values, lambda v: any(word in fold(v) for word in _CLUB_WORDS))


def guess(rows: list[dict[str, str]]) -> list[Column]:
    """Every column of the table with its proposed role and its first values."""
    headers = list(rows[0].keys()) if rows else []
    values = {header: _values(rows, header) for header in headers}
    roles: dict[str, Role] = {}

    def free(header: str) -> bool:
        return header not in roles

    def pick(role: Role, candidates: list[tuple[float, str]]) -> None:
        # ties broken by the heading, then by the column's position
        ranked = sorted(
            candidates,
            key=lambda c: (-c[0], not _hint(c[1], role), headers.index(c[1])),
        )
        if ranked:
            roles[ranked[0][1]] = role

    def filled(header: str) -> bool:
        return any(values[header])

    pick(
        "place",
        [(1.0, h) for h in headers if filled(h) and _place_like(values[h], len(rows))],
    )
    pick(
        "nationality",
        [
            (share, h)
            for h in headers
            if free(h) and filled(h)
            if (share := _share(values[h], lambda v: country_code(v) is not None)) >= 0.7
        ],
    )
    pick(
        "hr_id",
        [
            (1.0, h)
            for h in headers
            if free(h)
            and filled(h)
            and _share(values[h], lambda v: _INT.match(v) is not None) >= 0.9
        ],
    )

    def textual(h: str) -> bool:
        return (
            free(h)
            and filled(h)
            and _share(values[h], lambda v: _INT.match(v) is None and country_code(v) is None)
            >= 0.9
        )

    def words(h: str) -> float:
        return _share(values[h], lambda v: len(v.split()) >= 2)

    def single(h: str) -> float:
        return _share(values[h], lambda v: len(v.split()) == 1)

    names = [
        (_unique(values[h]) - _clubby(values[h]) + (0.2 if _hint(h, "name") else 0.0), h)
        for h in headers
        if textual(h) and words(h) >= 0.9 and _unique(values[h]) >= 0.8
    ]
    names = [(score, h) for score, h in names if not _hint(h, "club") or len(names) == 1]
    pick("name", names)

    if "name" not in roles.values():
        singles = [h for h in headers if textual(h) and single(h) >= 0.9]
        for left, right in zip(singles, singles[1:], strict=False):
            if headers.index(right) - headers.index(left) != 1:
                continue
            first, last = left, right
            if _hint(left, "last_name") or _hint(right, "first_name"):
                first, last = right, left
            roles[first] = "first_name"
            roles[last] = "last_name"
            break

    pick(
        "club",
        [
            (_clubby(values[h]) + (1 - _unique(values[h])) + (0.5 if _hint(h, "club") else 0.0), h)
            for h in headers
            if textual(h)
        ],
    )
    return [
        Column(
            header=h,
            role=roles.get(h, "ignore"),
            samples=[v for v in values[h][:5]],
        )
        for h in headers
    ]


def _place(text: str) -> int | None:
    match = _PLACE.match(text)
    return int(match.group(1)) if match else None


def _surname_last(name: str) -> str:
    words = name.split()
    return " ".join([*words[1:], words[0]]) if len(words) > 1 else name


def rows_for(
    rows: list[dict[str, str]],
    # as the organizer sent them: a role is checked here, not trusted
    roles: Mapping[str, str],
    surname_first: bool,
    team: bool,
) -> list[dict[str, Any]]:
    """The table's rows as a Board source, under the roles the organizer
    confirmed. Refused without a name, and where two rows are one person
    (spec board-sources, A table is loaded only through its preview)."""
    by_role: dict[str, str] = {}
    for header, role in roles.items():
        if role not in ROLES:
            raise HTTPException(status_code=422, detail="unknown_role")
        if role != "ignore":
            if role in by_role:
                raise HTTPException(status_code=422, detail="role_twice")
            by_role[role] = header
    has_name = "name" in by_role or ("first_name" in by_role and "last_name" in by_role)
    if not has_name:
        raise HTTPException(status_code=422, detail="no_name_column")

    out: list[dict[str, Any]] = []
    seen: dict[str, int] = {}
    for index, row in enumerate(rows):

        def cell(role: str, row: dict[str, str] = row) -> str:
            header = by_role.get(role)
            return row.get(header, "").strip() if header else ""

        if "name" in by_role:
            name = " ".join(cell("name").split())
            if surname_first:
                name = _surname_last(name)
        else:
            name = " ".join(f"{cell('first_name')} {cell('last_name')}".split())
        if not name:
            continue
        line = index + 2  # the file's own line: its header is line 1
        key = person_key(name, team)
        if key in seen:
            raise HTTPException(
                status_code=422,
                detail={"code": "same_person_twice", "rows": [seen[key], line], "name": name},
            )
        seen[key] = line
        hr_match = _INT.match(cell("hr_id"))
        place: int | None
        if "place" in by_role:
            place = _place(cell("place"))
        else:
            place = len(out) + 1
        out.append(
            {
                "ref": f"line:{line}",
                "place": place,
                "name": name,
                "club": cell("club") or None,
                "nationality": cell("nationality") or None,
                "hr_id": int(hr_match.group(1)) if hr_match else None,
                "members": None,
            }
        )
    return out

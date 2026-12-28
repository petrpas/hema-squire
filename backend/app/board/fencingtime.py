"""Reading a Fencing Time tournament file (`.ftx4`) (design add-ftx4-board-source).

The format is undocumented and known from one real file, so this asks only for
the elements it uses and says which one is missing. Places are the ones Fencing
Time computed; nothing here works them out from pools or bouts.
"""

import re
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Literal
from xml.etree.ElementTree import Element, ParseError

from defusedxml import ElementTree

from app.hr_index import country_code

_NS = "{http://www.fencingtime.com}"

# "3", and "3T" for a tie
_PLACE = re.compile(r"\s*(\d{1,6})(?!\d)")

Reason = Literal["team", "not_final"]


class NotFencingTimeError(ValueError):
    """The file is not a Fencing Time tournament."""


class IncompleteFileError(ValueError):
    """A Fencing Time file without something the reader needs."""

    def __init__(self, missing: str) -> None:
        super().__init__(missing)
        self.missing = missing


@dataclass
class Event:
    guid: str
    name: str
    weapon: str
    gender: str
    start: datetime | None
    fencers: int
    # why it cannot be loaded; None where it can
    reason: Reason | None
    # Board's rows in the order of their places, the unplaced last
    rows: list[dict[str, Any]]

    @property
    def title(self) -> str:
        """The event's own name, else what Fencing Time calls it: "Mixed Epee"."""
        return self.name or f"{self.gender} {self.weapon}".strip()


def _path(*tags: str) -> str:
    return "/".join(f"{_NS}{tag}" for tag in tags)


def _text(element: Element, *tags: str) -> str:
    return " ".join((element.findtext(_path(*tags)) or "").split())


def _attribute(element: Element, name: str) -> str:
    value = element.get(name)
    if not value:
        raise IncompleteFileError(f"{element.tag.removeprefix(_NS)}/@{name}")
    return value


def _by_id(elements: list[Element]) -> dict[str, Element]:
    return {_attribute(element, "id"): element for element in elements}


def _find(elements: dict[str, Element], tag: str, key: str) -> Element:
    found = elements.get(key)
    if found is None:
        raise IncompleteFileError(f"{tag} {key}")
    return found


def _start(text: str) -> datetime | None:
    try:
        return datetime.fromisoformat(text)
    except ValueError:
        return None


def _place(text: str) -> int | None:
    match = _PLACE.match(text)
    return (int(match.group(1)) or None) if match else None


def _results(event: Element) -> list[Element] | None:
    """The event's final places, or None while they are not final. `Finished`
    on the results round itself reads False on a finished event, so only the
    rounds before it are asked (design D3)."""
    rounds = event.findall(_path("ArrayOfRound", "Round"))
    index = next((i for i, r in enumerate(rounds) if r.get("type") == "Results"), None)
    if index is None or any(_text(r, "Finished") != "True" for r in rounds[:index]):
        return None
    return rounds[index].findall(_path("ArrayOfRoundSeed", "RoundSeed")) or None


def _rows(
    event: Element,
    results: list[Element],
    fencers: dict[str, Element],
    clubs: dict[str, Element],
) -> list[dict[str, Any]]:
    competitors = _by_id(event.findall(_path("ArrayOfCompetitor", "Competitor")))
    rows: list[dict[str, Any]] = []
    for result in results:
        cid = _attribute(result, "cid")
        entry = _find(competitors, "Competitor", cid).find(
            _path("ArrayOfEventFencer", "EventFencer")
        )
        if entry is None:
            raise IncompleteFileError(f"Competitor {cid}/EventFencer")
        fencer_id = _attribute(entry, "id")
        fencer = _find(fencers, "Fencer", fencer_id)
        name = f"{_text(fencer, 'FirstName')} {_text(fencer, 'LastName')}".strip()
        if not name:
            raise IncompleteFileError(f"Fencer {fencer_id}/LastName")
        club_id = _text(entry, "Club1ID")
        club = _text(_find(clubs, "Club", club_id), "Name") if club_id not in ("", "0") else ""
        country = _text(entry, "Country") or _text(fencer, "Country")
        rows.append(
            {
                "ref": f"competitor:{cid}",
                "place": _place(result.text or ""),
                "name": name,
                "club": club or None,
                "nationality": country_code(country) or country or None,
                "hr_id": None,
                "members": None,
            }
        )
    rows.sort(key=lambda row: (row["place"] is None, row["place"] or 0))
    return rows


def read(data: bytes) -> list[Event]:
    """Every event of the file in the file's order: its rows where it can be
    loaded, the reason where it cannot."""
    try:
        root: Element = ElementTree.fromstring(data)
    except ParseError, ValueError, LookupError:
        # defusedxml's refusal of an entity declaration is a ValueError
        raise NotFencingTimeError from None
    if root.tag != f"{_NS}FencingTimeData":
        raise NotFencingTimeError
    clubs = _by_id(root.findall(_path("ExternalDatabase", "ArrayOfClub", "Club")))
    fencers = _by_id(root.findall(_path("ExternalDatabase", "ArrayOfFencer", "Fencer")))

    events: list[Event] = []
    for element in root.findall(_path("Tournament", "ArrayOfEvent", "Event")):
        reason: Reason | None = None
        rows: list[dict[str, Any]] = []
        if element.get("type") != "ind":
            reason = "team"
        elif (results := _results(element)) is None:
            reason = "not_final"
        else:
            rows = _rows(element, results, fencers, clubs)
        events.append(
            Event(
                guid=_attribute(element, "guid"),
                name=_text(element, "AltName"),
                weapon=_text(element, "Weapon"),
                gender=_text(element, "GenderMix"),
                start=_start(_text(element, "DateTime")),
                fencers=len(element.findall(_path("ArrayOfCompetitor", "Competitor"))),
                reason=reason,
                rows=rows,
            )
        )
    return events

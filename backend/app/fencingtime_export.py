"""Writing a tournament as a Fencing Time file (`.ftx4`) (spec
fencing-time-export; `app/board/fencingtime.py` is the reader).

The format is undocumented. The order of elements and the constant values are
those of files Fencing Time 4.7 has loaded, so neither is tidied here.
"""

import uuid
from collections import Counter
from collections.abc import Iterable, Mapping
from datetime import datetime, time, timedelta
from typing import Literal
from xml.etree.ElementTree import Element, SubElement, indent, tostring

from app import exporttables, hr_index
from app.models import Discipline, Tournament
from app.rules import Row

Weapon = Literal["Epee", "Foil", "Saber"]

_NAMESPACE = "http://www.fencingtime.com"
_AUTHORITY = "FTE-CZE"
_COUNTRY = "CZE"
_UNRANKED = 9999
_FIRST_START = time(9)

_FIE_LISTS = [
    ("FIE Senior", "FIE Sr"),
    ("FIE Junior", "FIE Jr"),
    ("FIE Cadet", "FIE Cdt"),
    ("FIE Veteran A", "FIE Vet A"),
    ("FIE Veteran B", "FIE Vet B"),
    ("FIE Veteran C", "FIE Vet C"),
]


class NobodyToExportError(ValueError):
    """No individual discipline lists anybody."""


def _clean(text: str | None) -> str:
    """One line of characters XML can carry."""
    kept = "".join(c if c.isprintable() else " " for c in text or "")
    return " ".join(kept.split())


def _guid() -> str:
    return str(uuid.uuid4())


def _add(parent: Element, fields: Iterable[tuple[str, object]]) -> None:
    for tag, value in fields:
        SubElement(parent, tag).text = None if value == "" else str(value)


def split_name(name: str) -> tuple[str, str]:
    """(first names, surname): the surname is the last word with the
    lower-case particles before it, "von Muster" (design D9)."""
    words = name.split()
    start = max(len(words) - 1, 0)
    while start > 1 and words[start - 1].islower():
        start -= 1
    return " ".join(words[:start]), " ".join(words[start:])


def default_weapon(discipline: Discipline) -> Weapon:
    """The Fencing Time weapon offered for a discipline (design D3)."""
    if discipline.weapon == "SA":
        return "Saber"
    return "Foil" if discipline.gender == "W" else "Epee"


def _above_line(rows: list[Row], tab: exporttables.Tab) -> list[Row]:
    """The seated rows, cut at the capacity where no queue does it, as
    `rosterOrder` in the console draws the line."""
    seated = [row for row in rows if tab.key in (row.get("disciplines") or [])]
    if len(seated) == len(rows) and tab.capacity is not None:
        return seated[: tab.capacity]
    return seated


def _seeded(rows: list[Row], slug: str) -> list[tuple[Row, int]]:
    """The rows in seeding order, each with its rank (design D5)."""

    def rating(row: Row) -> float | None:
        return (row.get("ratings") or {}).get(slug)

    rated = sorted(
        ((value, row) for row in rows if (value := rating(row)) is not None),
        key=lambda pair: -pair[0],
    )
    first: dict[float, int] = {}
    for place, (value, _) in enumerate(rated, 1):
        first.setdefault(value, place)
    return [(row, first[value]) for value, row in rated] + [
        (row, _UNRANKED) for row in rows if rating(row) is None
    ]


def export(
    tournament: Tournament,
    rows: list[Row],
    active: bool,
    weapons: Mapping[str, Weapon] | None = None,
) -> bytes:
    """The file for the replayed fencer table `rows`; `active` narrows its
    priced disciplines to the paid, `weapons` states an event's weapon by the discipline's slug.
    Raises `NobodyToExportError` where it would list nobody."""
    events: list[tuple[Discipline, list[Row]]] = []
    for discipline in exporttables.individual_disciplines(tournament):
        tab = exporttables.find_tab(tournament, exporttables.DISCIPLINE, discipline.slug)
        if tab is None:
            continue
        # the switch does not reach a free discipline, as on its tab
        everyone = tab.free or not active
        listed = [r for r in exporttables.table_rows(rows, tab) if everyone or r.get("paid")]
        if above := _above_line(listed, tab):
            events.append((discipline, above))
    if not events:
        raise NobodyToExportError

    people: dict[str, Row] = {}
    genders: dict[str, str] = {}
    for discipline, listed in events:
        for row in listed:
            people.setdefault(row["id"], row)
            if discipline.gender in ("W", "M"):
                genders[row["id"]] = "F" if discipline.gender == "W" else "M"
    fencer_ids = {row_id: number for number, row_id in enumerate(people, 1)}
    countries = {
        row_id: hr_index.sporting_code(row.get("nationality")) or ""
        for row_id, row in people.items()
    }

    # one club however its fencers spelled its capitals and accents
    club_names: dict[str, str] = {}
    club_countries: dict[str, Counter[str]] = {}
    club_of: dict[str, str] = {}
    for row_id, row in people.items():
        name = _clean(row.get("club"))
        if not name:
            continue
        key = hr_index.fold(name)
        club_of[row_id] = key
        club_names.setdefault(key, name)
        counted = club_countries.setdefault(key, Counter())
        if countries[row_id]:
            counted[countries[row_id]] += 1
    club_numbers = {key: number for number, key in enumerate(club_names, 1)}

    def club_id(row_id: str) -> int:
        return club_numbers[club_of[row_id]] if row_id in club_of else 0

    root = Element("FencingTimeData", xmlns=_NAMESPACE, version="4.6.0", ftversion="4.6.1.1811")
    database = SubElement(root, "ExternalDatabase", databaseID=_guid())
    clubs = SubElement(database, "ArrayOfClub")
    for key, name in club_names.items():
        common = club_countries[key].most_common(1)
        _add(
            SubElement(clubs, "Club", id=str(club_numbers[key])),
            [
                ("Name", name),
                ("Abbreviation", name.upper()),
                ("Location", ""),
                ("MemberNum", ""),
                ("Division", ""),
                ("Country", common[0][0] if common else ""),
                ("FredID", 0),
            ],
        )
    fencers = SubElement(database, "ArrayOfFencer")
    for row_id, row in people.items():
        first_name, surname = split_name(_clean(row.get("name")))
        _add(
            SubElement(fencers, "Fencer", id=str(fencer_ids[row_id])),
            [
                ("LastName", surname),
                ("FirstName", first_name),
                ("MiddleName", ""),
                ("Suffix", ""),
                ("Nickname", ""),
                ("Gender", genders.get(row_id, "")),
                ("Handedness", "R"),
                ("BirthDate", ""),
                ("BDVerified", False),
                ("FIEID", row.get("hr_id") or 0),
                ("ODFID", ""),
                ("PhotoURL", ""),
                ("RefExpires", ""),
                ("IwasClass", "None"),
                ("FredID", 0),
                ("Club1", club_id(row_id)),
                ("Club2", 0),
                ("Country", countries[row_id]),
                ("Division", ""),
                ("Region", 0),
                ("ArrayOfMembership", ""),
                ("ArrayOfWeaponRating", ""),
                ("ArrayOfRefereeRating", ""),
            ],
        )

    midnight = datetime.combine(tournament.date, time())
    body = SubElement(root, "Tournament", guid=_guid())
    _add(
        body,
        [
            ("Name", _clean(tournament.display_name)),
            ("Venue", ""),
            ("City", _clean(tournament.city)),
            ("Country", _COUNTRY),
            ("RegFee", 0),
            ("StartDate", midnight.isoformat()),
            ("EndDate", midnight.isoformat()),
            ("Authority", _AUTHORITY),
            ("ExternalID", 0),
            ("ExternalIDType", ""),
            ("GamesMode", False),
            ("BCChair", ""),
            ("BCStaff", ""),
            ("RefAssigners", ""),
            ("FIEObserver", ""),
            ("Notes", ""),
            ("NextQuickID", 1),
            ("EventVer", 7),
            ("RefereeVer", 0),
            ("LRSettings", 61),
            ("FTLiveUrl", ""),
            ("LiveStreamStrips", ""),
        ],
    )
    array = SubElement(body, "ArrayOfEvent")
    lists = SubElement(body, "ArrayOfPointList")
    rankings = SubElement(body, "ArrayOfRanking")
    for name, abbreviation in _FIE_LISTS:
        _add_list(lists, name, abbreviation)
    for index, (discipline, listed) in enumerate(events):
        weapon = (weapons or {}).get(discipline.slug) or default_weapon(discipline)
        point_list = f"HR {discipline.slug}"
        _add_list(lists, f"HEMA Ratings {_clean(discipline.name)}", point_list)
        seeded = _seeded(listed, discipline.slug)
        _add_event(
            array,
            index,
            discipline,
            weapon,
            datetime.combine(tournament.date, _FIRST_START) + timedelta(hours=index),
            point_list,
            [
                (fencer_ids[row["id"]], rank, club_id(row["id"]), countries[row["id"]])
                for row, rank in seeded
            ],
        )
        for row, rank in seeded:
            SubElement(
                rankings,
                "Ranking",
                fencerID=str(fencer_ids[row["id"]]),
                weapon=weapon,
                pointList=point_list,
            ).text = str(rank)
    _add(body, [("ArrayOfRegFee", ""), ("ArrayOfRegNote", ""), ("ArrayOfReferee", "")])
    feed = SubElement(SubElement(body, "ArrayOfFeed"), "Feed")
    _add(
        feed,
        [
            ("Name", "Default Feed"),
            ("OmittedItems", 33280),
            ("DisplayOptions", 83),
            ("AnnouncementMessage", ""),
            ("AnnouncementPriority", "High"),
            ("AnnouncementOffTime", midnight.isoformat()),
        ],
    )
    shown = SubElement(feed, "ArrayOfEvent")
    for index in range(len(events)):
        SubElement(shown, "Event", id=str(index + 1))
    _add(
        body,
        [
            ("ArrayOfODFMessageVersion", ""),
            ("ArrayOfCommunication", ""),
            ("ArrayOfABCTeamResultsSet", ""),
        ],
    )

    indent(root)
    text = '<?xml version="1.0" encoding="utf-8"?>\n' + tostring(root, encoding="unicode")
    return text.replace("\n", "\r\n").encode("utf-8-sig")


def _add_list(lists: Element, name: str, abbreviation: str) -> None:
    _add(
        SubElement(lists, "PointList"),
        [("Name", name), ("Abbreviation", abbreviation), ("EventIDForRank", 0)],
    )


def _add_event(
    array: Element,
    index: int,
    discipline: Discipline,
    weapon: Weapon,
    start: datetime,
    point_list: str,
    # (fencer id, rank, club id, country), in seeding order
    entries: list[tuple[int, int, int, str]],
) -> None:
    event = SubElement(array, "Event", id=str(index + 1), guid=_guid(), type="ind")
    _add(
        event,
        [
            ("PublishOnLR", False),
            ("CompVer", 4),
            ("RoundVer", 0),
            ("DispIndex", index),
            ("DateTime", start.isoformat()),
            ("FinishTime", ""),
            ("EntryFee", 0),
            ("Weapon", weapon),
            ("GenderMix", "Mixed"),
            ("Wheelchair", "None"),
            ("AgeLimit", ""),
            ("ScratchExcluded", True),
            ("Championship", False),
            ("FIEType", "None"),
            ("AflRules", False),
            ("Notes", ""),
            ("AltName", _clean(discipline.name) or discipline.slug),
            ("OperatorName", ""),
            ("AssignerName", ""),
            ("PrelimSchedule", ""),
            ("AutoTimeMark", True),
            ("Level", "Open"),
            ("Region", 0),
            ("DidManualSeeding", False),
            ("QualRuleID", 0),
            ("AutoFormat", False),
            ("SeasonYearOffset", 0),
            ("BirthYearOnly", False),
            ("FormatID", ""),
            ("PBlackRule", False),
            ("PostStartCheckIn", False),
            ("PausePublish", False),
            ("ExternalID", ""),
        ],
    )
    _add(
        SubElement(event, "SeedStrategy", type="SeedByRank"),
        [
            ("PointList1", point_list),
            ("PointList2", ""),
            ("NumProt", 0),
            ("SeedFromEventID", ""),
            ("SeedFromEventID2", ""),
        ],
    )
    _add(event, [("ArrayOfTimeMark", ""), ("ArrayOfAthleteNote", ""), ("ArrayOfFIEChange", "")])
    competitors = SubElement(event, "ArrayOfCompetitor")
    for number, (fencer_id, rank, club_id, country) in enumerate(entries, 1):
        competitor = SubElement(competitors, "Competitor", type="ind", id=str(number), guid=_guid())
        _add(
            competitor,
            [
                ("EventFeePaid", 0),
                ("CheckInState", "Absent"),
                ("PSCheckInState", "Absent"),
                ("PreQualified", False),
                ("FencerVer", 0),
                ("MemAuth", _AUTHORITY),
                ("MaskNum", ""),
            ],
        )
        _add(
            SubElement(
                SubElement(competitor, "ArrayOfEventFencer"),
                "EventFencer",
                id=str(fencer_id),
                guid=_guid(),
            ),
            [
                ("WeaponRating", ""),
                ("Rank1", rank),
                ("Rank2", 0),
                ("Club1ID", club_id),
                ("Club2ID", 0),
                ("Division", ""),
                ("Country", country),
                ("Weapon", ""),
            ],
        )
    registration = SubElement(
        SubElement(event, "ArrayOfRound"), "Round", type="Registration", num="0", guid=_guid()
    )
    _add(
        registration,
        [
            ("Finished", False),
            ("NumByes", 0),
            ("RandPairsStartSeed", 0),
            ("RandPairsEndSeed", 0),
            ("StartTime", datetime.combine(start.date(), time()).isoformat()),
            ("EndTime", ""),
            ("NextRoundStrips", ""),
            ("HoldUntil", "1900-01-01T00:00:00"),
            ("WasHeld", False),
        ],
    )
    seeds = SubElement(registration, "ArrayOfRoundSeed")
    # the competitors stand in seeding order, so each one's number is its seed
    for number in range(1, len(entries) + 1):
        SubElement(seeds, "RoundSeed", cid=str(number), actual=str(number)).text = str(number)
    _add(
        registration,
        [
            ("ArrayOfReferee", ""),
            ("ArrayOfInactiveReferee", ""),
            ("ArrayOfWDXCompetitor", ""),
            ("ArrayOfElimination", ""),
        ],
    )

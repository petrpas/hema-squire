"""The standings of every discipline as data (spec results-data-export).

One gathered value, two files: `gather` decides which rows and values there
are, the JSON is that value serialized, and `workbook` writes the same value
as XLSX, so the two cannot disagree (design D1). Not the public CSV, whose
gate is publication, nor the canonical export, which restores a tournament.
"""

import io
import re
from collections.abc import Collection, Iterable, Sequence

from openpyxl import Workbook
from openpyxl.styles import Font
from openpyxl.utils import get_column_letter

from app.board.printout import nationality
from app.board.resultscsv import classification
from app.board.schemas import (
    ResultsFileDisciplineOut,
    ResultsFileMemberOut,
    ResultsFileOut,
    ResultsFileRowOut,
    ResultsFileTournamentOut,
)
from app.board.standing import Board, Entry
from app.i18n import catalog
from app.models import DisciplineKind, Tournament

Cell = str | int | None

# the header words, by their keys under `board.print`, in column order
_FENCER_COLUMNS = ("no", "fencer", "nat", "club", "hr_id")
_TEAM_COLUMNS = ("no", "team", "members")
_MEMBER_COLUMNS = ("no", "team", "fencer", "nat", "club")

# a sheet's name, as Excel allows it (design D7)
SHEET_NAME_MAX = 31
_SHEET_FORBIDDEN = re.compile(r"[\[\]:*?/\\]")
# Excel keeps this name for itself
_SHEET_RESERVED = "history"

# whatever XML 1.0 has no way to write; one in a club would cost the whole file
_NOT_XML = re.compile("[^\t\n\r\u0020-\ud7ff\ue000-\ufffd\U00010000-\U0010ffff]")

_WIDTH_CAP = 60


def gather(tournament: Tournament, board: Board, published: Collection[int]) -> ResultsFileOut:
    """Every discipline with a placed row, in the tournament's order."""
    disciplines: list[ResultsFileDisciplineOut] = []
    for discipline in tournament.disciplines:
        placed = board.standings[discipline.slug].placed
        if not placed:
            continue
        team = discipline.kind is DisciplineKind.TEAM
        weapon, gender, material = classification(discipline)
        disciplines.append(
            ResultsFileDisciplineOut(
                slug=discipline.slug,
                name=discipline.name or None,
                weapon=weapon,
                gender=gender,
                material=material,
                team=team,
                published=discipline.id in published,
                standing=[_row(entry, team) for entry in placed],
            )
        )
    return ResultsFileOut(
        tournament=ResultsFileTournamentOut(
            slug=tournament.slug,
            name=tournament.display_name,
            date=tournament.date,
            city=tournament.city or None,
        ),
        disciplines=disciplines,
    )


def _row(entry: Entry, team: bool) -> ResultsFileRowOut:
    return ResultsFileRowOut(
        place=entry.place or 0,
        name=entry.name,
        club=entry.club or None,
        nationality=nationality(entry.nationality) or None,
        hr_id=None if team else entry.hr_id,
        members=[
            ResultsFileMemberOut(
                name=member.get("name") or None,
                club=member.get("club") or None,
                nationality=nationality(member.get("nationality")) or None,
            )
            for member in entry.members or []
        ]
        if team
        else None,
    )


def workbook(document: ResultsFileOut, locale: str | None) -> bytes:
    """The document as XLSX: a sheet per discipline, and right after a team
    discipline's a sheet of its fencers where any team has one (design D8)."""

    def words(keys: Iterable[str]) -> list[str]:
        return [catalog.translate(f"board.print.{key}", locale) for key in keys]

    (fencers_word,) = words(("fencers",))
    book = Workbook()
    for sheet in book.worksheets:
        book.remove(sheet)
    taken: set[str] = set()
    for discipline in document.disciplines:
        base = discipline.name or ""
        title = sheet_name(base, discipline.slug, taken)
        if not discipline.team:
            _sheet(
                book,
                title,
                words(_FENCER_COLUMNS),
                [[r.place, r.name, r.nationality, r.club, r.hr_id] for r in discipline.standing],
            )
            continue
        _sheet(
            book,
            title,
            words(_TEAM_COLUMNS),
            [
                [r.place, r.name, ", ".join(m.name for m in r.members or [] if m.name) or None]
                for r in discipline.standing
            ],
        )
        members: list[list[Cell]] = [
            [r.place, r.name, m.name, m.nationality, m.club]
            for r in discipline.standing
            for m in r.members or []
        ]
        if members:
            title = sheet_name(base, discipline.slug, taken, f" – {fencers_word}")
            _sheet(book, title, words(_MEMBER_COLUMNS), members)
    buffer = io.BytesIO()
    book.save(buffer)
    return buffer.getvalue()


def sheet_name(name: str, slug: str, taken: set[str], ending: str = "") -> str:
    """The discipline's name as a sheet may carry it, told apart from the names
    already in `taken`, which it joins. `ending` always survives: the name is
    cut to make room for it, and for the number of a repeated name."""
    base = _sheet_text(name) or _sheet_text(slug)
    number = 1
    while True:
        tail = ending if number == 1 else f" ({number}){ending}"
        # a cut may end on a space, or on an apostrophe Excel refuses there
        title = _cut(base, SHEET_NAME_MAX - len(tail)).rstrip(" '") + tail
        if title.casefold() not in taken and title.casefold() != _SHEET_RESERVED:
            taken.add(title.casefold())
            return title
        number += 1


def _sheet_text(text: str) -> str:
    cleaned = _SHEET_FORBIDDEN.sub("-", _NOT_XML.sub("", text))
    return " ".join(cleaned.split()).strip(" '")


def _cut(text: str, units: int) -> str:
    # Excel counts UTF-16 units, so a character outside the BMP is two
    return text.encode("utf-16-le")[: units * 2].decode("utf-16-le", errors="ignore")


def _sheet(
    book: Workbook, title: str, headers: Sequence[str], rows: Sequence[Sequence[Cell]]
) -> None:
    sheet = book.create_sheet(title)
    widths = [0] * len(headers)
    for row_number, row in enumerate([headers, *rows], start=1):
        for column, value in enumerate(row, start=1):
            if value is None:
                continue
            cell = sheet.cell(row=row_number, column=column)
            if isinstance(value, str):
                value = _NOT_XML.sub("", value)
                cell.value = value
                # text whatever it reads like: openpyxl would take a leading
                # "=" for a formula and "#N/A" for an error (design D6)
                cell.data_type = "s"
            else:
                cell.value = value
            if row_number == 1:
                cell.font = Font(bold=True)
            widths[column - 1] = max(widths[column - 1], len(str(value)))
    for column, width in enumerate(widths, start=1):
        sheet.column_dimensions[get_column_letter(column)].width = min(width + 2, _WIDTH_CAP)
    sheet.freeze_panes = "A2"

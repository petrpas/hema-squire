"""The export tables typeset to PDF or PNG (changes roster-print,
print-item-lists).

A list's rows arrive formatted, exactly as the Export tab shows them; this
module only leaves out the columns the list has no use for and typesets the
rest. The template reads them from `sys.inputs` as JSON, so no name or club
ever becomes Typst source (design roster-print D2), and the fonts it is set in
ship beside it, so the output does not depend on the host (design D3). It is
set in the face the caller chose for the tournament (`typstprint.face_for`).
"""

import json
from collections.abc import Sequence
from dataclasses import asdict, dataclass, field
from typing import Literal

from app import typstprint

_TEMPLATE = typstprint.TEMPLATES / "export_tables.typ"

RosterFormat = typstprint.PrintFormat


@dataclass(frozen=True)
class PrintedList:
    """A list of people, or of teams with their fighters.

    `columns` name the template's columns, one per cell of a row. `last_in` is
    the 1-based row the heavier rule falls under; `team_starts`, on a team
    list, the 0-based rows a team begins at."""

    title: str
    columns: list[str]
    headers: list[str]
    rows: list[list[str]]
    last_in: int
    kind: Literal["list", "team"] = "list"
    team_starts: list[int] = field(default_factory=list)

    def without(self, dropped: set[str]) -> PrintedList:
        """The list without the columns named, cells and headings alike."""
        kept = [i for i, column in enumerate(self.columns) if column not in dropped]
        return PrintedList(
            title=self.title,
            columns=[self.columns[i] for i in kept],
            headers=[self.headers[i] for i in kept],
            rows=[[row[i] for i in kept] for row in self.rows],
            last_in=self.last_in,
            kind=self.kind,
            team_starts=self.team_starts,
        )


@dataclass(frozen=True)
class PrintedBlock:
    header: list[str] | None
    rows: list[list[str]]


@dataclass(frozen=True)
class PrintedFigures:
    """The summary or the revenue: tables of figures one under another."""

    title: str
    blocks: list[PrintedBlock]
    kind: Literal["figures"] = "figures"


def render(
    tables: Sequence[PrintedList | PrintedFigures],
    fmt: RosterFormat,
    face: typstprint.PrintFace,
) -> bytes:
    """The tables as one document of `fmt`, each starting a page of its own.

    A PDF is set on A4 pages, a table's header row repeated on each, since it
    is printed; a PNG on one page as tall as its content, so it is one image
    however long the list. A PNG is of one table: the first page is what is
    returned."""
    document = json.dumps(
        {
            "tables": [asdict(table) for table in tables],
            "paper": "a4" if fmt == "pdf" else "long",
            "font": face,
        }
    )
    return typstprint.compile_pages(_TEMPLATE, fmt, {"document": document})[0]

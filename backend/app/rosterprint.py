"""A discipline roster typeset to PDF or PNG (change roster-print).

The rows arrive formatted, exactly as the Export tab shows them; this module
only typesets them. The template reads them from `sys.inputs` as JSON, so no
name or club ever becomes Typst source (design D2), and the fonts it is set in
ship beside it, so the output does not depend on the host (design D3). It is
set in the face the caller chose for the tournament (`typstprint.face_for`).
"""

import json
from typing import Literal

from app import typstprint

_TEMPLATES = {
    "discipline": typstprint.TEMPLATES / "discipline_roster.typ",
    "team": typstprint.TEMPLATES / "team_roster.typ",
}

RosterFormat = typstprint.PrintFormat
# an individual discipline's seven columns, or a team discipline's flat eight
# (design team-export-layouts D1)
RosterTemplate = Literal["discipline", "team"]


def render(
    title: str,
    headers: list[str],
    rows: list[list[str]],
    last_in: int,
    fmt: RosterFormat,
    face: typstprint.PrintFace,
    template: RosterTemplate = "discipline",
    team_starts: list[int] | None = None,
) -> bytes:
    """The roster as one document of `fmt`.

    `last_in` is the 1-based row the heavier rule falls under; `team_starts`,
    on a team roster, the 0-based rows a team begins at. A PDF is set on A4
    pages, its header row repeated on each, since it is printed; a PNG on one
    page as tall as its content, so it is one image however long the roster.
    Should the binding still split a PNG, the first page is what is
    returned."""
    roster = json.dumps(
        {
            "title": title,
            "headers": headers,
            "rows": rows,
            "last_in": last_in,
            "team_starts": team_starts or [],
            "paper": "a4" if fmt == "pdf" else "long",
            "font": face,
        }
    )
    pages = typstprint.compile_pages(_TEMPLATES[template], fmt, {"roster": roster})
    return pages[0]

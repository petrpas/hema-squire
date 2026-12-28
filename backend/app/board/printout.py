"""A discipline's standing typeset to PDF and PNG (spec results-print).

The rows are the standing's placed entries, built here from the replayed board
rather than sent by the client (design D1). Python decides how they divide into
pages and images (design D3); the template only sets each part.
"""

import json
from collections.abc import Sequence

from app import typstprint
from app.board.standing import Entry
from app.hr_index import country_code

_TEMPLATES = {
    False: typstprint.TEMPLATES / "results.typ",
    True: typstprint.TEMPLATES / "team_results.typ",
}

PrintFormat = typstprint.PrintFormat

# owner decisions, 2026-12-19: 35 rows to a printed A4 page; a posted image
# holds at most 50, and a longer standing splits into equal images
PDF_ROWS_PER_PAGE = 35
PNG_MAX_ROWS = 50
# a team is two lines, its name and its members, so fewer stand on a page:
# 16 to an A4 page, at most 20 to an image (owner, 2026-12-19)
PDF_TEAMS_PER_PAGE = 16
PNG_MAX_TEAMS = 20
# the places whose No. and Fencer print in bold, as the public results draw them
TOP_PLACES = 4

ResultRow = list[str]


def split[T](rows: Sequence[T], fmt: PrintFormat, team: bool = False) -> list[list[T]]:
    """The rows as the parts the printout sets, each on a page of its own.

    A PDF takes consecutive parts of 35 (16 teams), the last holding the rest.
    A PNG takes the fewest parts of at most 50 (20 teams), equal within one
    row, the earlier parts holding the extra rows: 71 rows are 36 + 35, not
    50 + 21."""
    if not rows:
        return []
    if fmt == "pdf":
        per_page = PDF_TEAMS_PER_PAGE if team else PDF_ROWS_PER_PAGE
        return [list(rows[start : start + per_page]) for start in range(0, len(rows), per_page)]
    count = -(-len(rows) // (PNG_MAX_TEAMS if team else PNG_MAX_ROWS))
    size, extra = divmod(len(rows), count)
    parts: list[list[T]] = []
    start = 0
    for index in range(count):
        end = start + size + (1 if index < extra else 0)
        parts.append(list(rows[start:end]))
        start = end
    return parts


def nationality(value: str | None) -> str:
    """The two-letter code where a country is read from it, else as written."""
    if not value:
        return ""
    return country_code(value) or value


def result_row(entry: Entry) -> ResultRow:
    """One placed fencer as No., Fencer, Nat. and Club (design D4)."""
    return [
        str(entry.place) if entry.place is not None else "",
        entry.name,
        nationality(entry.nationality),
        entry.club or "",
    ]


def team_row(entry: Entry) -> ResultRow:
    """One placed team as its place, its name and its members' names joined by
    commas, empty where the source carried none. No nationality, no club."""
    members = ", ".join(str(member.get("name") or "") for member in entry.members or [])
    return [str(entry.place) if entry.place is not None else "", entry.name, members]


def render(
    heading: tuple[str, str, str],
    headers: list[str],
    rows: list[ResultRow],
    fmt: PrintFormat,
    face: typstprint.PrintFace,
    team: bool = False,
) -> list[bytes]:
    """The printout as files of `fmt`: one PDF holding every page, or one PNG
    per part. `heading` is the tournament, "Final Standings" and the discipline, in
    the order they stand left to right. A team discipline's rows are
    `team_row`s, set by its own template, which has no columns and so no
    `headers`."""
    left, centre, right = heading
    results = json.dumps(
        {
            "left": left,
            "centre": centre,
            "right": right,
            "headers": headers,
            "top_place": TOP_PLACES,
            "parts": split(rows, fmt, team),
            "paper": "a4" if fmt == "pdf" else "long",
            "font": face,
        }
    )
    return typstprint.compile_pages(_TEMPLATES[team], fmt, {"results": results})

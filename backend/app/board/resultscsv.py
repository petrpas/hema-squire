"""A tournament's published results as one CSV (spec board-publication, The
published results are also one CSV per tournament).

Neutral on purpose: it states what Squire knows and leaves any ladder's
divisions, country rules and event IDs to the reader (design add-results-csv D1).
The rows are `public_results`' rows flattened, so the gate and the
published-and-placed rules are inherited, never restated (D3).
"""

import csv
import io
from urllib.parse import quote

from app import taxonomy
from app.board.schemas import ResultsOut
from app.config import settings
from app.models import Discipline, Tournament

HEADER = (
    "tournament",
    "date",
    "city",
    "discipline",
    "weapon",
    "gender",
    "material",
    "place",
    "name",
    "club",
    "nationality",
    "hr_id",
    "results_link",
)

# a spreadsheet evaluates a cell starting with one of these (OWASP CSV
# injection); the file is public and its names come from uploaded tables (D7)
_FORMULA_LEADS = ("=", "+", "-", "@", "\t", "\r")


def _text(value: str | None) -> str:
    if not value:
        return ""
    return f"'{value}" if value.startswith(_FORMULA_LEADS) else value


def classification(discipline: Discipline) -> tuple[str, str, str]:
    """The weapon, gender and material in the words the public files use."""
    return (
        discipline.weapon,
        taxonomy.GENDERS.get(discipline.gender, "Open"),
        # stored as "" for steel; a pre-taxonomy row may read "Steel" itself (D4)
        taxonomy.MATERIALS.get(discipline.material, discipline.material),
    )


def results_csv(tournament: Tournament, results: ResultsOut) -> bytes:
    """The CSV bytes: UTF-8 opened by a BOM, `;`-separated, a header row, then
    one row per placed entry of each published discipline in the order
    `results` holds them (D6)."""
    by_slug = {discipline.slug: discipline for discipline in tournament.disciplines}
    base = f"{settings.public_base_url}/t/{quote(tournament.slug, safe='')}/results"
    buffer = io.StringIO()
    writer = csv.writer(buffer, delimiter=";")
    writer.writerow(HEADER)
    for published in results.disciplines:
        discipline = by_slug.get(published.slug)
        if discipline is None:
            continue
        weapon, gender, material = classification(discipline)
        link = f"{base}/{quote(published.slug, safe='')}"
        for entry in published.standing:
            writer.writerow(
                (
                    _text(tournament.display_name),
                    tournament.date.isoformat(),
                    _text(tournament.city),
                    _text(published.name),
                    _text(weapon),
                    gender,
                    material,
                    entry.place,
                    _text(entry.name),
                    _text(entry.club),
                    entry.country or _text(entry.nationality),
                    # a team row is the team: no HR identity of its own (D8)
                    "" if published.team or entry.hr_id is None else entry.hr_id,
                    link,
                )
            )
    return ("﻿" + buffer.getvalue()).encode("utf-8")

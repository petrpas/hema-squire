"""The floor's prints as PDF: pool sheets (spec floor-pools, Pool sheets list
the bouts in order), the bracket, and the officials' tables.

Every template takes its data as JSON through `sys.inputs`, so a name is never
Typst source. The fonts are the office's bundled ones, read by path.

Every print takes the tournament's `face`, by the office's rule (spec
floor-console, Floor prints are set in the tournament's print face), and hands
it to its template as `sys.inputs.face`.
"""

import json
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass, field
from pathlib import Path

import qrcode
import typst

from app.floor.adapters.office import PrintFace
from app.floor.engine import bracket as engine

_TEMPLATES = Path(__file__).parent / "typst"
_FONTS = Path(__file__).parent.parent / "typst" / "fonts"


@dataclass(frozen=True)
class SheetBout:
    number: int
    left: str
    right: str


@dataclass(frozen=True)
class PoolSheet:
    """What one pool's sheet states; None for what is not planned or stated."""

    tournament: str
    discipline: str
    number: int
    piste: str | None
    # the planned start on the tournament's clock, "HH:MM"
    start: str | None
    # the pool bout point target
    points: int | None
    fencers: list[str]
    bouts: list[SheetBout]
    # the link its code opens, for the volunteer's photo; None prints no code
    link: str | None = None


def initials(names: Sequence[str]) -> list[str]:
    """Each fencer's initials, which head their column in the score table:
    "JN". A fencer who shares them in the pool gets more of the surname's
    letters, "JNov" beside "JNe", and one whom four do not tell apart a
    number, in the pool's order (design print-pool-sheets D9)."""
    lengths = [[_initials(name, letters) for name in names] for letters in (1, 2, 3, 4)]
    numbered: dict[str, int] = {}
    found: list[str] = []
    for i in range(len(names)):
        label = next((of[i] for of in lengths if of.count(of[i]) == 1), None)
        if label is None:
            shared = lengths[0][i]
            numbered[shared] = numbered.get(shared, 0) + 1
            label = f"{shared}{numbered[shared]}"
        found.append(label)
    return found


def _initials(name: str, letters: int) -> str:
    words = name.split()
    if not words:
        return "?"
    first = words[0][0].upper() if len(words) > 1 else ""
    return first + words[-1][0].upper() + words[-1][1:letters]


def _code(link: str) -> str:
    """The link as a QR code in SVG, a unit a module, without a quiet zone:
    the sheet leaves white around it."""
    code = qrcode.QRCode(error_correction=qrcode.ERROR_CORRECT_M, border=0)
    code.add_data(link)
    code.make(fit=True)
    rows = code.get_matrix()
    # one path, so that no hairline shows between the modules
    path = "".join(
        f"M{x} {y}h1v1h-1z" for y, row in enumerate(rows) for x, dark in enumerate(row) if dark
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {len(rows)} {len(rows)}">'
        f'<path d="{path}"/></svg>'
    )


def sheet_inputs(pools: Sequence[PoolSheet], *, roster: bool) -> dict[str, str]:
    """What the pool sheets' template reads from `sys.inputs`."""
    sheets = [
        {
            **asdict(pool),
            "initials": initials(pool.fencers),
            "code": _code(pool.link) if pool.link is not None else None,
        }
        for pool in pools
    ]
    return {"sheets": json.dumps(sheets), "roster": "yes" if roster else "no"}


def _compile(template: Path, face: PrintFace, inputs: dict[str, str]) -> bytes:
    result = typst.compile(
        str(template),
        format="pdf",
        font_paths=[str(_FONTS)],
        ignore_system_fonts=True,
        sys_inputs={**inputs, "face": face},
    )
    return _document(result)


def _document(result: bytes | list[bytes]) -> bytes:
    # a PDF is one document whatever its pages; only a PNG comes back as a list
    return result[0] if isinstance(result, list) else result


def pool_sheets(pools: Sequence[PoolSheet], *, roster: bool, face: PrintFace) -> bytes:
    """The pools' sheets in one PDF, in the order given; with `roster`, the
    pools and their fencers for the wall come first."""
    return _compile(_TEMPLATES / "pool_sheet.typ", face, sheet_inputs(pools, roster=roster))


@dataclass(frozen=True)
class Figures:
    """Victories, bouts fenced, touches scored and received."""

    v: int
    m: int
    ts: int
    tr: int


@dataclass(frozen=True)
class RankedFencer:
    name: str
    club: str | None
    # who does not continue
    stopped: bool
    # None for one whom the pools do not place
    figures: Figures | None


@dataclass(frozen=True)
class RankedTeam:
    name: str
    # None for a team with too few placed members
    figure: float | None
    # the members the figure was computed from, with their places
    members: list[tuple[int, str]]
    stopped: bool


@dataclass(frozen=True)
class RankingSection:
    """One table of the printed ranking, of fencers or of teams, best first."""

    discipline: str
    title: str
    # the discipline whose pools rank this one, where it has none of its own
    source: str | None
    # the line stands under the last who advances; None draws no line
    advance: int | None
    fencers: list[RankedFencer] = field(default_factory=list)
    teams: list[RankedTeam] = field(default_factory=list)


def ranking_sheet(tournament: str, sections: Sequence[RankingSection], *, face: PrintFace) -> bytes:
    """The ranking after the pools for the wall, each section on a page of its
    own (spec floor-pools, The ranking prints for the wall)."""
    payload = {"tournament": tournament, "sections": [asdict(s) for s in sections]}
    return _compile(_TEMPLATES / "pool_results.typ", face, {"ranking": json.dumps(payload)})


@dataclass(frozen=True)
class BracketBout:
    """A bout as recorded so far; None for what is not known or recorded."""

    a: str | None
    b: str | None
    score_a: int | None
    score_b: int | None
    winner: str | None


@dataclass(frozen=True)
class Bracket:
    size: int
    advancing: int
    third_place: bool
    # the entrants' names by seed
    seeds: Mapping[int, str]
    # every bout there is, by its round, 0 the first, and position
    bouts: Mapping[tuple[int, int], BracketBout]


def _round_name(entrants: int) -> str:
    """A round by how many stand in it, as the console names it."""
    known = {2: "Final", 4: "Semifinals", 8: "Quarterfinals"}
    return known.get(entrants, f"Round of {entrants}")


def _bout_name(entrants: int, number: int) -> str:
    known = {2: "Final", 4: f"Semifinal {number}", 8: f"Quarterfinal {number}"}
    return known.get(entrants, f"Round of {entrants}, bout {number}")


def _bracket_page(bracket: Bracket, page: engine.Page) -> dict[str, object]:
    """One page as `bracket.typ` reads it."""
    size = bracket.size
    held = {(m.round, m.position): m for m in page.matches}
    depth = engine.rounds(page.places)
    # the page's own first place in its first round
    offset = ((page.part or 1) - 1) * page.places

    def waits(side: engine.Side) -> str | None:
        """The part a side comes from; the third place needs no such note."""
        if not isinstance(side, engine.Feed) or side.loser or side.round >= page.first:
            return None
        return f"Winner of {side.position + 1}/{page.parts}"

    def drawn(match: engine.Match) -> dict[str, object]:
        bout = bracket.bouts[(match.round, match.position)]

        def side(of: engine.Side, name: str | None, score: int | None) -> dict[str, object]:
            return {
                # where the entrant first stands, the second round after a bye
                "seed": None if isinstance(of, engine.Feed) else of,
                "name": name,
                "score": score,
                "says": waits(of) if name is None else None,
            }

        return {
            "sides": [side(match.a, bout.a, bout.score_a), side(match.b, bout.b, bout.score_b)],
            "winner": bout.winner,
        }

    columns: list[dict[str, object]] = []
    for column in range(depth):
        round_ = page.first + column
        count = page.places >> (column + 1)
        start = offset >> (column + 1)
        places = range(start, start + count)
        columns.append(
            {
                "name": _round_name(size >> round_),
                "bouts": [
                    drawn(held[(round_, p)]) if (round_, p) in held else None for p in places
                ],
            }
        )
    third = next((m for m in page.matches if m.third), None)
    if page.part is None:
        goes = "Winner"
    else:
        after = page.first + depth
        # each part leaves one, and two parts' winners meet
        goes = "to " + _bout_name(size >> after, (page.part - 1) // 2 + 1)
    if page.parts == 0:
        title = "Elimination"
    else:
        title = f"Elimination {page.part}/{page.parts}" if page.part is not None else "Finals"
    return {
        "title": title,
        "places": page.places,
        "columns": columns,
        "goes": goes,
        "third": drawn(third) if third is not None else None,
    }


def bracket_inputs(
    tournament: str, discipline: str, points: Sequence[str], bracket: Bracket
) -> dict[str, str]:
    """What the bracket's template reads from `sys.inputs`."""
    found = engine.matches(bracket.size, bracket.advancing, third_place=bracket.third_place)
    payload = {
        "tournament": tournament,
        "discipline": discipline,
        "points": list(points),
        "pages": [_bracket_page(bracket, page) for page in engine.pages(bracket.size, found)],
    }
    return {"bracket": json.dumps(payload)}


def bracket_sheet(
    tournament: str,
    discipline: str,
    points: Sequence[str],
    bracket: Bracket,
    *,
    face: PrintFace,
) -> bytes:
    """The bracket as recorded so far, whole or by parts of sixteen (spec
    floor-bracket, Brackets print and report progress)."""
    inputs = bracket_inputs(tournament, discipline, points, bracket)
    return _compile(_TEMPLATES / "bracket.typ", face, inputs)


def table_pdf(
    title: str, subtitle: str, headers: list[str], rows: list[list[str]], *, face: PrintFace
) -> bytes:
    """A titled table on A4: an official's rozpis or a piste's sheet."""
    payload = json.dumps({"title": title, "subtitle": subtitle, "headers": headers, "rows": rows})
    return _compile(_TEMPLATES / "table.typ", face, {"table": payload})

"""The floor's prints as PDF: pool sheets (spec floor-pools, Pool sheets list
the bouts in order), the bracket, and the officials' tables.

The pool sheets and the tables take their data as JSON through `sys.inputs`,
so a name is never Typst source. The bracket's templates, adopted from
`hema-agent`, still carry `{{placeholder}}` fields filled here. The fonts are
the office's bundled ones, read by path.

Every print takes the tournament's `face`, by the office's rule (spec
floor-console, Floor prints are set in the tournament's print face), and hands
it to its template as `sys.inputs.face`.
"""

import json
import shutil
import tempfile
from collections.abc import Sequence
from dataclasses import asdict, dataclass, field
from pathlib import Path

import qrcode
import typst

from app.floor.adapters.office import PrintFace

_TEMPLATES = Path(__file__).parent / "typst"
_FONTS = Path(__file__).parent.parent / "typst" / "fonts"


class NoTemplate(Exception):
    """No adopted template prints a bracket of this size."""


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


def _escape(text: str) -> str:
    # Typst markup: these would start code, labels, references, emphasis or a
    # comment, which cuts the rest of the line off
    for char in ("\\", "#", "[", "]", "*", "_", "@", "<", ">", "$", "`", "/"):
        text = text.replace(char, "\\" + char)
    return text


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


def _string(text: str) -> str:
    """A Typst string literal: plain text, never markup."""
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


def bracket_sheet(
    tournament: str,
    discipline: str,
    size: int,
    by_seed: list[str | None],
    advanced: list[list[str | None]],
    *,
    face: PrintFace,
) -> bytes:
    """The bracket as recorded so far, from the adopted elimination template:
    the seeds in their slots (`None` a bye), and per later round the names that
    have advanced into its slots."""
    template = _TEMPLATES / f"elimination_{size}.typ"
    if not template.exists():
        raise NoTemplate(size)
    fencers = ",\n".join(f"  {_string(n)}" if n is not None else "  []" for n in by_seed)
    byes = ",\n".join("  true" if n is None else "  false" for n in by_seed)
    rounds = ",\n".join(
        "  (" + ", ".join(_string(n) if n is not None else "none" for n in names) + ",)"
        for names in advanced
    )
    block = (
        f"#let fencers = (\n{fencers},\n)\n"
        f"#let is_bye = (\n{byes},\n)\n"
        f"#let advanced = (\n{rounds}{',' if advanced else ''}\n)"
    )
    source = template.read_text(encoding="utf-8")
    source = source.replace("{{fencers}}", block)
    source = source.replace("{{tournament}}", _escape(tournament))
    source = source.replace("{{discipline}}", _escape(discipline))
    with tempfile.TemporaryDirectory() as directory:
        filled = Path(directory) / "bracket.typ"
        filled.write_text(source, encoding="utf-8")
        # Typst reads an import from beside the document only
        shutil.copy(_TEMPLATES / "layout.typ", directory)
        return _compile(filled, face, {})


def table_pdf(
    title: str, subtitle: str, headers: list[str], rows: list[list[str]], *, face: PrintFace
) -> bytes:
    """A titled table on A4: an official's rozpis or a piste's sheet."""
    payload = json.dumps({"title": title, "subtitle": subtitle, "headers": headers, "rows": rows})
    return _compile(_TEMPLATES / "table.typ", face, {"table": payload})

"""The Typst call both printouts share: the roster (spec roster-print) and the
results (spec results-print).

The data reaches a template as JSON in `sys.inputs`, so no name or club ever
becomes Typst source, and the fonts it is set in ship beside the templates, so
the output does not depend on the host. Two faces ship there: GFS Neohellenic,
the house face, kept for the tournaments of the owners `house_font_owners`
lists, and Crimson Pro for every other tournament (`face_for`).
"""

from pathlib import Path
from typing import Literal

import typst

from app.config import settings
from app.models import Tournament

TYPST_DIR = Path(__file__).parent / "typst"
TEMPLATES = TYPST_DIR / "templates"
FONTS = TYPST_DIR / "fonts"

# hema-agent rendered at the binding's default of 144; 200 keeps the text crisp
# in an Instagram post at the page's 48em width (roster-print design D3)
_PNG_PPI = 200

PrintFormat = Literal["pdf", "png"]

# the families the fonts directory carries; a name outside it would fall back
# to Typst's embedded face with no more than a warning
PrintFace = Literal["GFS Neohellenic", "Crimson Pro"]
HOUSE_FACE: PrintFace = "GFS Neohellenic"
DEFAULT_FACE: PrintFace = "Crimson Pro"


def _house_owners() -> set[str]:
    return {part.strip().lower() for part in settings.house_font_owners.split(",") if part.strip()}


def face_for(tournament: Tournament) -> PrintFace:
    """The face the tournament's printouts are set in: the house face where its
    Tournament Owner's address is listed, Crimson Pro otherwise. Decided at each
    download and never stored, so it follows the owner the tournament has now
    (spec roster-print, The print face follows the tournament's owner)."""
    owner = tournament.owner
    email = owner.email if owner is not None else None
    if email is not None and email.strip().lower() in _house_owners():
        return HOUSE_FACE
    return DEFAULT_FACE


def compile_pages(template: Path, fmt: PrintFormat, inputs: dict[str, str]) -> list[bytes]:
    """Every page the binding produced: one entry for a PDF, which holds all its
    pages, and one entry per page for a PNG."""
    result = typst.compile(
        str(template),
        format=fmt,
        font_paths=[str(FONTS)],
        ignore_system_fonts=True,
        ppi=_PNG_PPI if fmt == "png" else None,
        sys_inputs=inputs,
    )
    return _pages(result)


def _pages(result: bytes | list[bytes]) -> list[bytes]:
    # the binding's stub promises `bytes` where no output path is given, but a
    # PNG of several pages comes back as a list of them, one per page
    return list(result) if isinstance(result, list) else [result]

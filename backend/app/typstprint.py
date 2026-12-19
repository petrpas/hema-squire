"""The Typst call both printouts share: the roster (spec roster-print) and the
results (spec results-print).

The data reaches a template as JSON in `sys.inputs`, so no name or club ever
becomes Typst source, and the fonts it is set in ship beside the templates, so
the output does not depend on the host.
"""

from pathlib import Path
from typing import Literal

import typst

TYPST_DIR = Path(__file__).parent / "typst"
TEMPLATES = TYPST_DIR / "templates"
_FONTS = TYPST_DIR / "fonts"

# hema-agent rendered at the binding's default of 144; 200 keeps the text crisp
# in an Instagram post at the page's 48em width (roster-print design D3)
_PNG_PPI = 200

PrintFormat = Literal["pdf", "png"]


def compile_pages(template: Path, fmt: PrintFormat, inputs: dict[str, str]) -> list[bytes]:
    """Every page the binding produced: one entry for a PDF, which holds all its
    pages, and one entry per page for a PNG."""
    result = typst.compile(
        str(template),
        format=fmt,
        font_paths=[str(_FONTS)],
        ignore_system_fonts=True,
        ppi=_PNG_PPI if fmt == "png" else None,
        sys_inputs=inputs,
    )
    return _pages(result)


def _pages(result: bytes | list[bytes]) -> list[bytes]:
    # the binding's stub promises `bytes` where no output path is given, but a
    # PNG of several pages comes back as a list of them, one per page
    return list(result) if isinstance(result, list) else [result]

"""Pool sheets as pictures, for the tests of what is read from a photo."""

import io

import typst
from PIL import Image

from app.floor import sheets
from app.floor.adapters.office import PrintFace


def rendered(
    pool: sheets.PoolSheet, *, width: int = 1800, face: PrintFace = "GFS Neohellenic"
) -> list[Image.Image]:
    """The sheet's pages as printed, `width` pixels wide."""
    result = typst.compile(
        str(sheets._TEMPLATES / "pool_sheet.typ"),
        format="png",
        ppi=width / 8.27,
        font_paths=[str(sheets._FONTS)],
        ignore_system_fonts=True,
        sys_inputs={**sheets.sheet_inputs([pool], roster=False), "face": face},
    )
    pages = [result] if isinstance(result, bytes) else result
    return [Image.open(io.BytesIO(page)).convert("RGB") for page in pages]


def photographed(page: Image.Image, *, tilt: float = 4) -> Image.Image:
    """The page lying a little askew on a table."""
    table = Image.new("RGB", (page.width + 300, page.height + 300), (120, 96, 74))
    table.paste(page, (150, 150))
    return table.rotate(tilt, Image.Resampling.BICUBIC, fillcolor=(120, 96, 74))


def encoded(image: Image.Image, fmt: str = "JPEG", **options: object) -> bytes:
    buffer = io.BytesIO()
    image.save(buffer, format=fmt, **options)
    return buffer.getvalue()

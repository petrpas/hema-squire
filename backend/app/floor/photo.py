"""A photo of a pool sheet, checked while the volunteer still holds the paper
(spec floor-sheet-photo, The volunteer sends the photo and is done; design
read-sheet-photo D3, D4).

The page scales and turns the photo before it is sent, and nothing here relies
on that. Nothing here is stored either.
"""

import io

import zxingcpp
from PIL import Image, ImageOps, UnidentifiedImageError
from sqlalchemy.orm import Session

from app.floor import sheetkey
from app.floor.models import FloorDraw, FloorPool
from app.floor.pools import Refused

MAX_BYTES = 10 * 1024 * 1024
# the long edge past which the model scales a picture down itself
MAX_EDGE = 2576
# what a small file may unpack to: a packed blank picture costs the memory of
# its pixels, whatever it weighs
_MAX_PIXELS = 50_000_000
_FORMATS = ("JPEG", "PNG", "WEBP")
_CODES = zxingcpp.BarcodeFormats(zxingcpp.BarcodeFormat.QRCode)


def prepare(raw: bytes) -> Image.Image:
    """The photo upright and at most `MAX_EDGE` long; refused where it is too
    large a file or no picture."""
    if len(raw) > MAX_BYTES:
        raise Refused("photo_too_large")
    try:
        with Image.open(io.BytesIO(raw), formats=_FORMATS) as image:
            # a JPEG is unpacked at the scale it is needed in
            image.draft("RGB", (MAX_EDGE, MAX_EDGE))
            if image.width * image.height > _MAX_PIXELS:
                raise Refused("photo_too_large")
            upright = ImageOps.exif_transpose(image).convert("RGB")
    except Image.DecompressionBombError:
        raise Refused("photo_too_large") from None
    except UnidentifiedImageError, OSError, SyntaxError, ValueError:
        # Pillow's readers answer a broken file with any of these
        raise Refused("photo_not_an_image") from None
    upright.thumbnail((MAX_EDGE, MAX_EDGE), Image.Resampling.LANCZOS)
    return upright


def jpeg(photo: Image.Image) -> bytes:
    """The prepared photo as it goes to the model, with none of the camera's
    data: no place and no time."""
    buffer = io.BytesIO()
    photo.save(buffer, format="JPEG", quality=88, exif=b"")
    return buffer.getvalue()


def keys_in(photo: Image.Image) -> list[str]:
    """The keys of the pool sheets' codes in the photo."""
    codes = zxingcpp.read_barcodes(photo, formats=_CODES)
    return [key for key in (sheetkey.key_in(code.text) for code in codes) if key is not None]


def check(session: Session, photo: Image.Image, pool: FloorPool, draw: FloorDraw) -> None:
    """Refuse a photo that does not show this pool's sheet, as printed for the
    present draw. Another pool of the tournament is named in the refusal."""
    keys = keys_in(photo)
    if not keys:
        raise Refused("photo_no_code")
    shown = [found for found in (sheetkey.resolve(session, key) for key in keys) if found]
    if any(other.id == pool.id for other, _ in shown):
        return
    for other, other_draw in shown:
        if other_draw.tournament_id == draw.tournament_id:
            raise Refused(
                "photo_other_pool",
                {"discipline_id": other_draw.discipline_id, "number": other.number},
            )
    # printed before the draw was reopened, or for another tournament
    raise Refused("photo_other_sheet")

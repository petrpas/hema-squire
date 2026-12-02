"""The cover a tournament's card wears, drawn as an image for link previews
(spec link-previews, The card's image is the tournament's cover; design
add-link-previews D10, D13).

Two of its rules are the frontend's, ported here because the image is drawn
on the server. They are kept as close to the TypeScript as Python allows, and
tests pin them to input/output pairs computed by the TypeScript:

- `slug_hash` is `slugHash` (frontend/src/slugHash.ts)
- `cover_tint` and `cover_photo` are `coverTint` and `coverPhoto`
  (frontend/src/TournamentCover.tsx)

A change to one side is a change to both.

Unlike the card, the image draws no monogram. A tournament with no logo shows
its chosen photo alone, and one with neither has no image at all, since a flat
pastel rectangle would say nothing (owner, 2026-12-02).
"""

import hashlib
import io
from typing import Literal

from PIL import Image, ImageOps

from app import palette
from app.logo_tint import CoverTint
from app.models import Tournament

WIDTH, HEIGHT = 1200, 630
# the plate's share of the cover's height on the card: 84 px on a 150 px band
PLATE = round(HEIGHT * 84 / 150)
# a wide logo may take this much of the width; a tall one is held by PLATE
LOGO_MAX_WIDTH = 720
JPEG_QUALITY = 85
# Bump when the drawing changes in a way the inputs below do not show: a new
# layout under the same logo must be a new address too (image_version).
RENDER_VERSION = 1

ImageFormat = Literal["png", "jpg"]

_SLUG_TINTS: tuple[CoverTint, ...] = ("blue", "green", "yellow")
# each tint's ground, as the cover's CSS names it (index.css,
# .home-card-cover[data-tint])
TINT_TOKENS: dict[CoverTint, str] = {
    "blue": "--file-blue",
    "green": "--seal-green",
    "yellow": "--form-yellow",
    "red": "--ledger-red",
}


def slug_hash(s: str) -> int:
    """`slugHash`: `hash * 31 + charCodeAt(i)` folded to a signed 32-bit
    integer at each step, then made non-negative. Over UTF-16 code units, as
    `charCodeAt` reads them."""
    value = 0
    units = s.encode("utf-16-le")
    for i in range(0, len(units), 2):
        value = (value * 31 + int.from_bytes(units[i : i + 2], "little")) & 0xFFFFFFFF
    if value >= 0x80000000:
        value -= 0x100000000
    return abs(value)


def cover_tint(tournament: Tournament) -> CoverTint:
    """`coverTint`: the tint the organizer chose; else the logo's hue band,
    warm wearing yellow; else one chosen from the slug."""
    ground = tournament.cover_tint
    if ground is not None and ground != "photo":
        return ground
    band = tournament.logo_tint
    if band == "warm":
        return "yellow"
    if band is not None:
        return band
    return _SLUG_TINTS[slug_hash(tournament.slug) % len(_SLUG_TINTS)]


def cover_photo(tournament: Tournament) -> bool:
    """`coverPhoto`: the photo is the ground only where the organizer chose it.
    One stored and not chosen stays out."""
    return tournament.cover_tint == "photo" and tournament.has_cover_photo


def has_image(tournament: Tournament) -> bool:
    """Whether the card carries an image: a logo to centre, or a chosen photo
    to show. With neither there is nothing worth a picture."""
    return tournament.has_logo or cover_photo(tournament)


def image_version(tournament: Tournament) -> str:
    """A short fingerprint of everything the image is drawn from: the logo, the
    chosen photo, the ground's color, the sizes and the drawing itself.

    Discord keeps an image by its address, so a cover that changed under the
    same address would show the old one on a fresh card. The card names the
    image with this as `?v=`, and any change to what is drawn is a new
    address (spec link-previews). Reads the stored images, not a render."""
    digest = hashlib.sha256()
    for part in (
        RENDER_VERSION,
        WIDTH,
        HEIGHT,
        PLATE,
        LOGO_MAX_WIDTH,
        JPEG_QUALITY,
        image_format(tournament),
        palette.color("--plate"),
    ):
        digest.update(repr(part).encode())
    if cover_photo(tournament):
        digest.update(b"photo:" + (tournament.cover_photo_bytes or b""))
    else:
        digest.update(b"tint:" + repr(palette.color(TINT_TOKENS[cover_tint(tournament)])).encode())
    if tournament.has_logo:
        digest.update(b"logo:" + (tournament.logo_bytes or b""))
    return digest.hexdigest()[:12]


def image_format(tournament: Tournament) -> ImageFormat:
    """JPEG over a photo, which as a PNG would weigh a megabyte some
    messengers refuse; PNG over a flat tint, which keeps the logo's edges
    clean at a fraction of that."""
    return "jpg" if cover_photo(tournament) else "png"


def _ground(tournament: Tournament) -> Image.Image:
    photo = tournament.cover_photo_bytes if cover_photo(tournament) else None
    if photo is not None:
        with Image.open(io.BytesIO(photo)) as image:
            return ImageOps.fit(image.convert("RGB"), (WIDTH, HEIGHT), Image.Resampling.LANCZOS)
    return Image.new("RGB", (WIDTH, HEIGHT), palette.color(TINT_TOKENS[cover_tint(tournament)]))


def _logo_plate(logo_bytes: bytes) -> Image.Image:
    """The logo at its own aspect ratio on a plate of exactly its size: a wide
    logo stays wide (owner, 2026-12-02), where the card crops it square."""
    with Image.open(io.BytesIO(logo_bytes)) as image:
        logo = image.convert("RGBA")
    scale = min(LOGO_MAX_WIDTH / logo.width, PLATE / logo.height)
    size = (max(1, round(logo.width * scale)), max(1, round(logo.height * scale)))
    logo = logo.resize(size, Image.Resampling.LANCZOS)
    plate = Image.new("RGBA", size, (*palette.color("--plate"), 255))
    plate.alpha_composite(logo)
    return plate.convert("RGB")


def render(tournament: Tournament) -> bytes:
    """The cover as an image: its ground, and the logo's plate at its centre
    where there is a logo. No text, and nothing of registration's state.
    Encoded as `image_format` says. Asked only where `has_image` holds."""
    canvas = _ground(tournament)
    logo = tournament.logo_bytes if tournament.has_logo else None
    if logo is not None:
        plate = _logo_plate(logo)
        canvas.paste(plate, ((WIDTH - plate.width) // 2, (HEIGHT - plate.height) // 2))
    buffer = io.BytesIO()
    if image_format(tournament) == "jpg":
        canvas.save(buffer, format="JPEG", quality=JPEG_QUALITY, optimize=True)
    else:
        canvas.save(buffer, format="PNG", optimize=True)
    return buffer.getvalue()

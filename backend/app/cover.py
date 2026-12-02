"""The cover a tournament's card wears, drawn as an image for link previews
(spec link-previews, The card's image is the tournament's cover; design
add-link-previews D10, D13).

Three of its rules are the frontend's, ported here because the image is drawn
on the server. They are kept as close to the TypeScript as Python allows, and
tests pin them to input/output pairs computed by the TypeScript:

- `slug_hash` is `slugHash` (frontend/src/slugHash.ts)
- `cover_tint` and `cover_photo` are `coverTint` and `coverPhoto`
  (frontend/src/TournamentCover.tsx)
- `monogram` is `monogram` (frontend/src/monogram.ts)

A change to one side is a change to both.
"""

import io
import unicodedata
from pathlib import Path
from typing import Literal

from PIL import Image, ImageDraw, ImageFont, ImageOps

from app import palette
from app.logo_tint import CoverTint
from app.models import Tournament

WIDTH, HEIGHT = 1200, 630
# the plate's share of the cover's height on the card: 84 px on a 150 px band
PLATE = round(HEIGHT * 84 / 150)
# a wide logo may take this much of the width; a tall one is held by PLATE
LOGO_MAX_WIDTH = 720
# the monogram's size on the card's plate: 26 px on 84
MONOGRAM_SIZE = round(PLATE * 26 / 84)
FONT = Path(__file__).parent / "fonts" / "IBMPlexSerif-Medium.ttf"

ImageFormat = Literal["png", "jpg"]

_SLUG_TINTS: tuple[CoverTint, ...] = ("blue", "green", "yellow")
# each tint's ground and ink, as the cover's CSS pairs them (index.css,
# .home-card-cover[data-tint])
TINT_TOKENS: dict[CoverTint, tuple[str, str]] = {
    "blue": ("--file-blue", "--file-blue-ink"),
    "green": ("--seal-green", "--seal-green-ink"),
    "yellow": ("--form-yellow", "--form-yellow-ink"),
    "red": ("--ledger-red", "--ledger-red-ink"),
}
_FUNCTION_WORDS = frozenset({"a", "i", "v", "ve", "na", "z", "ze", "do", "of", "the", "and"})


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
    warm wearing yellow; else one chosen from the slug. Under a photo the tint
    still colors the monogram."""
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


def _separates(c: str) -> bool:
    # `[\s\p{P}\p{S}]`: whitespace, punctuation, symbols
    return c.isspace() or unicodedata.category(c)[0] in "PS"


def _numeric(token: str) -> bool:
    # `^\p{N}+$`
    return all(unicodedata.category(c)[0] == "N" for c in token)


def monogram(display_name: str) -> str:
    """`monogram`: the initials of the first two meaningful words, uppercased,
    diacritics kept; never empty, never longer than three characters."""
    tokens: list[str] = []
    current = ""
    for c in display_name:
        if _separates(c):
            tokens.append(current)
            current = ""
        else:
            current += c
    tokens.append(current)
    tokens = [t for t in tokens if t != "" and not _numeric(t)]
    tokens = [t for t in tokens if t.lower() not in _FUNCTION_WORDS]
    if len(tokens) >= 2:
        result = tokens[0][:1] + tokens[1][:1]
    elif tokens:
        result = tokens[0][:2]
    else:
        result = "".join(c for c in display_name if not c.isspace())[:2]
    return result.upper()[:3] or "?"


def image_format(tournament: Tournament) -> ImageFormat:
    """JPEG over a photo, which as a PNG would weigh a megabyte some
    messengers refuse; PNG over a flat tint, which keeps the logo's edges
    clean at a fraction of that."""
    return "jpg" if cover_photo(tournament) else "png"


def _ground(tournament: Tournament, tint: CoverTint) -> Image.Image:
    photo = tournament.cover_photo_bytes if cover_photo(tournament) else None
    if photo is not None:
        with Image.open(io.BytesIO(photo)) as image:
            return ImageOps.fit(image.convert("RGB"), (WIDTH, HEIGHT), Image.Resampling.LANCZOS)
    return Image.new("RGB", (WIDTH, HEIGHT), palette.color(TINT_TOKENS[tint][0]))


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


def _monogram_plate(tournament: Tournament, tint: CoverTint) -> Image.Image:
    plate = Image.new("RGB", (PLATE, PLATE), palette.color("--paper"))
    text = tournament.short_code or monogram(tournament.display_name)
    font = ImageFont.truetype(str(FONT), MONOGRAM_SIZE)
    ImageDraw.Draw(plate).text(
        (PLATE / 2, PLATE / 2),
        text,
        fill=palette.color(TINT_TOKENS[tint][1]),
        font=font,
        anchor="mm",
    )
    return plate


def render(tournament: Tournament) -> bytes:
    """The cover as an image: its ground, and at its centre the plate with
    the logo or the monogram. No other text, and nothing of registration's
    state. Encoded as `image_format` says."""
    tint = cover_tint(tournament)
    canvas = _ground(tournament, tint)
    logo = tournament.logo_bytes if tournament.has_logo else None
    plate = _logo_plate(logo) if logo is not None else _monogram_plate(tournament, tint)
    canvas.paste(plate, ((WIDTH - plate.width) // 2, (HEIGHT - plate.height) // 2))
    buffer = io.BytesIO()
    if image_format(tournament) == "jpg":
        canvas.save(buffer, format="JPEG", quality=85, optimize=True)
    else:
        canvas.save(buffer, format="PNG", optimize=True)
    return buffer.getvalue()

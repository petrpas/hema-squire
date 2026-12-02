"""The card's cover image (spec link-previews, The card's image is the
tournament's cover): the ground the app's card wears, the logo at the centre at
its own aspect ratio or the monogram in its place, colors from tokens.css only,
and nothing for a tournament the public may not see.

The vectors below were computed by the TypeScript the port follows
(frontend/src/slugHash.ts, monogram.ts, TournamentCover.tsx). Regenerate them
there when those rules change."""

import io
from datetime import date, timedelta

import pytest
from PIL import Image, ImageChops

from app import palette
from app.cover import (
    HEIGHT,
    PLATE,
    TINT_TOKENS,
    WIDTH,
    cover_photo,
    cover_tint,
    image_format,
    monogram,
    render,
    slug_hash,
)
from app.models import Tournament
from tests.conftest import publish, today_utc


def subject(**fields) -> Tournament:
    tournament = Tournament(
        slug="cup",
        display_name="Cup",
        date=date(2027, 2, 6),
        cover_tint=None,
        logo_tint=None,
        logo_mime=None,
        cover_photo_mime=None,
        short_code=None,
    )
    for field, value in fields.items():
        setattr(tournament, field, value)
    return tournament


def png(image: Image.Image) -> bytes:
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def drawn(tournament: Tournament) -> Image.Image:
    with Image.open(io.BytesIO(render(tournament))) as image:
        return image.convert("RGB")


def plate_box(image: Image.Image, ground: tuple[int, int, int]) -> tuple[int, int, int, int] | None:
    """Where the image departs from a flat ground: the plate."""
    return ImageChops.difference(image, Image.new("RGB", image.size, ground)).getbbox()


# ------------------------------------------------------------------ the port, pinned


@pytest.mark.parametrize(
    ("slug", "expected"),
    [
        ("cup", 98878),
        ("brno-open-2028", 722250261),
        ("ttt-2027", 757142212),
        ("memorial-v-praze", 1469804030),
        ("a", 97),
        ("zz-very-long-slug-that-overflows-thirty-two-bits-hash-2027", 1829540928),
        ("šerm", 10616927),
    ],
)
def test_slug_hash_matches_the_frontend(slug, expected):
    assert slug_hash(slug) == expected


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("Memoriál v Praze", "MP"),
        ("TTT 2027", "TT"),
        ("Brno Open 2028", "BO"),
        ("2027", "20"),
        ("Of the Sword", "SW"),
        ("Šermířský turnaj Žďár", "ŠT"),
        ("  ", "?"),
        ("Ďáblova liga", "ĎL"),
        ("a-b", "B"),
        ("Řád", "ŘÁ"),
        ("ß cup", "SSC"),
        ("Turnaj #1 – Praha", "TP"),
    ],
)
def test_monogram_matches_the_frontend(name, expected):
    assert monogram(name) == expected


@pytest.mark.parametrize(
    ("slug", "ground", "band", "expected"),
    [
        ("cup", None, None, "green"),
        ("brno-open-2028", None, None, "blue"),
        ("ttt-2027", None, None, "green"),
        ("cup", None, "warm", "yellow"),
        ("cup", None, "green", "green"),
        ("cup", "red", "green", "red"),
        ("cup", "photo", "blue", "blue"),
        ("cup", "photo", None, "green"),
    ],
)
def test_cover_tint_matches_the_frontend(slug, ground, band, expected):
    assert cover_tint(subject(slug=slug, cover_tint=ground, logo_tint=band)) == expected


def test_a_photo_is_the_ground_only_where_chosen():
    assert cover_photo(subject(cover_photo_mime="image/jpeg", cover_tint="photo"))
    assert not cover_photo(subject(cover_photo_mime="image/jpeg", cover_tint="green"))
    assert not cover_photo(subject(cover_photo_mime="image/jpeg"))
    assert not cover_photo(subject(cover_tint="photo"))


def test_every_color_the_image_needs_is_in_tokens_css():
    for ground, ink in TINT_TOKENS.values():
        palette.color(ground)
        palette.color(ink)
    palette.color("--plate")
    palette.color("--paper")


# ------------------------------------------------------------------ the image


def test_the_image_is_open_graphs_size():
    assert drawn(subject()).size == (WIDTH, HEIGHT) == (1200, 630)


def test_a_wide_logo_stays_wide():
    logo = Image.new("RGBA", (400, 100), (30, 30, 60, 255))
    image = drawn(subject(logo_mime="image/png", logo_bytes=png(logo), cover_tint="blue"))
    box = plate_box(image, palette.color("--file-blue"))
    assert box is not None
    left, top, right, bottom = box
    assert (right - left, bottom - top) == (720, 180)
    assert (left + right) // 2 == WIDTH // 2
    assert (top + bottom) // 2 == HEIGHT // 2


def test_a_tall_logo_stays_tall():
    logo = Image.new("RGBA", (100, 200), (30, 30, 60, 255))
    image = drawn(subject(logo_mime="image/png", logo_bytes=png(logo), cover_tint="green"))
    box = plate_box(image, palette.color("--seal-green"))
    assert box is not None
    left, top, right, bottom = box
    assert (right - left, bottom - top) == (PLATE // 2, PLATE)


def test_a_stored_photo_not_chosen_stays_out():
    photo = Image.new("RGB", (1600, 1000), (10, 120, 200))
    buffer = io.BytesIO()
    photo.save(buffer, format="JPEG")
    tournament = subject(
        cover_photo_mime="image/jpeg", cover_photo_bytes=buffer.getvalue(), cover_tint="green"
    )
    assert image_format(tournament) == "png"
    image = drawn(tournament)
    assert image.getpixel((0, 0)) == palette.color("--seal-green")


def test_a_chosen_photo_is_the_ground():
    photo = Image.new("RGB", (1600, 1000), (10, 120, 200))
    buffer = io.BytesIO()
    photo.save(buffer, format="JPEG")
    tournament = subject(
        cover_photo_mime="image/jpeg", cover_photo_bytes=buffer.getvalue(), cover_tint="photo"
    )
    assert image_format(tournament) == "jpg"
    with Image.open(io.BytesIO(render(tournament))) as image:
        assert image.format == "JPEG"
        assert image.size == (1200, 630)
        corner = image.convert("RGB").getpixel((5, 5))
    assert isinstance(corner, tuple)
    # the photo's blue, give or take JPEG
    assert all(abs(a - b) <= 6 for a, b in zip(corner, (10, 120, 200), strict=True))


def test_no_logo_shows_the_monogram_on_a_square_plate():
    image = drawn(subject(slug="memorial-v-praze", display_name="Memoriál v Praze"))
    tint = cover_tint(subject(slug="memorial-v-praze"))
    ground, ink = TINT_TOKENS[tint]
    box = plate_box(image, palette.color(ground))
    assert box is not None
    left, top, right, bottom = box
    assert (right - left, bottom - top) == (PLATE, PLATE)
    plate = image.crop(box)
    colors = plate.getcolors(maxcolors=PLATE * PLATE)
    assert colors is not None
    assert palette.color(ink) in {color for _count, color in colors}


# ------------------------------------------------------------------ through the endpoint


def make_cup(client, organizer, *, publish_it=True):
    client.post(
        "/api/tournaments",
        json={"slug": "cup", "display_name": "Cup", "date": str(today_utc() + timedelta(days=30))},
        headers=organizer,
    )
    client.patch(
        "/api/tournaments/cup",
        json={"city": "Brno", "organizers": [{"name": "Org", "link": None}]},
        headers=organizer,
    )
    client.post(
        "/api/tournaments/cup/disciplines",
        json={"slug": "LS", "weapon": "LS", "capacity": 2, "fee": 500},
        headers=organizer,
    )
    if publish_it:
        publish(client, organizer, "cup")


def test_a_public_tournaments_image_is_served(client, auth_headers):
    make_cup(client, auth_headers())
    response = client.get("/api/tournaments/cup/preview.png")
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/png"
    with Image.open(io.BytesIO(response.content)) as image:
        assert image.size == (1200, 630)
    # only the name the card gives exists
    assert client.get("/api/tournaments/cup/preview.jpg").status_code == 404


def test_a_draft_has_no_image(client, auth_headers):
    make_cup(client, auth_headers(), publish_it=False)
    draft = client.get("/api/tournaments/cup/preview.png")
    unknown = client.get("/api/tournaments/no-such-tournament/preview.png")
    assert draft.status_code == unknown.status_code == 404
    assert draft.content == unknown.content

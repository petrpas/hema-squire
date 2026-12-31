"""The code on a pool sheet and the check of a photo of it (spec
floor-sheet-photo; design read-sheet-photo D1 to D4, D10)."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest
from PIL import Image
from sqlalchemy import select

from app.config import settings
from app.floor import photo, pools_api, sheetkey, sheets
from app.floor.models import FloorDraw, FloorPool
from app.floor.pools import Refused
from tests.floor.sheet_photos import encoded, photographed, rendered
from tests.floor.test_floor_pools import drawn
from tests.floor.test_floor_roster import db_session
from tests.floor.test_floor_setup import BASE, ok
from tests.floor.test_floor_sheets import full_sheet


def announced(session) -> tuple[FloorDraw, list[FloorPool]]:
    draw = session.scalars(select(FloorDraw)).one()
    found = session.scalars(select(FloorPool).order_by(FloorPool.number)).all()
    return draw, list(found)


def key_of(pool: FloorPool, draw: FloorDraw) -> str:
    key = sheetkey.key_for(pool, draw)
    assert key is not None
    return key


def sheet_with(link: str | None) -> sheets.PoolSheet:
    return replace(full_sheet(8), link=link)


def refusal(call, *args) -> Refused:
    with pytest.raises(Refused) as refused:
        call(*args)
    return refused.value


# ------------------------------------------------------------ the key


@pytest.fixture
def printed_links(monkeypatch) -> list[list[str | None]]:
    """The links on each print's sheets, a model being configured."""
    seen: list[list[str | None]] = []

    def fake(found, *, roster, face):
        seen.append([sheet.link for sheet in found])
        return b"%PDF"

    monkeypatch.setattr(sheets, "pool_sheets", fake)
    monkeypatch.setattr(pools_api, "llm_configured", lambda: True)
    return seen


def test_every_print_carries_the_same_code_until_the_draw_is_reopened(
    client, auth_headers, printed_links
):
    organizer, ls = drawn(client, auth_headers)

    def print_sheets() -> list[str | None]:
        ok_pdf = client.get(f"{BASE}/pools/{ls}/sheets", headers=organizer)
        assert ok_pdf.status_code == 200, ok_pdf.text
        return printed_links[-1]

    def opens(link: str | None) -> int | None:
        key = sheetkey.key_in(link or "")
        found = sheetkey.resolve(db_session(), key or "")
        return found[0].number if found is not None else None

    first, second = print_sheets(), print_sheets()
    assert first == second
    assert [opens(link) for link in first] == [1, 2]

    ok(client.post(f"{BASE}/pools/{ls}/reopen", headers=organizer))
    assert [opens(link) for link in first] == [None, None]

    ok(client.post(f"{BASE}/pools/{ls}/announce", headers=organizer))
    assert [opens(link) for link in first] == [None, None]
    assert [opens(link) for link in print_sheets()] == [1, 2]


def test_without_a_model_the_sheets_carry_no_code(client, auth_headers, printed_links, monkeypatch):
    monkeypatch.setattr(pools_api, "llm_configured", lambda: False)
    organizer, ls = drawn(client, auth_headers)

    client.get(f"{BASE}/pools/{ls}/sheets", headers=organizer)

    assert printed_links == [[None, None]]


def test_a_wrong_key_and_a_missing_pool_are_refused_alike(client, auth_headers):
    drawn(client, auth_headers)
    session = db_session()
    draw, (one, two) = announced(session)
    mac = key_of(one, draw).partition(".")[2]
    missing = FloorPool(id=9999)

    for wrong in (
        f"{two.id}.{mac}",
        key_of(missing, draw),
        f"{one.id}.{'x' * 22}",
        f"{one.id}.",
        "",
        # what no column holds, digits that are no number, a byte no key has
        f"{10**30}.{mac}",
        f"²{one.id}.{mac}",
        f"{one.id}.{mac[:-1]}é",
    ):
        assert sheetkey.resolve(session, wrong) is None, wrong


# ------------------------------------------------------------ the print


@pytest.mark.parametrize(("size", "pages"), [(8, 1), (9, 2)])
def test_every_page_of_a_sheet_carries_the_pools_link(size, pages):
    link = sheetkey.link(f"12345.{'aB3_-' * 4}xy")

    found = rendered(replace(full_sheet(size), link=link))

    assert [photo.keys_in(page) for page in found] == [[f"12345.{'aB3_-' * 4}xy"]] * pages


def test_a_sheet_without_a_link_has_no_code():
    (page,) = rendered(sheet_with(None))

    assert photo.keys_in(page) == []


# ------------------------------------------------------------ the photo


@pytest.mark.parametrize("quarter", [Image.Transpose.ROTATE_90, Image.Transpose.ROTATE_270])
def test_a_photo_the_camera_stored_turned_is_set_upright(quarter):
    upright = photographed(rendered(sheet_with(sheetkey.link(f"1.{'a' * 22}")))[0])
    # EXIF's 6 is shown turned right, its 8 turned left
    exif = Image.Exif()
    exif[0x0112] = 6 if quarter is Image.Transpose.ROTATE_90 else 8
    # where the photo was taken stays with the camera
    exif[0x010F] = "Camera"

    prepared = photo.prepare(encoded(upright.transpose(quarter), exif=exif))

    assert prepared.height > prepared.width
    small, before = prepared.resize((60, 80)), upright.resize((60, 80))
    differing = sum(
        abs(a - b)
        for a, b in zip(small.convert("L").tobytes(), before.convert("L").tobytes(), strict=True)
    )
    assert differing / (60 * 80) < 5
    assert b"Camera" not in photo.jpeg(prepared)


def test_a_large_photo_is_scaled_to_what_the_model_reads():
    page = rendered(sheet_with(sheetkey.link(f"1.{'a' * 22}")), width=3400)[0]

    prepared = photo.prepare(encoded(photographed(page)))

    assert max(prepared.size) == photo.MAX_EDGE
    assert photo.keys_in(prepared) == [f"1.{'a' * 22}"]


def test_a_file_that_is_too_large_or_no_picture_is_refused():
    broken = encoded(Image.new("RGB", (400, 400)))[:300]

    assert refusal(photo.prepare, b"x" * (photo.MAX_BYTES + 1)).code == "photo_too_large"
    # small to send, large to unpack
    blank = encoded(Image.new("1", (9000, 9000)), "PNG")
    assert refusal(photo.prepare, blank).code == "photo_too_large"
    for raw in (b"", b"%PDF-1.7", broken, encoded(Image.new("RGB", (9, 9)), "TIFF")):
        assert refusal(photo.prepare, raw).code == "photo_not_an_image"


def shot(key: str) -> Image.Image:
    return photo.prepare(encoded(photographed(rendered(sheet_with(sheetkey.link(key)))[0])))


def test_only_a_photo_of_the_pools_own_sheet_is_accepted(client, auth_headers):
    organizer, ls = drawn(client, auth_headers)
    session = db_session()
    draw, (one, two) = announced(session)
    older = FloorDraw(announced_at=datetime.now(UTC) - timedelta(hours=1))

    photo.check(session, shot(key_of(one, draw)), one, draw)

    other = refusal(photo.check, session, shot(key_of(two, draw)), one, draw)
    assert (other.code, other.detail) == ("photo_other_pool", {"discipline_id": ls, "number": 2})
    outdated = refusal(photo.check, session, shot(key_of(one, older)), one, draw)
    assert outdated.code == "photo_other_sheet"
    bare = photo.prepare(encoded(rendered(sheet_with(None))[0]))
    assert refusal(photo.check, session, bare, one, draw).code == "photo_no_code"


def test_a_code_that_is_no_sheets_is_not_read_as_one():
    assert sheetkey.key_in("https://example.org/menu#1.abc") is None
    assert sheetkey.key_in(f"{settings.public_base_url}/floor/sheet#1.abc") == "1.abc"

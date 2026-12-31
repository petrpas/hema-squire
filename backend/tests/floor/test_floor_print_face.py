"""The face the floor's prints are set in (spec floor-console, Floor prints are
set in the tournament's print face; design print-floor-in-owner-face)."""

import json
import re

import pytest
import typst

from app.config import settings
from app.floor import sheets
from tests.floor.test_floor_bracket_print import full_bracket
from tests.floor.test_floor_officials import staffed
from tests.floor.test_floor_ranking_print import fencers, teams
from tests.floor.test_floor_results import finished
from tests.floor.test_floor_setup import BASE
from tests.floor.test_floor_sheets import FACES, full_sheet

# adopted from `hema-agent`, and nothing prints from it
UNUSED = {"pools_seed.typ"}


@pytest.mark.parametrize("face", FACES)
def test_every_print_finds_the_face(face, monkeypatch):
    """A face the fonts directory lacks falls back to Typst's own with no more
    than a warning, which the plain compile drops."""
    seen: list[str] = []
    compiled: list[str] = []

    def compile_noting_warnings(source, **kwargs):
        result, warnings = typst.compile_with_warnings(source, **kwargs)
        compiled.append(kwargs["sys_inputs"]["face"])
        seen.extend(warning.message for warning in warnings)
        return result

    monkeypatch.setattr(sheets.typst, "compile", compile_noting_warnings)

    sheets.pool_sheets([full_sheet(5)], roster=True, face=face)
    sheets.ranking_sheet("Cup", [fencers(4), teams(4)], face=face)
    sheets.bracket_sheet("Cup", "LS", [], full_bracket(16, 16), face=face)
    sheets.table_pdf("LS", "Cup", ["Pořadí", "Jméno"], [["1", "Šermíř Ř"]], face=face)

    assert compiled == [face] * 4
    assert not [message for message in seen if "unknown font family" in message]


@pytest.mark.parametrize("weight", ["regular", "bold"])
@pytest.mark.parametrize("face", FACES)
def test_digits_are_equally_wide(face, weight, tmp_path):
    source = tmp_path / "digits.typ"
    source.write_text(
        f"""#set text(font: "{face}", weight: "{weight}", size: 100pt, number-width: "tabular")
#context [#metadata(range(10).map(d => measure(str(d)).width.pt())) <widths>]""",
        encoding="utf-8",
    )

    (widths,) = json.loads(
        typst.query(
            str(source),
            "<widths>",
            field="value",
            font_paths=[str(sheets._FONTS)],
            ignore_system_fonts=True,
        )
    )

    assert len(widths) == 10
    # at 100pt: GFS Neohellenic's bold digits are drawn 0.2pt apart, which is
    # 0.03pt on paper; Crimson Pro's own, without the setting, are 24pt apart
    assert max(widths) - min(widths) < 0.5


def test_no_template_names_a_face_or_leaves_its_digits_uneven():
    setting = {
        path.name: re.findall(r"^.*\bfont:.*$", path.read_text(encoding="utf-8"), re.MULTILINE)
        for path in sheets._TEMPLATES.glob("*.typ")
        if path.name not in UNUSED
    }
    lines = [line for found in setting.values() for line in found]

    assert lines
    for line in lines:
        assert "font: sys.inputs.face" in line and 'number-width: "tabular"' in line


# ------------------------------------------------------------ whose tournament


@pytest.fixture
def faces(monkeypatch) -> list[str]:
    """The face of each print typeset, the typesetting itself left out."""
    seen: list[str] = []

    def fake(source, *, sys_inputs, **_):
        seen.append(sys_inputs["face"])
        return b"%PDF"

    monkeypatch.setattr(sheets.typst, "compile", fake)
    return seen


def download(client, headers, path: str) -> None:
    response = client.get(f"{BASE}/{path}", headers=headers)
    assert response.status_code == 200, response.text


OWNERS = pytest.mark.parametrize(
    ("listed", "face"),
    [("organizer@example.com", "GFS Neohellenic"), ("someone@example.com", "Crimson Pro")],
)


@OWNERS
def test_pools_bracket_and_standing_follow_the_owner(
    client, auth_headers, monkeypatch, faces, listed, face
):
    monkeypatch.setattr(settings, "house_font_owners", listed)
    organizer, ls = finished(client, auth_headers)

    for path in (
        f"pools/{ls}/sheets",
        f"pools/{ls}/sheets/1",
        f"pools/{ls}/ranking.pdf",
        f"bracket/{ls}/sheet",
        f"results/{ls}/pdf",
    ):
        download(client, organizer, path)

    assert faces == [face] * 5


@OWNERS
def test_the_officials_prints_follow_the_owner(
    client, auth_headers, monkeypatch, faces, listed, face
):
    monkeypatch.setattr(settings, "house_font_owners", listed)
    organizer, _ = staffed(client, auth_headers, ["Eva"])
    setup = client.get(f"{BASE}/setup", headers=organizer).json()

    for kind, subject in (("official", setup["officials"][0]), ("piste", setup["pistes"][0])):
        download(client, organizer, f"officials/print/{kind}/{subject['id']}")

    assert faces == [face] * 2


@pytest.mark.parametrize(
    ("listed", "face"),
    [("organizer@example.com", "GFS Neohellenic"), ("helper@example.com", "Crimson Pro")],
)
def test_a_team_members_download_follows_the_owner(
    client, auth_headers, monkeypatch, faces, listed, face
):
    monkeypatch.setattr(settings, "house_font_owners", listed)
    organizer, ls = finished(client, auth_headers)
    helper = auth_headers(email="helper@example.com", name="Helper")
    added = client.post(
        "/api/tournaments/cup/team", json={"email": "helper@example.com"}, headers=organizer
    )
    assert added.status_code == 201, added.text

    download(client, helper, f"pools/{ls}/sheets/1")

    assert faces == [face]

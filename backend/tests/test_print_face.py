"""The face a tournament's printouts are set in (spec roster-print, The print
face follows the tournament's owner)."""

from typing import get_args

import pytest
import typst

from app import rosterprint, typstprint
from app.board import printout
from app.config import settings
from app.models import Fencer, Tournament

FACES = get_args(typstprint.PrintFace)


def owned_by(email: str | None) -> Tournament:
    return Tournament(owner=Fencer(email=email, display_name="Owner"))


@pytest.fixture
def house(monkeypatch):
    monkeypatch.setattr(settings, "house_font_owners", "owner@example.org, club@example.org")


@pytest.mark.usefixtures("house")
@pytest.mark.parametrize(
    ("tournament", "face"),
    [
        (owned_by("owner@example.org"), "GFS Neohellenic"),
        (owned_by("club@example.org"), "GFS Neohellenic"),
        (owned_by("other@example.org"), "Crimson Pro"),
        (owned_by(None), "Crimson Pro"),
        (Tournament(), "Crimson Pro"),
    ],
    ids=["listed", "second-listed", "unlisted", "no-address", "no-owner"],
)
def test_the_face_follows_the_owner(tournament, face):
    assert typstprint.face_for(tournament) == face


def test_letter_case_and_whitespace_do_not_matter(monkeypatch):
    monkeypatch.setattr(settings, "house_font_owners", " Owner@Example.org ")

    assert typstprint.face_for(owned_by("owner@example.org")) == "GFS Neohellenic"


def test_an_empty_setting_prints_everything_in_crimson_pro(monkeypatch):
    monkeypatch.setattr(settings, "house_font_owners", "")

    assert typstprint.face_for(owned_by("owner@example.org")) == "Crimson Pro"


def test_both_faces_ship_in_four_styles():
    fonts = typst.Fonts(
        include_system_fonts=False,
        include_embedded_fonts=False,
        font_paths=[str(typstprint.FONTS)],
    )

    for face in FACES:
        styles = {(font.style, font.weight) for font in fonts.fonts() if font.family == face}
        assert styles == {("normal", 400), ("normal", 700), ("italic", 400), ("italic", 700)}, face


@pytest.fixture
def warnings_seen(monkeypatch):
    """Every Typst warning the printouts raise, which the plain compile drops:
    a face the fonts directory lacks falls back to Typst's own with only a
    warning."""
    seen: list[str] = []

    def compile_noting_warnings(*args, **kwargs):
        result, warnings = typst.compile_with_warnings(*args, **kwargs)
        seen.extend(warning.message for warning in warnings)
        return result

    monkeypatch.setattr(typstprint.typst, "compile", compile_noting_warnings)
    return seen


@pytest.mark.parametrize("face", FACES)
def test_every_template_finds_the_face(face, warnings_seen):
    rows = [["1", "Šermíř Ř", "CZ", "Klub", "10234", "12", "Ano"]]
    team_rows = [["1", "Wolves", "Šermíř Ř", "CZ", "Klub", "10234", "12", "Ano"]]

    columns = ["position", "name", "nat", "club", "hr_id", "rank", "paid"]
    team_columns = ["position", "team", *columns[1:]]
    rosterprint.render(
        [
            rosterprint.PrintedList("Cup — LS", columns, ["h"] * 7, rows, 1),
            rosterprint.PrintedList(
                "Cup — LS-T", team_columns, ["h"] * 8, team_rows, 1, "team", [0]
            ),
        ],
        "pdf",
        face,
    )
    printout.render(
        ("Cup", "Final Standings", "LS"), ["h"] * 4, [["1", "Šermíř", "CZ", "Klub"]], "pdf", face
    )
    printout.render(
        ("Cup", "Final Standings", "LST"), [], [["1", "Wolves", "Jan"]], "pdf", face, team=True
    )

    assert not [warning for warning in warnings_seen if "unknown font family" in warning]

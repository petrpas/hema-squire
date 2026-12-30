"""A day stored before the skeleton plans as it did (design add-day-skeleton
D9). The golden placements were recorded from the pre-skeleton scheduler on
these plain-data fixtures; each is translated by the migration's rules and
scheduled again, with no slack and no gaps between elimination rounds, since
both are new behaviour (designs add-day-skeleton, tune-floor-timing)."""

import json
from pathlib import Path

import pytest

from app.floor.engine import schedule as scheduling
from app.floor.engine.model import Choice
from app.floor.engine.schedule import schedule
from tests.floor.legacy_skeleton import translate

GOLDEN = json.loads((Path(__file__).parent / "fixtures" / "legacy_schedules.json").read_text())

# a sequence pin was a soft barrier inside one run: the next discipline's
# pools waited for the previous one's non-final work. As segments the
# barrier is whole: everything of the first segment ends first.
DIFFERS = {"sequence_pin"}


@pytest.fixture(autouse=True)
def _no_round_gaps(monkeypatch):
    """The pre-skeleton scheduler started a round when the one before it
    ended."""
    monkeypatch.setattr(scheduling, "round_gap", lambda rest, final: 0)


def _run(name: str):
    spec = GOLDEN[name]
    prob = translate(spec)
    choices = [Choice(discipline=int(d), k=k) for d, k in spec["k"].items()]
    return spec, prob, schedule(prob, choices)


def _unnumbered(activity: str) -> str:
    """Pools are numbered by wave since (change rework-floor-draw-screen), so a
    place is compared without its pool's number."""
    return activity.rsplit(":", 1)[0] if ":pool:" in activity else activity


@pytest.mark.parametrize("name", sorted(set(GOLDEN) - DIFFERS))
def test_a_migrated_day_places_as_before(name):
    spec, _, outcome = _run(name)

    assert outcome.overrun is None
    placed = [[_unnumbered(a.id), a.piste, a.day, a.start, a.end] for a in outcome.activities]
    assert sorted(placed) == sorted([_unnumbered(a[0]), *a[1:]] for a in spec["activities"])
    assert sorted({p for p, _ in outcome.reserve_used}) == spec["reserve_used"]


def test_a_sequence_pin_becomes_segments_in_its_order():
    spec, _, outcome = _run("sequence_pin")

    assert outcome.overrun is None
    assert len(outcome.activities) == len(spec["activities"])
    first, second = outcome.segments
    # the pin read 2 before 1
    assert all(a.end <= first.end for a in outcome.activities if a.discipline == 2)
    assert all(a.start >= second.start for a in outcome.activities if a.discipline == 1)

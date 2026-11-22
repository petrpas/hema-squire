"""Finals pistes and finals referees (spec floor-planner, Finals go on finals
pistes; Finals referees are taken first and spared; spec floor-officials, The
finals are their own blocks). No database."""

from hypothesis import given, settings
from hypothesis import strategies as st

from app.floor.engine.model import Activity, Plan, Problem
from app.floor.engine.officials import blocks, order
from app.floor.engine.variants import plan
from tests.floor.engine_fixtures import (
    crew,
    day,
    discipline,
    fmt,
    items,
    lane,
    problem,
    segment,
)


def first(prob: Problem) -> Plan:
    found = plan(prob)
    assert found.variants, found.infeasible
    return found.variants[0]


def finals_of(variant: Plan) -> list[Activity]:
    return [a for a in variant.activities if a.final]


def test_finals_go_only_on_the_finals_piste_and_wait_for_it():
    sabre, longsword = discipline(1, 16, format=fmt(third=True)), discipline(2, 16)
    variant = first(problem(sabre, longsword, piste_count=4, finals=(3,)))

    finals = finals_of(variant)
    assert {a.piste for a in finals} == {3}
    for i, a in enumerate(finals):
        assert not any(a.start < b.end and b.start < a.end for b in finals[i + 1 :])


def test_a_lane_without_a_finals_piste_is_warned_of():
    rapier = discipline(1, 14)
    days = (day(0, "09:00", "21:00", segment(1, lane((1, 2, 3), items(1)))),)
    variant = first(problem(rapier, days=days, piste_count=4, finals=(4,)))

    assert {a.piste for a in finals_of(variant)} <= {1, 2, 3}
    assert variant.metrics.finals_off == ((1, 1),)


def test_without_finals_pistes_nothing_changes():
    # the final and the third-place bout run side by side, as any two bouts may
    variant = first(problem(discipline(1, 16, format=fmt(third=True)), piste_count=4))

    final, third = sorted(finals_of(variant), key=lambda a: a.id)
    assert final.start == third.start and final.piste != third.piste
    assert variant.metrics.finals_off == ()


def test_a_finals_referee_leads_the_final():
    # Eva (2) is Sabre's finals referee; Karel (1) comes first in Setup
    karel, eva = crew(1) + crew(1, first=2, finals=(1,))
    variant = first(problem(discipline(1, 14), piste_count=2, officials=(karel, eva)))

    final = next(a for a in finals_of(variant) if a.round > 0 and a.ordinal == 1)
    seat = next(s for s in variant.seats if s.activity == final.id and s.slot == 0)
    assert seat.official == 2


def test_a_finals_referee_is_spared():
    # Eva's 40 minutes count as 80 against Karel's 60
    eva = order(False, False, 1, 40, 1, spared=True)
    karel = order(False, False, 1, 60, 2)

    assert karel < eva


def test_the_finals_are_their_own_blocks():
    semi = Activity("SB:r2:1", 1, "bout", 1, 2, 1, 0, 600, 610)
    final = Activity("SB:r3:1", 1, "bout", 1, 3, 1, 0, 612, 622, final=True)

    found = blocks([semi, final], {1: 10}, {(1, "elim"): 1})

    assert [b.activities for b in found] == [("SB:r2:1",), ("SB:r3:1",)]
    assert [b.final for b in found] == [False, True]


def test_the_finals_rest_is_stated():
    referees = crew(2) + crew(1, first=3, finals=(1,))
    variant = first(problem(discipline(1, 28), piste_count=2, officials=referees))

    ((official, discipline_id, minutes, pause),) = variant.metrics.finals_rest
    assert (official, discipline_id) == (3, 1)
    assert minutes >= 0
    assert pause is None or pause >= 0


@settings(max_examples=20, deadline=None)
@given(
    sizes=st.lists(st.integers(8, 30), min_size=1, max_size=3),
    pistes=st.integers(2, 5),
    marked=st.integers(1, 5),
    third=st.booleans(),
)
def test_every_final_is_on_a_finals_piste(sizes, pistes, marked, third):
    disciplines = tuple(discipline(i + 1, n, format=fmt(third=third)) for i, n in enumerate(sizes))
    prob = problem(*disciplines, piste_count=pistes, finals=(min(marked, pistes),))

    for variant in plan(prob).variants:
        assert all(a.piste == min(marked, pistes) for a in finals_of(variant))

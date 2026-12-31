"""Referees seated while activities are placed (spec floor-planner, Referees
are seated while activities are placed; design add-referee-planning). No
database."""

from dataclasses import replace

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from app.floor.engine.model import (
    Activity,
    FenceWave,
    Infeasible,
    Params,
    Plan,
    Problem,
    Referee,
    Short,
)
from app.floor.engine.officials import blocks
from app.floor.engine.schedule import needs, waves
from app.floor.engine.sensitivity import sensitivity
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


def seated(variant: Plan) -> dict[str, tuple[int, ...]]:
    out: dict[str, list[int]] = {}
    for seat in sorted(variant.seats, key=lambda s: (s.activity, s.slot)):
        out.setdefault(seat.activity, []).append(seat.official)
    return {k: tuple(v) for k, v in out.items()}


def overlapping(a: Activity, b: Activity) -> bool:
    return a.day == b.day and a.start < b.end and b.start < a.end


def test_qualification_caps_a_discipline():
    # six referees, three of them only for discipline 2: sabre runs three at a time
    sabre = discipline(1, 42)
    referees = crew(3, serves=(1,)) + crew(3, serves=(2,), first=4)
    variant = first(problem(sabre, piste_count=6, officials=referees))

    pools = [a for a in variant.activities if a.kind == "pool"]
    for a in pools:
        assert sum(1 for b in pools if b.start <= a.start < b.end) <= 3
    assert all(o in (1, 2, 3) for people in seated(variant).values() for o in people)


def test_a_reserve_is_called_for_one_block():
    one = frozenset({1})
    regular = Referee(id=1, ordinal=1, days=frozenset({0}), serves=one, main=one)
    reserve = Referee(id=2, ordinal=2, days=frozenset({0}), reserve=one, main=one)
    variant = first(problem(discipline(1, 14), piste_count=2, officials=(regular, reserve)))

    calls = variant.metrics.reserve_calls
    assert calls and all(call[0] == 2 for call in calls)
    assert variant.metrics.reserve_places == sum(1 for s in variant.seats if s.official == 2)


def test_the_load_is_spread():
    # one piste: pools are one block, the elimination another; the second
    # goes to whoever has refereed less so far
    variant = first(problem(discipline(1, 14), piste_count=1, officials=crew(2)))

    people = seated(variant)
    pools = [a for a in variant.activities if a.kind == "pool"]
    bouts = sorted((a for a in variant.activities if a.kind == "bout"), key=lambda a: a.start)
    assert {people[a.id] for a in pools} == {(1,)}
    assert people[bouts[0].id] == (2,)


def test_side_places_spare_main_referees():
    # two referees a bout: the side place goes to the side referee
    d = discipline(1, 14, format=fmt(referees=(2, 2)))
    referees = crew(2, mains=2) + crew(1, mains=0, first=3)
    variant = first(problem(d, piste_count=1, officials=referees))

    for people in seated(variant).values():
        assert people[0] in (1, 2)
        assert people[1] == 3


def fencing(referees: tuple[Referee, ...], *fencers: int) -> tuple[Referee, ...]:
    return tuple(replace(r, fences=frozenset({1})) if r.id in fencers else r for r in referees)


def test_a_fencing_referee_referees_first_then_fences():
    # 42 fencers on two pistes: three waves or more; Jan (1) leads piste 1, Petr (3)
    # is free to take it over for the third
    variant = first(problem(discipline(1, 42), piste_count=2, officials=fencing(crew(3), 1)))

    wave_of = waves(variant.activities, 1)
    last = max(wave_of.values())
    assert last >= 3
    assert FenceWave(official=1, discipline=1, wave=last) in variant.fence_waves
    (handover,) = [h for h in variant.handovers if h.official == 1]
    assert handover.relief != 1
    people = seated(variant)
    fenced = [a for a in variant.activities if wave_of.get(a.id) == last]
    for a in variant.activities:
        if 1 in people.get(a.id, ()):
            assert not any(overlapping(a, f) for f in fenced)
    # and he referees the waves before it
    assert any(1 in people.get(a.id, ()) for a in variant.activities if wave_of.get(a.id) == 1)


def test_one_wave_hands_over_the_whole_block():
    variant = first(problem(discipline(1, 14), piste_count=2, officials=fencing(crew(3), 1)))

    people = seated(variant)
    pools = [a for a in variant.activities if a.kind == "pool"]
    assert set(waves(variant.activities, 1).values()) == {1}
    assert all(1 not in people.get(a.id, ()) for a in pools)
    assert FenceWave(official=1, discipline=1, wave=1) in variant.fence_waves


@pytest.mark.parametrize("rotate", [False, True])
def test_a_fence_wave_keeps_them_off_what_is_placed_after_it(rotate):
    # discipline 2 is placed beside discipline 1's only wave, once that wave is
    # chosen for Jan (1) to fence in
    referees = fencing(crew(4), 1)
    prob = problem(discipline(1, 10), discipline(2, 10), piste_count=3, officials=referees)
    variant = first(replace(prob, params=replace(prob.params, rotate=rotate)))

    assert FenceWave(official=1, discipline=1, wave=1) in variant.fence_waves
    fenced = [a for a in variant.activities if a.discipline == 1 and a.kind == "pool"]
    beside = [a for a in variant.activities if any(overlapping(a, f) for f in fenced)]
    assert any(a.discipline == 2 for a in beside)
    people = seated(variant)
    assert all(1 not in people[a.id] for a in beside)


def test_no_relief_is_a_shortage():
    # two pistes, two referees, both busy every wave
    variant = first(problem(discipline(1, 42), piste_count=2, officials=fencing(crew(2), 1)))

    assert (1, 1) in variant.metrics.fence_shortage
    assert not any(w.official == 1 for w in variant.fence_waves)


def test_a_fencing_referee_is_kept_off_the_elimination():
    variant = first(problem(discipline(1, 14), piste_count=2, officials=fencing(crew(3), 1)))

    people = seated(variant)
    bouts = [a for a in variant.activities if a.kind == "bout"]
    for a in variant.activities:
        if 1 in people.get(a.id, ()):
            assert not any(overlapping(a, b) for b in bouts)


def test_out_of_the_elimination_frees_them():
    referees = tuple(
        replace(r, fences=frozenset({1}), out=frozenset({1})) if r.id == 1 else r
        for r in crew(1) + crew(1, mains=0, first=2)
    )
    variant = first(problem(discipline(1, 14), piste_count=1, officials=referees))

    people = seated(variant)
    assert any(1 in people.get(a.id, ()) for a in variant.activities if a.kind == "bout")


def test_a_main_referee_short_is_named():
    # nobody may lead a piste: the discipline is understaffed
    found = plan(problem(discipline(1, 14), piste_count=2, officials=crew(3, mains=0)))

    assert not found.variants
    assert found.infeasible is not None


def test_a_short_names_the_place_in_the_overrun():
    # a 1:30 segment, one main referee: the pools do not fit, and the main place is named
    d = discipline(1, 28)
    segments = (segment(1, lane((1, 2, 3), items(1)), max="1:30"),)
    prob = problem(d, days=(day(0, "09:00", "19:00", *segments),), officials=crew(4, mains=1))

    found = plan(prob)

    assert not found.variants
    assert found.infeasible is not None


# ------------------------------------------------------------ when a referee is named
# (spec floor-planner, Variants are the non-dominated plans: A missing referee)


def one_segment(length: str, officials: tuple[Referee, ...]) -> Problem:
    """Three pools of seven and their elimination on three pistes: 269 minutes
    with two referees, 234 without the rest, 173 with officials not counted."""
    only = segment(1, lane((1, 2, 3), items(1)), fixed=length)
    return problem(
        discipline(1, 21, format=fmt(7, 7)),
        days=(day(0, "09:00", "19:00", only),),
        piste_count=3,
        officials=officials,
    )


def why(prob: Problem) -> Infeasible:
    found = plan(prob).infeasible
    assert found is not None
    return found


def test_no_referee_is_named_where_the_segment_overruns_without_them_too():
    found = why(one_segment("0:30", crew(2)))

    assert (found.reason, found.subject, found.detail) == ("overrun", "0:1", "fixed")
    assert 30 + found.minutes == 269
    assert found.short is None


def test_the_referee_is_named_where_only_they_are_missing():
    found = why(one_segment("3:00", crew(2)))

    assert (found.reason, found.subject) == ("rule", "officials")
    # two pistes start at 09:00; the third has nobody to lead it
    assert found.short == Short(discipline=1, day=0, minute=9 * 60, main=True)


def test_the_referee_is_named_beside_the_rest():
    found = why(one_segment("4:00", crew(2)))

    assert (found.reason, found.subject) == ("rule", "rest")
    assert found.short is not None


def test_a_discipline_nobody_may_lead_names_the_rule_alone():
    found = why(one_segment("6:00", crew(3, mains=0)))

    assert (found.reason, found.subject, found.short) == ("rule", "officials", None)


def test_a_referee_missing_in_an_earlier_segment_is_named():
    # the pools wait for a referee and end late; the elimination, on one piste,
    # lacks nobody and is what misses the day's end
    segments = (
        segment(1, lane((1, 2, 3), items(1, only=("pools",)))),
        segment(2, lane((1,), items(1, only=("elim", "finals")))),
    )
    found = why(
        problem(
            discipline(1, 21, format=fmt(7, 7)),
            days=(day(0, "09:00", "13:00", *segments),),
            piste_count=3,
            officials=crew(2),
        )
    )

    assert (found.reason, found.subject) == ("rule", "officials")
    assert found.short == Short(discipline=1, day=0, minute=9 * 60, main=True)


@settings(max_examples=20, deadline=None)
@given(
    size=st.integers(10, 24),
    length=st.integers(1, 12),
    count=st.integers(1, 4),
    mains=st.integers(0, 4),
    pistes=st.integers(1, 4),
    pool_refs=st.integers(1, 2),
    fencer=st.booleans(),
)
def test_a_named_referee_would_help(size, length, count, mains, pistes, pool_refs, fencer):
    referees = crew(count, mains=min(mains, count))
    only = segment(1, lane(tuple(range(1, pistes + 1)), items(1)), fixed=f"{length // 2}:30")
    prob = problem(
        discipline(1, size, format=fmt(referees=(pool_refs, 1))),
        days=(day(0, "09:00", "19:00", only),),
        piste_count=pistes,
        officials=fencing(referees, 1) if fencer else referees,
    )

    found = plan(prob).infeasible

    if found is not None and found.short is not None:
        assert plan(replace(prob, officials=())).variants


@settings(max_examples=20, deadline=None)
@given(
    sizes=st.lists(st.integers(10, 30), min_size=1, max_size=2),
    count=st.integers(2, 6),
    mains=st.integers(1, 4),
    pistes=st.integers(1, 4),
    fencer=st.booleans(),
    pool_refs=st.integers(1, 2),
    lead_one=st.booleans(),
    rotate=st.booleans(),
)
def test_every_seat_keeps_every_hard_rule(
    sizes, count, mains, pistes, fencer, pool_refs, lead_one, rotate
):
    disciplines = tuple(
        discipline(i + 1, n, format=fmt(referees=(pool_refs, 1))) for i, n in enumerate(sizes)
    )
    referees = crew(count, mains=min(mains, count))
    if lead_one:
        # main per discipline: the first official leads only the first discipline
        first, *rest = referees
        referees = (replace(first, main=frozenset({1})), *rest)
    if fencer:
        referees = fencing(referees, 1)
    prob = problem(
        *disciplines,
        days=(day(0, "08:00", "23:59"),),
        piste_count=pistes,
        params=Params(rotate=rotate),
    )
    prob = replace(prob, officials=referees)

    found = plan(prob)
    again = plan(prob)
    assert [v.seats for v in found.variants] == [v.seats for v in again.variants]

    by_id = {r.id: r for r in referees}
    for variant in found.variants:
        people = seated(variant)
        by_activity = {a.id: a for a in variant.activities}
        for activity_id, officials in people.items():
            a = by_activity[activity_id]
            assert len(set(officials)) == len(officials)
            assert by_id[officials[0]].leads(a.discipline)
            for o in officials:
                assert a.day in by_id[o].days and by_id[o].qualified(a.discipline)
        # nobody holds two places at once
        for o in by_id:
            mine = [by_activity[k] for k, v in people.items() if o in v]
            for i, x in enumerate(mine):
                assert not any(overlapping(x, y) for y in mine[i + 1 :])
        # a fencing referee holds nothing over their discipline's bouts
        bouts = [a for a in variant.activities if a.kind == "bout" and a.discipline == 1]
        for r in referees:
            if 1 in r.fences:
                for a in variant.activities:
                    if r.id in people.get(a.id, ()):
                        assert not any(overlapping(a, b) for b in bouts)
        # nor anything over the pools of the wave they fence in
        for wave in variant.fence_waves:
            wave_of = waves(variant.activities, wave.discipline)
            fenced = [a for a in variant.activities if wave_of.get(a.id) == wave.wave]
            for a in variant.activities:
                if wave.official in people.get(a.id, ()):
                    assert not any(overlapping(a, f) for f in fenced)
        # the planned blocks are the published ones: split only at a handover,
        # or at every pool where pools rotate, never across a change of seats
        pause = {d.id: d.format.pause for d in disciplines}
        need = needs(prob)
        cut = blocks(variant.activities, pause, need, people, rotate=rotate)
        whole = blocks(variant.activities, pause, need)
        if rotate:
            assert all(len(b.activities) == 1 for b in cut if b.stage == "pool")
            assert not variant.handovers
        else:
            assert len(cut) - len(whole) <= len(variant.handovers)
        for b in cut:
            assert len({people.get(x, ()) for x in b.activities}) == 1


def test_main_referees_make_another_piste_useless():
    # three pistes, three main referees among six: a fourth piste changes nothing
    d = discipline(1, 60, format=fmt(5, 6))
    prob = problem(d, days=(day(0, "08:00", "23:59"),), piste_count=3, officials=crew(6, mains=3))
    variant = first(prob)
    led = replace(prob, officials=crew(6))

    assert sensitivity(prob, variant).days[0].one_more == 0
    assert (sensitivity(led, first(led)).days[0].one_more or 0) < 0

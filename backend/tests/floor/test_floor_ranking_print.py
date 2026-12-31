"""The ranking after the pools on paper (spec floor-pools, The ranking prints
for the wall; design print-pool-ranking)."""

import pytest
from sqlalchemy import select

from app.floor import sheets
from app.floor.models import FloorFormat, FloorSnapshot, FloorSnapshotEntrant
from app.floor.sheets import Figures, RankedFencer, RankedTeam, RankingSection
from app.models import Discipline, DisciplineKind
from tests.floor.test_floor_bracket import taking_over, view
from tests.floor.test_floor_pools import drawn, finish, pools_of
from tests.floor.test_floor_roster import db_session
from tests.floor.test_floor_setup import BASE, ok
from tests.floor.test_floor_sheets import FACES, pdf_pages
from tests.floor.test_floor_stopped import close, injured, mark, ranked, seeds
from tests.floor.test_floor_team_draw import draw, ready
from tests.test_entrants import register

LONG = "Maximiliána Bartolomějská-Schwarzenbergová z Hradce Králové"


def fencers(count: int, *, advance: int | None = 16, source: str | None = None) -> RankingSection:
    """A section with everything stated and nothing short."""
    return RankingSection(
        discipline="Dlouhý meč smíšený, pokročilí a mistři, kvalifikace " * 2,
        title="pool results",
        source=source,
        advance=advance,
        fencers=[
            RankedFencer(
                name=f"{LONG} {n}",
                club="Spolek historického šermu mistra Jana z Trocnova " * 2,
                stopped=n == count,
                figures=Figures(4, 5, 20, 1) if n < count else None,
            )
            for n in range(1, count + 1)
        ],
    )


def teams(count: int) -> RankingSection:
    return RankingSection(
        discipline="Longsword Teams",
        title="pool results",
        source="Longsword Open",
        advance=count,
        teams=[
            RankedTeam(f"{LONG} {n}", 4.67, [(2, LONG), (4, LONG), (9, LONG)], stopped=False)
            for n in range(1, count + 1)
        ],
    )


# ------------------------------------------------------------ the page


@pytest.mark.parametrize("face", FACES)
@pytest.mark.parametrize(("count", "pages"), [(4, 1), (29, 1), (39, 1), (40, 2), (65, 2), (79, 3)])
def test_a_ranking_takes_a_page_for_every_39_fencers(count, pages, face):
    pdf = sheets.ranking_sheet("Memoriál " * 20, [fencers(count)], face=face)

    assert pdf_pages(pdf) == pages


@pytest.mark.parametrize("face", FACES)
def test_each_section_starts_a_page(face):
    found = [fencers(12), teams(8), fencers(8, source="Longsword Open")]

    assert pdf_pages(sheets.ranking_sheet("Cup", found, face=face)) == 3


def test_a_name_is_text_and_never_syntax():
    section = RankingSection(
        "[LS]",
        "pool results",
        "#pagebreak()",
        1,
        fencers=[RankedFencer("#pagebreak()", "*A* _b_ $x$ @c <d> ] [", False, None)],
    )
    team = RankingSection(
        "TM", "pool results", None, 1, teams=[RankedTeam("#[", None, [(1, "\\ ]")], True)]
    )

    pdf = sheets.ranking_sheet("#pagebreak()", [section, team], face="Crimson Pro")

    assert pdf_pages(pdf) == 2


# ------------------------------------------------------------ what it states


@pytest.fixture
def printed(monkeypatch) -> list[RankingSection]:
    """What the endpoint hands the template, without typesetting it."""
    seen: list[RankingSection] = []

    def fake(tournament, found, *, face):
        seen[:] = found
        return b"%PDF"

    monkeypatch.setattr(sheets, "ranking_sheet", fake)
    return seen


def ask(client, headers, discipline: int):
    return client.get(f"{BASE}/pools/{discipline}/ranking.pdf", headers=headers)


def as_shown(body: dict) -> list[tuple[str, Figures]]:
    """The tab's ranking, as the print states it."""
    return [
        (body["names"][r["key"]], Figures(r["v"], r["m"], r["ts"], r["tr"]))
        for r in body["standings"]["ranking"]
    ]


def test_the_ranking_prints(client, auth_headers):
    organizer, ls = drawn(client, auth_headers)
    finish(client, organizer, ls)

    response = ask(client, organizer, ls)

    assert response.status_code == 200, response.text
    assert response.headers["content-type"] == "application/pdf"
    assert pdf_pages(response.content) == 1


def test_paper_and_console_agree_before_closing_and_after(client, auth_headers, printed):
    organizer, ls = drawn(client, auth_headers)
    session = db_session()
    session.scalars(select(FloorFormat).where(FloorFormat.discipline_id == ls)).one().advance = 4
    session.commit()
    finish(client, organizer, ls)
    first = ranked(client, organizer, ls)[0]
    ok(mark(client, organizer, ls, first))
    body = pools_of(client, organizer, ls)

    assert ask(client, organizer, ls).status_code == 200
    (before,) = list(printed)
    ok(close(client, organizer, ls))
    assert ask(client, organizer, ls).status_code == 200
    (after,) = printed

    assert [(f.name, f.figures) for f in before.fencers] == as_shown(body)
    assert (before.advance, before.source) == (4, None)
    assert [f.name for f in before.fencers if f.stopped] == [body["names"][first]]
    assert before.fencers[-1].stopped
    assert after == before


def test_a_missing_bout_refuses_the_print(client, auth_headers):
    organizer, ls, key = injured(client, auth_headers)

    refused = ask(client, organizer, ls)
    ok(mark(client, organizer, ls, key))

    assert (refused.status_code, refused.json()["detail"]) == (409, "pools_incomplete")
    assert ask(client, organizer, ls).status_code == 200


def test_teams_print_before_their_members(client, auth_headers, printed):
    organizer, tm, _ = ready(client, auth_headers)
    ok(draw(client, organizer, tm))
    ok(client.post(f"{BASE}/pools/{tm}/announce", headers=organizer))
    finish(client, organizer, tm)
    first = pools_of(client, organizer, tm)["teams"][0]["key"]
    ok(mark(client, organizer, tm, first))
    body = pools_of(client, organizer, tm)
    names = body["names"]
    at = {r["key"]: n for n, r in enumerate(body["standings"]["ranking"], start=1)}

    assert ask(client, organizer, tm).status_code == 200
    shown, members = printed

    assert [(t.name, t.figure, t.stopped) for t in shown.teams] == [
        (names[t["key"]], t["figure"], t["key"] == first) for t in body["teams"]
    ]
    for team, row in zip(shown.teams, body["teams"], strict=True):
        counted = sorted((at[m], names[m]) for m in row["members"])[: len(row["places"])]
        assert team.members == counted
        assert [place for place, _ in team.members] == row["places"]
    # the teams advance, not their members
    assert (shown.advance, members.advance) == (3, None)
    assert [(f.name, f.figures) for f in members.fencers] == as_shown(body)


# ------------------------------------------------------------ shared pools


def test_an_individual_target_prints_in_the_order_that_seeds_it(client, auth_headers, printed):
    organizer, ids = taking_over(client, auth_headers)
    source, target = ids["LS"], ids["SB"]
    finish(client, organizer, source)
    stopped = ranked(client, organizer, source)[0]
    ok(mark(client, organizer, source, stopped))
    body = pools_of(client, organizer, source)

    assert ask(client, organizer, source).status_code == 200
    own, taken = list(printed)
    ok(close(client, organizer, source))
    seeded = seeds(client, organizer, target)
    names = view(client, organizer, target)["names"]

    assert [(f.name, f.figures) for f in own.fencers] == as_shown(body)
    # asked before the pools closed, and equal to what the bracket proposes after
    assert taken.advance == len(seeded) == 10
    assert [f.name for f in taken.fencers] == [names[k] for k in [*seeded, stopped]]
    figures = dict(as_shown(body))
    assert [f.figures for f in taken.fencers] == [figures.get(f.name) for f in taken.fencers]
    # the one the source does not place, above only who does not continue
    assert (taken.fencers[-2].name, taken.fencers[-2].figures) == ("Late Comer", None)
    assert taken.fencers[-1].stopped
    assert taken.source == own.discipline


def test_a_team_target_prints_its_teams_by_places_in_the_source(client, auth_headers, printed):
    organizer, ids = taking_over(client, auth_headers)
    source, target = ids["LS"], ids["SB"]
    finish(client, organizer, source)
    order = ranked(client, organizer, source)
    names = pools_of(client, organizer, source)["names"]
    lineups = {
        "Draci": [order[8], order[1], order[3]],
        "Vlci": [order[2], order[0]],
        # too few of them fenced the source's pools
        "Lvi": [order[5], "reg:999999"],
        "Sovy": [],
    }
    session = db_session()
    discipline = session.get(Discipline, target)
    assert discipline is not None
    discipline.kind = DisciplineKind.TEAM
    discipline.team_min, discipline.team_max = 2, 4
    snapshot = session.scalars(
        select(FloorSnapshot).where(FloorSnapshot.discipline_id == target)
    ).one()
    for row in session.scalars(
        select(FloorSnapshotEntrant).where(FloorSnapshotEntrant.snapshot_id == snapshot.id)
    ):
        session.delete(row)
    session.flush()
    for n, (name, members) in enumerate(lineups.items()):
        session.add(
            FloorSnapshotEntrant(
                snapshot_id=snapshot.id,
                entrant_key=f"team:{n}",
                kind="team",
                name=name,
                members=members,
                lineup=[],
            )
        )
    session.commit()

    assert ask(client, organizer, source).status_code == 200
    own, taken = printed

    assert len(own.fencers) == 10 and own.source is None
    assert taken.source == own.discipline
    assert [(t.name, t.figure, t.members) for t in taken.teams] == [
        ("Vlci", 2.0, [(1, names[order[0]]), (3, names[order[2]])]),
        ("Draci", 3.0, [(2, names[order[1]]), (4, names[order[3]])]),
        ("Lvi", None, [(6, names[order[5]])]),
        ("Sovy", None, []),
    ]
    assert taken.advance == 4
    listed = pools_of(client, organizer, source)["taken_by"]
    assert [(t["advance"], t["most"], t["total"]) for t in listed] == [(4, 4, 4)]

    # the format's count holds for a team target too
    count = {"advance": 3}
    ok(client.put(f"{BASE}/pools/{target}/advance", json=count, headers=organizer))
    assert ask(client, organizer, source).status_code == 200
    assert [section.advance for section in printed] == [10, 3]


def test_every_target_of_the_pools_prints_and_none_prints_alone(client, auth_headers, printed):
    organizer, ids = taking_over(client, auth_headers)
    client.post(
        "/api/tournaments/cup/disciplines",
        json={"slug": "LW", "weapon": "LS", "capacity": 10, "fee": 800},
        headers=organizer,
    )
    register(client, auth_headers(email="third@example.com", name="Third Comer"), ("LW",))
    session = db_session()
    third = session.scalars(select(Discipline).where(Discipline.slug == "LW")).one()
    copied = session.scalars(
        select(FloorFormat).where(FloorFormat.discipline_id == ids["SB"])
    ).one()
    values = {c.key: getattr(copied, c.key) for c in FloorFormat.__table__.columns if c.key != "id"}
    session.add(FloorFormat(**{**values, "discipline_id": third.id}))
    session.commit()
    finish(client, organizer, ids["LS"])

    assert ask(client, organizer, ids["LS"]).status_code == 200
    refused = ask(client, organizer, ids["SB"])

    assert [len(s.fencers) for s in printed] == [10, 11, 1]
    source = printed[0].discipline
    assert [s.source for s in printed] == [None, source, source]
    assert (refused.status_code, refused.json()["detail"]) == (409, "taken_over")

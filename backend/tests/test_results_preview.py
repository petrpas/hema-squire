"""The card a link-preview crawler gets on a tournament's results (spec
results-previews): the podium, then what `club` and `team` keep, `…` where
rows are left out, the time it was built, a flag as its emoji and Russia as
`rus`, inside Discord's limits with source text kept as text, and the not-yet
card where nothing published answers."""

import json
import re
from datetime import UTC, date, datetime

from app.board.schemas import ResultDisciplineOut, ResultEntryOut, ResultsOut
from app.linkpreview import COMPONENT_BUDGET, PAYLOAD_BUDGET, component_count
from app.models import Discipline, DisciplineKind, Tournament
from app.resultspreview import (
    FIGURE_SPACE,
    GAP,
    MEDALS,
    Filter,
    listing,
    results_document,
    standings_embed,
)
from tests.test_board_api import ROLES, TABLE, upload
from tests.test_board_api import setup as board_cup

# 17:30 UTC on a winter evening: 18:30 in Prague
NOW = datetime(2026, 12, 20, 17, 30, tzinfo=UTC)
CZECH_FLAG = "\U0001f1e8\U0001f1ff"


def cup() -> Tournament:
    tournament = Tournament(
        slug="cup", display_name="Brno Open", date=date(2026, 12, 5), timezone="Europe/Prague"
    )
    tournament.disciplines = [
        Discipline(name=name, slug=slug, kind=DisciplineKind.INDIVIDUAL, capacity=64)
        for name, slug in (("Longsword", "LS"), ("Sabre", "SB"), ("Rapier", "RA"))
    ]
    return tournament


def entry(place: int, name: str, club: str | None = None, **fields) -> ResultEntryOut:
    values = {"nationality": None, "country": None, "hr_id": None, "members": None, **fields}
    return ResultEntryOut(place=place, name=name, club=club, **values)


def discipline(
    entries: list[ResultEntryOut], slug="LS", name="Longsword", team=False
) -> ResultDisciplineOut:
    return ResultDisciplineOut(slug=slug, name=name, team=team, standing=entries)


def numbered(count: int, clubs: dict[int, str] | None = None) -> ResultDisciplineOut:
    clubs = clubs or {}
    return discipline(
        [entry(p, f"Fencer {p}", clubs.get(p, "Elsewhere")) for p in range(1, count + 1)]
    )


def places(d: ResultDisciplineOut, query: Filter, **kwargs) -> list[int | str]:
    return [GAP if i is None else d.standing[i].place for i in listing(d, query, **kwargs)]


def query(*pairs: tuple[str, str]) -> Filter:
    return Filter.of(list(pairs))


def walk(component: dict):
    yield component
    for child in component.get("components", []):
        yield from walk(child)


def card(*disciplines: ResultDisciplineOut, slug: str | None = "LS", q: Filter | None = None):
    text = standings_embed(cup(), list(disciplines), slug, q or Filter(), NOW)
    return text, json.loads(text)["component"]


def texts(component: dict) -> list[str]:
    return [c["content"] for c in walk(component) if c["type"] == 10]


# ------------------------------------------------------------------ row selection


def test_podium_then_our_fencers():
    longsword = numbered(48, {14: "KHŠ Ostrava", 15: "KHŠ Ostrava", 31: "Ostrava"})
    assert places(longsword, query(("club", "ostrava"))) == [1, 2, 3, GAP, 14, 15, GAP, 31, GAP]


def test_a_shared_third_place_is_all_podium():
    shared = discipline([entry(p, f"F{i}") for i, p in enumerate([1, 2, 3, 3, 5, 6])])
    assert places(shared, query(("club", "nowhere"))) == [1, 2, 3, 3, GAP]


def test_our_fencer_on_the_podium_is_listed_once():
    longsword = numbered(10, {2: "Ostrava", 4: "Ostrava"})
    assert places(longsword, query(("club", "ostrava"))) == [1, 2, 3, 4, GAP]


def test_no_gap_after_the_last_row():
    longsword = numbered(6, {6: "Ostrava"})
    assert places(longsword, query(("club", "ostrava"))) == [1, 2, 3, GAP, 6]


def test_without_a_filter_a_discipline_lists_everything():
    assert places(numbered(6), Filter()) == [1, 2, 3, 4, 5, 6]


def test_the_tournaments_card_without_a_filter_lists_podiums():
    _, component = card(numbered(10), numbered(2), slug=None)
    longsword, sabre = texts(component)[1:3]
    assert longsword.startswith("**Longsword**\n")
    assert longsword.splitlines()[-1] == GAP
    assert len(longsword.splitlines()) == 1 + 3 + 1
    # two rows, both on the podium: nothing left out, no gap
    assert GAP not in sabre


# ------------------------------------------------------------------ the filter


def test_diacritics_and_case_are_ignored():
    longsword = numbered(10, {7: "Šermířský klub Žďár"})
    assert 7 in places(longsword, query(("club", "ZDAR")))
    assert 7 in places(longsword, query(("club", "  sermirsky   KLUB ")))


def test_team_or_club_on_a_team_discipline():
    def team(place, name, member_club):
        return entry(place, name, members=[{"name": "X", "club": member_club}])

    teams = discipline(
        [
            team(1, "A", "x"),
            team(2, "B", "x"),
            team(3, "C", "x"),
            team(4, "D", "x"),
            team(5, "Draci", "Jinde"),
            team(6, "E", "x"),
            team(7, "Rytíři", "Duelanti"),
            team(8, "F", "x"),
        ],
        team=True,
    )
    q = query(("team", "draci"), ("club", "duelanti"))
    assert places(teams, q) == [1, 2, 3, GAP, 5, GAP, 7, GAP]
    _, component = card(teams, q=q)
    rows = texts(component)[1].splitlines()
    assert rows[4] == "5\\. Draci"
    assert rows[6] == "7\\. Rytíři"


def test_team_keeps_no_individual():
    longsword = numbered(6)
    longsword.standing[4].name = "Draci"
    assert places(longsword, query(("team", "draci"))) == [1, 2, 3, GAP]


def test_a_repeated_club_widens_the_match():
    longsword = numbered(10, {5: "KHŠ Ostrava", 8: "Klub historického šermu Ostrava"})
    q = query(("club", "KHŠ Ostrava"), ("club", "Klub historického šermu Ostrava"))
    assert places(longsword, q) == [1, 2, 3, GAP, 5, GAP, 8, GAP]


def test_empty_values_are_no_filter():
    assert not query(("club", ""), ("team", "  "), ("club", "--")).given
    assert places(numbered(5), query(("club", ""))) == [1, 2, 3, 4, 5]


def test_a_filter_keeping_nobody_is_still_stated():
    _, component = card(numbered(10), q=query(("club", "nowhere")))
    shown = texts(component)
    assert shown[1].splitlines()[-1] == GAP
    assert shown[-1].splitlines()[0] == "-# Filter: nowhere"


def test_other_parameters_change_nothing():
    longsword = numbered(40, {20: "Ostrava"})
    plain = card(longsword, q=Filter.of([("club", "ostrava")]))[0]
    versioned = card(longsword, q=Filter.of([("club", "ostrava"), ("v", "2")]))[0]
    assert plain == versioned


# ------------------------------------------------------------------ rows


def test_an_individual_row():
    jan = entry(14, "Jan Novák", "KHŠ Ostrava", nationality="CZE", country="CZ")
    _, component = card(discipline([entry(p, f"F{p}") for p in range(1, 14)] + [jan]))
    assert texts(component)[1].splitlines()[-1] == f"14\\. {CZECH_FLAG} Jan Novák · KHŠ Ostrava"


def test_names_one_to_four_are_strong_and_no_place_is():
    _, component = card(numbered(5))
    rows = texts(component)[1].splitlines()
    assert rows[3] == "4\\. **Fencer 4** · Elsewhere"
    assert rows[4] == "5\\. Fencer 5 · Elsewhere"


def test_the_podium_reads_medals_and_later_places_are_padded():
    _, component = card(numbered(12))
    rows = texts(component)[1].splitlines()
    assert [r.split(" ")[0] for r in rows[:3]] == [MEDALS[1], MEDALS[2], MEDALS[3]]
    assert rows[3].startswith(f"{FIGURE_SPACE}4\\. ")
    assert rows[8].startswith(f"{FIGURE_SPACE}9\\. ")
    assert rows[9].startswith("10\\. ")
    # nothing past 9 listed: nothing padded
    _, component = card(numbered(12, {5: "Ostrava"}), q=query(("club", "ostrava")))
    assert texts(component)[1].splitlines()[4].startswith("5\\. ")


def test_a_shared_place_shares_its_medal():
    shared = discipline([entry(p, f"F{i}") for i, p in enumerate([1, 2, 3, 3, 5])])
    _, component = card(shared)
    rows = texts(component)[1].splitlines()
    assert [r.split(" ")[0] for r in rows[2:4]] == [MEDALS[3], MEDALS[3]]


def test_russia_in_words():
    ivan = entry(7, "Ivan", nationality="Russia", country="RU")
    _, component = card(discipline([entry(p, f"F{p}") for p in range(1, 7)] + [ivan]))
    row = texts(component)[1].splitlines()[-1]
    assert row == "7\\. rus Ivan"
    assert not re.search("[\U0001f1e6-\U0001f1ff]", row)


def test_an_unread_nationality_is_written_and_none_is_nothing():
    _, component = card(discipline([entry(1, "A", nationality="Bohemia"), entry(2, "B")]))
    rows = texts(component)[1].splitlines()
    assert rows == [f"{MEDALS[1]} Bohemia **A**", f"{MEDALS[2]} **B**"]


def test_a_team_row_names_no_member_and_no_club():
    draci = entry(
        2,
        "Draci",
        "Duelanti",
        country="CZ",
        members=[{"name": "Jan", "club": "Duelanti", "country": "CZ"}],
    )
    _, component = card(discipline([entry(1, "A"), draci], team=True))
    assert texts(component)[1].splitlines()[1] == f"{MEDALS[2]} **Draci**"


# ------------------------------------------------------------------ frame and limits


def test_the_time_line():
    _, component = card(numbered(3))
    assert texts(component)[-1] == "-# As of 20.12.2026 at 18:30 CET"


def test_the_field_size_stands_where_one_discipline_is_listed():
    one_team = discipline([entry(1, "Draci")], slug="TLS", name="Teams", team=True)
    _, component = card(one_team, slug="TLS")
    assert texts(component)[0].endswith("Final standings — 1 team")
    # the filter narrows the rows, never the field size
    _, component = card(numbered(12, {7: "Ostrava"}), q=query(("club", "ostrava")))
    assert texts(component)[0].endswith("Final standings — 12 fencers")
    # across several disciplines one number would count a person twice
    sabre = discipline([entry(1, "A")], slug="SA", name="Sabre")
    _, component = card(numbered(3), sabre, slug=None)
    assert texts(component)[0] == "## Brno Open\nFinal standings"


def test_the_heading_and_the_button():
    _, component = card(numbered(3), q=query(("club", "x")))
    assert texts(component)[0] == "## Brno Open\nLongsword\nFinal standings — 3 fencers"
    buttons = [c for c in walk(component) if c["type"] == 2]
    assert [(b["label"], b["url"].endswith("/t/cup/results/LS")) for b in buttons] == [
        ("Open results", True)
    ]


def test_a_long_standing_is_cut_at_its_end():
    text, component = card(numbered(120))
    assert len(text.encode()) <= PAYLOAD_BUDGET
    rows = texts(component)[1].splitlines()
    assert rows[0].startswith(MEDALS[1])
    shown = len(rows) - 1
    assert rows[-1] == f"and {120 - shown} more"
    assert rows[-2].lstrip(FIGURE_SPACE).startswith(f"{shown}\\. ")
    assert texts(component)[-1].startswith("-# As of")
    assert any(c["type"] == 2 for c in walk(component))


def test_many_disciplines_stay_within_the_component_ceiling():
    many = [
        discipline([entry(p, f"F{p}") for p in range(1, 4)], slug=f"D{i}", name=f"D{i}")
        for i in range(60)
    ]
    text, component = card(*many, slug=None)
    assert component_count(component) <= COMPONENT_BUDGET
    assert len(text.encode()) <= PAYLOAD_BUDGET
    assert re.fullmatch(r"and \d+ more disciplines", texts(component)[-2])


def test_markup_in_a_club_stays_literal():
    _, component = card(discipline([entry(1, "A", "**Best** club")]))
    assert texts(component)[1] == f"{MEDALS[1]} **A** · \\*\\*Best\\*\\* club"


def test_a_huge_filter_cannot_push_out_the_rest():
    text, component = card(numbered(10), q=query(("club", "x" * 5000)))
    assert len(text.encode()) <= PAYLOAD_BUDGET
    assert texts(component)[-1].endswith("CET")


def test_open_graph_carries_the_rows():
    longsword = discipline([entry(1, "Jan", "KHŠ", country="CZ")])
    answer = results_document(cup(), ResultsOut(disciplines=[longsword]), "LS", Filter(), NOW)
    assert answer.listed
    assert '<meta property="og:title" content="Brno Open · Longsword">' in answer.document
    assert f'content="{MEDALS[1]} {CZECH_FLAG} Jan · KHŠ"' in answer.document


# ------------------------------------------------------------------ through the endpoint


def results_preview(client, path: str):
    return client.get(f"/api/tournaments/{path}")


def published_cup(client, organizer, *, publish_it=True):
    board_cup(client, organizer, publish_it=publish_it)
    if publish_it:
        upload(client, organizer, "LS", TABLE, ROLES)
        assert (
            client.post("/api/tournaments/cup/board/LS/publish", headers=organizer).status_code
            == 201
        )


def test_a_draft_discloses_nothing(client, auth_headers):
    organizer = auth_headers()
    board_cup(client, organizer, publish_it=False)
    draft = results_preview(client, "cup/results-preview/LS")
    unknown = results_preview(client, "no-such-cup/results-preview/LS")
    assert draft.status_code == unknown.status_code == 404
    assert draft.content == unknown.content
    assert results_preview(client, "cup/results-preview").content == unknown.content


def test_a_published_discipline_lists_its_standing(client, auth_headers):
    organizer = auth_headers()
    published_cup(client, organizer)
    response = results_preview(client, "cup/results-preview/LS?club=ostrava&v=2")
    assert response.status_code == 200
    assert "no-store" not in response.headers.get("cache-control", "")
    assert "Jan Novák" in response.text
    assert "Filter: ostrava" in response.text
    # the button leads to the results without the filter, nor does the
    # filter reach any address on the page
    embed = json.loads(response.text.split('type="application/json">')[1].split("</script>")[0])
    buttons = [c for c in walk(embed["component"]) if c["type"] == 2]
    assert [b["url"].endswith("/t/cup/results/LS") for b in buttons] == [True]
    assert "club=" not in response.text


def test_unpublished_and_unknown_disciplines_are_not_yet(client, auth_headers):
    organizer = auth_headers()
    published_cup(client, organizer)
    # Sabre holds a complete source, but is not published
    upload(client, organizer, "SB", TABLE, ROLES)
    sabre = results_preview(client, "cup/results-preview/SB")
    unknown = results_preview(client, "cup/results-preview/no-such-discipline")
    for response in (sabre, unknown):
        assert response.status_code == 200
        assert response.headers["cache-control"] == "no-store"
        assert "Results are not available yet." in response.text
        assert "Jan Novák" not in response.text
    assert "no-such-discipline" not in unknown.text

    tournament_card = results_preview(client, "cup/results-preview")
    assert "Jan Novák" in tournament_card.text
    assert "Sabre" not in tournament_card.text and "SB" not in tournament_card.text


def test_nothing_published_reads_not_yet_on_the_tournaments_card(client, auth_headers):
    organizer = auth_headers()
    board_cup(client, organizer)
    response = results_preview(client, "cup/results-preview")
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    assert "Results are not available yet." in response.text

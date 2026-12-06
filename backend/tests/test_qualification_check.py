"""A row judged against its discipline's HEMA Ratings conditions, as of now
(spec qualification-check; change check-qualification-criteria).

What is tested is the judgement the export table attaches — which figures are
judged, how a missing or inactive figure reads, when a row waits rather than
reads as an amateur — the organizer's acceptance of a failing row, and that
none of it leaves the screen."""

from collections.abc import Iterable, Iterator
from datetime import UTC, datetime

import pytest

from app import qualification
from app.hr_sync import SnapshotCoverage, get_hr_fetcher
from app.main import app
from app.models import CriterionBound, CriterionKind, DisciplineCriterion
from app.sheets_export import get_sheets_client_factory
from tests.conftest import publish, set_features
from tests.test_sheets_export import FakeHRFetcher, InMemorySheets

LONGSWORD = "Mixed & Men's Steel Longsword"
SABRE = "Mixed & Men's Steel Sabre"

RATING_BELOW_1400 = {"kind": "hr_rating", "bound": "short_of", "threshold": 1400}
RATING_AT_LEAST_1400 = {"kind": "hr_rating", "bound": "reaches", "threshold": 1400}
RANK_TOP_300 = {"kind": "hr_rank", "bound": "reaches", "threshold": 300}
RANK_OUTSIDE_300 = {"kind": "hr_rank", "bound": "short_of", "threshold": 300}
NO_MEDAL = {"kind": "text", "text": "bez medaile na turnaji o 30 a více lidech"}


# --- the judgement itself -----------------------------------------------------


def condition(kind: CriterionKind, bound: CriterionBound, threshold: int) -> DisciplineCriterion:
    return DisciplineCriterion(kind=kind, bound=bound, threshold=threshold)


BELOW_1400 = condition(CriterionKind.HR_RATING, CriterionBound.SHORT_OF, 1400)
AT_LEAST_1400 = condition(CriterionKind.HR_RATING, CriterionBound.REACHES, 1400)
TOP_300 = condition(CriterionKind.HR_RANK, CriterionBound.REACHES, 300)
OUTSIDE_300 = condition(CriterionKind.HR_RANK, CriterionBound.SHORT_OF, 300)


def fetched(rating: float | None, rank: int | None, hr_id: int | None = 7) -> dict:
    return {"hr_id": hr_id, "ratings": {"B": rating}, "ranks": {"B": rank}}


def test_a_strong_fencer_fails_the_lower_tier():
    judgement = qualification.qualify(fetched(1452.7, 80), "B", [BELOW_1400], asked=True)

    assert judgement == qualification.Fails((0,))


def test_no_profile_reads_as_an_amateur():
    amateur = {"hr_id": None, "ratings": {}, "ranks": {}}

    # no profile is never waiting, whatever the snapshot asked
    assert qualification.qualify(amateur, "B", [BELOW_1400], asked=False) == qualification.Meets()
    assert qualification.qualify(amateur, "B", [AT_LEAST_1400], asked=False) == (
        qualification.Fails((0,))
    )
    assert qualification.qualify(amateur, "B", [OUTSIDE_300], asked=False) == qualification.Meets()


def test_two_tiers_cut_at_one_number_take_every_fencer_once():
    at_1400, at_1399 = fetched(1400.0, None), fetched(1399.0, None)
    ranked_300, ranked_301 = fetched(None, 300), fetched(None, 301)

    def meets(row, conditions):
        return qualification.qualify(row, "B", conditions, asked=True) == qualification.Meets()

    assert meets(at_1400, [AT_LEAST_1400]) and not meets(at_1400, [BELOW_1400])
    assert meets(at_1399, [BELOW_1400]) and not meets(at_1399, [AT_LEAST_1400])
    assert meets(ranked_300, [TOP_300]) and not meets(ranked_300, [OUTSIDE_300])
    assert meets(ranked_301, [OUTSIDE_300]) and not meets(ranked_301, [TOP_300])


def test_a_bound_fencer_not_asked_is_waiting_not_an_amateur():
    # the figures exist and have not been read: as an amateur they would pass
    judgement = qualification.qualify(fetched(None, None), "B", [BELOW_1400], asked=False)

    assert judgement == qualification.Waiting()


def test_free_text_alone_is_never_judged():
    free = DisciplineCriterion(kind=CriterionKind.TEXT, text="bez medaile")

    assert qualification.qualify(fetched(None, None), "B", [free], asked=False) == (
        qualification.Meets()
    )


def test_a_failure_is_named_by_its_position_among_the_conditions():
    free = DisciplineCriterion(kind=CriterionKind.TEXT, text="bez medaile")

    judgement = qualification.qualify(
        fetched(1500.0, 412), "B", [free, TOP_300, BELOW_1400], asked=True
    )

    assert judgement == qualification.Fails((1, 2))


# --- whom a snapshot asked ----------------------------------------------------


def coverage(codes: dict[str, str] | None, rated_codes: Iterable[str] = ()) -> SnapshotCoverage:
    return SnapshotCoverage(
        taken_at=datetime(2026, 11, 10, tzinfo=UTC),
        asked=frozenset({1, 2}),
        rated=frozenset({1}),
        codes=codes,
        rated_codes=frozenset(rated_codes),
    )


def test_a_code_the_snapshot_did_not_read_counts_every_fighter_as_not_asked():
    longsword_only = coverage({"LS": LONGSWORD})

    assert longsword_only.asked_for(1, "LS", LONGSWORD)
    assert not longsword_only.asked_for(1, "SA", SABRE)
    assert longsword_only.missing({1, 2, 3}, "LS", LONGSWORD) == 1
    assert longsword_only.missing({1, 2, 3}, "SA", SABRE) == 3


def test_a_changed_keyword_reads_as_not_asked():
    assert not coverage({"LS": LONGSWORD}).asked_for(1, "LS", "Some Other Longsword")


def test_an_older_snapshot_reads_the_codes_it_holds_ratings_for():
    legacy = coverage(None, rated_codes={"LS"})

    assert legacy.asked_for(1, "LS", LONGSWORD)
    assert not legacy.asked_for(1, "SA", SABRE)


def test_no_snapshot_asked_nobody():
    nothing = SnapshotCoverage(taken_at=None, asked=None, rated=frozenset())

    assert not nothing.asked_for(1, "LS", LONGSWORD)
    assert nothing.missing({1, 2}, "LS", LONGSWORD) == 2


# --- through the export table -------------------------------------------------


def page(rows: list[tuple[str, float, int | None]]) -> str:
    """A fighter page whose rank cell reads "Inactive" where the rank is None,
    as hemaratings.com prints a fencer who has not competed for 24 months."""
    body = "".join(
        f"<tr><td>{category}</td><td>2024-05-01</td>"
        f"<td>{'Inactive' if rank is None else f'#{rank}'}</td><td>{rating}</td></tr>"
        for category, rating, rank in rows
    )
    return f"<h3>Ratings</h3><table><tbody>{body}</tbody></table>"


@pytest.fixture
def fetcher() -> Iterator[FakeHRFetcher]:
    fetcher = FakeHRFetcher()
    app.dependency_overrides[get_hr_fetcher] = lambda: fetcher
    yield fetcher
    app.dependency_overrides.pop(get_hr_fetcher, None)


def add_discipline(client, organizer, slug: str, weapon: str, conditions: list[dict]):
    response = client.post(
        "/api/tournaments/cup/disciplines",
        json={
            "slug": slug,
            "weapon": weapon,
            "capacity": 10,
            "fee": 1000,
            "qualification": conditions,
        },
        headers=organizer,
    )
    assert response.status_code == 201, response.text


def make_cup(client, auth_headers, disciplines: dict[str, tuple[str, list[dict]]]):
    organizer = auth_headers()
    response = client.post(
        "/api/tournaments",
        json={"slug": "cup", "display_name": "Cup", "date": "2099-12-05"},
        headers=organizer,
    )
    assert response.status_code == 201, response.text
    set_features(client, organizer, "cup", feature_qualification=True)
    for slug, (weapon, conditions) in disciplines.items():
        add_discipline(client, organizer, slug, weapon, conditions)
    publish(client, organizer, "cup")
    return organizer


def enter(client, auth_headers, name: str, hr_id: int | None, disciplines: list[str]):
    fencer = auth_headers(email=f"{name.split()[0].lower()}@example.com", name=name)
    if hr_id is not None:
        bound = client.post("/api/account/hr-binding", json={"hr_id": hr_id}, headers=fencer)
        assert bound.status_code == 200, bound.text
    response = client.post(
        "/api/tournaments/cup/register", json={"disciplines": disciplines}, headers=fencer
    )
    assert response.status_code in (200, 201), response.text
    return fencer


def snapshot(client, organizer):
    response = client.post("/api/tournaments/cup/ratings/snapshot", headers=organizer)
    assert response.status_code == 200, response.text


def table(client, organizer, slug: str) -> dict:
    response = client.get(
        "/api/tournaments/cup/export/table",
        params={"kind": "discipline", "key": slug},
        headers=organizer,
    )
    assert response.status_code == 200, response.text
    return response.json()


def row(client, organizer, slug: str, name: str) -> dict:
    return next(r for r in table(client, organizer, slug)["rows"] if r["name"] == name)


def judged(client, organizer, slug: str, name: str) -> dict:
    """The row's judgement; a row carrying none fails the lookup."""
    return row(client, organizer, slug, name)["qualification"]


def rule(client, organizer, kind: str, target: str, payload: dict, phase: str = "export"):
    response = client.post(
        "/api/tournaments/cup/rules",
        json={"phase": phase, "kind": kind, "target": target, "payload": payload},
        headers=organizer,
    )
    assert response.status_code in (200, 201), response.text
    return response.json()["id"]


def accept(client, organizer, target: str, slug: str) -> int:
    return rule(client, organizer, "qualification_accept", target, {"discipline": slug})


def test_an_inactive_fencer_is_unranked_but_keeps_the_rating(client, auth_headers, fetcher):
    organizer = make_cup(
        client, auth_headers, {"SAB": ("SA", [RANK_OUTSIDE_300, RATING_BELOW_1400])}
    )
    enter(client, auth_headers, "Lukas Mueller", 8821, ["SAB"])
    fetcher.pages[8821] = page([(SABRE, 1471.9, None)])
    snapshot(client, organizer)

    lukas = row(client, organizer, "SAB", "Lukas Mueller")

    assert lukas["ratings"]["SAB"] == 1471.9
    assert lukas["ranks"]["SAB"] is None
    assert lukas["inactive"] == ["SAB"]
    # the rank condition is met, the rating condition fails
    assert lukas["qualification"] == {"state": "fails", "failed": [1], "accepted": False}


def test_a_typed_rating_is_the_one_judged(client, auth_headers, fetcher):
    organizer = make_cup(client, auth_headers, {"LSB": ("LS", [RATING_BELOW_1400])})
    enter(client, auth_headers, "Jan Novák", 10234, ["LSB"])
    fetcher.pages[10234] = page([(LONGSWORD, 1452.7, 80)])
    snapshot(client, organizer)
    jan = row(client, organizer, "LSB", "Jan Novák")
    assert jan["qualification"]["state"] == "fails"

    rule(client, organizer, "rating_override", jan["id"], {"discipline": "LSB", "rating": 1350})

    typed = row(client, organizer, "LSB", "Jan Novák")
    assert typed["qualification"]["state"] == "meets"
    # a typed rating makes nobody inactive
    assert typed["inactive"] == []


def test_registered_after_the_refresh_waits_until_the_next(client, auth_headers, fetcher):
    organizer = make_cup(client, auth_headers, {"LSB": ("LS", [RATING_BELOW_1400])})
    enter(client, auth_headers, "Petr Svoboda", 5567, ["LSB"])
    fetcher.pages[5567] = page([(LONGSWORD, 900.0, 4000)])
    snapshot(client, organizer)
    enter(client, auth_headers, "Anna Kowalska", 3340, ["LSB"])
    fetcher.pages[3340] = page([(LONGSWORD, 1500.0, 50)])

    waiting = table(client, organizer, "LSB")
    assert judged(client, organizer, "LSB", "Anna Kowalska") == {
        "state": "waiting",
        "failed": [],
        "accepted": False,
    }
    assert waiting["ratings_missing"] == 1
    assert waiting["qualification_failing"] == 0

    snapshot(client, organizer)

    anna = row(client, organizer, "LSB", "Anna Kowalska")
    assert anna["qualification"]["state"] == "fails"
    # the registration itself is untouched
    assert anna["disciplines"] == ["LSB"]


def test_a_discipline_added_after_the_snapshot_waits_for_every_fighter(
    client, auth_headers, fetcher
):
    organizer = make_cup(client, auth_headers, {"LSB": ("LS", [RATING_BELOW_1400])})
    enter(client, auth_headers, "Jan Novák", 10234, ["LSB"])
    fetcher.pages[10234] = page([(LONGSWORD, 900.0, 4000), (SABRE, 1600.0, 20)])
    snapshot(client, organizer)
    add_discipline(client, organizer, "SAB", "SA", [RATING_BELOW_1400])
    target = row(client, organizer, "LSB", "Jan Novák")["id"]
    amended = client.post(
        "/api/tournaments/cup/rules",
        json={
            "phase": "fencers",
            "kind": "registration_amendment",
            "target": target,
            "payload": {"field": "disciplines", "value": ["LSB", "SAB"]},
        },
        headers=organizer,
    )
    assert amended.status_code in (200, 201), amended.text

    # asked for longsword, never for sabre: not an amateur passing the tier
    assert judged(client, organizer, "LSB", "Jan Novák")["state"] == "meets"
    assert judged(client, organizer, "SAB", "Jan Novák")["state"] == "waiting"
    assert table(client, organizer, "SAB")["ratings_missing"] == 1

    snapshot(client, organizer)

    assert judged(client, organizer, "SAB", "Jan Novák")["state"] == "fails"


def test_free_text_and_a_tab_without_conditions_carry_no_judgement(client, auth_headers, fetcher):
    organizer = make_cup(client, auth_headers, {"LSB": ("LS", [NO_MEDAL]), "SA": ("SA", [])})
    enter(client, auth_headers, "Jan Novák", 10234, ["LSB", "SA"])
    fetcher.pages[10234] = page([(LONGSWORD, 1900.0, 1), (SABRE, 1900.0, 1)])
    snapshot(client, organizer)

    free = table(client, organizer, "LSB")
    assert "qualification" not in free["rows"][0]
    assert free["qualification"] == [{**NO_MEDAL, "bound": None, "threshold": None}]
    assert (free["qualification_failing"], free["qualification_accepted"]) == (0, 0)
    assert "qualification" not in table(client, organizer, "SA")["rows"][0]


def test_counts_are_over_every_listed_row_and_leave_out_the_accepted(client, auth_headers, fetcher):
    organizer = make_cup(client, auth_headers, {"LSB": ("LS", [RATING_BELOW_1400])})
    for hr_id, name, rating in (
        (5567, "Petr Svoboda", 1500.0),
        (3340, "Anna Kowalska", 1450.0),
        (7012, "Tom Andersen", 1410.0),
        (10234, "Jan Novák", 900.0),
    ):
        enter(client, auth_headers, name, hr_id, ["LSB"])
        fetcher.pages[hr_id] = page([(LONGSWORD, rating, 100)])
    snapshot(client, organizer)
    accept(client, organizer, row(client, organizer, "LSB", "Tom Andersen")["id"], "LSB")

    counted = table(client, organizer, "LSB")

    assert (counted["qualification_failing"], counted["qualification_accepted"]) == (2, 1)
    tom = next(r for r in counted["rows"] if r["name"] == "Tom Andersen")
    assert tom["qualification"] == {"state": "fails", "failed": [0], "accepted": True}


def test_an_acceptance_survives_a_refresh_and_is_removed_through_the_log(
    client, auth_headers, fetcher
):
    organizer = make_cup(client, auth_headers, {"LSB": ("LS", [RATING_BELOW_1400])})
    enter(client, auth_headers, "Jan Novák", 10234, ["LSB"])
    fetcher.pages[10234] = page([(LONGSWORD, 1452.7, 80)])
    snapshot(client, organizer)
    target = row(client, organizer, "LSB", "Jan Novák")["id"]
    rule_id = accept(client, organizer, target, "LSB")

    fetcher.pages[10234] = page([(LONGSWORD, 1480.0, 70)])
    snapshot(client, organizer)
    assert judged(client, organizer, "LSB", "Jan Novák")["accepted"] is True
    edits = client.get("/api/tournaments/cup/sheet", headers=organizer).json()["edits"]
    entry = next(e for e in edits if e["field"] == "qualification:LSB")
    assert (entry["phase"], entry["after"]) == ("export", True)

    client.delete(f"/api/tournaments/cup/rules/{rule_id}", headers=organizer)

    assert judged(client, organizer, "LSB", "Jan Novák") == {
        "state": "fails",
        "failed": [0],
        "accepted": False,
    }


def test_a_substitution_ends_the_acceptance(client, auth_headers, fetcher):
    organizer = make_cup(client, auth_headers, {"LSB": ("LS", [RATING_BELOW_1400])})
    enter(client, auth_headers, "Jan Novák", 10234, ["LSB"])
    fetcher.pages[10234] = page([(LONGSWORD, 1452.7, 80)])
    snapshot(client, organizer)
    target = row(client, organizer, "LSB", "Jan Novák")["id"]
    accept(client, organizer, target, "LSB")

    # the substitute's profile was not asked; a refresh reads their 1500
    rule(
        client,
        organizer,
        "row_substitute",
        target,
        {"name": "Petr Náhradník", "email": "petr@example.com", "hr_id": 7012},
        phase="fencers",
    )
    fetcher.pages[7012] = page([(LONGSWORD, 1500.0, 40)])
    snapshot(client, organizer)

    assert judged(client, organizer, "LSB", "Petr Náhradník") == {
        "state": "fails",
        "failed": [0],
        "accepted": False,
    }


def test_an_acceptance_names_an_individual_discipline_of_the_tournament(
    client, auth_headers, fetcher
):
    organizer = make_cup(client, auth_headers, {"LSB": ("LS", [RATING_BELOW_1400])})
    enter(client, auth_headers, "Jan Novák", 10234, ["LSB"])
    target = row(client, organizer, "LSB", "Jan Novák")["id"]

    refused = client.post(
        "/api/tournaments/cup/rules",
        json={
            "phase": "export",
            "kind": "qualification_accept",
            "target": target,
            "payload": {"discipline": "XX"},
        },
        headers=organizer,
    )

    assert refused.status_code == 422
    assert refused.json()["detail"]["code"] == "unknown_discipline_slug"


def test_the_spreadsheet_carries_values_and_never_the_judgement(client, auth_headers, fetcher):
    """Every worksheet is identical with and without conditions and an
    acceptance, and an inactive fencer's rank leaves empty (spec
    qualification-check, The judgement stays on the screen)."""
    organizer = make_cup(client, auth_headers, {"SAB": ("SA", [])})
    enter(client, auth_headers, "Lukas Mueller", 8821, ["SAB"])
    enter(client, auth_headers, "Jan Novák", 10234, ["SAB"])
    fetcher.pages[8821] = page([(SABRE, 1471.9, None)])
    fetcher.pages[10234] = page([(SABRE, 1452.7, 80)])
    snapshot(client, organizer)

    def exported() -> dict[str, list[list[str]]]:
        sheets = InMemorySheets()
        app.dependency_overrides[get_sheets_client_factory] = lambda: lambda _t: sheets
        try:
            response = client.post("/api/tournaments/cup/export/sheet", headers=organizer)
            assert response.status_code == 200, response.text
        finally:
            app.dependency_overrides.pop(get_sheets_client_factory, None)
        return sheets.worksheets

    plain = exported()
    patched = client.patch(
        "/api/tournaments/cup/disciplines/SAB",
        json={
            "weapon": "SA",
            "capacity": 10,
            "fee": 1000,
            "qualification": [RATING_BELOW_1400, RANK_TOP_300],
        },
        headers=organizer,
    )
    assert patched.status_code == 200, patched.text
    accept(client, organizer, row(client, organizer, "SAB", "Jan Novák")["id"], "SAB")
    assert judged(client, organizer, "SAB", "Lukas Mueller")["state"] == "fails"

    assert exported() == plain
    roster = next(grid for grid in plain.values() if len(grid[0]) == 8)
    rank_at = 6  # DISCIPLINE_COLUMNS: position, name, nat, club, hr_id, rating, rank, paid
    lukas = next(line for line in roster[1:] if line[1] == "Lukas Mueller")
    # "inactive" is the screen's word alone
    assert lukas[rank_at] == ""
    assert lukas[rank_at - 1] == 1471.9

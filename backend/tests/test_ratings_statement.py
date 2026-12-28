"""A discipline tab states whose ratings are not fetched (spec export-tables):
when the latest snapshot was taken, and how many of the tab's bound fighters
it holds no fetch for the discipline's category — a team member bound after it
among them, and every fighter of a category the snapshot did not read under its
present keyword; a fighter asked and unrated in the category not."""

from collections.abc import Iterator
from datetime import datetime, timedelta

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.hr_sync import get_hr_fetcher
from app.main import app
from app.models import Discipline, HRRatingSnapshot
from tests.test_sheets_export import FakeHRFetcher, fighter_page
from tests.test_team_sheet_export import enter, make_cup

SABRE = "Mixed & Men's Steel Sabre"


@pytest.fixture
def fetcher() -> Iterator[FakeHRFetcher]:
    fetcher = FakeHRFetcher()
    app.dependency_overrides[get_hr_fetcher] = lambda: fetcher
    yield fetcher
    app.dependency_overrides.pop(get_hr_fetcher, None)


def statement(client, organizer):
    table = client.get(
        "/api/tournaments/cup/export/table?kind=discipline&key=SA", headers=organizer
    ).json()
    return table["ratings_fetched_at"], table["ratings_missing"]


def snapshot(client, organizer):
    response = client.post("/api/tournaments/cup/ratings/snapshot", headers=organizer)
    assert response.status_code == 200, response.text


def team_of(client, auth_headers, members):
    organizer = auth_headers()
    make_cup(client, organizer)
    captain = auth_headers(email="a@example.com", name="Ann A")
    enter(client, captain, "Wolves", members)
    return organizer, captain


def test_no_snapshot_counts_every_bound_fighter(client, auth_headers, fetcher):
    organizer, _ = team_of(
        client,
        auth_headers,
        [{"name": "Ann A", "hr_id": 1}, {"name": "Bob B", "hr_id": 2}, {"name": "Cid C"}],
    )

    assert statement(client, organizer) == (None, 2)


def test_asked_and_unrated_is_not_missing(client, auth_headers, fetcher):
    organizer, _ = team_of(
        client, auth_headers, [{"name": "Ann A", "hr_id": 1}, {"name": "Bob B", "hr_id": 2}]
    )
    fetcher.pages[1] = fighter_page([(SABRE, 1400.0, 12)])
    # Bob's page holds no sabre rating: HEMA Ratings was asked
    fetcher.pages[2] = fighter_page([("Mixed & Men's Longsword", 1200.0, 30)])

    snapshot(client, organizer)

    taken_at, missing = statement(client, organizer)
    # with its zone, or the console states the hour in UTC as its own
    assert datetime.fromisoformat(taken_at).utcoffset() == timedelta(0)
    assert missing == 0


def test_a_member_bound_after_the_snapshot_is_missing(client, auth_headers, fetcher):
    organizer, captain = team_of(client, auth_headers, [{"name": "Ann A", "hr_id": 1}])
    fetcher.pages[1] = fighter_page([(SABRE, 1400.0, 12)])
    snapshot(client, organizer)

    own = client.get("/api/tournaments/cup/my-registration", headers=captain).json()
    team = own["teams"][0]
    members = team["members"]
    response = client.put(
        f"/api/tournaments/cup/my-registration/teams/{team['id']}/roster",
        json={
            "members": [
                {"id": members[0]["id"], "name": "Ann A", "hr_id": 1},
                {"name": "Bob B", "hr_id": 2},
            ]
        },
        headers=captain,
    )
    assert response.status_code == 200, response.text

    assert statement(client, organizer)[1] == 1


def test_an_old_snapshot_counts_by_what_it_rated(client, auth_headers, fetcher, engine):
    organizer, _ = team_of(
        client, auth_headers, [{"name": "Ann A", "hr_id": 1}, {"name": "Bob B", "hr_id": 2}]
    )
    fetcher.pages[1] = fighter_page([(SABRE, 1400.0, 12)])
    fetcher.pages[2] = fighter_page([("Mixed & Men's Longsword", 1200.0, 30)])
    snapshot(client, organizer)
    # a snapshot taken before it recorded whom it asked
    with Session(engine) as session:
        for row in session.scalars(select(HRRatingSnapshot)):
            row.hr_ids = None
        session.commit()

    # Ann has a rating in it; Bob has none, and the old record cannot say he
    # was asked
    assert statement(client, organizer)[1] == 1


def sabre_code(engine) -> str:
    with Session(engine) as session:
        return session.scalars(select(Discipline)).one().taxonomy_code


def test_a_changed_mapping_counts_every_fighter_until_the_next_refresh(
    client, auth_headers, fetcher, engine
):
    organizer, _ = team_of(
        client, auth_headers, [{"name": "Ann A", "hr_id": 1}, {"name": "Bob B", "hr_id": 2}]
    )
    fetcher.pages[1] = fighter_page([(SABRE, 1400.0, 12)])
    fetcher.pages[2] = fighter_page([(SABRE, 1200.0, 30)])
    snapshot(client, organizer)
    assert statement(client, organizer)[1] == 0

    # the snapshot read sabre under another keyword than the one it maps to now
    response = client.patch(
        "/api/tournaments/cup",
        json={"hr_category_map": {sabre_code(engine): "Mixed & Men's Steel Sabre (Open)"}},
        headers=organizer,
    )
    assert response.status_code == 200, response.text
    assert statement(client, organizer)[1] == 2

    snapshot(client, organizer)

    # asked under the new keyword, and unrated in it: not missing
    assert statement(client, organizer)[1] == 0


def test_an_old_snapshot_reads_the_codes_it_holds_ratings_for(
    client, auth_headers, fetcher, engine
):
    organizer, _ = team_of(
        client, auth_headers, [{"name": "Ann A", "hr_id": 1}, {"name": "Bob B", "hr_id": 2}]
    )
    # nobody holds a sabre rating, so an old record cannot say sabre was read
    fetcher.pages[1] = fighter_page([("Mixed & Men's Longsword", 1400.0, 12)])
    fetcher.pages[2] = fighter_page([("Mixed & Men's Longsword", 1200.0, 30)])
    snapshot(client, organizer)
    with Session(engine) as session:
        for row in session.scalars(select(HRRatingSnapshot)):
            row.codes = None
        session.commit()

    assert statement(client, organizer)[1] == 2

    fetcher.pages[1] = fighter_page([(SABRE, 1400.0, 12)])
    snapshot(client, organizer)
    with Session(engine) as session:
        for row in session.scalars(select(HRRatingSnapshot)):
            row.codes = None
        session.commit()

    # Ann's sabre rating shows sabre was read, and both were asked
    assert statement(client, organizer)[1] == 0


def test_a_snapshot_records_the_categories_it_read(client, auth_headers, fetcher, engine):
    organizer, _ = team_of(client, auth_headers, [{"name": "Ann A", "hr_id": 1}])
    fetcher.pages[1] = fighter_page([(SABRE, 1400.0, 12)])

    snapshot(client, organizer)

    with Session(engine) as session:
        taken = session.scalars(select(HRRatingSnapshot)).one()
        assert taken.codes == {sabre_code(engine): SABRE}

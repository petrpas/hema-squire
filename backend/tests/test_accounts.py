import pytest

from tests.conftest import follow_signup


def signup(client, **overrides):
    payload = {
        "email": "fencer@example.com",
        "password": "long-enough-pass",
        "display_name": "Fencer",
        **overrides,
    }
    return follow_signup(client, payload)


def headers_from(response):
    return {"Authorization": f"Bearer {response.json()['token']}"}


def test_hr_search_is_diacritics_insensitive(client):
    hits = client.get("/api/hr/search", params={"q": "novak"}).json()
    assert [h["name"] for h in hits] == ["Jan Novák"]
    hits = client.get("/api/hr/search", params={"q": "Novák"}).json()
    assert [h["hr_id"] for h in hits] == [10234]


def test_hr_search_nationality_filter_narrows_results(client):
    # nationality filters to CZE first; both CZE profiles are scored (D4: no
    # score threshold once nationality narrows the space), but the actual
    # name match ("svoboda") ranks first
    hits = client.get("/api/hr/search", params={"q": "svoboda", "nationality": "CZE"}).json()
    assert [h["hr_id"] for h in hits][0] == 5567
    assert {h["hr_id"] for h in hits} == {10234, 5567}

    # POL has a single profile — it's still returned even though the query
    # doesn't match it well
    hits = client.get("/api/hr/search", params={"q": "svoboda", "nationality": "POL"}).json()
    assert [h["hr_id"] for h in hits] == [3340]


def test_hr_nationalities_lists_distinct_sorted_values(client):
    nationalities = client.get("/api/hr/nationalities").json()
    assert nationalities == ["CZE", "DEU", "DNK", "POL"]


def test_signup_with_hr_binding_prefills_profile(client):
    response = signup(client, display_name=None, hr_id=10234)
    assert response.status_code == 200

    account = client.get("/api/account", headers=headers_from(response)).json()
    assert account["display_name"] == "Jan Novák"  # HR canonical name
    # stored as the country the index's spelling names
    assert account["nationality"] == "CZ"
    assert account["club"] == "Prague HEMA"
    assert account["hr_id"] == 10234


def test_signup_may_adjust_club(client):
    response = signup(client, display_name=None, hr_id=5567, club="SK Brno")
    account = client.get("/api/account", headers=headers_from(response)).json()
    assert account["club"] == "SK Brno"
    assert account["display_name"] == "Petr Svoboda"


def test_signup_without_hr_states_a_country_and_a_club(client):
    response = signup(client, nationality="sk", club="Fénix Bratislava")
    account = client.get("/api/account", headers=headers_from(response)).json()
    assert account["nationality"] == "SK"
    assert account["country"] == "SK"
    assert account["club"] == "Fénix Bratislava"
    assert account["hr_id"] is None


def test_the_form_overrides_a_confirmed_profiles_country_and_club(client):
    response = signup(client, hr_id=10234, nationality="AT", club="Wiener Klingen")
    account = client.get("/api/account", headers=headers_from(response)).json()
    assert (account["nationality"], account["club"]) == ("AT", "Wiener Klingen")
    assert account["hr_id"] == 10234


def test_a_field_emptied_after_confirming_stays_empty(client):
    response = signup(client, hr_id=10234, nationality=None, club=None)
    account = client.get("/api/account", headers=headers_from(response)).json()
    assert account["nationality"] is None
    assert account["club"] is None


def test_a_nationality_outside_the_list_is_a_field_error(client):
    refused = signup(client, nationality="XX")
    assert refused.status_code == 422
    [error] = refused.json()["detail"]["errors"]
    assert (error["field"], error["code"]) == ("nationality", "bad_enum")
    assert signup(client, nationality="Czechia").status_code == 422


def test_profile_sets_and_clears_the_country_and_club(client):
    headers = headers_from(signup(client))
    saved = client.patch(
        "/api/account", json={"nationality": "SK", "club": "Fénix"}, headers=headers
    ).json()
    assert (saved["nationality"], saved["country"], saved["club"]) == ("SK", "SK", "Fénix")
    cleared = client.patch(
        "/api/account", json={"nationality": None, "club": None}, headers=headers
    ).json()
    assert (cleared["nationality"], cleared["club"]) == (None, None)


def test_binding_later_keeps_a_stated_club_and_stores_a_code(client):
    headers = headers_from(signup(client))
    client.patch("/api/account", json={"club": "Šerm Brno"}, headers=headers)
    bound = client.post("/api/account/hr-binding", json={"hr_id": 5567}, headers=headers).json()
    assert (bound["nationality"], bound["club"]) == ("CZ", "Šerm Brno")


def test_a_stored_spelling_reads_as_its_country(client):
    from sqlalchemy import select

    from app.models import Fencer
    from tests.test_matching import db_session

    headers = headers_from(signup(client))
    # as a binding stored it before nationalities were stored as codes
    session = db_session()
    session.scalar(
        select(Fencer).where(Fencer.email == "fencer@example.com")
    ).nationality = "Czech Republic"
    session.commit()
    account = client.get("/api/account", headers=headers).json()
    assert (account["nationality"], account["country"]) == ("Czech Republic", "CZ")
    hits = client.get("/api/hr/search", params={"q": "novak"}).json()
    assert hits[0]["nationality"] == "CZE"
    assert hits[0]["country"] == "CZ"


def test_claiming_an_already_claimed_hr_id_succeeds(client):
    assert signup(client, hr_id=10234).status_code == 200
    second = signup(client, email="other@example.com", hr_id=10234)
    assert second.status_code == 200
    account = client.get("/api/account", headers=headers_from(second)).json()
    assert account["hr_id"] == 10234


def test_signup_without_hr_profile_and_bind_later(client):
    response = signup(client)
    assert response.status_code == 200
    headers = headers_from(response)
    assert client.get("/api/account", headers=headers).json()["hr_id"] is None

    bound = client.post("/api/account/hr-binding", json={"hr_id": 8821}, headers=headers)
    assert bound.status_code == 200
    account = bound.json()
    assert account["hr_id"] == 8821
    assert account["display_name"] == "Lukas Mueller"

    again = client.post("/api/account/hr-binding", json={"hr_id": 3340}, headers=headers)
    assert again.status_code == 409
    assert again.json()["detail"] == "already_bound"


def test_late_binding_allows_an_already_claimed_hr_id(client):
    signup(client, hr_id=3340)
    other = signup(client, email="b@example.com")
    response = client.post(
        "/api/account/hr-binding", json={"hr_id": 3340}, headers=headers_from(other)
    )
    assert response.status_code == 200
    assert response.json()["hr_id"] == 3340


def test_hr_search_marks_claimed_profiles(client):
    signup(client, hr_id=10234)

    hits = client.get("/api/hr/search", params={"q": "novak"}).json()
    assert [(h["hr_id"], h["claimed"]) for h in hits] == [(10234, True)]

    hits = client.get("/api/hr/search", params={"q": "mueller"}).json()
    assert [(h["hr_id"], h["claimed"]) for h in hits] == [(8821, False)]


def test_profile_update_is_audited(client):
    from sqlalchemy import select

    from app.db import get_session
    from app.main import app
    from app.models import FencerProfileAudit

    response = signup(client)
    headers = headers_from(response)
    updated = client.patch("/api/account", json={"club": "Nový klub"}, headers=headers)
    assert updated.status_code == 200
    assert updated.json()["club"] == "Nový klub"

    session_gen = app.dependency_overrides[get_session]()
    session = next(session_gen)
    entries = session.scalars(select(FencerProfileAudit)).all()
    assert [(e.field, e.old_value, e.new_value) for e in entries] == [("club", None, "Nový klub")]


def test_display_name_required_without_hr(client):
    response = signup(client, display_name=None)
    assert response.status_code == 422


def test_signup_stores_chosen_language(client):
    response = signup(client, language="en")
    assert response.status_code == 200
    account = client.get("/api/account", headers=headers_from(response)).json()
    assert account["language"] == "en"


def test_signup_defaults_language_to_en(client):
    response = signup(client)
    account = client.get("/api/account", headers=headers_from(response)).json()
    assert account["language"] == "en"


def test_signup_rejects_unknown_language(client):
    response = signup(client, language="xx")
    assert response.status_code == 422


def test_language_change_via_account_update_is_audited(client):
    from sqlalchemy import select

    from app.db import get_session
    from app.main import app
    from app.models import FencerProfileAudit

    response = signup(client)
    headers = headers_from(response)
    updated = client.patch("/api/account", json={"language": "cs"}, headers=headers)
    assert updated.status_code == 200
    assert updated.json()["language"] == "cs"

    session_gen = app.dependency_overrides[get_session]()
    session = next(session_gen)
    entries = session.scalars(select(FencerProfileAudit)).all()
    assert [(e.field, e.old_value, e.new_value) for e in entries] == [("language", "en", "cs")]


def test_account_update_rejects_unknown_language(client):
    response = signup(client)
    headers = headers_from(response)
    updated = client.patch("/api/account", json={"language": "xx"}, headers=headers)
    assert updated.status_code == 422


@pytest.mark.parametrize("field", ["display_name", "email", "language"])
def test_account_update_refuses_to_null_a_required_field(client, field):
    """Omitting a field leaves it alone; nulling one is refused.

    `display_name` and `language` are NOT NULL on the fencer, so an explicit
    null failed the write. `email` is nullable on the column — a roster-only
    record needs none — but an account that cleared its own address is one
    nobody can log into again. Both answered 500; both now say what is wrong.
    Found by the contract fuzzer (static-analysis change, phase 4).
    """
    headers = headers_from(signup(client))
    refused = client.patch("/api/account", json={field: None}, headers=headers)
    assert refused.status_code == 422
    assert refused.json()["detail"]["errors"] == [
        {"field": field, "code": "required", "params": {}}
    ]


def test_account_update_still_clears_a_nullable_field(client):
    """The refusal above is about the two NOT NULL columns only — clearing a
    club is a real edit and stays one."""
    headers = headers_from(signup(client))
    assert client.patch("/api/account", json={"club": "Klub"}, headers=headers).status_code == 200
    cleared = client.patch("/api/account", json={"club": None}, headers=headers)
    assert cleared.status_code == 200
    assert cleared.json()["club"] is None


def test_clubs_of_a_country_most_fighters_first(client):
    from app.hr_index import STUB_PROFILES, HRProfile, StubHRIndex, get_hr_index
    from app.main import app

    index = StubHRIndex(
        [
            *STUB_PROFILES,
            HRProfile(hr_id=1, name="A", nationality="Czech Republic", club="Brno Sword Club"),
            HRProfile(hr_id=2, name="B", nationality="Czechia", club=" Brno Sword Club "),
            HRProfile(hr_id=3, name="C", nationality="Slovakia", club="Prague HEMA"),
            HRProfile(hr_id=4, name="D", nationality="CZE", club="  "),
        ]
    )
    app.dependency_overrides[get_hr_index] = lambda: index
    # three spellings of one country, one club written with stray spaces; the
    # Slovak fighter of a Prague club does not make it a Czech club twice
    assert client.get("/api/hr/clubs", params={"country": "cz"}).json() == [
        "Brno Sword Club",
        "Prague HEMA",
    ]
    assert client.get("/api/hr/clubs", params={"country": "AT"}).json() == []
    assert client.get("/api/hr/clubs", params={"country": "XX"}).status_code == 422

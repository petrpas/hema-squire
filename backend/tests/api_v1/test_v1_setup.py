"""v1's setup operations against the console routes they stand for (spec
public-api, A v1 operation does what the console does; What v1 offers)."""

from tests.api_v1.v1_support import V1, add_discipline, codes, create, v1_token


def _console(client, organizer, path):
    response = client.get(f"/api{path}", headers=organizer)
    assert response.status_code == 200, response.text
    return response.json()


def test_tournaments_are_listed_drafts_included(client, auth_headers):
    organizer = auth_headers()
    token = v1_token(client, organizer, setup="read", data="off")
    for slug in ("alpha", "beta"):
        client.post(
            "/api/tournaments",
            json={"slug": slug, "display_name": slug, "date": "2099-12-05"},
            headers=organizer,
        )

    response = client.get(f"{V1}/tournaments", headers=token)

    assert response.status_code == 200, response.text
    listed = response.json()
    assert [t["slug"] for t in listed] == ["alpha", "beta"]
    assert all(t["published_at"] is None and t["setup_missing"] is None for t in listed)


def test_a_draft_is_created_and_read_with_what_it_lacks(client, auth_headers):
    """The spec's scenario: a draft without a city and without discipline
    prices states both as missing."""
    organizer = auth_headers()
    token = v1_token(client, organizer)
    created = create(client, token)
    add_discipline(client, token, fee=None)

    read = client.get(f"{V1}/tournaments/cup", headers=token).json()

    assert created["mode"] == "automatic"
    assert created["published_at"] is None
    assert {"city", "discipline_prices"} <= set(read["setup_missing"])
    console = _console(client, organizer, "/tournaments/cup")
    assert read["setup_missing"] == console["setup_missing"]
    assert read["vs_prefix"] == console["vs_prefix"]


def test_a_patch_answers_the_normalised_value(client, auth_headers):
    """The spec's clipped value: a Czech account number is stored as its IBAN,
    a rate is rounded to two places, and a rate given while EUR is not taken
    is dropped. The answer states what was stored, not what was sent."""
    organizer = auth_headers()
    token = v1_token(client, organizer)
    create(client, token)

    dropped = client.patch(
        f"{V1}/tournaments/cup",
        json={"bank_account": "2000145399/0800", "eur_rate": "24.987"},
        headers=token,
    )
    rounded = client.patch(
        f"{V1}/tournaments/cup",
        json={"eur_payments_enabled": True, "eur_rate": "24.987"},
        headers=token,
    )

    assert dropped.status_code == 200, dropped.text
    assert dropped.json()["bank_account"] == "CZ7908000000002000145399"
    assert dropped.json()["eur_rate"] is None
    assert rounded.json()["eur_rate"] == "24.99"
    console = _console(client, organizer, "/tournaments/cup")
    assert (console["bank_account"], console["eur_rate"]) == ("CZ7908000000002000145399", "24.99")


def test_a_patch_leaves_an_omitted_field_alone(client, auth_headers):
    organizer = auth_headers()
    token = v1_token(client, organizer)
    create(client, token)
    client.patch(f"{V1}/tournaments/cup", json={"city": "Brno", "address": "Hala 1"}, headers=token)

    response = client.patch(f"{V1}/tournaments/cup", json={"city": "Praha"}, headers=token)

    assert response.json()["city"] == "Praha"
    assert response.json()["address"] == "Hala 1"


def test_a_null_for_a_required_field_is_refused_in_the_envelope(client, auth_headers):
    organizer = auth_headers()
    token = v1_token(client, organizer)
    create(client, token)

    response = client.patch(f"{V1}/tournaments/cup", json={"display_name": None}, headers=token)

    assert response.status_code == 422
    assert codes(response) == ["required"]
    assert response.json()["errors"][0]["field"] == "display_name"


def test_an_unknown_field_is_refused_rather_than_dropped(client, auth_headers):
    organizer = auth_headers()
    token = v1_token(client, organizer)
    create(client, token)

    response = client.patch(f"{V1}/tournaments/cup", json={"citty": "Brno"}, headers=token)

    assert response.status_code == 422
    assert codes(response) == ["unknown_field"]
    assert response.json()["errors"][0]["field"] == "citty"


def test_a_console_bare_code_is_wrapped(client, auth_headers):
    """`slug_taken` and `tournament_not_found` reach v1 as codes with hints."""
    organizer = auth_headers()
    token = v1_token(client, organizer)
    create(client, token)

    taken = client.post(
        f"{V1}/tournaments",
        json={"slug": "cup", "display_name": "Again", "date": "2099-12-05"},
        headers=token,
    )
    unknown = client.get(f"{V1}/tournaments/nowhere", headers=token)

    assert (taken.status_code, codes(taken)) == (409, ["slug_taken"])
    assert (unknown.status_code, codes(unknown)) == (404, ["tournament_not_found"])


def test_features_patch_sets_only_the_switches_given(client, auth_headers):
    organizer = auth_headers()
    token = v1_token(client, organizer)
    create(client, token)
    client.patch(f"{V1}/tournaments/cup/features", json={"feature_teams": True}, headers=token)

    response = client.patch(
        f"{V1}/tournaments/cup/features", json={"feature_extras": True}, headers=token
    )

    assert response.status_code == 200, response.text
    features = client.get(f"{V1}/tournaments/cup/features", headers=token).json()
    assert features == _console(client, organizer, "/tournaments/cup/features")
    assert features["feature_teams"] and features["feature_extras"]
    assert not features["feature_payments"]


def test_the_mode_is_set_by_its_own_name(client, auth_headers):
    organizer = auth_headers()
    token = v1_token(client, organizer)
    create(client, token)

    response = client.patch(f"{V1}/tournaments/cup/mode", json={"mode": "manual"}, headers=token)

    assert response.status_code == 200, response.text
    assert response.json()["mode"] == "manual"
    console = _console(client, organizer, "/tournaments/cup")
    assert console["registrations_kept_by"] == "organizer"


def test_exclusive_pairs_are_set(client, auth_headers):
    organizer = auth_headers()
    token = v1_token(client, organizer)
    create(client, token)
    add_discipline(client, token, weapon="LS")
    add_discipline(client, token, weapon="SA")

    response = client.put(
        f"{V1}/tournaments/cup/discipline-exclusions",
        json={"pairs": [["LS", "SA"]]},
        headers=token,
    )
    unknown = client.put(
        f"{V1}/tournaments/cup/discipline-exclusions",
        json={"pairs": [["LS", "XX"]]},
        headers=token,
    )

    assert response.json()["exclusive_pairs"] == [["LS", "SA"]]
    assert unknown.status_code == 422
    assert "exclusion_unknown_discipline" in codes(unknown)


def test_a_discipline_is_added_changed_in_part_and_deleted(client, auth_headers):
    organizer = auth_headers()
    token = v1_token(client, organizer)
    create(client, token)
    added = add_discipline(client, token, name="Open Longsword", fee=900)

    changed = client.patch(
        f"{V1}/tournaments/cup/disciplines/{added['slug']}", json={"capacity": 64}, headers=token
    )

    assert changed.status_code == 200, changed.text
    assert changed.json()["capacity"] == 64
    # what the patch did not name stays as it was
    assert changed.json()["name"] == "Open Longsword"
    assert changed.json()["fee"] == 900
    assert _console(client, organizer, "/tournaments/cup")["disciplines"][0]["capacity"] == 64

    deleted = client.delete(f"{V1}/tournaments/cup/disciplines/{added['slug']}", headers=token)
    missing = client.delete(f"{V1}/tournaments/cup/disciplines/{added['slug']}", headers=token)

    assert deleted.status_code == 204
    assert (missing.status_code, codes(missing)) == (404, ["discipline_not_found"])


def test_a_console_field_refusal_keeps_its_field(client, auth_headers):
    """A team discipline without the teams feature is refused by the console;
    a money ceiling by currency is the console's too."""
    organizer = auth_headers()
    token = v1_token(client, organizer)
    create(client, token)

    response = client.post(
        f"{V1}/tournaments/cup/disciplines",
        json={"weapon": "LS", "capacity": 10, "fee": 10_000_000},
        headers=token,
    )

    assert response.status_code == 422
    error = response.json()["errors"][0]
    assert (error["code"], error["field"]) == ("out_of_range", "fee")
    assert "max" in error["params"]


def test_an_extra_item_is_added_changed_in_part_and_deleted(client, auth_headers):
    organizer = auth_headers()
    token = v1_token(client, organizer)
    create(client, token)
    added = client.post(
        f"{V1}/tournaments/cup/extra-items",
        json={
            "name": "Triko",
            "category": "merch",
            "price": 300,
            "max_qty": 2,
            "public_roster": False,
        },
        headers=token,
    )
    assert added.status_code == 201, added.text
    item_id = added.json()["id"]

    changed = client.patch(
        f"{V1}/tournaments/cup/extra-items/{item_id}", json={"price": 350}, headers=token
    )

    assert changed.json()["price"] == 350
    assert changed.json()["name"] == "Triko"
    assert changed.json()["max_qty"] == 2
    # a change of something else never puts a private item back on show
    assert changed.json()["public_roster"] is False
    assert (
        client.delete(f"{V1}/tournaments/cup/extra-items/{item_id}", headers=token).status_code
        == 204
    )
    assert _console(client, organizer, "/tournaments/cup")["extra_items"] == []


def test_discount_codes_are_kept(client, auth_headers):
    organizer = auth_headers()
    token = v1_token(client, organizer)
    create(client, token)
    body = {"name": "Club", "code": "klub", "effect": {"kind": "percent", "value": 10}}

    created = client.post(f"{V1}/tournaments/cup/discount-codes", json=body, headers=token)
    code_id = created.json()["id"]
    replaced = client.put(
        f"{V1}/tournaments/cup/discount-codes/{code_id}",
        json={**body, "max_uses": 5},
        headers=token,
    )
    listed = client.get(f"{V1}/tournaments/cup/discount-codes", headers=token).json()

    assert created.status_code == 201, created.text
    assert replaced.json()["max_uses"] == 5
    assert listed == _console(client, organizer, "/tournaments/cup/discount-codes")
    assert (
        client.delete(f"{V1}/tournaments/cup/discount-codes/{code_id}", headers=token).status_code
        == 204
    )


def test_the_taxonomy_and_the_suggestions_are_the_consoles(client, auth_headers):
    organizer = auth_headers()
    token = v1_token(client, organizer, setup="read", data="off")
    client.post(
        "/api/tournaments",
        json={"slug": "cup", "display_name": "Cup", "date": "2099-12-05"},
        headers=organizer,
    )
    client.patch("/api/tournaments/cup", json={"city": "Brno"}, headers=organizer)

    taxonomy = client.get(f"{V1}/taxonomy/disciplines", headers=token)
    suggestions = client.get(f"{V1}/suggestions", headers=token)

    assert taxonomy.json() == _console(client, organizer, "/taxonomy/disciplines")
    assert suggestions.json()["cities"] == ["Brno"]

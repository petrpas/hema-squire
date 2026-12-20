"""v1's fencer data reads and rule writes against the console routes they stand
for (spec public-api, What v1 offers; A v1 operation does what the console
does; Files travel as files; What v1 withholds)."""

from datetime import UTC, datetime

import pytest

from tests import contract_seed
from tests.api_v1.v1_support import V1, codes, v1_token

SLUG = contract_seed.SLUG


@pytest.fixture
def seeded(client, auth_headers, engine):
    """A published tournament with a registration, a payment, a rule and a
    statement's transactions, and a token reading and writing its data."""
    seed = contract_seed.build(client, auth_headers, engine)
    return seed.headers, v1_token(client, seed.headers, setup="read", data="write"), seed


def _instant(text: str) -> datetime:
    moment = datetime.fromisoformat(text)
    return moment if moment.tzinfo is not None else moment.replace(tzinfo=UTC)


def _same(v1: object, console: object, where: str = "") -> None:
    """Every field v1 answers is the console's own value: v1 may leave fields
    out, it never states one differently."""
    if isinstance(v1, dict):
        assert isinstance(console, dict), where
        for key, value in v1.items():
            assert key in console, f"{where}.{key}"
            _same(value, console[key], f"{where}.{key}")
    elif isinstance(v1, list):
        assert isinstance(console, list) and len(v1) == len(console), where
        for index, (left, right) in enumerate(zip(v1, console, strict=True)):
            _same(left, right, f"{where}[{index}]")
    elif isinstance(v1, str) and isinstance(console, str) and v1 != console:
        # v1 states every moment with its offset; the console may write the
        # UTC it stored without one (`app.api_v1.instant`)
        assert _instant(v1) == _instant(console), where
    else:
        assert v1 == console, where


@pytest.mark.parametrize(
    ("v1_path", "console_path"),
    [
        ("/fencers", "/sheet"),
        ("/export/tables", "/export/tables"),
        ("/export/table", "/export/table"),
        ("/export/table?kind=discipline&key=LS", "/export/table?kind=discipline&key=LS"),
        ("/export/summary", "/export/summary"),
        ("/export/revenue", "/export/revenue"),
        ("/rules", "/rules"),
        ("/rules/journal", "/rules/journal"),
        ("/import/status", "/import/status"),
        ("/import/dedup/groups", "/import/dedup/groups"),
        ("/operations", "/operations"),
        ("/payments/transactions", "/payments/transactions"),
        ("/payments/credited", "/payments/credited"),
        ("/payments/uncredited", "/payments/uncredited"),
        ("/payments/order-lines", "/payments/order-lines"),
        ("/discount-codes/redemptions", "/discount-codes/redemptions"),
    ],
)
def test_a_read_states_what_the_console_states(client, seeded, v1_path, console_path):
    organizer, token, _seed = seeded

    through_v1 = client.get(f"{V1}/tournaments/{SLUG}{v1_path}", headers=token)
    through_console = client.get(f"/api/tournaments/{SLUG}{console_path}", headers=organizer)

    assert through_v1.status_code == 200, through_v1.text
    _same(through_v1.json(), through_console.json())


def test_the_json_export_is_a_file(client, seeded):
    organizer, token, _seed = seeded

    response = client.get(f"{V1}/tournaments/{SLUG}/export/json", headers=token)

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/json"
    assert response.headers["content-disposition"] == f'attachment; filename="{SLUG}.json"'
    console = client.get(f"/api/tournaments/{SLUG}/export/json", headers=organizer).json()
    assert response.json().keys() == console.keys()


@pytest.mark.parametrize(("fmt", "signature"), [("pdf", b"%PDF"), ("png", b"\x89PNG")])
def test_a_roster_is_the_consoles_file(client, seeded, fmt, signature):
    organizer, token, _seed = seeded
    body = {"discipline": "LS", "rows": [["1", "F1", "CZ", "Club", "", "", "ano"]]}

    through_v1 = client.post(
        f"{V1}/tournaments/{SLUG}/export/roster.{fmt}", json=body, headers=token
    )
    through_console = client.post(
        f"/api/tournaments/{SLUG}/export/roster.{fmt}", json=body, headers=organizer
    )

    assert through_v1.status_code == 200, through_v1.text
    assert through_v1.content.startswith(signature)
    assert through_v1.headers["content-type"] == through_console.headers["content-type"]
    assert through_v1.headers["content-disposition"] == f'attachment; filename="{SLUG}-LS.{fmt}"'


def test_a_roster_of_the_wrong_width_is_refused_in_the_envelope(client, seeded):
    _organizer, token, _seed = seeded
    body = {"discipline": "LS", "rows": [["1", "F1", "CZ", "Club", "", "", "", "x"]]}

    response = client.post(f"{V1}/tournaments/{SLUG}/export/roster.pdf", json=body, headers=token)

    assert (response.status_code, codes(response)) == (422, ["roster_width"])


def test_a_rule_is_added_changed_and_withdrawn(client, seeded):
    organizer, token, _seed = seeded
    target = client.get(f"{V1}/tournaments/{SLUG}/fencers", headers=token).json()["rows"][0]["id"]

    created = client.post(
        f"{V1}/tournaments/{SLUG}/rules",
        json={
            "phase": "fencers",
            "kind": "field_edit",
            "target": target,
            "payload": {"field": "club", "value": "Nový klub"},
        },
        headers=token,
    )
    assert created.status_code == 201, created.text
    rule_id = created.json()["id"]
    changed = client.patch(
        f"{V1}/tournaments/{SLUG}/rules/{rule_id}",
        json={"payload": {"field": "club", "value": "Jiný klub"}},
        headers=token,
    )
    row = next(
        row
        for row in client.get(f"/api/tournaments/{SLUG}/sheet", headers=organizer).json()["rows"]
        if row["id"] == target
    )

    assert changed.json()["payload"]["value"] == "Jiný klub"
    assert row["club"] == "Jiný klub"
    assert (
        client.delete(f"{V1}/tournaments/{SLUG}/rules/{rule_id}", headers=token).status_code == 204
    )
    actions = [
        entry["action"]
        for entry in client.get(f"{V1}/tournaments/{SLUG}/rules/journal", headers=token).json()
        if entry["rule_id"] == rule_id
    ]
    assert actions == ["created", "updated", "deleted"]


def test_a_payment_link_is_not_a_rule_v1_makes_or_changes(client, seeded):
    """Pairing a payment is a payment write: v1 refuses to make one, and to
    change or withdraw one the console made."""
    organizer, token, seed = seeded
    made = client.post(
        f"{V1}/tournaments/{SLUG}/rules",
        json={"phase": "payments", "kind": "payment_link", "target": "txn:1", "payload": {}},
        headers=token,
    )
    linked = client.post(
        f"/api/tournaments/{SLUG}/payments/link",
        json={
            "transaction_id": seed.path_params["transaction_id"],
            "registration_ids": [seed.path_params["registration_id"]],
        },
        headers=organizer,
    )
    assert linked.status_code == 201, linked.text
    link = next(
        rule
        for rule in client.get(f"{V1}/tournaments/{SLUG}/rules", headers=token).json()
        if rule["kind"] == "payment_link"
    )

    changed = client.patch(
        f"{V1}/tournaments/{SLUG}/rules/{link['id']}", json={"payload": {}}, headers=token
    )
    withdrawn = client.delete(f"{V1}/tournaments/{SLUG}/rules/{link['id']}", headers=token)

    assert (made.status_code, codes(made)) == (422, ["bad_enum"])
    assert (changed.status_code, codes(changed)) == (409, ["rule_kind_not_offered"])
    assert (withdrawn.status_code, codes(withdrawn)) == (409, ["rule_kind_not_offered"])
    assert any(
        rule["id"] == link["id"]
        for rule in client.get(f"/api/tournaments/{SLUG}/rules", headers=organizer).json()
    )

"""Shared by the v1 tests (spec public-api): an organizer with a token, a
tournament set up through v1, and the console's own answer to compare with."""

from tests.api_token_support import bearer, make_token

V1 = "/api/v1"


def v1_token(client, organizer, *, setup="write", data="write") -> dict:
    """An organizer's token, as headers."""
    return bearer(make_token(client, organizer, setup=setup, data=data))


def create(client, token, slug="cup", **extra) -> dict:
    response = client.post(
        f"{V1}/tournaments",
        json={"slug": slug, "display_name": slug.title(), "date": "2099-12-05", **extra},
        headers=token,
    )
    assert response.status_code == 201, response.text
    return response.json()


def add_discipline(client, token, tournament="cup", **fields) -> dict:
    body = {"weapon": "LS", "capacity": 40, "fee": 800, **fields}
    response = client.post(f"{V1}/tournaments/{tournament}/disciplines", json=body, headers=token)
    assert response.status_code == 201, response.text
    return response.json()


def codes(response) -> list[str]:
    """The refusal codes of a v1 answer, checking the envelope on the way."""
    body = response.json()
    assert set(body) == {"errors"}, body
    for error in body["errors"]:
        assert set(error) == {"code", "params", "field", "hint"}, error
        assert error["hint"], error
    return [error["code"] for error in body["errors"]]

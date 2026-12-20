"""Shared by the personal access token tests (spec api-tokens).

The routes that admit a token are v1's (add-public-api-v1, tested under
`tests/api_v1/`). The token's own rules are tested here on a route of their
own, the `probe` fixture, declared exactly as a v1 route is:
`api_principal(area, level)` as its credential, `require_token_permission`
where it checks console access, so those rules are seen apart from any
adapter."""

from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from typing import Annotated

import pytest
from fastapi import Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import (
    ApiPrincipal,
    api_principal,
    require_token_permission,
    require_tournament_creation,
)
from app.db import get_session
from app.main import app
from app.models import ApiToken, Fencer, TokenArea, TokenLevel, Tournament

PASSWORD = "correct-horse"

SessionDep = Annotated[Session, Depends(get_session)]


def bearer(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def create_token(client, headers, *, setup="write", data="off", days=90, name="script", **extra):
    return client.post(
        "/api/account/tokens",
        json={
            "name": name,
            "validity_days": days,
            "setup": setup,
            "data": data,
            "password": PASSWORD,
            **extra,
        },
        headers=headers,
    )


def make_token(client, headers, **levels) -> str:
    response = create_token(client, headers, **levels)
    assert response.status_code == 201, response.text
    return response.json()["token"]


def make_tournament(client, headers, slug="cup") -> None:
    response = client.post(
        "/api/tournaments",
        json={"slug": slug, "display_name": slug.title(), "date": "2099-12-05"},
        headers=headers,
    )
    assert response.status_code == 201, response.text


def backdate_tokens(engine, email: str, by=timedelta(minutes=1)) -> None:
    """Move an account's tokens into the past, as a session signed in earlier
    is: the watermark is kept in whole seconds, so a token made in the same
    second as a password change reads as made with it."""
    with Session(engine) as session:
        fencer_id = session.scalar(select(Fencer.id).where(Fencer.email == email))
        for token in session.scalars(select(ApiToken).where(ApiToken.fencer_id == fencer_id)):
            token.created_at = token.created_at - by
        session.commit()


def tokens_of(engine, email: str) -> list[ApiToken]:
    with Session(engine, expire_on_commit=False) as session:
        fencer_id = session.scalar(select(Fencer.id).where(Fencer.email == email))
        return list(session.scalars(select(ApiToken).where(ApiToken.fencer_id == fencer_id)))


def expire_tokens(engine, ago=timedelta(seconds=1)) -> None:
    with Session(engine) as session:
        for token in session.scalars(select(ApiToken)):
            token.expires_at = datetime.now(UTC) - ago
        session.commit()


def _tournament(session: Session, slug: str) -> Tournament:
    tournament = session.scalar(select(Tournament).where(Tournament.slug == slug))
    if tournament is None:
        raise HTTPException(status_code=404, detail="tournament_not_found")
    return tournament


_setup_write = api_principal(TokenArea.SETUP, TokenLevel.WRITE)
_setup_read = api_principal(TokenArea.SETUP, TokenLevel.READ)
_data_write = api_principal(TokenArea.DATA, TokenLevel.WRITE)


def _probe_setup_write(
    slug: str, session: SessionDep, principal: Annotated[ApiPrincipal, Depends(_setup_write)]
) -> dict[str, bool]:
    require_token_permission(session, principal, _tournament(session, slug))
    return {"ok": True}


def _probe_setup_read(
    slug: str, session: SessionDep, principal: Annotated[ApiPrincipal, Depends(_setup_read)]
) -> dict[str, bool]:
    require_token_permission(session, principal, _tournament(session, slug))
    return {"ok": True}


def _probe_data_write(
    slug: str, session: SessionDep, principal: Annotated[ApiPrincipal, Depends(_data_write)]
) -> dict[str, bool]:
    require_token_permission(session, principal, _tournament(session, slug))
    return {"ok": True}


def _probe_create(principal: Annotated[ApiPrincipal, Depends(_setup_write)]) -> dict[str, bool]:
    require_tournament_creation(principal)
    return {"ok": True}


SETUP_PROBE = "/api/test-probe/{slug}/setup"
DATA_PROBE = "/api/test-probe/{slug}/data"
CREATE_PROBE = "/api/test-probe/create"


@pytest.fixture
def probe() -> Iterator[None]:
    """Mount the probe routes for one test, and take them away after it."""
    before = list(app.router.routes)
    app.add_api_route(SETUP_PROBE, _probe_setup_write, methods=["POST"])
    app.add_api_route(SETUP_PROBE, _probe_setup_read, methods=["GET"])
    app.add_api_route(DATA_PROBE, _probe_data_write, methods=["POST"])
    app.add_api_route(CREATE_PROBE, _probe_create, methods=["POST"])
    try:
        yield
    finally:
        app.router.routes[:] = before

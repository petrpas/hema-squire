"""How a v1 adapter authorizes its caller and reaches the console route it
stands for (design add-public-api-v1 D2).

An adapter's route depends on `tournament_caller(operation)` or
`account_caller(operation)`. The dependency resolves the credential through
`api_principal` with the area and level the registry gives the operation,
checks the tournament permission, and **closes the request's database
session** before the adapter runs: SQLite takes one writer, and the console
route opens its own. What it hands the adapter is a `Caller`, which can only
call the console in-process, with a loopback credential naming the same
account and token.
"""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Annotated, Any
from urllib.parse import quote

import httpx
from fastapi import Depends, HTTPException, Path, Request
from pydantic import TypeAdapter
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api_v1.errors import from_console
from app.api_v1.registry import OPERATIONS
from app.auth import (
    ApiPrincipal,
    api_principal,
    mint_loopback_credential,
    require_token_permission,
    require_tournament_creation,
    token_permits,
)
from app.db import get_session
from app.models import Tournament

SessionDep = Annotated[Session, Depends(get_session)]
Slug = Annotated[str, Path(description="The tournament's slug, as it appears in its address.")]


def loopback_client(root: Any) -> httpx.AsyncClient:
    """The client every adapter of one application shares: requests go to the
    root application in-process and never touch a socket. No timeout applies:
    `ASGITransport` awaits the application, it does not wait on a network."""
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=root), base_url="http://loopback")


def encoded_path(path: str) -> str:
    """The path with every segment percent-encoded, so a path parameter is
    one segment of the console path and nothing else.

    Starlette hands a v1 route its parameters decoded: `%2E%2E` arrives as
    `..`, `%1F` as a control character. Interpolated as they are, the first
    is a dot segment httpx resolves — `/disciplines/..` would become the
    tournament itself, and a DELETE through it a deletion v1 withholds — and
    the second a URL httpx refuses. A segment of dots alone is spelled out
    as `%2E`, which `quote` leaves as it is; the console decodes it back."""
    segments = []
    for segment in path.split("/"):
        encoded = quote(segment, safe="")
        segments.append(encoded.replace(".", "%2E") if set(segment) == {"."} else encoded)
    return "/".join(segments)


@dataclass(frozen=True)
class Caller:
    """Who a v1 call was made for, able to call the console as them."""

    fencer_id: int
    token_id: int | None
    client: httpx.AsyncClient

    async def send(
        self,
        method: str,
        path: str,
        *,
        json: Any = None,
        params: dict[str, Any] | None = None,
        files: dict[str, Any] | None = None,
    ) -> httpx.Response:
        """Call the console route at `/api{path}`. A refusal is raised in v1's
        envelope with the console's status and codes."""
        credential = mint_loopback_credential(self.fencer_id, self.token_id)
        response = await self.client.request(
            method,
            f"/api{encoded_path(path)}",
            json=json,
            params={k: v for k, v in (params or {}).items() if v is not None},
            files=files,
            headers={"Authorization": f"Bearer {credential}"},
        )
        if response.status_code >= 400:
            try:
                body = response.json()
            except ValueError:
                body = None
            raise from_console(response.status_code, body)
        return response

    async def read[T](self, model: type[T], method: str, path: str, **kwargs: Any) -> T:
        """Call the console and read its answer into a v1 model."""
        response = await self.send(method, path, **kwargs)
        return TypeAdapter(model).validate_json(response.content)


def _caller(request: Request, principal: ApiPrincipal, session: Session) -> Caller:
    caller = Caller(
        fencer_id=principal.fencer.id,
        token_id=principal.token.id if principal.token is not None else None,
        client=request.app.state.loopback,
    )
    # the console route behind the adapter opens its own session and may
    # write; this one must hold nothing by then (design D2)
    session.close()
    return caller


def _operation_principal(operation: str) -> Callable[..., ApiPrincipal]:
    area, level = OPERATIONS[operation]
    return api_principal(area, level)


def tournament_caller(operation: str) -> Callable[..., Caller]:
    """The dependency of an operation on one tournament: the account's console
    access and the token's grant on that tournament (`require_token_permission`)."""
    principal_dependency = _operation_principal(operation)

    def dependency(
        request: Request,
        slug: Slug,
        principal: Annotated[ApiPrincipal, Depends(principal_dependency)],
        session: SessionDep,
    ) -> Caller:
        tournament = session.scalar(select(Tournament).where(Tournament.slug == slug))
        if tournament is None:
            raise HTTPException(status_code=404, detail="tournament_not_found")
        require_token_permission(session, principal, tournament)
        return _caller(request, principal, session)

    return dependency


def account_caller(operation: str) -> Callable[..., Caller]:
    """The dependency of an operation on the account rather than on one
    tournament: a token needs its grant over every tournament. Creating a
    tournament asks the organizer role as well (`require_tournament_creation`)."""
    principal_dependency = _operation_principal(operation)

    def dependency(
        request: Request,
        principal: Annotated[ApiPrincipal, Depends(principal_dependency)],
        session: SessionDep,
    ) -> Caller:
        if operation == "create_tournament":
            require_tournament_creation(principal)
        elif principal.token is not None and not token_permits(
            principal.token, None, principal.area, principal.level
        ):
            raise HTTPException(
                status_code=403,
                detail={
                    "code": "token_permission_missing",
                    "area": principal.area.value,
                    "level": principal.level.value,
                },
            )
        return _caller(request, principal, session)

    return dependency

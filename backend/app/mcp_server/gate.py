"""The door of the MCP server: a personal access token or nothing (spec
organizer-mcp, An MCP server is served at /api/mcp to token holders; design
add-organizer-mcp D2).

A small ASGI wrapper rather than the SDK's `TokenVerifier`: that one
advertises OAuth protected-resource metadata, which invites a client to start
an OAuth flow Squire does not offer. The token is checked with the very
function v1 uses, and only that it is live. What it may do is v1's business,
asked again on every operation a tool calls.

What the door learns is left on the request's state for the tools and the
instructions: the token's identifier, for the log line, and its account's
language, for the instructions.
"""

from collections.abc import Callable, Generator
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from fastapi import HTTPException
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from starlette.types import ASGIApp, Receive, Scope, Send

from app.api_v1.errors import ErrorOut, ErrorsOut, entry
from app.auth import API_TOKEN_PREFIX, validate_api_token

STATE_KEY = "mcp_principal"

# the console's hint for this code sends a client to /api/v1, which is not
# what a browser session presented here needs to hear
_SESSION_HINT = "The MCP server takes a personal access token, not a browser session."


@dataclass(frozen=True)
class McpPrincipal:
    """Whom the door let in."""

    token_id: int
    language: str


def _refusal(code: str) -> JSONResponse:
    error = entry(code, status=401)
    if code == "token_not_accepted":
        error = ErrorOut(code=code, hint=_SESSION_HINT)
    body = ErrorsOut(errors=[error]).model_dump(mode="json")
    return JSONResponse(status_code=401, content=body)


def _bearer(scope: Scope) -> str | None:
    for name, value in scope.get("headers", ()):
        if name == b"authorization":
            scheme, _, credential = value.decode("latin-1").partition(" ")
            if scheme.lower() == "bearer" and credential.strip():
                return credential.strip()
    return None


class TokenGate:
    """Admits a request carrying a live personal access token to `app`, and
    answers every other one `401` in v1's envelope before the MCP server sees
    it, so nothing is listed or called without a token."""

    def __init__(self, app: ASGIApp, sessions: Callable[[], Generator[Session]]) -> None:
        self.app = app
        # the session factory, as a dependency yields one: the application's
        # `get_session`, or the override a test installed for it
        self.sessions = sessions

    def _admit(self, presented: str) -> McpPrincipal:
        source = self.sessions()
        session = next(source)
        try:
            token = validate_api_token(session, presented, datetime.now(UTC))
            return McpPrincipal(token_id=token.id, language=token.fencer.language)
        finally:
            # nothing is held while the tool runs: v1, behind it, opens its own
            source.close()

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        presented = _bearer(scope)
        refusal: str | None = None
        if presented is None:
            refusal = "not_authenticated"
        elif not presented.startswith(API_TOKEN_PREFIX):
            refusal = "token_not_accepted"
        else:
            try:
                principal = await run_in_threadpool(self._admit, presented)
            except HTTPException as exc:
                refusal = str(exc.detail)
            else:
                state: dict[str, Any] = scope.setdefault("state", {})
                state[STATE_KEY] = principal
        if refusal is not None:
            await _refusal(refusal)(scope, receive, send)
            return
        await self.app(scope, receive, send)

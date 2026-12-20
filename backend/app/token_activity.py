"""The record of writes made with a personal access token (spec `api-tokens`,
Writes made with a token are recorded and shown; design add-api-tokens D8).

Two halves, because neither can do it alone. `auth.api_principal` knows that a
token was accepted and leaves a `TokenUse` on the request; only a middleware
sees the response's status. This one runs after the response and writes a line
for a marked request whose method changes something. Reads are not recorded:
the record is about what changed, and it stays small.

The line is written in a session of its own, since the request's is closed by
then. A failure to write it is logged and swallowed: the response has already
gone, and the write it describes stands either way.
"""

import logging
from datetime import UTC, datetime

from fastapi.concurrency import run_in_threadpool
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.auth import TokenUse
from app.db import SessionLocal
from app.models import ApiTokenActivity

logger = logging.getLogger(__name__)

_READS = frozenset({"GET", "HEAD", "OPTIONS"})


def record(use: TokenUse, method: str, status: int) -> None:
    try:
        with SessionLocal() as session:
            session.add(
                ApiTokenActivity(
                    token_id=use.token_id,
                    tournament_id=use.tournament_id,
                    method=method,
                    path=use.path[:300],
                    status=status,
                    at=datetime.now(UTC),
                )
            )
            session.commit()
    except Exception:
        logger.exception("recording a token's write failed")


class TokenActivityMiddleware:
    """Pure ASGI rather than `BaseHTTPMiddleware`, which would run the route in
    a task of its own; this one only watches the status go by."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or scope["method"] in _READS:
            await self.app(scope, receive, send)
            return
        status = 500

        async def watch(message: Message) -> None:
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
            await send(message)

        try:
            await self.app(scope, receive, watch)
        finally:
            # `request.state` is this dict, shared by every Request made over
            # the scope, the dependency's included
            use = scope.get("state", {}).get("api_token_use")
            if isinstance(use, TokenUse):
                await run_in_threadpool(record, use, scope["method"], status)

"""Squire's MCP server for organizers who work with Claude Code (spec
organizer-mcp; design add-organizer-mcp).

It holds no business logic: one tool, one v1 operation, the input forwarded
as set, the answer returned as is. Anything a tool would need to decide belongs
in the console route or in v1.

Served at exactly `/api/mcp` (D1): `/api/*` is what Caddy already proxies, and
a route rather than a mount answers the bare path without a redirect. It runs
stateless and answers JSON rather than an event stream, since no tool streams
and plain JSON passes any proxy. The session manager the SDK needs is made
fresh for each run of the application's lifespan, because one can be run only
once and the test suite runs the lifespan once per test.
"""

from collections.abc import AsyncIterator, Generator
from contextlib import asynccontextmanager
from urllib.parse import urlsplit

from fastapi import FastAPI
from mcp.server.transport_security import TransportSecuritySettings
from sqlalchemy.orm import Session
from starlette.routing import Route
from starlette.types import Receive, Scope, Send

from app.api_v1.caller import loopback_client
from app.config import settings
from app.db import get_session
from app.mcp_server import (  # noqa: F401  (registers the tools)
    tools_data,
    tools_import,
    tools_setup,
)
from app.mcp_server.gate import TokenGate
from app.mcp_server.loopback import LOOPBACK_STATE
from app.mcp_server.server import server

PATH = "/api/mcp"


def _transport_security() -> TransportSecuritySettings:
    """The SDK's guard against DNS rebinding. The Host header is Caddy's to
    check, which serves only the deployment's own names; an Origin, which only
    a browser sends, must be the deployment's own."""
    origin = urlsplit(settings.public_base_url)
    return TransportSecuritySettings(
        enable_dns_rebinding_protection=True,
        validate_host=False,
        allowed_origins=[f"{origin.scheme}://{origin.netloc}"],
    )


async def _serve(scope: Scope, receive: Receive, send: Send) -> None:
    # the manager of the current run, read per request
    await server.session_manager.handle_request(scope, receive, send)


def mount(root: FastAPI) -> None:
    """Serve the MCP server at `PATH` in `root`, behind the token gate. The
    tools reach v1 in-process through `root`."""
    setattr(root.state, LOOPBACK_STATE, loopback_client(root))

    def sessions() -> Generator[Session]:
        factory = root.dependency_overrides.get(get_session, get_session)
        return factory()

    root.router.routes.append(Route(PATH, endpoint=TokenGate(_serve, sessions)))


@asynccontextmanager
async def running() -> AsyncIterator[None]:
    """Run the MCP server's session manager for the application's lifespan."""
    server.streamable_http_app(
        streamable_http_path=PATH,
        stateless_http=True,
        json_response=True,
        transport_security=_transport_security(),
    )
    async with server.session_manager.run():
        yield

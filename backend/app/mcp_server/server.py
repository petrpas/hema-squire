"""The MCP server and how a tool is declared (design add-organizer-mcp D1, D5,
D7).

A tool is declared with `@tool("v1_operation")`. The decorator takes
everything the agent is shown about the tool from what already states it: its
name and effect from `MCP_TOOLS` in v1's registry, its permission from
`OPERATIONS`, and its summary and description from the v1 route. So a tool
cannot claim a permission, or describe itself, differently from the operation
it stands for.

The instructions are given in the language of the account the token belongs
to, Czech or English (owner, 2026-12-20). The server holds the English text;
a middleware replaces it in the answer to `initialize` and `server/discover`
when the account reads Czech.
"""

import logging
from collections.abc import Callable
from pathlib import Path
from typing import Any

from fastapi.routing import APIRoute
from mcp.server.context import CallNext, HandlerResult, ServerRequestContext
from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations
from starlette.requests import Request

from app.api_v1 import routes_data, routes_import, routes_setup
from app.api_v1.registry import MCP_TOOLS, OPERATIONS, Effect, Tool
from app.mcp_server.gate import STATE_KEY, McpPrincipal

# the SDK logs a failing tool's message at INFO, and a message may quote what
# the agent sent; nothing of the SDK's below WARNING is wanted (design D8)
logging.getLogger("mcp").setLevel(logging.WARNING)

_HERE = Path(__file__).parent
INSTRUCTIONS = {
    "en": (_HERE / "instructions.md").read_text(encoding="utf-8"),
    "cs": (_HERE / "instructions.cs.md").read_text(encoding="utf-8"),
}


def instructions_for(language: str) -> str:
    return INSTRUCTIONS.get(language, INSTRUCTIONS["en"])


async def _localized(ctx: ServerRequestContext[Any, Any], call_next: CallNext) -> HandlerResult:
    """The instructions in the caller's language."""
    result = await call_next(ctx)
    if ctx.method not in ("initialize", "server/discover") or not isinstance(result, dict):
        return result
    request = ctx.request
    principal = getattr(request.state, STATE_KEY, None) if isinstance(request, Request) else None
    if isinstance(principal, McpPrincipal) and result.get("instructions"):
        return {**result, "instructions": instructions_for(principal.language)}
    return result


server: MCPServer[Any] = MCPServer(
    "Squire",
    title="HEMA Squire",
    instructions=INSTRUCTIONS["en"],
    # no logging configuration of the SDK's own: the application's applies
    log_level=None,
    middleware=[_localized],
)

_V1_ROUTES: dict[str, APIRoute] = {
    route.operation_id: route
    for router in (routes_setup.router, routes_data.router, routes_import.router)
    for route in router.routes
    if isinstance(route, APIRoute) and route.operation_id
}

_ANNOTATIONS: dict[Effect, ToolAnnotations] = {
    Effect.READ: ToolAnnotations(read_only_hint=True, open_world_hint=False),
    Effect.WRITE: ToolAnnotations(
        read_only_hint=False, destructive_hint=False, idempotent_hint=False, open_world_hint=False
    ),
    Effect.UPDATE: ToolAnnotations(
        read_only_hint=False, destructive_hint=False, idempotent_hint=True, open_world_hint=False
    ),
    Effect.DESTRUCTIVE: ToolAnnotations(
        read_only_hint=False, destructive_hint=True, open_world_hint=False
    ),
    # the tool itself only composes a command; the command is the agent's to run
    Effect.FILE: ToolAnnotations(read_only_hint=True, open_world_hint=False),
}

_AFTERWORDS: dict[Effect, str] = {
    Effect.DESTRUCTIVE: (
        "A decision: present it to the organizer first and call this only once they agree."
    ),
    Effect.FILE: (
        "Answers the v1 address and a `curl` command reading the token from `$HSQ_TOKEN`; "
        "run the command in the shell."
    ),
}


def description(operation: str) -> str:
    """What the agent reads about the tool standing for `operation`: the
    permission it needs, then the v1 route's own summary and description."""
    area, level = OPERATIONS[operation]
    route = _V1_ROUTES[operation]
    record = MCP_TOOLS[operation]
    # the route states the permission in its own words at the end; the tool
    # states it first, in brackets
    text = (route.description or "").split("Token permission:")[0].strip()
    parts = [f"[{area.value}: {level.value}] {route.summary}."]
    if text:
        parts.append(text)
    if isinstance(record, Tool) and record.effect in _AFTERWORDS:
        parts.append(_AFTERWORDS[record.effect])
    return " ".join(parts)


def tool[F: Callable[..., Any]](operation: str) -> Callable[[F], F]:
    """Declare the tool standing for the v1 operation `operation`."""
    record = MCP_TOOLS[operation]
    if not isinstance(record, Tool):
        raise ValueError(f"{operation} is recorded as having no tool: {record.reason}")

    def register(fn: F) -> F:
        server.add_tool(
            fn,
            name=record.name,
            description=description(operation),
            annotations=_ANNOTATIONS[record.effect],
            # a tool answers v1's JSON as it came, as a CallToolResult it builds
            structured_output=False,
        )
        return fn

    return register

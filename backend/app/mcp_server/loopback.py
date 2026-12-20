"""How a tool reaches its v1 operation, and how it answers (design
add-organizer-mcp D3, D6, D8).

A tool calls v1 in-process with the bearer the MCP request carried, so v1
admits the token itself: the permission check, the rate limit and the record
of writes happen once, in v1, exactly as for a script. What v1 answers is what
the tool answers, its JSON unchanged, and a refusal is a tool error carrying
v1's envelope.

A file does not travel through a tool. The tools standing for an upload or a
file export answer the v1 address and a `curl` command that performs it with
the token read from `$HSQ_TOKEN`, which the agent runs in its own shell. No
answer carries a token.

Each call leaves one log line: the tool, the token's identifier, the outcome
and the duration. Arguments and answers are never logged, nor kept.
"""

import json
import logging
import shlex
import time
from typing import Any
from urllib.parse import urlencode

import httpx
from mcp.server.mcpserver import Context
from mcp.types import CallToolResult, TextContent
from pydantic import BaseModel
from starlette.requests import Request

from app.api_v1 import PREFIX
from app.api_v1.caller import encoded_path
from app.config import settings
from app.mcp_server.gate import STATE_KEY, McpPrincipal

logger = logging.getLogger(__name__)

SHELL_VARIABLE = "HSQ_TOKEN"
LOOPBACK_STATE = "mcp_loopback"


def body(model: BaseModel) -> dict[str, Any]:
    """A v1 input as the agent set it. A field it left out is left out here, so
    an update naming one field changes that field alone (design D4)."""
    return model.model_dump(mode="json", exclude_unset=True)


def _request(ctx: Context) -> Request:
    request = ctx.request_context.request
    if not isinstance(request, Request):
        raise RuntimeError("an MCP tool was called outside an HTTP request")
    return request


def _principal(request: Request) -> McpPrincipal:
    principal = getattr(request.state, STATE_KEY, None)
    if not isinstance(principal, McpPrincipal):
        # the gate lets nothing through without leaving one
        raise RuntimeError("an MCP tool was called past no token gate")
    return principal


def _tool_name(ctx: Context) -> str:
    params = ctx.request_context.params or {}
    name = params.get("name")
    return name if isinstance(name, str) else "?"


def _log(ctx: Context, principal: McpPrincipal, outcome: str, started: float) -> None:
    tool = _tool_name(ctx)
    duration = round((time.perf_counter() - started) * 1000)
    logger.info(
        "mcp tool=%s token=%s outcome=%s ms=%d", tool, principal.token_id, outcome, duration
    )


def _text(payload: Any) -> TextContent:
    return TextContent(type="text", text=json.dumps(payload, ensure_ascii=False))


def _answer(response: httpx.Response) -> CallToolResult:
    if not response.content:
        # a delete: v1 answers 204 and nothing else
        return CallToolResult(content=[_text({"status": response.status_code})])
    payload = response.json()
    if response.status_code >= 400:
        return CallToolResult(
            content=[_text({"status": response.status_code, **payload})], is_error=True
        )
    structured = payload if isinstance(payload, dict) else None
    return CallToolResult(content=[_text(payload)], structured_content=structured)


def _outcome(response: httpx.Response) -> str:
    if response.status_code < 400:
        return str(response.status_code)
    try:
        errors = response.json().get("errors") or [{}]
        return f"{response.status_code}:{errors[0].get('code', '')}"
    except ValueError, AttributeError:
        return str(response.status_code)


def path(*segments: str | int) -> str:
    """A v1 path from its segments, each percent-encoded as one segment, so an
    argument cannot climb out of the operation it was given to."""
    return encoded_path("/" + "/".join(str(segment) for segment in segments))


async def call(
    ctx: Context,
    method: str,
    v1_path: str,
    *,
    json_body: Any = None,
    params: dict[str, Any] | None = None,
) -> CallToolResult:
    """Call the v1 operation at `v1_path` with the caller's own bearer and
    answer what it answered."""
    started = time.perf_counter()
    request = _request(ctx)
    principal = _principal(request)
    client: httpx.AsyncClient = getattr(request.app.state, LOOPBACK_STATE)
    response = await client.request(
        method,
        f"{PREFIX}{v1_path}",
        json=json_body,
        params={key: value for key, value in (params or {}).items() if value is not None},
        headers={"Authorization": request.headers["authorization"]},
    )
    _log(ctx, principal, _outcome(response), started)
    return _answer(response)


def _url(v1_path: str, params: dict[str, Any] | None = None) -> str:
    query = f"?{urlencode(params)}" if params else ""
    return f"{settings.public_base_url.rstrip('/')}{PREFIX}{v1_path}{query}"


def address(
    ctx: Context,
    method: str,
    v1_path: str,
    *,
    output: str | None = None,
    upload: str | None = None,
    json_body: Any = None,
) -> CallToolResult:
    """The v1 address of a file operation and the `curl` command that performs
    it. `upload` is the local file to send as `file`; `output` the name to save
    the answer under; `json_body` the request's JSON. The token stays a
    variable of the agent's shell."""
    started = time.perf_counter()
    principal = _principal(_request(ctx))
    url = _url(v1_path)
    words = ["curl", "--fail-with-body", "-X", method]
    command = " ".join(shlex.quote(word) for word in words)
    # double quotes, so the shell expands the variable and the tool never sees it
    command += f' -H "Authorization: Bearer ${SHELL_VARIABLE}"'
    if json_body is not None:
        payload = json.dumps(json_body, ensure_ascii=False, separators=(",", ":"))
        command += f" -H 'Content-Type: application/json' --data-binary {shlex.quote(payload)}"
    if upload is not None:
        command += f" -F {shlex.quote(f'file=@{upload}')}"
    if output is not None:
        command += f" -o {shlex.quote(output)}"
    command += f" {shlex.quote(url)}"
    _log(ctx, principal, "address", started)
    answer = {"method": method, "url": url, "curl": command}
    return CallToolResult(content=[_text(answer)], structured_content=answer)

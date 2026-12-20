"""Shared by the MCP server tests (spec organizer-mcp): JSON-RPC over the
real HTTP endpoint, as Claude Code speaks it."""

import json
from itertools import count

from tests.api_token_support import bearer

MCP = "/api/mcp"
PROTOCOL = "2025-06-18"
_ids = count(1)


def rpc(client, headers: dict | None, method: str, params: dict | None = None):
    """One JSON-RPC request to the server; the raw HTTP response."""
    return client.post(
        MCP,
        json={"jsonrpc": "2.0", "id": next(_ids), "method": method, "params": params or {}},
        headers={
            "Accept": "application/json, text/event-stream",
            "MCP-Protocol-Version": PROTOCOL,
            **(headers or {}),
        },
    )


def initialize(client, headers: dict) -> dict:
    response = rpc(
        client,
        headers,
        "initialize",
        {
            "protocolVersion": PROTOCOL,
            "capabilities": {},
            "clientInfo": {"name": "test", "version": "1"},
        },
    )
    assert response.status_code == 200, response.text
    return response.json()["result"]


def list_tools(client, headers: dict) -> dict[str, dict]:
    response = rpc(client, headers, "tools/list")
    assert response.status_code == 200, response.text
    return {tool["name"]: tool for tool in response.json()["result"]["tools"]}


def call_tool(client, headers: dict, name: str, arguments: dict | None = None) -> dict:
    """A tool's result: `isError`, and the JSON its text content carries as
    `answer`."""
    response = rpc(client, headers, "tools/call", {"name": name, "arguments": arguments or {}})
    assert response.status_code == 200, response.text
    body = response.json()
    assert "result" in body, body
    result = body["result"]
    text = result["content"][0]["text"] if result.get("content") else ""
    try:
        answer = json.loads(text)
    except ValueError:
        answer = text
    return {"isError": result.get("isError", False), "answer": answer, "raw": result}


def mcp_token(make_token, client, organizer, **levels) -> dict:
    return bearer(make_token(client, organizer, **levels))

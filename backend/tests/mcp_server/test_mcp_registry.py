"""Every v1 operation has a tool or a recorded reason, and every tool stands
for a v1 operation (spec organizer-mcp, A tool stands for one v1 operation and
does nothing else; design add-organizer-mcp D5)."""

import asyncio

from app.api_v1.registry import MCP_TOOLS, OPERATIONS, NoTool, Tool
from app.mcp_server import server


def test_every_v1_operation_has_a_tool_or_a_reason():
    undecided = sorted(set(OPERATIONS) - set(MCP_TOOLS))
    assert undecided == [], f"record a tool or a reason in MCP_TOOLS: {undecided}"


def test_no_record_names_an_operation_that_is_gone():
    stale = sorted(set(MCP_TOOLS) - set(OPERATIONS))
    assert stale == [], f"these MCP_TOOLS entries name no v1 operation: {stale}"


def test_a_reason_is_stated():
    for operation, record in MCP_TOOLS.items():
        if isinstance(record, NoTool):
            assert record.reason.strip(), operation


def test_the_server_lists_exactly_the_recorded_tools():
    """A tool the server lists without a v1 operation fails here, as does a
    recorded tool the server does not list."""
    listed = {tool.name for tool in asyncio.run(server.list_tools())}
    recorded = [record.name for record in MCP_TOOLS.values() if isinstance(record, Tool)]

    assert len(recorded) == len(set(recorded)), "two operations name the same tool"
    assert listed == set(recorded)

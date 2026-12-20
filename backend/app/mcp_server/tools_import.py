"""The import tools: upload, HR matching, deduplication, issuing and the
operations that carry the long work, one per v1 operation (spec
organizer-mcp). Deciding a group and issuing are decisions about people, each a
tool of its own and marked destructive, apart from the reads they rest on."""

from typing import Annotated

from mcp.server.mcpserver import Context
from mcp.types import CallToolResult
from pydantic import Field

from app.api_v1.models_data import DedupDecisionIn
from app.mcp_server.arguments import OperationKey, TournamentSlug
from app.mcp_server.loopback import address, body, call, path
from app.mcp_server.server import tool


@tool("upload_import")
async def upload_import(
    slug: TournamentSlug,
    file: Annotated[
        str,
        Field(
            min_length=1,
            description="The path of the CSV or XLSX table on the machine the agent runs on.",
        ),
    ],
    ctx: Context,
) -> CallToolResult:
    return address(ctx, "POST", path("tournaments", slug, "import"), upload=file)


@tool("read_import_status")
async def get_import_status(slug: TournamentSlug, ctx: Context) -> CallToolResult:
    return await call(ctx, "GET", path("tournaments", slug, "import", "status"))


@tool("start_matching")
async def start_matching(slug: TournamentSlug, ctx: Context) -> CallToolResult:
    return await call(ctx, "POST", path("tournaments", slug, "import", "match"))


@tool("start_dedup")
async def start_deduplication(slug: TournamentSlug, ctx: Context) -> CallToolResult:
    return await call(ctx, "POST", path("tournaments", slug, "import", "dedup"))


@tool("list_dedup_groups")
async def list_duplicate_groups(slug: TournamentSlug, ctx: Context) -> CallToolResult:
    return await call(ctx, "GET", path("tournaments", slug, "import", "dedup", "groups"))


@tool("decide_dedup_group")
async def decide_duplicate_group(
    slug: TournamentSlug, decision: DedupDecisionIn, ctx: Context
) -> CallToolResult:
    return await call(
        ctx,
        "POST",
        path("tournaments", slug, "import", "dedup", "decide"),
        json_body=body(decision),
    )


@tool("read_issue_preview")
async def preview_issue(slug: TournamentSlug, ctx: Context) -> CallToolResult:
    return await call(ctx, "GET", path("tournaments", slug, "import", "issue"))


@tool("issue_registrations")
async def issue_registrations(slug: TournamentSlug, ctx: Context) -> CallToolResult:
    return await call(ctx, "POST", path("tournaments", slug, "import", "issue"))


@tool("list_operations")
async def list_operations(slug: TournamentSlug, ctx: Context) -> CallToolResult:
    return await call(ctx, "GET", path("tournaments", slug, "operations"))


@tool("read_operation")
async def get_operation(
    slug: TournamentSlug, operation_id: OperationKey, ctx: Context
) -> CallToolResult:
    return await call(ctx, "GET", path("tournaments", slug, "operations", operation_id))

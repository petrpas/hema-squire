"""The fencer data tools: the fencer list, the export, the edit rules and the
payment reads, one per v1 operation (spec organizer-mcp). The two exports that
answer a file answer its address instead (design add-organizer-mcp D6)."""

import re
from typing import Annotated

from mcp.server.mcpserver import Context
from mcp.types import CallToolResult
from pydantic import Field

from app.api_v1.enums import RosterFormat
from app.api_v1.models_data import RosterIn, RuleIn, RulePatch, TabKind
from app.mcp_server.arguments import RuleKey, TournamentSlug
from app.mcp_server.loopback import address, body, call, path
from app.mcp_server.server import tool


def _file_safe(name: str) -> str:
    """A name the saved file can carry in the agent's working directory."""
    return re.sub(r"[^A-Za-z0-9_.-]", "_", name).lstrip(".") or "export"


@tool("list_fencers")
async def list_fencers(slug: TournamentSlug, ctx: Context) -> CallToolResult:
    return await call(ctx, "GET", path("tournaments", slug, "fencers"))


# ---------------------------------------------------------------- export


@tool("list_export_tables")
async def list_export_tables(slug: TournamentSlug, ctx: Context) -> CallToolResult:
    return await call(ctx, "GET", path("tournaments", slug, "export", "tables"))


@tool("read_export_table")
async def get_export_table(
    slug: TournamentSlug,
    ctx: Context,
    kind: Annotated[TabKind, Field(description="What the table is of.")] = TabKind.FENCERS,
    key: Annotated[
        str, Field(max_length=64, description="A discipline slug or a category; empty otherwise.")
    ] = "",
) -> CallToolResult:
    return await call(
        ctx,
        "GET",
        path("tournaments", slug, "export", "table"),
        params={"kind": kind.value, "key": key},
    )


@tool("read_export_summary")
async def get_export_summary(slug: TournamentSlug, ctx: Context) -> CallToolResult:
    return await call(ctx, "GET", path("tournaments", slug, "export", "summary"))


@tool("read_export_revenue")
async def get_export_revenue(slug: TournamentSlug, ctx: Context) -> CallToolResult:
    return await call(ctx, "GET", path("tournaments", slug, "export", "revenue"))


@tool("download_export_json")
async def export_json(slug: TournamentSlug, ctx: Context) -> CallToolResult:
    return address(
        ctx, "GET", path("tournaments", slug, "export", "json"), output=f"{_file_safe(slug)}.json"
    )


@tool("download_roster")
async def export_roster(
    slug: TournamentSlug,
    format: Annotated[RosterFormat, Field(description="The file format.")],
    roster: RosterIn,
    ctx: Context,
) -> CallToolResult:
    table = roster.category.value if roster.category is not None else roster.discipline or "roster"
    return address(
        ctx,
        "POST",
        path("tournaments", slug, "export", f"roster.{format.value}"),
        output=f"{_file_safe(slug)}-{_file_safe(table)}.{format.value}",
        json_body=body(roster),
    )


# ---------------------------------------------------------------- rules


@tool("list_rules")
async def list_rules(
    slug: TournamentSlug,
    ctx: Context,
    phase: Annotated[
        str | None, Field(max_length=32, description="Only the rules of this phase.")
    ] = None,
) -> CallToolResult:
    return await call(ctx, "GET", path("tournaments", slug, "rules"), params={"phase": phase})


@tool("create_rule")
async def add_rule(slug: TournamentSlug, rule: RuleIn, ctx: Context) -> CallToolResult:
    return await call(ctx, "POST", path("tournaments", slug, "rules"), json_body=body(rule))


@tool("update_rule")
async def update_rule(
    slug: TournamentSlug, rule_id: RuleKey, changes: RulePatch, ctx: Context
) -> CallToolResult:
    return await call(
        ctx, "PATCH", path("tournaments", slug, "rules", rule_id), json_body=body(changes)
    )


@tool("delete_rule")
async def delete_rule(slug: TournamentSlug, rule_id: RuleKey, ctx: Context) -> CallToolResult:
    return await call(ctx, "DELETE", path("tournaments", slug, "rules", rule_id))


@tool("read_rule_journal")
async def get_rule_journal(slug: TournamentSlug, ctx: Context) -> CallToolResult:
    return await call(ctx, "GET", path("tournaments", slug, "rules", "journal"))


# ---------------------------------------------------------------- payments


@tool("list_transactions")
async def list_transactions(slug: TournamentSlug, ctx: Context) -> CallToolResult:
    return await call(ctx, "GET", path("tournaments", slug, "payments", "transactions"))


@tool("list_credited_payments")
async def list_credited_payments(slug: TournamentSlug, ctx: Context) -> CallToolResult:
    return await call(ctx, "GET", path("tournaments", slug, "payments", "credited"))


@tool("list_uncredited_payments")
async def list_uncredited_payments(slug: TournamentSlug, ctx: Context) -> CallToolResult:
    return await call(ctx, "GET", path("tournaments", slug, "payments", "uncredited"))


@tool("list_order_lines")
async def list_order_lines(slug: TournamentSlug, ctx: Context) -> CallToolResult:
    return await call(ctx, "GET", path("tournaments", slug, "payments", "order-lines"))


@tool("list_discount_code_redemptions")
async def list_discount_code_redemptions(slug: TournamentSlug, ctx: Context) -> CallToolResult:
    return await call(ctx, "GET", path("tournaments", slug, "discount-codes", "redemptions"))

"""The setup tools: one per v1 setup operation, each a call and nothing else
(spec organizer-mcp, A tool stands for one v1 operation and does nothing
else)."""

from mcp.server.mcpserver import Context
from mcp.types import CallToolResult

from app.api_v1.models_setup import (
    DisciplineIn,
    DisciplinePatch,
    DiscountCodeIn,
    ExclusionsIn,
    ExtraItemIn,
    ExtraItemPatch,
    FeaturesPatch,
    ModeIn,
    TournamentCreate,
)
from app.api_v1.models_tournament import TournamentPatch
from app.mcp_server.arguments import CodeKey, DisciplineKey, ItemKey, TournamentSlug
from app.mcp_server.loopback import body, call, path
from app.mcp_server.server import tool

# ---------------------------------------------------------------- tournaments


@tool("list_tournaments")
async def list_tournaments(ctx: Context) -> CallToolResult:
    return await call(ctx, "GET", path("tournaments"))


@tool("create_tournament")
async def create_draft(tournament: TournamentCreate, ctx: Context) -> CallToolResult:
    return await call(ctx, "POST", path("tournaments"), json_body=body(tournament))


@tool("read_tournament")
async def get_setup(slug: TournamentSlug, ctx: Context) -> CallToolResult:
    return await call(ctx, "GET", path("tournaments", slug))


@tool("update_tournament")
async def update_tournament(
    slug: TournamentSlug, changes: TournamentPatch, ctx: Context
) -> CallToolResult:
    return await call(ctx, "PATCH", path("tournaments", slug), json_body=body(changes))


@tool("read_features")
async def get_features(slug: TournamentSlug, ctx: Context) -> CallToolResult:
    return await call(ctx, "GET", path("tournaments", slug, "features"))


@tool("update_features")
async def update_features(
    slug: TournamentSlug, changes: FeaturesPatch, ctx: Context
) -> CallToolResult:
    return await call(
        ctx,
        "PATCH",
        path("tournaments", slug, "features"),
        json_body=body(changes),
    )


@tool("set_mode")
async def set_mode(slug: TournamentSlug, mode: ModeIn, ctx: Context) -> CallToolResult:
    return await call(ctx, "PATCH", path("tournaments", slug, "mode"), json_body=body(mode))


@tool("set_discipline_exclusions")
async def set_discipline_exclusions(
    slug: TournamentSlug, exclusions: ExclusionsIn, ctx: Context
) -> CallToolResult:
    return await call(
        ctx,
        "PUT",
        path("tournaments", slug, "discipline-exclusions"),
        json_body=body(exclusions),
    )


# ---------------------------------------------------------------- disciplines


@tool("add_discipline")
async def add_discipline(
    slug: TournamentSlug, discipline: DisciplineIn, ctx: Context
) -> CallToolResult:
    return await call(
        ctx,
        "POST",
        path("tournaments", slug, "disciplines"),
        json_body=body(discipline),
    )


@tool("update_discipline")
async def update_discipline(
    slug: TournamentSlug, discipline: DisciplineKey, changes: DisciplinePatch, ctx: Context
) -> CallToolResult:
    return await call(
        ctx,
        "PATCH",
        path("tournaments", slug, "disciplines", discipline),
        json_body=body(changes),
    )


@tool("delete_discipline")
async def delete_discipline(
    slug: TournamentSlug, discipline: DisciplineKey, ctx: Context
) -> CallToolResult:
    return await call(ctx, "DELETE", path("tournaments", slug, "disciplines", discipline))


# ---------------------------------------------------------------- extra items


@tool("add_extra_item")
async def add_extra_item(slug: TournamentSlug, item: ExtraItemIn, ctx: Context) -> CallToolResult:
    return await call(
        ctx,
        "POST",
        path("tournaments", slug, "extra-items"),
        json_body=body(item),
    )


@tool("update_extra_item")
async def update_extra_item(
    slug: TournamentSlug, item_id: ItemKey, changes: ExtraItemPatch, ctx: Context
) -> CallToolResult:
    return await call(
        ctx,
        "PATCH",
        path("tournaments", slug, "extra-items", item_id),
        json_body=body(changes),
    )


@tool("delete_extra_item")
async def delete_extra_item(slug: TournamentSlug, item_id: ItemKey, ctx: Context) -> CallToolResult:
    return await call(ctx, "DELETE", path("tournaments", slug, "extra-items", item_id))


# ---------------------------------------------------------------- discount codes


@tool("list_discount_codes")
async def list_discount_codes(slug: TournamentSlug, ctx: Context) -> CallToolResult:
    return await call(ctx, "GET", path("tournaments", slug, "discount-codes"))


@tool("create_discount_code")
async def add_discount_code(
    slug: TournamentSlug, code: DiscountCodeIn, ctx: Context
) -> CallToolResult:
    return await call(
        ctx,
        "POST",
        path("tournaments", slug, "discount-codes"),
        json_body=body(code),
    )


@tool("update_discount_code")
async def replace_discount_code(
    slug: TournamentSlug, code_id: CodeKey, code: DiscountCodeIn, ctx: Context
) -> CallToolResult:
    return await call(
        ctx,
        "PUT",
        path("tournaments", slug, "discount-codes", code_id),
        json_body=body(code),
    )


@tool("delete_discount_code")
async def delete_discount_code(
    slug: TournamentSlug, code_id: CodeKey, ctx: Context
) -> CallToolResult:
    return await call(
        ctx,
        "DELETE",
        path("tournaments", slug, "discount-codes", code_id),
    )


# ---------------------------------------------------------------- the account's


@tool("read_discipline_taxonomy")
async def get_discipline_taxonomy(ctx: Context) -> CallToolResult:
    return await call(ctx, "GET", path("taxonomy", "disciplines"))


@tool("read_setup_suggestions")
async def get_setup_suggestions(ctx: Context) -> CallToolResult:
    return await call(ctx, "GET", path("suggestions"))

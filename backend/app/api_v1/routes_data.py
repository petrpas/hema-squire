"""v1's fencer data operations: the fencer list, the export, the edit rules and
the payment reads (design add-public-api-v1 D2, D5, D8).

Files travel as files (spec public-api, Files travel as files): a roster
answers its PDF or PNG and the JSON export answers a JSON file, each with its
content type and a name.
"""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Path, Query, Response

from app.api_v1.caller import Caller, Slug, tournament_caller
from app.api_v1.enums import RosterFormat
from app.api_v1.errors import V1Error, entry
from app.api_v1.models_data import (
    ExportRevenue,
    ExportSummary,
    ExportTab,
    ExportTable,
    Fencers,
    JournalEntry,
    RosterIn,
    Rule,
    RuleIn,
    RulePatch,
    TabKind,
)
from app.api_v1.models_payments import (
    CreditedPayment,
    OrderLines,
    Redemptions,
    Transaction,
    UncreditedPayment,
)
from app.api_v1.routing import ERROR_RESPONSES, operation

router = APIRouter(tags=["data"])

RuleId = Annotated[int, Path(description="The rule's identifier.", ge=1)]


def _caller(name: str) -> Any:
    return Depends(tournament_caller(name))


def _file_responses(*media_types: str) -> dict[int | str, dict[str, Any]]:
    return {
        200: {
            "description": "The file, with a `Content-Disposition` naming it.",
            "content": {
                media_type: {"schema": {"type": "string", "format": "binary"}}
                for media_type in media_types
            },
        },
        **ERROR_RESPONSES,
    }


# the export is a file, and also JSON: it is stated as the object it is, so a
# client parsing it is told so, while `Content-Disposition` still names it
_JSON_EXPORT_RESPONSES: dict[int | str, dict[str, Any]] = {
    200: {
        "description": "The export, with a `Content-Disposition` naming it `{slug}.json`.",
        "content": {
            "application/json": {
                "schema": {
                    "type": "object",
                    "description": (
                        "Squire's versioned export document; `schema_version` names its "
                        "layout. Its fields are Squire's own and not part of the v1 contract."
                    ),
                }
            }
        },
    },
    **ERROR_RESPONSES,
}


@router.get(
    "/tournaments/{slug}/fencers",
    **operation(
        "list_fencers",
        "Read the fencer list",
        "Every row of the tournament's fencer list with all rules replayed, and every cell "
        "that differs from the source data. Deleted and merged rows are included, marked.",
    ),
)
async def list_fencers(slug: Slug, caller: Annotated[Caller, _caller("list_fencers")]) -> Fencers:
    return await caller.read(Fencers, "GET", f"/tournaments/{slug}/sheet")


# ---------------------------------------------------------------- export


@router.get(
    "/tournaments/{slug}/export/tables",
    **operation(
        "list_export_tables",
        "List the export tables",
        "The tables the tournament exports: the fencer table, each discipline, each item "
        "category it sells something in, the summary and the revenue. Published tournaments "
        "only.",
    ),
)
async def list_export_tables(
    slug: Slug, caller: Annotated[Caller, _caller("list_export_tables")]
) -> list[ExportTab]:
    return await caller.read(list[ExportTab], "GET", f"/tournaments/{slug}/export/tables")


@router.get(
    "/tournaments/{slug}/export/table",
    **operation(
        "read_export_table",
        "Read one export table",
        "The rows of one fencer, discipline or category table. The summary and revenue have "
        "their own operations.",
    ),
)
async def read_export_table(
    slug: Slug,
    caller: Annotated[Caller, _caller("read_export_table")],
    kind: Annotated[TabKind, Query(description="What the table is of.")] = TabKind.FENCERS,
    key: Annotated[
        str, Query(max_length=64, description="A discipline slug or a category; empty otherwise.")
    ] = "",
) -> ExportTable:
    return await caller.read(
        ExportTable,
        "GET",
        f"/tournaments/{slug}/export/table",
        params={"kind": kind.value, "key": key},
    )


@router.get(
    "/tournaments/{slug}/export/summary",
    **operation("read_export_summary", "Read the export summary"),
)
async def read_export_summary(
    slug: Slug, caller: Annotated[Caller, _caller("read_export_summary")]
) -> ExportSummary:
    return await caller.read(ExportSummary, "GET", f"/tournaments/{slug}/export/summary")


@router.get(
    "/tournaments/{slug}/export/revenue",
    **operation("read_export_revenue", "Read the revenue"),
)
async def read_export_revenue(
    slug: Slug, caller: Annotated[Caller, _caller("read_export_revenue")]
) -> ExportRevenue:
    return await caller.read(ExportRevenue, "GET", f"/tournaments/{slug}/export/revenue")


@router.get(
    "/tournaments/{slug}/export/json",
    response_class=Response,
    **operation(
        "download_export_json",
        "Download the tournament as JSON",
        "Squire's canonical export of the tournament, its setup and its data, as a file.",
        responses=_JSON_EXPORT_RESPONSES,
    ),
)
async def download_export_json(
    slug: Slug, caller: Annotated[Caller, _caller("download_export_json")]
) -> Response:
    response = await caller.send("GET", f"/tournaments/{slug}/export/json")
    return Response(
        content=response.content,
        media_type="application/json",
        headers={"Content-Disposition": f'attachment; filename="{slug}.json"'},
    )


@router.post(
    "/tournaments/{slug}/export/roster.{format}",
    response_class=Response,
    **operation(
        "download_roster",
        "Typeset a roster or an item list",
        "The rows given, typeset as the console prints them. Send the rows of the export "
        "table of a discipline or an item category as displayed. Published tournaments only.",
        responses=_file_responses("application/pdf", "image/png"),
    ),
)
async def download_roster(
    slug: Slug,
    format: Annotated[RosterFormat, Path(description="The file format.")],
    data: RosterIn,
    caller: Annotated[Caller, _caller("download_roster")],
) -> Response:
    response = await caller.send(
        "POST",
        f"/tournaments/{slug}/export/roster.{format.value}",
        json=data.model_dump(mode="json"),
    )
    return Response(
        content=response.content,
        media_type=response.headers["content-type"],
        headers={"Content-Disposition": response.headers["content-disposition"]},
    )


# ---------------------------------------------------------------- rules


@router.get(
    "/tournaments/{slug}/rules",
    **operation(
        "list_rules",
        "List the edit rules",
        "Every live rule the fencer list replays, oldest first.",
    ),
)
async def list_rules(
    slug: Slug,
    caller: Annotated[Caller, _caller("list_rules")],
    phase: Annotated[
        str | None, Query(max_length=32, description="Only the rules of this phase.")
    ] = None,
) -> list[Rule]:
    return await caller.read(
        list[Rule], "GET", f"/tournaments/{slug}/rules", params={"phase": phase}
    )


@router.post(
    "/tournaments/{slug}/rules",
    status_code=201,
    **operation(
        "create_rule",
        "Add an edit rule",
        "A change to the fencer list, kept as a rule and replayed on every read. An amendment "
        "or a substitution writes to the registration and may mail the people it concerns, "
        "as in the console. Published tournaments only.",
    ),
)
async def create_rule(
    slug: Slug, data: RuleIn, caller: Annotated[Caller, _caller("create_rule")]
) -> Rule:
    return await caller.read(
        Rule, "POST", f"/tournaments/{slug}/rules", json=data.model_dump(mode="json")
    )


async def _offered_rule(caller: Caller, slug: str, rule_id: int) -> None:
    """A paired payment is a rule in the console, and a payment write here: v1
    neither changes nor withdraws one (spec public-api, What v1 withholds)."""
    rules = await caller.read(list[Rule], "GET", f"/tournaments/{slug}/rules")
    rule = next((rule for rule in rules if rule.id == rule_id), None)
    if rule is None:
        raise V1Error(404, [entry("rule_not_found", status=404)])
    if rule.kind == "payment_link":
        raise V1Error(409, [entry("rule_kind_not_offered", {"kind": rule.kind}, status=409)])


@router.patch(
    "/tournaments/{slug}/rules/{rule_id}",
    **operation("update_rule", "Change an edit rule's payload"),
)
async def update_rule(
    slug: Slug, rule_id: RuleId, data: RulePatch, caller: Annotated[Caller, _caller("update_rule")]
) -> Rule:
    await _offered_rule(caller, slug, rule_id)
    return await caller.read(
        Rule, "PATCH", f"/tournaments/{slug}/rules/{rule_id}", json=data.model_dump(mode="json")
    )


@router.delete(
    "/tournaments/{slug}/rules/{rule_id}",
    status_code=204,
    **operation(
        "delete_rule",
        "Withdraw an edit rule",
        "The fencer list replays without it; an amendment's registration returns to what the "
        "remaining rules give.",
    ),
)
async def delete_rule(
    slug: Slug, rule_id: RuleId, caller: Annotated[Caller, _caller("delete_rule")]
) -> Response:
    await _offered_rule(caller, slug, rule_id)
    await caller.send("DELETE", f"/tournaments/{slug}/rules/{rule_id}")
    return Response(status_code=204)


@router.get(
    "/tournaments/{slug}/rules/journal",
    **operation("read_rule_journal", "Read the rule journal", "Every rule's life, in order."),
)
async def read_rule_journal(
    slug: Slug, caller: Annotated[Caller, _caller("read_rule_journal")]
) -> list[JournalEntry]:
    return await caller.read(list[JournalEntry], "GET", f"/tournaments/{slug}/rules/journal")


# ---------------------------------------------------------------- payments


@router.get(
    "/tournaments/{slug}/payments/transactions",
    **operation("list_transactions", "List the bank transactions", "Every payment in, by date."),
)
async def list_transactions(
    slug: Slug, caller: Annotated[Caller, _caller("list_transactions")]
) -> list[Transaction]:
    return await caller.read(list[Transaction], "GET", f"/tournaments/{slug}/payments/transactions")


@router.get(
    "/tournaments/{slug}/payments/credited",
    **operation("list_credited_payments", "List the credited payments"),
)
async def list_credited_payments(
    slug: Slug, caller: Annotated[Caller, _caller("list_credited_payments")]
) -> list[CreditedPayment]:
    return await caller.read(list[CreditedPayment], "GET", f"/tournaments/{slug}/payments/credited")


@router.get(
    "/tournaments/{slug}/payments/uncredited",
    **operation("list_uncredited_payments", "List the payments credited to nobody"),
)
async def list_uncredited_payments(
    slug: Slug, caller: Annotated[Caller, _caller("list_uncredited_payments")]
) -> list[UncreditedPayment]:
    return await caller.read(
        list[UncreditedPayment], "GET", f"/tournaments/{slug}/payments/uncredited"
    )


@router.get(
    "/tournaments/{slug}/payments/order-lines",
    **operation(
        "list_order_lines",
        "List what each registration is made of",
        "Every registration's priced lines.",
    ),
)
async def list_order_lines(
    slug: Slug, caller: Annotated[Caller, _caller("list_order_lines")]
) -> list[OrderLines]:
    return await caller.read(list[OrderLines], "GET", f"/tournaments/{slug}/payments/order-lines")


@router.get(
    "/tournaments/{slug}/discount-codes/redemptions",
    **operation("list_discount_code_redemptions", "List discount code uses"),
)
async def list_discount_code_redemptions(
    slug: Slug, caller: Annotated[Caller, _caller("list_discount_code_redemptions")]
) -> Redemptions:
    return await caller.read(Redemptions, "GET", f"/tournaments/{slug}/discount-codes/redemptions")

"""v1's import pipeline: upload, HR matching, deduplication, verdicts, issuing,
and the background operations that carry the long work (design
add-public-api-v1 D2, D5, D8).

The steps that ask a language model answer `202` with an operation at once;
the caller polls `read_operation` until it states finished (spec public-api,
Long-running work is started and then read).
"""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, File, Path, UploadFile

from app.api_v1.caller import Caller, Slug, tournament_caller
from app.api_v1.errors import V1Error, entry
from app.api_v1.models_data import (
    DedupDecision,
    DedupDecisionIn,
    DedupGroup,
    ImportAccepted,
    ImportStatus,
    IssuePreview,
    IssueReport,
    Operation,
    Operations,
    OperationStarted,
)
from app.api_v1.routing import operation

router = APIRouter(tags=["import"])

OperationId = Annotated[int, Path(description="The operation's identifier.", ge=1)]


def _caller(name: str) -> Any:
    return Depends(tournament_caller(name))


@router.post(
    "/tournaments/{slug}/import",
    status_code=202,
    **operation(
        "upload_import",
        "Upload a table of entrants",
        "A CSV or XLSX file as `multipart/form-data`, field `file`. The rows the tournament "
        "lacks land at once; reading them runs as the operation answered. Manual-mode, "
        "published tournaments only.",
    ),
)
async def upload_import(
    slug: Slug,
    file: Annotated[UploadFile, File(description="The table, CSV or XLSX.")],
    caller: Annotated[Caller, _caller("upload_import")],
) -> ImportAccepted:
    content = await file.read()
    upload = (
        file.filename or "upload.csv",
        content,
        file.content_type or "application/octet-stream",
    )
    response = await caller.send("POST", f"/tournaments/{slug}/import", files={"file": upload})
    return ImportAccepted.model_validate({"operation_id": None, **response.json()})


@router.get(
    "/tournaments/{slug}/import/status",
    **operation("read_import_status", "Read where the import stands"),
)
async def read_import_status(
    slug: Slug, caller: Annotated[Caller, _caller("read_import_status")]
) -> ImportStatus:
    return await caller.read(ImportStatus, "GET", f"/tournaments/{slug}/import/status")


@router.post(
    "/tournaments/{slug}/import/match",
    status_code=202,
    **operation(
        "start_matching",
        "Start matching rows to HEMA Ratings",
        "Proposes a HEMA Ratings profile for each unmatched row. Runs as the operation answered.",
    ),
)
async def start_matching(
    slug: Slug, caller: Annotated[Caller, _caller("start_matching")]
) -> OperationStarted:
    return await caller.read(OperationStarted, "POST", f"/tournaments/{slug}/import/match")


@router.post(
    "/tournaments/{slug}/import/dedup",
    status_code=202,
    **operation(
        "start_dedup",
        "Start finding duplicate rows",
        "Groups rows that may be one person. Runs as the operation answered; the groups are "
        "then read and decided.",
    ),
)
async def start_dedup(
    slug: Slug, caller: Annotated[Caller, _caller("start_dedup")]
) -> OperationStarted:
    return await caller.read(OperationStarted, "POST", f"/tournaments/{slug}/import/dedup")


@router.get(
    "/tournaments/{slug}/import/dedup/groups",
    **operation(
        "list_dedup_groups", "List the deduplication groups", "Every group and its verdict."
    ),
)
async def list_dedup_groups(
    slug: Slug, caller: Annotated[Caller, _caller("list_dedup_groups")]
) -> list[DedupGroup]:
    return await caller.read(list[DedupGroup], "GET", f"/tournaments/{slug}/import/dedup/groups")


@router.post(
    "/tournaments/{slug}/import/dedup/decide",
    **operation(
        "decide_dedup_group",
        "Decide a deduplication group",
        "Merge the group or keep its rows apart. Any group may be decided again.",
    ),
)
async def decide_dedup_group(
    slug: Slug, data: DedupDecisionIn, caller: Annotated[Caller, _caller("decide_dedup_group")]
) -> DedupDecision:
    return await caller.read(
        DedupDecision,
        "POST",
        f"/tournaments/{slug}/import/dedup/decide",
        json=data.model_dump(mode="json"),
    )


@router.get(
    "/tournaments/{slug}/import/issue",
    **operation(
        "read_issue_preview",
        "Preview issuing registrations",
        "What issuing would do, and the rows it would leave out.",
    ),
)
async def read_issue_preview(
    slug: Slug, caller: Annotated[Caller, _caller("read_issue_preview")]
) -> IssuePreview:
    return await caller.read(IssuePreview, "GET", f"/tournaments/{slug}/import/issue")


@router.post(
    "/tournaments/{slug}/import/issue",
    **operation(
        "issue_registrations",
        "Issue registrations for the fencer list",
        "Gives each row a registration, priced. Only where Squire does not collect payments "
        "(its payment intake issues otherwise), and only once every deduplication group is "
        "decided.",
    ),
)
async def issue_registrations(
    slug: Slug, caller: Annotated[Caller, _caller("issue_registrations")]
) -> IssueReport:
    return await caller.read(IssueReport, "POST", f"/tournaments/{slug}/import/issue")


@router.get(
    "/tournaments/{slug}/operations",
    **operation(
        "list_operations",
        "List the tournament's operations",
        "The operation running, if any, and the latest finished one of each kind.",
    ),
)
async def list_operations(
    slug: Slug, caller: Annotated[Caller, _caller("list_operations")]
) -> Operations:
    return await caller.read(Operations, "GET", f"/tournaments/{slug}/operations")


@router.get(
    "/tournaments/{slug}/operations/{operation_id}",
    **operation(
        "read_operation",
        "Read one operation",
        "Its state, progress and, once finished, outcome. Answers the running operation and "
        "the latest finished one of each kind; an older one is gone.",
    ),
)
async def read_operation(
    slug: Slug, operation_id: OperationId, caller: Annotated[Caller, _caller("read_operation")]
) -> Operation:
    listed = await caller.read(Operations, "GET", f"/tournaments/{slug}/operations")
    candidates = [listed.running, *listed.concluded]
    found = next((op for op in candidates if op is not None and op.id == operation_id), None)
    if found is None:
        raise V1Error(404, [entry("operation_not_found", status=404)])
    return found

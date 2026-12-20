"""What every v1 route declares: its operation id, the permission it needs,
and the one refusal shape (design add-public-api-v1 D1, D4)."""

from typing import Any

from app.api_v1.errors import ErrorsOut
from app.api_v1.registry import OPERATIONS

# every refusal, whatever its status, is the one envelope. Declared as `4XX`,
# which also keeps FastAPI from documenting its own 422 shape beside it
ERROR_RESPONSES: dict[int | str, dict[str, Any]] = {
    "4XX": {"model": ErrorsOut, "description": "Refused; `errors` says why."},
    "5XX": {"model": ErrorsOut, "description": "Squire could not do it; `errors` says why."},
}


def operation(
    name: str,
    summary: str,
    description: str = "",
    *,
    responses: dict[int | str, dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """The route keywords of the v1 operation `name`: its id, its summary and
    description with the permission a token needs stated in them, and the
    refusal envelope, or `responses` where the operation answers a file and
    states it (they carry the envelope too)."""
    area, level = OPERATIONS[name]
    permission = f"Token permission: **{area.value}** at **{level.value}**."
    return {
        "operation_id": name,
        "summary": summary,
        "description": f"{description}\n\n{permission}" if description else permission,
        "responses": ERROR_RESPONSES if responses is None else responses,
        "openapi_extra": {"x-token-permission": {"area": area.value, "level": level.value}},
    }

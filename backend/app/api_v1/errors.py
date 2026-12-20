"""One refusal envelope for v1 (spec public-api, Every v1 refusal carries a
stable code and a hint; design add-public-api-v1 D4).

Every v1 refusal answers

    {"errors": [{"code": ..., "params": {...}, "field": ... | null, "hint": ...}]}

whatever produced it: v1's own validation, the token check, or the console
route an adapter called, whose answer comes in any of the three shapes the
console still sends (a bare code, `{"code": ...}`, or the field envelope of
`app.errors`). The bare-string form never leaves v1.

Codes are the contract, not the console's spelling of them: `RENAMES` is where
a console code is given its v1 name, and `HINTS` holds the one English line a
client shows or an agent reads beside each.
"""

import re
from collections.abc import Mapping
from typing import Any, get_args

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from pydantic_core.core_schema import ErrorType
from starlette.exceptions import HTTPException

from app.api_v1.hints import HINTS
from app.errors import FieldValidationError, pydantic_error_to_entry


class ErrorOut(BaseModel):
    """One reason a request was refused."""

    code: str = Field(
        description="Stable snake_case name of the reason. Part of the contract: a client "
        "branches on it."
    )
    params: dict[str, Any] = Field(
        default_factory=dict,
        description="Values the reason depends on, such as the bound broken (`min`, `max`) or "
        "the area and level a token lacks. Keys are named per code.",
    )
    field: str | None = Field(
        default=None,
        description="Dotted path of the input field the reason concerns, such as `capacity` or "
        "`effect.value`; null when it concerns the request as a whole.",
    )
    hint: str = Field(description="One line of English saying what the code means and what to do.")


class ErrorsOut(BaseModel):
    """The body of every v1 refusal."""

    errors: list[ErrorOut] = Field(description="Every reason found; at least one.")


class V1Error(Exception):
    """A refusal on its way out, already in v1's terms."""

    def __init__(self, status_code: int, errors: list[ErrorOut]) -> None:
        super().__init__(errors[0].code if errors else "refused")
        self.status_code = status_code
        self.errors = errors


# console codes that carry a value in their own spelling, given a stable name
# and the value as a parameter
RENAMES: tuple[tuple[re.Pattern[str], str, str], ...] = (
    (re.compile(r"^vs_series_exhausted_for_year_(\d+)$"), "vs_series_exhausted", "year"),
)

# what pydantic names its own failures; one the console did not map to a
# closed code is reported as `bad_type`, so no framework spelling enters v1,
# except a field v1 does not know, which says so
_PYDANTIC_TYPES = frozenset(get_args(ErrorType))
_PYDANTIC_RENAMES = {"extra_forbidden": "unknown_field"}
_SNAKE = re.compile(r"^[a-z][a-z0-9_]*$")
_FALLBACK_HINT = "Squire refused the request for the reason the code names."


def _generic_code(status_code: int) -> str:
    return {
        401: "not_authenticated",
        403: "forbidden",
        404: "not_found",
        405: "method_not_allowed",
        422: "invalid",
    }.get(status_code, "refused")


def entry(
    code: str, params: dict[str, Any] | None = None, field: str | None = None, *, status: int = 400
) -> ErrorOut:
    """One error in v1's terms: renamed, and with its hint."""
    params = dict(params or {})
    for pattern, name, key in RENAMES:
        found = pattern.match(code)
        if found:
            code, params = name, {**params, key: int(found.group(1))}
            break
    code = _PYDANTIC_RENAMES.get(code, code)
    if code not in HINTS:
        if code in _PYDANTIC_TYPES:
            code, params = "bad_type", {**params, "type": code}
        elif not _SNAKE.match(code):
            code, params = _generic_code(status), {**params, "message": code}
    return ErrorOut(
        code=code, params=params, field=field or None, hint=HINTS.get(code, _FALLBACK_HINT)
    )


def _split(detail: str) -> tuple[str, dict[str, Any]]:
    """`code: value` is how a few console codes carry their value."""
    code, sep, rest = detail.partition(":")
    if sep and _SNAKE.match(code.strip()):
        return code.strip(), {"value": rest.strip()}
    return detail, {}


def from_detail(status_code: int, detail: Any) -> list[ErrorOut]:
    """The errors a console `detail` states, in any of its shapes."""
    if isinstance(detail, str):
        code, params = _split(detail)
        return [entry(code, params, status=status_code)]
    if isinstance(detail, dict):
        listed = detail.get("errors")
        if isinstance(listed, list):
            return [
                entry(
                    str(item.get("code", "invalid")),
                    item.get("params") or {},
                    item.get("field"),
                    status=status_code,
                )
                for item in listed
                if isinstance(item, dict)
            ]
        if isinstance(detail.get("code"), str):
            params = {key: value for key, value in detail.items() if key != "code"}
            return [entry(detail["code"], params, status=status_code)]
        if len(detail) == 1:
            ((key, value),) = detail.items()
            return [entry(str(key), {"value": value}, status=status_code)]
        return [entry(_generic_code(status_code), {"detail": detail}, status=status_code)]
    return [entry(_generic_code(status_code), status=status_code)]


def from_console(status_code: int, body: Any) -> V1Error:
    """A console route's refusal, as v1 answers it: same status, same codes."""
    detail = body.get("detail") if isinstance(body, dict) else None
    return V1Error(status_code, from_detail(status_code, detail))


def _respond(
    status_code: int, errors: list[ErrorOut], headers: Mapping[str, str] | None = None
) -> JSONResponse:
    content = ErrorsOut(errors=errors).model_dump(mode="json")
    return JSONResponse(status_code=status_code, content=content, headers=headers)


async def v1_error_handler(request: Request, exc: V1Error) -> JSONResponse:
    return _respond(exc.status_code, exc.errors)


async def http_exception_handler(request: Request, exc: HTTPException) -> JSONResponse:
    return _respond(exc.status_code, from_detail(exc.status_code, exc.detail), exc.headers)


async def validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    errors = [pydantic_error_to_entry(error) for error in exc.errors()]
    return _respond(422, from_detail(422, {"errors": errors}))


async def field_validation_error_handler(
    request: Request, exc: FieldValidationError
) -> JSONResponse:
    return _respond(exc.status_code, from_detail(exc.status_code, {"errors": exc.errors}))

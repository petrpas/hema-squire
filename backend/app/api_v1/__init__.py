"""Squire's public API, version 1 (spec public-api; design add-public-api-v1).

A FastAPI application of its own, mounted at `/api/v1` by `app.main` (D1), so
its OpenAPI document holds v1's operations and nothing of the console's, and
its snapshot is exactly the contract. The root application's middleware wraps
it, the token activity record included.

Its operations are adapters (D2): each authorizes the caller and calls the
console route it stands for in-process, so validation, refusals, side effects
and mail are the console's own.
"""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from app import errors as console_errors
from app.api_v1 import routes_data, routes_import, routes_setup
from app.api_v1.caller import loopback_client
from app.api_v1.errors import (
    V1Error,
    field_validation_error_handler,
    http_exception_handler,
    v1_error_handler,
    validation_exception_handler,
)
from app.errors import FieldValidationError

PREFIX = "/api/v1"

DESCRIPTION = """\
The organizer's API to HEMA Squire: tournament setup, fencer data, imports and
exports, for scripts and agents.

**Authentication.** Send `Authorization: Bearer hsq_pat_…`, a personal access
token made on the Profile page. A token grants tournament **setup** and fencer
**data**, each at *read* or *write*; every operation states what it needs, and a
token never reaches further than its account's own console access.

**Refusals.** Every refusal answers `{"errors": [{"code", "params", "field",
"hint"}]}`. Codes are stable and part of the contract.

**Compatibility.** v1 changes only in ways an existing client cannot notice:
new operations, new optional inputs, new output fields, new error codes, new
output enum values. Anything else is `/api/v2`, and v1 is then served at least
six months longer with `Deprecation` and `Sunset` headers.

**What stays in the browser.** Publishing, cancelling or deleting a tournament,
ownership and the team, the bank feed token, images, Sheets export, clearing an
import, and every payment write.
"""


def create_v1_app(root: FastAPI) -> FastAPI:
    """The v1 application. `root` is the application it is mounted in, which
    its adapters call in-process; it shares the root's dependency overrides, so
    a test that replaces the database or a model replaces it for v1 too."""
    v1 = FastAPI(
        title="HEMA Squire API",
        version="1",
        description=DESCRIPTION,
        openapi_url="/openapi.json",
        docs_url="/docs",
        redoc_url=None,
        # stated rather than taken from the request's root path, so the
        # document is the same whether rendered in a test or served
        servers=[{"url": PREFIX}],
        root_path_in_servers=False,
    )
    v1.dependency_overrides = root.dependency_overrides
    v1.state.loopback = loopback_client(root)
    # Starlette types `add_exception_handler` over bare `Exception`; see the
    # same registrations in `app.main` for why the narrowed handlers need this
    v1.add_exception_handler(V1Error, v1_error_handler)  # pyright: ignore[reportArgumentType]
    # Starlette's, which FastAPI's subclasses: an unknown path or method is
    # refused in the envelope too
    v1.add_exception_handler(
        HTTPException,
        http_exception_handler,  # pyright: ignore[reportArgumentType]
    )
    v1.add_exception_handler(
        RequestValidationError,
        validation_exception_handler,  # pyright: ignore[reportArgumentType]
    )
    v1.add_exception_handler(
        FieldValidationError,
        field_validation_error_handler,  # pyright: ignore[reportArgumentType]
    )
    v1.include_router(routes_setup.router)
    v1.include_router(routes_data.router)
    v1.include_router(routes_import.router)
    return v1


def mount(root: FastAPI) -> None:
    """Serve v1 at `PREFIX` in `root`.

    Starlette matches a mount with a pattern whose `.*` stops at a line break,
    so a path under `PREFIX` carrying an encoded one (`%0A`) never reaches v1
    and is refused by the root's router. The root's handler for Starlette's own
    refusals is therefore one that answers such a path in v1's envelope, and
    every other path as the console always has: FastAPI's `HTTPException`, the
    one console routes raise, keeps its own handler, which this does not reach."""
    root.mount(PREFIX, create_v1_app(root))

    async def refused(request: Request, exc: HTTPException) -> JSONResponse:
        path = request.url.path
        if path == PREFIX or path.startswith(f"{PREFIX}/"):
            return await http_exception_handler(request, exc)
        return await console_errors.http_exception_handler(request, exc)

    root.add_exception_handler(HTTPException, refused)  # pyright: ignore[reportArgumentType]

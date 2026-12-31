import asyncio
import logging
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.openapi.utils import get_openapi
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app import api_v1, mcp_server
from app.config import DEV_FIO_TOKEN_KEY, DEV_SECRET_KEY, settings
from app.errors import (
    FieldValidationError,
    ValidationErrorResponse,
    field_validation_error_handler,
    http_exception_handler,
    validation_exception_handler,
)
from app.floor import api as floor_api
from app.floor import photo_api as floor_photo_api
from app.floor import pools_api as floor_pools_api
from app.floor import public as floor_public
from app.floor import sheet_api as floor_sheet_api
from app.ratelimit import limiter
from app.routers import (
    accounts,
    admin,
    api_tokens,
    auth,
    board_api,
    contact_email_api,
    discount_codes_api,
    export_api,
    guests,
    hr_api,
    import_api,
    link_preview,
    mail_api,
    manual_api,
    payments,
    registrations,
    rules_api,
    taxonomy_api,
    tournaments,
)
from app.scheduler import scheduler_loop
from app.token_activity import TokenActivityMiddleware

logger = logging.getLogger(__name__)


def _configure_app_logging() -> None:
    """Send the application's own INFO lines to stderr.

    Uvicorn configures its own loggers and leaves the root at Python's default,
    WARNING, so every `logger.info` under `app.` was dropped — among them the
    retention pass's dry-run report, the one line its rollout is read from
    (design data-retention, Migration Plan). The handler sits on `app` alone,
    so libraries stay as quiet as they were; propagation stays on, so pytest's
    log capture still sees these records.
    """
    app_logger = logging.getLogger("app")
    if app_logger.handlers:
        return
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    app_logger.addHandler(handler)
    app_logger.setLevel(logging.INFO)


_configure_app_logging()


def _refuse_dev_secrets() -> None:
    """Refuse to run on either key this repository publishes.

    A missing HEMA_SQUIRE_SECRET_KEY is silent by nature: everything works, and
    the only symptom is that anyone can mint a token for any account, Owner
    included. The feed-token key is the same kind of silence: a Fio token
    sealed under the published key reads as encrypted and is not. So both are
    a refusal to start rather than a warning, and debug mode — dev.sh and the
    test suite — is the single explicit exemption.
    """
    if settings.debug:
        return
    if settings.secret_key == DEV_SECRET_KEY:
        raise RuntimeError(
            "HEMA_SQUIRE_SECRET_KEY is still the published development default. "
            "Set it (openssl rand -hex 32), or set HEMA_SQUIRE_DEBUG=1 for local work."
        )
    if settings.fio_token_key == DEV_FIO_TOKEN_KEY:
        raise RuntimeError(
            "HEMA_SQUIRE_FIO_TOKEN_KEY is the published development key. Set a key "
            "of the deployment's own (Fernet.generate_key()), or set HEMA_SQUIRE_DEBUG=1 "
            "for local work."
        )


def _refuse_real_mail_without_origin() -> None:
    """Refuse to send real mail whose links would point at the dev server.

    Every guest message carries a manage link and every signup a verification
    link (spec guest-registration, fencer-accounts). With SMTP configured and
    the origin left at its default, each would be a link nobody outside the
    developer's machine can open — silently, since the mail itself is sent.
    """
    if settings.smtp_host and settings.public_base_url.startswith("http://localhost"):
        raise RuntimeError(
            "HEMA_SQUIRE_SMTP_HOST is set but HEMA_SQUIRE_PUBLIC_BASE_URL is not. "
            "Set it to the origin the app is served from (https://…), since mail carries links."
        )


def _warn_when_owner_unmatched() -> None:
    from sqlalchemy import select
    from sqlalchemy.orm import Session

    from app.db import engine
    from app.models import Fencer

    if not settings.owner_email:
        logger.warning("HEMA_SQUIRE_OWNER_EMAIL is not set; no deployment Owner")
        return
    try:
        with Session(engine) as session:
            match = session.scalar(select(Fencer.id).where(Fencer.email == settings.owner_email))
        if match is None:
            logger.warning(
                "no account matches owner email %s; Owner capabilities are dormant",
                settings.owner_email,
            )
    except Exception:
        logger.exception("owner email check failed")


def _populate_hr_index_if_empty() -> None:
    from sqlalchemy.orm import Session

    from app import hr_sync
    from app.db import engine

    try:
        with Session(engine) as session:
            outcome = hr_sync.ensure_index(session, hr_sync.get_hr_fetcher())
        if outcome is not None:
            logger.info("HR index auto-population: %s", outcome)
    except Exception:
        logger.exception("HR index auto-population failed; serving without it")


def _sweep_interrupted_operations() -> None:
    """Conclude the operations the previous process left running.

    An operation cannot outlive its process, so anything still unconcluded at
    startup was interrupted (spec console-operations, Work interrupted by a
    restart is recovered at startup). Sound only under `--workers 1`; see
    `operations.sweep_interrupted`.
    """
    from sqlalchemy.orm import Session

    from app import operations
    from app.db import engine

    try:
        with Session(engine) as session:
            operations.sweep_interrupted(session)
    except Exception:
        logger.exception("startup sweep of interrupted operations failed")


@asynccontextmanager
async def lifespan(app: FastAPI):
    _refuse_dev_secrets()
    _refuse_real_mail_without_origin()
    _warn_when_owner_unmatched()
    if settings.operations_sweep_enabled:
        _sweep_interrupted_operations()
    tasks = []
    if settings.scheduler_enabled:
        tasks.append(asyncio.create_task(scheduler_loop()))
    if settings.hr_auto_refresh:
        # fresh deployment: fetch the fighters index in the background
        tasks.append(asyncio.create_task(asyncio.to_thread(_populate_hr_index_if_empty)))
    # the MCP server's session manager (design add-organizer-mcp D1)
    async with mcp_server.running():
        yield
    for task in tasks:
        task.cancel()


def create_app() -> FastAPI:
    app = FastAPI(title="HEMA Squire", lifespan=lifespan)
    # slowapi reads the limiter off app.state and needs its own handler for the
    # 429; the decorated routes are in routers/auth.py
    app.state.limiter = limiter
    # the record of writes made with a personal access token (design
    # add-api-tokens D8); inert on a request no token was accepted for
    app.add_middleware(TokenActivityMiddleware)
    # Starlette types `add_exception_handler` as taking a handler over bare
    # `Exception`. A handler narrowed to the exception it actually handles —
    # which is how Starlette's and FastAPI's own documentation write them — is
    # therefore not assignable under contravariance. The narrowing is the whole
    # point of these handlers; it is the registration that cannot be expressed.
    app.add_exception_handler(
        RateLimitExceeded,
        _rate_limit_exceeded_handler,  # pyright: ignore[reportArgumentType]
    )
    app.add_exception_handler(
        RequestValidationError,
        validation_exception_handler,  # pyright: ignore[reportArgumentType]
    )
    app.add_exception_handler(
        HTTPException,
        http_exception_handler,  # pyright: ignore[reportArgumentType]
    )
    app.add_exception_handler(
        FieldValidationError,
        field_validation_error_handler,  # pyright: ignore[reportArgumentType]
    )

    @app.get("/api/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    app.include_router(auth.router)
    app.include_router(accounts.router)
    app.include_router(api_tokens.router)
    app.include_router(admin.router)
    app.include_router(tournaments.router)
    app.include_router(registrations.router)
    app.include_router(guests.router)
    app.include_router(payments.router)
    app.include_router(rules_api.router)
    app.include_router(board_api.router)
    app.include_router(import_api.router)
    app.include_router(import_api.operations_router)
    app.include_router(manual_api.router)
    app.include_router(discount_codes_api.router)
    app.include_router(contact_email_api.router)
    app.include_router(contact_email_api.link_router)
    app.include_router(mail_api.router)
    app.include_router(export_api.router)
    app.include_router(hr_api.router)
    app.include_router(hr_api.ratings_router)
    app.include_router(taxonomy_api.router)
    app.include_router(link_preview.router)
    app.include_router(floor_api.router)
    app.include_router(floor_pools_api.router)
    app.include_router(floor_public.router)
    app.include_router(floor_sheet_api.router)
    app.include_router(floor_photo_api.router)
    _describe_real_validation_errors(app)
    # the public API: its own application, its own document, adapters over the
    # routes above (design add-public-api-v1 D1)
    api_v1.mount(app)
    # the MCP server for organizers' agents, in front of v1 (design
    # add-organizer-mcp D1)
    mcp_server.mount(app)
    return app


def _flatten_nested_any_of(node: object) -> None:
    """Fold `anyOf: [{anyOf: [A, B]}, C]` into `anyOf: [A, B, C]`.

    Pydantic renders `Decimal | None` that way — a Decimal is itself
    `number | string`, and the optional wraps it — and the nesting means the
    same thing as the flat list while being harder for every consumer to read.
    Schemathesis is one such consumer: it took the string branch's `pattern`
    and the number branch's value together and crashed generating a case for
    `TournamentUpdate.eur_rate`, which made the contract suite fail about one
    run in three. Flattening is lossless, so it is done for the document rather
    than worked around for the one tool.

    A constraint sitting beside the inner `anyOf` — `eur_rate` carries `gt: 0`
    there — is carried onto each branch it is lifted out of, where it says the
    same thing it said on their parent, rather than being dropped.
    """
    if isinstance(node, dict):
        branches = node.get("anyOf")
        if isinstance(branches, list):
            flattened: list[object] = []
            for branch in branches:
                inner = isinstance(branch, dict) and branch.get("anyOf")
                if isinstance(inner, list):
                    siblings = {k: v for k, v in branch.items() if k != "anyOf"}
                    flattened.extend(
                        {**sub, **siblings} if isinstance(sub, dict) else sub for sub in inner
                    )
                else:
                    flattened.append(branch)
            node["anyOf"] = flattened
        for value in node.values():
            _flatten_nested_any_of(value)
    elif isinstance(node, list):
        for value in node:
            _flatten_nested_any_of(value)


def _describe_real_validation_errors(app: FastAPI) -> None:
    """Publish the 422 body this application actually sends.

    FastAPI documents every operation's 422 as its own `HTTPValidationError`,
    whose `detail` is an array of pydantic errors. `app.errors` replaces that
    response with an envelope whose `detail` is an object carrying `errors`,
    so the generated document described a shape no client ever receives — a
    generated client would type its own error handling wrongly and never be
    told. Substituting the component leaves every `$ref` to it pointing at the
    truth, so no route has to restate its own responses.
    """
    schemas = ValidationErrorResponse.model_json_schema(ref_template="#/components/schemas/{model}")
    nested = schemas.pop("$defs", {})

    def openapi() -> dict[str, Any]:
        if app.openapi_schema is None:
            document = get_openapi(title=app.title, version=app.version, routes=app.routes)
            components = document.setdefault("components", {}).setdefault("schemas", {})
            components.update(nested)
            components["HTTPValidationError"] = schemas
            _flatten_nested_any_of(document)
            # FastAPI's own error model is now unreferenced
            components.pop("ValidationError", None)
            app.openapi_schema = document
        return app.openapi_schema

    app.openapi = openapi


app = create_app()

"""Email + password authentication and authorization.

Two independent layers:
- the global role ladder (Role enum; rank-based capabilities, with the
  deployment Owner computed from settings.owner_email, never stored), and
- per-tournament console access (Tournament Owner via tournaments.owner_id,
  team members via TournamentOrganizer). No global role grants console
  access — Admins manage people, not tournaments.

Two credentials: the browser's session JWT, and a personal access token
(`hsq_pat_…`, spec `api-tokens`). Every existing dependency refuses a token;
only a route that declares the area and level it needs, through
`api_principal`, admits one (design add-api-tokens D3).

A third never leaves the process: the loopback credential (`hsq_loop_…`) a
`/api/v1` adapter presents when it calls the console route it stands for
(design add-public-api-v1 D2). It is accepted where a session is.
"""

import hashlib
import hmac
import secrets
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Annotated, Literal

import jwt
from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import privacy, ratelimit
from app.config import settings
from app.db import get_session
from app.models import (
    ApiToken,
    Fencer,
    FencerProfileAudit,
    Role,
    TokenArea,
    TokenLevel,
    Tournament,
    TournamentOrganizer,
)

_bearer = HTTPBearer(auto_error=False)


# scrypt's work factor. Not recorded in the stored hash, so changing it locks out
# every password already set; the test suite lowers it, since it hashes several
# per test and is not what guards anybody's account (tests/conftest.py)
SCRYPT_N = 2**14


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=SCRYPT_N, r=8, p=1)
    return f"scrypt${salt}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        _, salt, digest_hex = stored.split("$")
    except ValueError:
        return False
    digest = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=SCRYPT_N, r=8, p=1)
    return secrets.compare_digest(digest.hex(), digest_hex)


def create_token(fencer: Fencer) -> str:
    now = datetime.now(UTC)
    payload = {
        "sub": str(fencer.id),
        # whole seconds, as the session watermark is kept (`set_password`)
        "iat": int(now.timestamp()),
        "exp": now + timedelta(hours=settings.token_ttl_hours),
    }
    return jwt.encode(payload, settings.secret_key, algorithm="HS256")


def _session_still_valid(fencer: Fencer, payload: dict[str, object]) -> bool:
    """Whether a token was issued at or after the account's session watermark
    (spec `password-reset`, "Changing the password ends every other session").

    A token without `iat` was issued before this rule existed. It stands while
    the account has no watermark — introducing the rule signs nobody out — and
    falls with every other old session once the password is changed."""
    valid_from = fencer.sessions_valid_from
    if valid_from is None:
        return True
    issued_at = payload.get("iat")
    if not isinstance(issued_at, int):
        return False
    # SQLite hands timestamps back naive; they were written in UTC
    if valid_from.tzinfo is None:
        valid_from = valid_from.replace(tzinfo=UTC)
    return issued_at >= int(valid_from.timestamp())


def set_password(session: Session, fencer: Fencer, password: str) -> str:
    """Change an account's password and end every other session; return the
    session token of the browser that made the change (design password-reset
    D3). The one function both a reset and a Profile change go through, so
    neither can forget the watermark.

    Audited without the password: the trail records that it changed, never the
    hash — the hash is the credential the trail would otherwise hand out."""
    fencer.password_hash = hash_password(password)
    session.add(FencerProfileAudit(fencer_id=fencer.id, field="password"))
    return end_earlier_sessions(fencer)


def end_earlier_sessions(fencer: Fencer) -> str:
    """Refuse every session token issued before now and return a fresh one for
    the browser making the change — what a password change and a confirmed
    address change both do (spec password-reset, profile-page)."""
    # truncated to the second, so the token issued below — stamped in whole
    # seconds within the same instant — is never earlier than it
    fencer.sessions_valid_from = datetime.now(UTC).replace(microsecond=0)
    return create_token(fencer)


def _presented_fencer(
    request: Request, credentials: HTTPAuthorizationCredentials, session: Session
) -> Fencer:
    """The account behind a credential that was presented. A credential the
    server does not accept is refused here, whichever dependency asked.

    A personal access token is never accepted here, valid or not, so
    `current_fencer` and `optional_fencer` refuse it on every route that uses
    them. A route admits a token only by asking `api_principal` instead, which
    looks at the prefix before it ever reaches this (design add-api-tokens D3):
    a route added later is closed to tokens unless it says otherwise.

    A loopback credential is accepted as the session of the account it names,
    and leaves on the request the token the v1 call was made with, if any."""
    if credentials.credentials.startswith(API_TOKEN_PREFIX):
        raise HTTPException(status_code=401, detail="token_not_accepted")
    if credentials.credentials.startswith(LOOPBACK_PREFIX):
        return _loopback_fencer(request, credentials.credentials, session)
    try:
        payload = jwt.decode(credentials.credentials, settings.secret_key, algorithms=["HS256"])
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="invalid_token") from None
    fencer = session.get(Fencer, int(payload["sub"]))
    # a deleted account is no account: refused outright, not only by the
    # session watermark, which a token stamped in the same second would pass
    # (spec account-deletion, A session stops working)
    if fencer is None or fencer.deleted_at is not None:
        raise HTTPException(status_code=401, detail="unknown_account")
    # the same refusal as a token that has expired: the client signs in again
    # at the URL it is on, which is all an ended session should ask of it
    if not _session_still_valid(fencer, payload):
        raise HTTPException(status_code=401, detail="invalid_token")
    return fencer


def current_fencer(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
    session: Annotated[Session, Depends(get_session)],
) -> Fencer:
    if credentials is None:
        raise HTTPException(status_code=401, detail="not_authenticated")
    return _presented_fencer(request, credentials, session)


def optional_fencer(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
    session: Annotated[Session, Depends(get_session)],
) -> Fencer | None:
    """The account behind the request, or `None` where there is no account at
    all — a public endpoint's dependency (spec `public-browsing`).

    An absent credential and a rejected one are different facts. Only the
    absent one yields `None`; a credential that was presented and is not
    accepted is refused with 401 exactly as `current_fencer` refuses it, so a
    visitor holding an expired session is told to sign in rather than quietly
    downgraded to an anonymous reader of a stripped page.

    It is a separate dependency rather than a nullable `current_fencer` so that
    the `None` lives in the type: an endpoint that must have an account cannot
    reach this one by forgetting a check (design Decision 1)."""
    if credentials is None:
        return None
    return _presented_fencer(request, credentials, session)


# ------------------------------------------------------------ loopback credential

# what a `/api/v1` adapter presents to the console route it calls (design
# add-public-api-v1 D2); a marker, not a secret
LOOPBACK_PREFIX = "hsq_loop_"
LOOPBACK_TTL_SECONDS = 60
# drawn once per process and kept nowhere: a loopback credential means nothing
# in another worker, after a restart or outside the process, which is all it
# needs, since the loopback never leaves the process
_LOOPBACK_KEY = secrets.token_bytes(32)


def _loopback_signature(claims: str) -> str:
    return hmac.new(_LOOPBACK_KEY, claims.encode(), hashlib.sha256).hexdigest()


def mint_loopback_credential(fencer_id: int, token_id: int | None) -> str:
    """A credential naming the account a v1 call was made for, and the token
    it was made with (0 for a session), good for a minute."""
    expiry = int(time.time()) + LOOPBACK_TTL_SECONDS
    claims = f"{fencer_id}.{token_id or 0}.{expiry}"
    return f"{LOOPBACK_PREFIX}{claims}.{_loopback_signature(claims)}"


def _loopback_fencer(request: Request, presented: str, session: Session) -> Fencer:
    """The account a loopback credential names, refused as an invalid session
    is where the signature does not hold or the minute has passed. The account
    is looked up again, so one deleted in the meantime is no account here
    either."""
    claims, _, signature = presented.removeprefix(LOOPBACK_PREFIX).rpartition(".")
    parts = claims.split(".")
    if (
        len(parts) != 3
        or not all(part.isdigit() for part in parts)
        or not hmac.compare_digest(signature, _loopback_signature(claims))
        or int(parts[2]) < time.time()
    ):
        raise HTTPException(status_code=401, detail="invalid_token")
    fencer = session.get(Fencer, int(parts[0]))
    if fencer is None or fencer.deleted_at is not None:
        raise HTTPException(status_code=401, detail="unknown_account")
    # the token the work was done with, for whatever attributes it; None for a
    # v1 call made with a session
    request.state.via_token = int(parts[1]) or None
    return fencer


# ------------------------------------------------------- personal access tokens

# the marker every personal access token starts with, not a secret: a server
# dispatches on it and a secret scanner recognises a leaked token by it
API_TOKEN_PREFIX = "hsq_pat_"  # noqa: S105
# how often a token's last use is written: a read should not take SQLite's
# write lock on every request (design add-api-tokens D7)
LAST_USE_GRANULARITY = timedelta(minutes=1)

TokenEnd = Literal["revoked", "expired", "signed_out"]


def generate_api_token() -> str:
    """A new token: the prefix, which lets a server dispatch on it and a secret
    scanner recognise one, and 256 bits of randomness (design D1)."""
    return API_TOKEN_PREFIX + secrets.token_urlsafe(32)


def api_token_digest(token: str) -> str:
    """What is stored of a token. SHA-256 rather than scrypt: the secret is
    random, not chosen by a person, so it cannot be guessed however fast the
    hash, and a fast one keeps the lookup on every request cheap."""
    return hashlib.sha256(token.encode()).hexdigest()


def _aware(moment: datetime) -> datetime:
    # SQLite hands timestamps back naive; they were written in UTC
    return moment if moment.tzinfo is not None else moment.replace(tzinfo=UTC)


def api_token_end(token: ApiToken, now: datetime) -> TokenEnd | None:
    """Why a token no longer works, or None while it does (design D5). Asked in
    the order the API tab states it: a revoked token reads as revoked even once
    its expiry has passed too.

    `signed_out` is the account's session watermark: a password change or
    reset, or an address change, ends every session and every token made
    before it, compared as a session's issue time is (`_session_still_valid`).
    """
    if token.revoked_at is not None:
        return "revoked"
    if now >= _aware(token.expires_at):
        return "expired"
    valid_from = token.fencer.sessions_valid_from
    if valid_from is not None and _aware(token.created_at) < _aware(valid_from):
        return "signed_out"
    return None


def validate_api_token(session: Session, presented: str, now: datetime) -> ApiToken:
    """The live token behind a presented one, or a 401. An expired token says
    so, since the remedy is a new token; anything else that no longer works is
    `invalid_token`, as an ended session is (spec api-tokens, A token ends)."""
    token = session.scalar(
        select(ApiToken).where(ApiToken.token_hash == api_token_digest(presented))
    )
    # a deleted account's tokens are deleted with it; refused here as well,
    # as a session is, should one ever survive
    if token is None or token.fencer.deleted_at is not None:
        raise HTTPException(status_code=401, detail="invalid_token")
    end = api_token_end(token, now)
    if end == "expired":
        raise HTTPException(status_code=401, detail="token_expired")
    if end is not None:
        raise HTTPException(status_code=401, detail="invalid_token")
    return token


def _note_use(session: Session, token: ApiToken, now: datetime) -> None:
    last = token.last_used_at
    if last is None or now - _aware(last) >= LAST_USE_GRANULARITY:
        token.last_used_at = now
        session.commit()


def token_permits(
    token: ApiToken, tournament_id: int | None, area: TokenArea, level: TokenLevel
) -> bool:
    """Whether the token's grants reach `area` at `level` on a tournament.
    `tournament_id` None asks for a grant over every tournament, which is what
    creating one needs. `WRITE` includes `READ`."""
    return any(
        grant.area == area
        and (grant.tournament_id is None or grant.tournament_id == tournament_id)
        and (grant.level == TokenLevel.WRITE or level == TokenLevel.READ)
        for grant in token.grants
    )


@dataclass
class TokenUse:
    """A request made with a token, as the activity record will keep it: the
    route's template, never the raw path, and the tournament once one is
    resolved (design D8). Left on `request.state` for `token_activity`, which
    alone sees the status."""

    token_id: int
    path: str
    tournament_id: int | None = None


@dataclass(frozen=True)
class ApiPrincipal:
    """Who is calling a route that admits tokens, and what the route asks of a
    token. `token` None: a browser session, held to the account's own access
    only."""

    fencer: Fencer
    token: ApiToken | None
    area: TokenArea
    level: TokenLevel
    use: TokenUse | None = None


def api_principal(area: TokenArea, level: TokenLevel) -> Callable[..., ApiPrincipal]:
    """The dependency of a route that admits a personal access token, naming
    what it needs of one. It accepts a session as `current_fencer` does, and a
    token as long as it is live and within its rate limit. The grant itself is
    checked against a tournament by `require_token_permission`, which the route
    calls where it would call `require_console_access`.

    A route must not also depend on `current_fencer`, which refuses a token."""

    def principal(
        request: Request,
        credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
        session: Annotated[Session, Depends(get_session)],
    ) -> ApiPrincipal:
        if credentials is None:
            raise HTTPException(status_code=401, detail="not_authenticated")
        if not credentials.credentials.startswith(API_TOKEN_PREFIX):
            return ApiPrincipal(_presented_fencer(request, credentials, session), None, area, level)
        now = datetime.now(UTC)
        token = validate_api_token(session, credentials.credentials, now)
        if not ratelimit.token_request_allowed(token.id):
            raise HTTPException(status_code=429, detail="rate_limited")
        _note_use(session, token, now)
        route = request.scope.get("route")
        # a route of a mounted application (`/api/v1`) knows its path below
        # the mount only; the record names the path as it was called
        template = getattr(route, "path", None)
        path = request.scope.get("root_path", "") + template if template else request.url.path
        use = TokenUse(token_id=token.id, path=path)
        request.state.api_token_use = use
        return ApiPrincipal(token.fencer, token, area, level, use)

    return principal


def _permission_missing(area: TokenArea, level: TokenLevel) -> HTTPException:
    return HTTPException(
        status_code=403,
        detail={"code": "token_permission_missing", "area": area.value, "level": level.value},
    )


def require_token_permission(
    session: Session, principal: ApiPrincipal, tournament: Tournament
) -> None:
    """The meet of the account's console access and the token's grant (design
    D4). The account's access comes first and is the one check every route
    already makes, so ownership, the team and the organizer terms stay where
    they are; a token is then held to its grant as well. A session stops after
    the first."""
    require_console_access(session, tournament, principal.fencer)
    if principal.use is not None:
        principal.use.tournament_id = tournament.id
    token = principal.token
    if token is not None and not token_permits(
        token, tournament.id, principal.area, principal.level
    ):
        raise _permission_missing(principal.area, principal.level)


def require_tournament_creation(principal: ApiPrincipal) -> None:
    """Creating a tournament: the organizer role, and of a token a grant of
    setup at write over every tournament, since the new one is none of the
    tournaments a narrower grant names (design D4)."""
    require_role(principal.fencer, Role.ORGANIZER)
    token = principal.token
    if token is not None and not token_permits(token, None, TokenArea.SETUP, TokenLevel.WRITE):
        raise _permission_missing(TokenArea.SETUP, TokenLevel.WRITE)


def is_deployment_owner(fencer: Fencer) -> bool:
    return bool(settings.owner_email) and fencer.email == settings.owner_email


_RANK = {Role.FENCER: 0, Role.ORGANIZER: 1, Role.ADMIN: 2}


def has_role(fencer: Fencer, minimum: Role) -> bool:
    """Rank check on the global ladder; the deployment Owner outranks all."""
    return is_deployment_owner(fencer) or _RANK[fencer.role] >= _RANK[minimum]


def require_role(fencer: Fencer, minimum: Role) -> None:
    if not has_role(fencer, minimum):
        raise HTTPException(status_code=403, detail="insufficient_role")


def has_console_access(session: Session, tournament: Tournament, fencer: Fencer) -> bool:
    """Tournament Owner or team member; no global role counts."""
    if tournament.owner_id == fencer.id:
        return True
    member = session.scalar(
        select(TournamentOrganizer.id).where(
            TournamentOrganizer.tournament_id == tournament.id,
            TournamentOrganizer.fencer_id == fencer.id,
        )
    )
    return member is not None


def require_console_access(session: Session, tournament: Tournament, fencer: Fencer) -> None:
    """Tournament Owner or team member; no global role bypasses this.

    An owner who has not accepted the current organizer data terms is refused
    until they do, here rather than only in the console's dialog, so that no
    request skirts the dialog (spec privacy). A team member is never asked."""
    if not has_console_access(session, tournament, fencer):
        raise HTTPException(status_code=403, detail="not_an_organizer")
    if tournament.owner_id == fencer.id and privacy.organizer_terms_due(session, fencer):
        raise HTTPException(status_code=403, detail="organizer_terms_due")


def require_tournament_owner(tournament: Tournament, fencer: Fencer) -> None:
    if tournament.owner_id != fencer.id:
        raise HTTPException(status_code=403, detail="not_tournament_owner")


def require_published(tournament: Tournament) -> None:
    """A draft holds no participants and no money: every write of a
    tournament's data is refused until it is published (spec
    tournament-publication, A tournament is a draft until it is published).

    A sibling of `require_console_access` rather than a condition inside it.
    That one is asked by reads and writes alike — the console's tables ask it,
    and so does the statement import — and the reads stay open on a draft
    (design D1). So this is called by the writers, one line each.

    Refused rather than ignored, and 409 rather than 404 (design D5): the
    console stops sending these once its phases state their wait, so what
    reaches here is a retry, a tab left open from before publication, or a
    script, and each should learn why instead of seeing a tournament that
    appears not to exist."""
    if tournament.published_at is None:
        raise HTTPException(status_code=409, detail={"code": "not_published"})

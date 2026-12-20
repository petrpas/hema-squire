"""The account's personal access tokens: listed, made and revoked on the
Profile page's API tab (spec `api-tokens`, `profile-page`).

Every route here depends on `current_fencer`, which refuses a token: a token
can neither make another token nor revoke one, so a leaked token cannot
entrench itself (design add-api-tokens D3)."""

from datetime import UTC, datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app import constraints, emails
from app.auth import (
    api_token_digest,
    api_token_end,
    current_fencer,
    generate_api_token,
    verify_password,
)
from app.db import get_session
from app.fieldtypes import RowId
from app.models import (
    ApiToken,
    ApiTokenActivity,
    ApiTokenGrant,
    Fencer,
    TokenArea,
    TokenLevel,
    Tournament,
)
from app.outgoing import QueuedMailerDep
from app.ratelimit import limiter
from app.schemas import (
    ApiTokenActivityOut,
    ApiTokenCreatedOut,
    ApiTokenGrantOut,
    ApiTokenIn,
    ApiTokenOut,
)

router = APIRouter(tags=["api-tokens"])

SessionDep = Annotated[Session, Depends(get_session)]
FencerDep = Annotated[Fencer, Depends(current_fencer)]

# the newest writes listed with a token; a script can write thousands a day,
# and the tab states how many more there are
ACTIVITY_SHOWN = 100


def _grant_out(session: Session, grant: ApiTokenGrant) -> ApiTokenGrantOut:
    slug = (
        None
        if grant.tournament_id is None
        else session.scalar(select(Tournament.slug).where(Tournament.id == grant.tournament_id))
    )
    return ApiTokenGrantOut(area=grant.area, level=grant.level, tournament=slug)


def token_out(session: Session, token: ApiToken, now: datetime) -> ApiTokenOut:
    lines = session.execute(
        select(ApiTokenActivity, Tournament.display_name)
        .outerjoin(Tournament, Tournament.id == ApiTokenActivity.tournament_id)
        .where(ApiTokenActivity.token_id == token.id)
        .order_by(ApiTokenActivity.at.desc(), ApiTokenActivity.id.desc())
        .limit(ACTIVITY_SHOWN)
    ).all()
    count = session.scalar(
        select(func.count())
        .select_from(ApiTokenActivity)
        .where(ApiTokenActivity.token_id == token.id)
    )
    return ApiTokenOut(
        id=token.id,
        name=token.name,
        hint=token.hint,
        grants=[
            _grant_out(session, grant)
            for grant in sorted(token.grants, key=lambda grant: grant.area.value, reverse=True)
        ],
        created_at=token.created_at,
        expires_at=token.expires_at,
        last_used_at=token.last_used_at,
        revoked_at=token.revoked_at,
        ended=api_token_end(token, now),
        activity=[
            ApiTokenActivityOut(
                id=line.id,
                tournament=tournament,
                method=line.method,
                path=line.path,
                status=line.status,
                at=line.at,
            )
            for line, tournament in lines
        ],
        activity_count=count or 0,
    )


@router.get("/api/account/tokens", response_model=list[ApiTokenOut])
def list_tokens(session: SessionDep, fencer: FencerDep):
    """Every token the account still has, newest first: live ones, and ended
    ones until the retention pass takes them 90 days on (spec
    `data-retention`)."""
    tokens = session.scalars(
        select(ApiToken)
        .where(ApiToken.fencer_id == fencer.id)
        .options(selectinload(ApiToken.grants))
        .order_by(ApiToken.created_at.desc(), ApiToken.id.desc())
    ).all()
    now = datetime.now(UTC)
    return [token_out(session, token, now) for token in tokens]


@router.post("/api/account/tokens", response_model=ApiTokenCreatedOut, status_code=201)
@limiter.limit("5/minute")
def create_token(
    request: Request,
    data: ApiTokenIn,
    session: SessionDep,
    fencer: FencerDep,
    mailer: QueuedMailerDep,
):
    """Make a token, shown in this response and never again (spec
    `api-tokens`, An account can create a personal access token).

    The password is asked even of a signed-in browser: a stolen session lasts
    hours, and a token made from it would last a year (design D6). Throttled
    as the other password checks are. A wrong password is 403, as on the
    password change, since the session itself is fine."""
    days = data.validity_days
    if days > max(constraints.API_TOKEN_VALIDITY_DAYS):
        raise HTTPException(status_code=422, detail="token_validity_too_long")
    if days not in constraints.API_TOKEN_VALIDITY_DAYS:
        raise HTTPException(status_code=422, detail="token_validity_invalid")
    if data.setup == "off" and data.data == "off":
        raise HTTPException(status_code=422, detail="token_without_permission")
    if fencer.password_hash is None or not verify_password(data.password, fencer.password_hash):
        raise HTTPException(status_code=403, detail="wrong_password")

    now = datetime.now(UTC)
    secret = generate_api_token()
    token = ApiToken(
        fencer_id=fencer.id,
        name=data.name,
        token_hash=api_token_digest(secret),
        hint=secret[-4:],
        created_at=now,
        expires_at=now + timedelta(days=days),
    )
    for area, level in ((TokenArea.SETUP, data.setup), (TokenArea.DATA, data.data)):
        if level != "off":
            token.grants.append(ApiTokenGrant(area=area, level=TokenLevel(level)))
    session.add(token)
    session.flush()
    emails.send_api_token_created(mailer, fencer, token)
    session.commit()
    return ApiTokenCreatedOut(token=secret, created=token_out(session, token, now))


@router.post("/api/account/tokens/{token_id}/revoke", response_model=ApiTokenOut)
def revoke_token(token_id: RowId, session: SessionDep, fencer: FencerDep):
    """End a token from its next request (spec `api-tokens`, Revocation). Only
    the account's own; revoking one already revoked keeps the first moment."""
    token = session.get(ApiToken, token_id)
    if token is None or token.fencer_id != fencer.id:
        raise HTTPException(status_code=404, detail="token_not_found")
    now = datetime.now(UTC)
    if token.revoked_at is None:
        token.revoked_at = now
        session.commit()
    return token_out(session, token, now)

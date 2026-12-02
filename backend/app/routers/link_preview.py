"""The link preview a crawler is answered with on a tournament's public address
(spec link-previews). Caddy rewrites `/t/{slug}…` here for known preview
crawlers only; a visitor never reaches it (deploy/Caddyfile)."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import HTMLResponse
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.db import get_session
from app.linkpreview import NOT_FOUND_DOCUMENT, card_document
from app.list_counts import metered_program_items
from app.models import Tournament
from app.routers.tournaments import require_public

router = APIRouter(prefix="/api/tournaments", tags=["link-previews"])


@router.get("/{slug}/preview", response_class=HTMLResponse)
def tournament_preview(
    slug: str, session: Annotated[Session, Depends(get_session)]
) -> HTMLResponse:
    """The tournament's card, or, for an unknown slug, a draft and a cancelled
    tournament alike, one fixed document naming nothing. Not the JSON
    not-found the other public reads give: a crawler reads this as a page, and
    all three must be indistinguishable (design D8)."""
    tournament = session.scalar(
        select(Tournament)
        .where(Tournament.slug == slug)
        .options(selectinload(Tournament.disciplines))
    )
    if tournament is None:
        return HTMLResponse(NOT_FOUND_DOCUMENT, status_code=404)
    try:
        # the public detail's own line, read where it is spelled
        require_public(tournament)
    except HTTPException:
        return HTMLResponse(NOT_FOUND_DOCUMENT, status_code=404)
    items = metered_program_items(session, [tournament.id]) if tournament.is_event else []
    return HTMLResponse(card_document(tournament, items))

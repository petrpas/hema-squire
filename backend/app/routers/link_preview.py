"""The link preview a crawler is answered with on a tournament's public address
(spec link-previews), and the cover image its card shows. Caddy rewrites
`/t/{slug}…` here for known preview crawlers only; a visitor never reaches the
card (deploy/Caddyfile). The image is fetched by the crawler from the address
the card names. `/t/{slug}/results…` comes to the results card instead, its
query kept (spec results-previews)."""

from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import HTMLResponse
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app import cover
from app.db import get_session
from app.linkpreview import NOT_FOUND_DOCUMENT, card_document
from app.list_counts import metered_program_items
from app.models import Tournament
from app.resultspreview import Filter, results_document
from app.routers.board_api import public_results
from app.routers.tournaments import require_public

router = APIRouter(prefix="/api/tournaments", tags=["link-previews"])

SessionDep = Annotated[Session, Depends(get_session)]

_MEDIA_TYPES: dict[cover.ImageFormat, str] = {"png": "image/png", "jpg": "image/jpeg"}


def _public(session: Session, slug: str) -> Tournament | None:
    """The tournament, where the public may see it; None for an unknown slug,
    a draft and a cancelled tournament alike."""
    tournament = session.scalar(
        select(Tournament)
        .where(Tournament.slug == slug)
        .options(selectinload(Tournament.disciplines))
    )
    if tournament is None:
        return None
    try:
        # the public detail's own line, read where it is spelled
        require_public(tournament)
    except HTTPException:
        return None
    return tournament


@router.get("/{slug}/preview", response_class=HTMLResponse)
def tournament_preview(slug: str, session: SessionDep) -> HTMLResponse:
    """The tournament's card, or, for an unknown slug, a draft and a cancelled
    tournament alike, one fixed document naming nothing. Not the JSON
    not-found the other public reads give: a crawler reads this as a page, and
    all three must be indistinguishable (design D8)."""
    tournament = _public(session, slug)
    if tournament is None:
        return HTMLResponse(NOT_FOUND_DOCUMENT, status_code=404)
    items = metered_program_items(session, [tournament.id]) if tournament.is_event else []
    return HTMLResponse(card_document(tournament, items, datetime.now(UTC)))


@router.get("/{slug}/preview.{image_format}")
def tournament_preview_image(slug: str, image_format: str, session: SessionDep) -> Response:
    """The card's image: the tournament's cover with its logo at the centre
    (app.cover). Only the name the card gives exists — `.jpg` over a photo,
    `.png` otherwise — and nothing at all for a tournament with neither a logo
    nor a chosen photo, or one the public may not see."""
    tournament = _public(session, slug)
    if (
        tournament is None
        or not cover.has_image(tournament)
        or image_format != cover.image_format(tournament)
    ):
        return Response(status_code=404)
    return Response(
        cover.render(tournament), media_type=_MEDIA_TYPES[cover.image_format(tournament)]
    )


def _results_card(
    request: Request, session: Session, slug: str, discipline: str | None
) -> HTMLResponse:
    tournament = _public(session, slug)
    if tournament is None:
        return HTMLResponse(NOT_FOUND_DOCUMENT, status_code=404)
    # read through the public tab's own answer, so the card can state nothing
    # that tab does not (design add-results-previews D2)
    answer = results_document(
        tournament,
        public_results(session, tournament),
        discipline,
        Filter.of(request.query_params.multi_items()),
        datetime.now(UTC),
    )
    # the not-yet card must not be kept: pasted again after publication, the
    # link should be crawled afresh (D8)
    headers = {} if answer.listed else {"Cache-Control": "no-store"}
    return HTMLResponse(answer.document, headers=headers)


@router.get("/{slug}/results-preview", response_class=HTMLResponse)
def tournament_results_preview(slug: str, request: Request, session: SessionDep) -> HTMLResponse:
    """The tournament's results card: every published discipline, its podium
    or what the query's `club` and `team` keep (spec results-previews). The
    same 404 document as the tournament card where the public may not look."""
    return _results_card(request, session, slug, None)


@router.get("/{slug}/results-preview/{discipline}", response_class=HTMLResponse)
def discipline_results_preview(
    slug: str, discipline: str, request: Request, session: SessionDep
) -> HTMLResponse:
    """One discipline's results card, or the not-yet card where its results
    are not published or the slug names no discipline."""
    return _results_card(request, session, slug, discipline)

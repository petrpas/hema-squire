"""Where replies to a tournament's messages go (spec tournament-contact-email).

Outside the tournament PATCH, because setting an address stores a request and
not the address: that one is in force only once its own mailbox confirms it
(design add-tournament-contact-email D4)."""

import hashlib
import secrets
from datetime import UTC, datetime

from fastapi import APIRouter, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import contact_email, emails
from app.auth import require_tournament_owner
from app.models import PendingContactEmail, Tournament
from app.outgoing import QueuedMailerDep
from app.ratelimit import limiter
from app.routers.accounts import EMAIL_CHANGE_TTL
from app.routers.tournaments import FencerDep, SessionDep, TournamentDep
from app.schemas import (
    ContactEmailIn,
    ContactEmailKeyIn,
    ContactEmailLinkOut,
    ContactEmailOut,
)

router = APIRouter(prefix="/api/tournaments/{slug}/contact-email", tags=["contact-email"])
# following the mailed link, which needs no account and names no tournament
link_router = APIRouter(prefix="/api/contact-email", tags=["contact-email"])


def _key_hash(key: str) -> str:
    return hashlib.sha256(key.encode()).hexdigest()


def _pending(session: Session, tournament: Tournament) -> PendingContactEmail | None:
    return session.scalar(
        select(PendingContactEmail).where(PendingContactEmail.tournament_id == tournament.id)
    )


def _is_live(pending: PendingContactEmail) -> bool:
    expires_at = pending.expires_at
    if expires_at.tzinfo is None:  # SQLite hands it back naive; it was written in UTC
        expires_at = expires_at.replace(tzinfo=UTC)
    return expires_at > datetime.now(UTC)


def _out(session: Session, tournament: Tournament) -> ContactEmailOut:
    pending = _pending(session, tournament)
    return ContactEmailOut(
        email=emails.contact_address(tournament),
        is_default=not tournament.contact_email,
        pending=pending.new_email if pending is not None and _is_live(pending) else None,
    )


@router.get("", response_model=ContactEmailOut)
def read_contact_email(tournament: TournamentDep, session: SessionDep, fencer: FencerDep):
    require_tournament_owner(tournament, fencer)
    return _out(session, tournament)


@router.put("", response_model=ContactEmailOut)
@limiter.limit("5/minute")
def request_contact_email(
    request: Request,
    data: ContactEmailIn,
    tournament: TournamentDep,
    session: SessionDep,
    fencer: FencerDep,
    mailer: QueuedMailerDep,
):
    """Mail a link to the address; the one in force stays until it is followed
    and confirmed. Rate-limited, since it mails whatever address it is given.

    The owner's own account address is verified already and is the default, so
    entering it returns to the default at once. Entering the address already
    set changes nothing and mails nobody. Either ends an earlier link."""
    require_tournament_owner(tournament, fencer)
    new_email = str(data.email)
    if contact_email.is_squires_own(new_email):
        raise HTTPException(status_code=422, detail="contact_email_is_squires")
    folded = new_email.casefold()
    if folded == (fencer.email or "").casefold():
        tournament.contact_email = None
        contact_email.end_pending(session, tournament)
        session.commit()
        return _out(session, tournament)
    if folded == (tournament.contact_email or "").casefold():
        contact_email.end_pending(session, tournament)
        session.commit()
        return _out(session, tournament)
    # one row per tournament, the latest request winning: an earlier link dies
    pending = _pending(session, tournament)
    if pending is None:
        pending = PendingContactEmail(tournament_id=tournament.id)
        session.add(pending)
    key = secrets.token_urlsafe(32)
    pending.new_email = new_email
    pending.key_hash = _key_hash(key)
    pending.created_at = datetime.now(UTC)
    pending.expires_at = pending.created_at + EMAIL_CHANGE_TTL
    session.commit()
    emails.send_contact_email_link(mailer, tournament, new_email, key)
    return _out(session, tournament)


@router.delete("", response_model=ContactEmailOut)
def reset_contact_email(tournament: TournamentDep, session: SessionDep, fencer: FencerDep):
    """Return to the owner's account address, at once and mailing nobody."""
    require_tournament_owner(tournament, fencer)
    tournament.contact_email = None
    contact_email.end_pending(session, tournament)
    session.commit()
    return _out(session, tournament)


def _live(session: Session, key: str) -> PendingContactEmail:
    """The request a mailed key names while it still works. A key never issued,
    replaced, used or expired is refused alike."""
    pending = session.scalar(
        select(PendingContactEmail).where(PendingContactEmail.key_hash == _key_hash(key))
    )
    if pending is None or not _is_live(pending):
        raise HTTPException(status_code=410, detail="contact_email_link_invalid")
    return pending


def _link_out(pending: PendingContactEmail) -> ContactEmailLinkOut:
    return ContactEmailLinkOut(email=pending.new_email, tournament=pending.tournament.display_name)


@link_router.post("/inspect", response_model=ContactEmailLinkOut)
@limiter.limit("10/minute")
def inspect_contact_email(request: Request, data: ContactEmailKeyIn, session: SessionDep):
    """What a live link would set, consuming nothing: a mail scanner opening
    the link confirms no address."""
    return _link_out(_live(session, data.key))


@link_router.post("/confirm", response_model=ContactEmailLinkOut)
@limiter.limit("10/minute")
def confirm_contact_email(request: Request, data: ContactEmailKeyIn, session: SessionDep):
    """Put the address in force. No sign-in: following the link is the proof
    that the mailbox agrees, and it grants nothing else."""
    pending = _live(session, data.key)
    out = _link_out(pending)
    pending.tournament.contact_email = pending.new_email
    session.delete(pending)
    session.commit()
    return out

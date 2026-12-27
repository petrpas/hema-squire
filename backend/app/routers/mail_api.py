"""The Mail phase's two reads (spec `mail-console`, design add-mail-tab D5).
Nothing is written or sent here."""

from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from app import mailconsole
from app.auth import require_console_access
from app.fieldtypes import RowId
from app.models import MailRecord
from app.routers.tournaments import FencerDep, SessionDep, TournamentDep
from app.schemas import MailMessageTextOut, MailOut

router = APIRouter(prefix="/api/tournaments/{slug}/mail", tags=["mail"])


@router.get("", response_model=MailOut)
def read_mail(tournament: TournamentDep, session: SessionDep, fencer: FencerDep) -> MailOut:
    """Who is written to and what they were sent, without the texts: search and
    filters run in the browser over the whole list."""
    require_console_access(session, tournament, fencer)
    return mailconsole.overview(session, tournament)


@router.get("/{message_id}", response_model=MailMessageTextOut)
def read_message(
    message_id: RowId, tournament: TournamentDep, session: SessionDep, fencer: FencerDep
) -> MailMessageTextOut:
    require_console_access(session, tournament, fencer)
    record = session.scalar(
        select(MailRecord).where(
            MailRecord.id == message_id, MailRecord.tournament_id == tournament.id
        )
    )
    if record is None:
        raise HTTPException(status_code=404, detail="message_not_found")
    return MailMessageTextOut(
        **mailconsole.message_fields(record), text=record.text, attachments=record.attachments
    )

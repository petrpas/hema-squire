"""What a tournament's contact address may be, and when an unconfirmed one ends
(spec `tournament-contact-email`). Where replies go is answered by
`emails.contact_address`."""

from email.utils import parseaddr

from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.config import settings
from app.models import PendingContactEmail, Tournament


def is_squires_own(address: str) -> bool:
    """Whether Squire sends from this address or receives at its domain. A
    reply sent there would come back to Squire, so it is never a contact."""
    folded = address.casefold()
    return (
        folded == parseaddr(settings.email_sender)[1].casefold()
        or folded.rpartition("@")[2] == settings.mail_archive_domain.casefold()
    )


def end_pending(session: Session, tournament: Tournament) -> None:
    """Forget the address awaiting confirmation, and with it its link. Asked by
    a return to the default and by every change of owner: the link was the
    former owner's request. Does not commit."""
    session.execute(
        delete(PendingContactEmail).where(PendingContactEmail.tournament_id == tournament.id)
    )

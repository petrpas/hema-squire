"""Removing what Squire recorded of its messages (specs `outgoing-mail`,
`data-retention`).

One door, because a message still waiting names its record: SQLite hands a
freed id out again, so a reference left behind would come to mean another
message's record."""

from sqlalchemy import ColumnElement, delete, select, update
from sqlalchemy.orm import Session

from app.models import MailRecord, OutgoingMail


def delete_records(session: Session, which: ColumnElement[bool]) -> int:
    """Delete the records `which` selects and answer how many went. A message
    still waiting is delivered all the same. The caller commits."""
    doomed = select(MailRecord.id).where(which)
    session.flush()
    session.execute(
        update(OutgoingMail).where(OutgoingMail.record_id.in_(doomed)).values(record_id=None)
    )
    result = session.execute(delete(MailRecord).where(which))
    # a DML statement returns a CursorResult, which `execute` types as the
    # plain Result; read the count the way app.outgoing does
    return getattr(result, "rowcount", 0)

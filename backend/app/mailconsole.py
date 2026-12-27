"""What the Mail phase lists (spec `mail-console`): a tournament's rows with the
address Squire writes to for each, and the messages recorded of it."""

from collections.abc import Iterable

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app import emails, rules, sheet
from app.models import (
    MailRecord,
    Registration,
    RegistrationDiscipline,
    RegistrationState,
    Team,
    Tournament,
)
from app.schemas import MailMessageOut, MailOut, MailRowOut, MailState, MailTeamOut


def state_of(record: MailRecord) -> MailState:
    if record.sent_at is not None:
        return "sent"
    return "waiting" if record.failed_at is None else "failed"


def message_fields(record: MailRecord) -> dict:
    """A record as both reads state it, its text left to the read of one. The
    error of an attempt that a later one made good is no longer news."""
    state = state_of(record)
    return {
        "id": record.id,
        "registration_id": record.registration_id,
        "recipient": record.recipient,
        "subject": record.subject,
        "created_at": record.created_at,
        "sent_at": record.sent_at,
        "failed_at": record.failed_at,
        "state": state,
        "last_error": None if state == "sent" else record.last_error,
    }


def _registrations(session: Session, tournament: Tournament) -> dict[int, Registration]:
    return {
        registration.id: registration
        for registration in session.scalars(
            select(Registration)
            .where(Registration.tournament_id == tournament.id)
            .options(
                selectinload(Registration.fencer),
                selectinload(Registration.entries).selectinload(RegistrationDiscipline.discipline),
                selectinload(Registration.teams).selectinload(Team.discipline),
            )
            .order_by(Registration.registered_at, Registration.id)
        )
    }


def _of_registration(
    row_id: str, name: str | None, registration: Registration, *, listed: bool
) -> MailRowOut:
    teams = sorted(registration.teams, key=lambda team: team.id)
    return MailRowOut(
        id=row_id,
        registration_id=registration.id,
        name=name,
        fights=bool(registration.entries) or not teams,
        teams=[MailTeamOut(name=team.name, discipline=team.discipline.slug) for team in teams],
        disciplines=[entry.discipline.slug for entry in registration.entries],
        # where its messages go, by the one rule that decides it (design D6)
        email=emails.recipient(registration, registration.fencer) or None,
        live=listed and registration.state is RegistrationState.RESERVED,
    )


def _of_source_row(row: dict) -> MailRowOut:
    """A row of a manual tournament's list, which no registration stands behind."""
    return MailRowOut(
        id=row["id"],
        registration_id=None,
        name=row["name"],
        fights=True,
        teams=[],
        disciplines=row["disciplines"],
        email=row["email"] or None,
        live=True,
    )


def rows(session: Session, tournament: Tournament, written_to: Iterable[int]) -> list[MailRowOut]:
    """The rows the Payments phase lists, in its order, the ones no longer live
    after the rest. `written_to` names the registrations with messages: one that
    has left the table — cancelled, or taken off it — is listed all the same."""
    registrations = _registrations(session, tournament)
    replayed, _audit = rules.replay(
        sheet.base_rows(session, tournament), rules.active_rules(session, tournament)
    )
    listed: list[MailRowOut] = []
    seen: set[int] = set()
    for row in replayed.values():
        # a roster member holds no order and no address (spec etl-console)
        if row["_deleted"] or row["state"] == "member":
            continue
        registration = registrations.get(row["registration_id"] or 0)
        if registration is None:
            listed.append(_of_source_row(row))
            continue
        seen.add(registration.id)
        listed.append(_of_registration(row["id"], row["name"], registration, listed=True))
    wanted = set(written_to) - seen
    for registration in registrations.values():
        if registration.id in wanted:
            row_id = registration.source_row_id or f"reg:{registration.id}"
            name = registration.fencer.display_name
            listed.append(_of_registration(row_id, name, registration, listed=False))
    # stable, so each half keeps the order it was listed in
    return sorted(listed, key=lambda row: not row.live)


def overview(session: Session, tournament: Tournament) -> MailOut:
    records = session.scalars(
        select(MailRecord)
        .where(MailRecord.tournament_id == tournament.id)
        .order_by(MailRecord.created_at.desc(), MailRecord.id.desc())
    ).all()
    written_to = {r.registration_id for r in records if r.registration_id is not None}
    return MailOut(
        rows=rows(session, tournament, written_to),
        messages=[MailMessageOut(**message_fields(record)) for record in records],
    )

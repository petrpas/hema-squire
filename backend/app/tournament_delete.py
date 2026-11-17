"""Hard deletion of a tournament and everything recorded under it.

Two callers, one cascade. The Tournament Owner deletes only an empty tournament;
a global Admin deletes one in any state, registrations and payment history
included, once confirmed (spec tournament-admin, Tournament deletion and
cancellation). Who may call it, and whether registrations stop it, is the
caller's to decide; this module only removes.

SQLite has no ON DELETE CASCADE here and the relationships do not
delete-orphan, so every child table is named and deleted explicitly, children
before parents, in the caller's transaction. A table added later that refers to
a tournament or to one of its registrations has to be added here too; the
metadata-driven test in `tests/test_tournament_delete.py` fails until it is.

The floor's tables are the exception: the office may not import `app.floor`, so
they are found by their `floor_` prefix on the shared metadata and deleted
children first (design add-floor-console D4). A floor table added later needs
nothing here.
"""

from sqlalchemy import Table, delete, or_, select, update
from sqlalchemy.orm import Session

from app import mailrecords
from app.db import Base
from app.models import (
    ApiTokenActivity,
    ApiTokenGrant,
    BankTransaction,
    BoardPublication,
    BoardSource,
    Discipline,
    DisciplineCriterion,
    DisciplineExclusion,
    DiscountCode,
    ExtraItem,
    HRRatingSnapshot,
    HRSnapshotRating,
    ImportBatch,
    ImportDecision,
    ImportedRow,
    MailRecord,
    ManualPayment,
    ManualRow,
    Operation,
    PaymentCredit,
    PaymentEvent,
    PaymentWaiver,
    PendingContactEmail,
    Registration,
    RegistrationDiscipline,
    RegistrationExtra,
    RosterChange,
    Rule,
    RuleJournalEntry,
    SheetRowNumber,
    Team,
    TeamMember,
    Tournament,
    TournamentOrganizer,
)


def _delete_registrations(session: Session, tid: int) -> None:
    """Everything hanging off the tournament's registrations, then the
    registrations. Payment events and bank transactions point at a
    registration, so they go before it."""
    registration_ids = select(Registration.id).where(Registration.tournament_id == tid)
    team_ids = select(Team.id).where(Team.tournament_id == tid)
    # the roster log names a member, so it goes before the members
    session.execute(delete(RosterChange).where(RosterChange.team_id.in_(team_ids)))
    session.execute(delete(TeamMember).where(TeamMember.team_id.in_(team_ids)))
    session.execute(delete(Team).where(Team.tournament_id == tid))
    session.execute(
        delete(RegistrationDiscipline).where(
            RegistrationDiscipline.registration_id.in_(registration_ids)
        )
    )
    session.execute(
        delete(RegistrationExtra).where(RegistrationExtra.registration_id.in_(registration_ids))
    )
    mailrecords.delete_records(session, MailRecord.tournament_id == tid)
    session.execute(delete(PaymentCredit).where(PaymentCredit.tournament_id == tid))
    session.execute(delete(PaymentWaiver).where(PaymentWaiver.tournament_id == tid))
    session.execute(delete(ManualPayment).where(ManualPayment.tournament_id == tid))
    session.execute(delete(PaymentEvent).where(PaymentEvent.tournament_id == tid))
    session.execute(delete(BankTransaction).where(BankTransaction.tournament_id == tid))
    session.execute(delete(Registration).where(Registration.tournament_id == tid))
    # after the registrations, whose rows name them
    session.execute(delete(DiscountCode).where(DiscountCode.tournament_id == tid))


def _floor_scope(table: Table, tid: int):
    """The condition selecting a floor table's rows of this tournament: by its
    own `tournament_id`, else through the floor parent it hangs from, however
    deep (a pool's members hang from a pool, which hangs from a draw)."""
    if "tournament_id" in table.c:
        return table.c.tournament_id == tid
    for fk in table.foreign_keys:
        parent = fk.column.table
        if parent.name.startswith("floor_") and parent is not table:
            owned = select(fk.column).where(_floor_scope(parent, tid))
            return fk.parent.in_(owned)
    raise LookupError(f"{table.name} cannot be scoped to a tournament")


def _delete_floor(session: Session, tid: int) -> None:
    """Every `floor_` table's rows of the tournament, children before parents."""
    for table in reversed(Base.metadata.sorted_tables):
        if table.name.startswith("floor_"):
            session.execute(delete(table).where(_floor_scope(table, tid)))


def delete_tournament(session: Session, tournament: Tournament) -> None:
    """Remove the tournament and every row recorded under it. Accounts are
    untouched: a fencer registered for it, or an organizer of it, keeps theirs.
    Does not commit."""
    tid = tournament.id
    # first: floor rows refer to the tournament's disciplines
    _delete_floor(session, tid)
    _delete_registrations(session, tid)
    snapshot_ids = select(HRRatingSnapshot.id).where(HRRatingSnapshot.tournament_id == tid)
    session.execute(delete(HRSnapshotRating).where(HRSnapshotRating.snapshot_id.in_(snapshot_ids)))
    session.execute(delete(HRRatingSnapshot).where(HRRatingSnapshot.tournament_id == tid))
    batch_ids = select(ImportBatch.id).where(ImportBatch.tournament_id == tid)
    session.execute(delete(ImportedRow).where(ImportedRow.batch_id.in_(batch_ids)))
    session.execute(delete(ImportDecision).where(ImportDecision.tournament_id == tid))
    session.execute(delete(ImportBatch).where(ImportBatch.tournament_id == tid))
    session.execute(delete(RuleJournalEntry).where(RuleJournalEntry.tournament_id == tid))
    session.execute(delete(Rule).where(Rule.tournament_id == tid))
    session.execute(delete(BoardSource).where(BoardSource.tournament_id == tid))
    session.execute(delete(BoardPublication).where(BoardPublication.tournament_id == tid))
    session.execute(delete(ManualRow).where(ManualRow.tournament_id == tid))
    # the numbers those rows held; a tournament being deleted keeps none of them
    session.execute(delete(SheetRowNumber).where(SheetRowNumber.tournament_id == tid))
    session.execute(delete(Operation).where(Operation.tournament_id == tid))
    session.execute(delete(PendingContactEmail).where(PendingContactEmail.tournament_id == tid))
    session.execute(delete(TournamentOrganizer).where(TournamentOrganizer.tournament_id == tid))
    # a token's grant naming it goes; a write made with a token stays on the
    # token's record, without the tournament (design add-api-tokens D2)
    session.execute(delete(ApiTokenGrant).where(ApiTokenGrant.tournament_id == tid))
    session.execute(
        update(ApiTokenActivity)
        .where(ApiTokenActivity.tournament_id == tid)
        .values(tournament_id=None)
    )
    session.execute(delete(ExtraItem).where(ExtraItem.tournament_id == tid))
    discipline_ids = select(Discipline.id).where(Discipline.tournament_id == tid)
    session.execute(
        delete(DisciplineCriterion).where(DisciplineCriterion.discipline_id.in_(discipline_ids))
    )
    session.execute(
        delete(DisciplineExclusion).where(
            or_(
                DisciplineExclusion.discipline_a_id.in_(discipline_ids),
                DisciplineExclusion.discipline_b_id.in_(discipline_ids),
            )
        )
    )
    session.execute(delete(Discipline).where(Discipline.tournament_id == tid))
    session.delete(tournament)

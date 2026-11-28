"""Discipline seat/queue counts. Shared by the registration availability
endpoint (registrations.py) and the fencer-facing open-tournaments list
(tournaments.py) — kept here, not in either router, to avoid a circular
import between the two.

A team discipline is counted in teams, never in fencers: `taken_seats`/
`queue_length` and `taken_team_slots`/`team_queue_length` are mutually
exclusive by `discipline.kind` (design team-disciplines D1/2.6) — calling the
wrong pair for a discipline's kind is a programming error, asserted below."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Literal

from fastapi import HTTPException
from sqlalchemy import ColumnElement, and_, func, or_, select, update
from sqlalchemy.orm import Session

from app.models import (
    Discipline,
    DisciplineKind,
    ExtraItem,
    PaymentEvent,
    Registration,
    RegistrationDiscipline,
    RegistrationExtra,
    RegistrationState,
    Team,
    Tournament,
)
from app.setup import seating_has_settled

ITEM_SOLD_OUT = "item_sold_out"


def live_teams(session: Session, discipline: Discipline) -> list[Team]:
    """A team discipline's teams on live registrations, in waitlist order.

    Entry order, except that a team demoted for non-payment waits from the
    moment it was demoted, at the end of the waitlist. A team whose entering
    registration expired or was cancelled no longer exists for the waitlist:
    it is not listed and takes no place (spec team-disciplines, Team capacity
    and the team waitlist).

    Here rather than in the console's router because three surfaces read it:
    the organizer's teams view, the queue, and the export band's tab per team
    discipline (`exporttables`).
    """
    from sqlalchemy.orm import selectinload

    return list(
        session.scalars(
            select(Team)
            .join(Registration)
            .where(Team.discipline_id == discipline.id, live_registration())
            .options(selectinload(Team.members), selectinload(Team.registration))
            .order_by(Team.waitlisted_since, Team.created_at, Team.id)
        ).all()
    )


EXPIRY_EVENT_KINDS = ("reservation_expired", "expired_holding_payment")
"""The payment events the scheduler records when a reservation expires, with
and without money credited (spec payments, Expiry holding money is recorded
distinctly)."""


LapseReason = Literal["expired", "cancelled"]


@dataclass(frozen=True)
class LapsedTeam:
    """A team whose entering registration expired or was cancelled, with why
    and when: what the organizer's Teams and Queue phases list below their
    live teams (spec team-disciplines, Organizer's teams view)."""

    team: Team
    reason: LapseReason
    # None only for an expiry that left no event and had no window recorded,
    # which nothing written since the scheduler began recording events does
    lapsed_at: datetime | None


def lapsed_teams(session: Session, discipline: Discipline) -> list[LapsedTeam]:
    """A team discipline's teams on expired or cancelled registrations, the
    most recent lapse first.

    Its own reader rather than a switch on `live_teams`, whose callers count
    capacity and the waitlist and must never meet one of these (design
    show-lapsed-teams D1). A team cancelled alone is deleted with its roster,
    so it is not here: there is nothing of it left to show.

    The moment is the cancellation's own for a cancelled registration, and for
    an expired one the latest expiry event — a registration reinstated by a
    late payment and expired again lapsed the second time — falling back to
    the window's end where no event was recorded (design D2)."""
    from sqlalchemy.orm import selectinload

    teams = session.scalars(
        select(Team)
        .join(Registration)
        .where(
            Team.discipline_id == discipline.id,
            Registration.state.in_((RegistrationState.EXPIRED, RegistrationState.CANCELLED)),
        )
        .options(selectinload(Team.members), selectinload(Team.registration))
        .order_by(Team.created_at, Team.id)
    ).all()
    expired_ids = {
        team.registration_id
        for team in teams
        if team.registration.state is RegistrationState.EXPIRED
    }
    expired_at: dict[int, datetime] = {}
    if expired_ids:
        rows = session.execute(
            select(PaymentEvent.registration_id, func.max(PaymentEvent.created_at))
            .where(
                PaymentEvent.registration_id.in_(expired_ids),
                PaymentEvent.kind.in_(EXPIRY_EVENT_KINDS),
            )
            .group_by(PaymentEvent.registration_id)
        ).all()
        expired_at = {rid: at for rid, at in rows if rid is not None}
    lapsed: list[LapsedTeam] = []
    for team in teams:
        registration = team.registration
        if registration.state is RegistrationState.CANCELLED:
            lapsed.append(LapsedTeam(team, "cancelled", registration.cancelled_at))
        else:
            at = expired_at.get(registration.id, registration.expires_at)
            lapsed.append(LapsedTeam(team, "expired", at))
    # most recent first; an undated lapse last, in entry order as read
    lapsed.sort(key=lambda row: _utc(row.lapsed_at), reverse=True)
    return lapsed


def _utc(moment: datetime | None) -> datetime:
    """A moment comparable with every other: SQLite hands timestamps back
    naive, and they are stored as UTC."""
    if moment is None:
        return datetime.min.replace(tzinfo=UTC)
    return moment if moment.tzinfo is not None else moment.replace(tzinfo=UTC)


def live_registration():
    """The registration still exists: reserved within its validity window, or
    paid for. Cancelled and expired registrations are neither.

    Both halves are now inside the reserved state, because `PAID` left the
    enum: a paid registration is a reserved one whose money is in, and the
    settled derivation is what says so. A settled registration counts whatever
    its window says, exactly as the paid state used to.

    One definition, asked by everything that counts a placement — a seat
    against capacity and a place in the queue alike. Counting a queue from
    reserved registrations alone was only ever correct while a queued
    registration could never be paid, which stopped being true once a
    submission could seat one discipline and queue another (design D3): a
    fencer who paid for their seat would drop out of the queue they were
    waiting in and hand their position to somebody else."""
    return (Registration.state == RegistrationState.RESERVED) & (
        Registration.settled
        | (Registration.expires_at.is_(None))
        | (Registration.expires_at > datetime.now(UTC))
    )


QUEUE_ORDER = (RegistrationDiscipline.queued_since, Registration.registered_at, Registration.id)
"""The substitute queue's order: the placement's queue moment, then the
registration time, then the registration. The moment is the registration time
for a placement queued at registration and the moment of demotion for one moved
there for non-payment (spec seating-queue); registrations demoted together share
it and so fall back to the order they registered in. Every reader of queue
order sorts by this, so the position a fencer is shown and the order the
organizer's view lists them in cannot disagree."""


def queued_before(entry: RegistrationDiscipline) -> ColumnElement[bool]:
    """Whether a placement in the selection sits ahead of `entry` in
    `QUEUE_ORDER`. Spelled out rather than as a row-value comparison, which not
    every database this runs on accepts with bound parameters."""
    moment, registered_at, registration_id = QUEUE_ORDER
    registration = entry.registration
    return or_(
        moment < entry.queued_since,
        and_(
            moment == entry.queued_since,
            or_(
                registered_at < registration.registered_at,
                and_(
                    registered_at == registration.registered_at, registration_id < registration.id
                ),
            ),
        ),
    )


def queue_position(session: Session, entry: RegistrationDiscipline) -> int:
    """Where a substitute placement stands in its discipline's queue, counted
    over live placements in `QUEUE_ORDER`."""
    earlier = session.scalar(
        select(func.count())
        .select_from(RegistrationDiscipline)
        .join(Registration)
        .where(
            RegistrationDiscipline.discipline_id == entry.discipline_id,
            RegistrationDiscipline.is_substitute.is_(True),
            live_registration(),
            queued_before(entry),
        )
    )
    return (earlier or 0) + 1


def team_waitlist_position(session: Session, team: Team) -> int:
    """Where a waitlisted team stands on its discipline's waitlist: entry order,
    except that a team demoted for non-payment waits from the moment it was
    demoted — `(waitlisted_since, id)`, as the console's team view lists them."""
    earlier = session.scalar(
        select(func.count())
        .select_from(Team)
        .join(Registration)
        .where(
            Team.discipline_id == team.discipline_id,
            Team.waitlisted.is_(True),
            live_registration(),
            or_(
                Team.waitlisted_since < team.waitlisted_since,
                and_(Team.waitlisted_since == team.waitlisted_since, Team.id < team.id),
            ),
        )
    )
    return (earlier or 0) + 1


def full_disciplines(session: Session, disciplines: list[Discipline]) -> set[str]:
    """Which of `disciplines` have no free place right now, by slug.

    The one expression of the placement rule: an entry is a substitute when its
    own discipline is full at the moment it is placed, independently of every
    other discipline in the same submission (spec: registration, "Capacity and
    substitutes"). `register` and `amend` both ask this rather than each
    deciding for itself — they had already drifted once, `register` deciding in
    bulk for the whole submission while `amend` decided per entry, and the
    drift was invisible because each side read reasonably on its own.

    Individual disciplines only; a team discipline's capacity is counted in
    teams and answered by `team_waitlist_flags`."""
    return {
        d.slug
        for d in disciplines
        if d.kind == DisciplineKind.INDIVIDUAL and taken_seats(session, d) >= d.capacity
    }


def queued_on_entry(
    session: Session, tournament: Tournament, disciplines: list[Discipline], now: datetime
) -> set[str]:
    """Which of a new submission's individual disciplines are placed in the
    queue rather than a seat, by slug: each full one — and, once seating has
    settled, every one, free places or not (spec registration, Registration
    after seating has settled).

    The placement every new registration is given, whichever road it arrives
    by: the fencer's own submission and an organizer's hand entry ask this
    rather than each deciding, so an entry at the door is placed exactly as a
    submission is (design manual-entry-registers D1)."""
    if seating_has_settled(tournament, now):
        return {d.slug for d in disciplines}
    return full_disciplines(session, disciplines)


def teams_waitlisted_on_entry(
    session: Session,
    tournament: Tournament,
    team_entries: Sequence[tuple[Discipline, object]],
    now: datetime,
) -> list[bool]:
    """Whether each of a new registration's teams is waitlisted rather than
    seated, in entry order: every one once seating has settled, otherwise each
    one its discipline has no team place left for (spec registration,
    Registration after seating has settled; team-disciplines, Team capacity and
    the team waitlist).

    The team half of `queued_on_entry`, asked by the same two roads — the
    fencer's own submission and an organizer's hand entry — so a team entered
    at the console is placed exactly as a submitted one is (design
    add-hand-entered-teams D1)."""
    if seating_has_settled(tournament, now):
        return [True] * len(team_entries)
    return team_waitlist_flags(session, team_entries)


def _require_kind(discipline: Discipline, kind: DisciplineKind) -> None:
    """These counts are per-kind: a team discipline's capacity is consumed by
    teams and an individual's by registrations, and the queries below are not
    interchangeable. A caller reaching the wrong one is a programming error, so
    it raises rather than returning a number that would be quietly wrong."""
    if discipline.kind != kind:
        raise AssertionError(f"{discipline.slug} is a {discipline.kind} discipline, not {kind}")


def taken_seats(session: Session, discipline: Discipline) -> int:
    """Capacity is consumed by paid registrations and unexpired reservations."""
    _require_kind(discipline, DisciplineKind.INDIVIDUAL)
    return (
        session.scalar(
            select(func.count())
            .select_from(RegistrationDiscipline)
            .join(Registration)
            .where(
                RegistrationDiscipline.discipline_id == discipline.id,
                RegistrationDiscipline.is_substitute.is_(False),
                live_registration(),
            )
        )
        or 0
    )


def item_taken(session: Session, item: ExtraItem) -> int:
    """Pieces of an item held by live registrations, queued ones included: a
    fencer waiting for a seat keeps their item, so that admission can never
    meet a full one (spec item-capacity)."""
    return (
        session.scalar(
            select(func.sum(RegistrationExtra.qty))
            .join(Registration)
            .where(RegistrationExtra.extra_item_id == item.id, live_registration())
        )
        or 0
    )


def sold_out_items(
    session: Session,
    tournament: Tournament,
    wanted: Mapping[int, int],
    held: Mapping[int, int] | None = None,
) -> list[int]:
    """Which capped items have no room for `wanted`, by id. `held` is what the
    registration already holds and `item_taken` already counts: only an
    increase needs room, so a kept item is never refused."""
    held = held or {}
    return [
        item.id
        for item in tournament.extra_items
        if item.capacity is not None
        and wanted.get(item.id, 0) > held.get(item.id, 0)
        and item_taken(session, item) + wanted[item.id] - held.get(item.id, 0) > item.capacity
    ]


def claim_items(
    session: Session,
    tournament: Tournament,
    wanted: Mapping[int, int],
    held: Mapping[int, int] | None = None,
) -> None:
    """Take the pieces of a registration already flushed holding `wanted`.

    Touching an item's row is the lock, as `discount_codes.claim` has it, taken
    in id order so that two submissions cannot deadlock over two items. The
    count then includes the registration itself. Refusing rolls back, so the
    submission creates nothing."""
    held = held or {}
    claimed = sorted(
        (
            item
            for item in tournament.extra_items
            if item.capacity is not None and wanted.get(item.id, 0) > held.get(item.id, 0)
        ),
        key=lambda item: item.id,
    )
    for item in claimed:
        session.execute(
            update(ExtraItem).where(ExtraItem.id == item.id).values(name=ExtraItem.name)
        )
    refused = [item.id for item in claimed if item_taken(session, item) > (item.capacity or 0)]
    if refused:
        session.rollback()
        raise HTTPException(status_code=422, detail={ITEM_SOLD_OUT: refused})


def queue_length(session: Session, discipline: Discipline) -> int:
    _require_kind(discipline, DisciplineKind.INDIVIDUAL)
    return (
        session.scalar(
            select(func.count())
            .select_from(RegistrationDiscipline)
            .join(Registration)
            .where(
                RegistrationDiscipline.discipline_id == discipline.id,
                RegistrationDiscipline.is_substitute.is_(True),
                live_registration(),
            )
        )
        or 0
    )


def taken_team_slots(
    session: Session, discipline: Discipline, *, exclude_registration_id: int | None = None
) -> int:
    """A team discipline's capacity is consumed by teams on paid registrations
    and teams on unexpired reservations — the same predicate `taken_seats`
    applies to fencers, applied to teams instead.

    `exclude_registration_id`, when given, omits that registration's own
    teams from the count — used when recomputing an amendment's waitlist
    status, so a registration's existing teams are not counted against
    themselves (design team-disciplines 4.3)."""
    _require_kind(discipline, DisciplineKind.TEAM)
    conditions = [
        Team.discipline_id == discipline.id,
        Team.waitlisted.is_(False),
        live_registration(),
    ]
    if exclude_registration_id is not None:
        conditions.append(Team.registration_id != exclude_registration_id)
    return (
        session.scalar(select(func.count()).select_from(Team).join(Registration).where(*conditions))
        or 0
    )


def team_queue_length(session: Session, discipline: Discipline) -> int:
    _require_kind(discipline, DisciplineKind.TEAM)
    return (
        session.scalar(
            select(func.count())
            .select_from(Team)
            .join(Registration)
            .where(
                Team.discipline_id == discipline.id,
                Team.waitlisted.is_(True),
                live_registration(),
            )
        )
        or 0
    )


def team_waitlist_flags(
    session: Session,
    team_entries: Sequence[tuple[Discipline, object]],
    *,
    exclude_registration_id: int | None = None,
) -> list[bool]:
    """One waitlisted flag per team entry, in submission order, assigning
    remaining capacity sequentially so two teams entered into the same
    discipline in one submission are not both charged into the same last-open
    slot. `exclude_registration_id` excludes a registration's own current
    teams from the count, so recomputing on amendment does not count a team
    against itself (design team-disciplines 4.3)."""
    counts: dict[int, int] = {}
    flags = []
    for discipline, _ in team_entries:
        if discipline.id not in counts:
            counts[discipline.id] = taken_team_slots(
                session, discipline, exclude_registration_id=exclude_registration_id
            )
        taken = counts[discipline.id]
        waitlisted = taken >= discipline.capacity
        counts[discipline.id] = taken if waitlisted else taken + 1
        flags.append(waitlisted)
    return flags

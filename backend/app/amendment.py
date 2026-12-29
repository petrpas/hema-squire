"""The amendment itself, reached from two sides.

`routers/registrations.amend_registration` holds the HTTP concerns — the
amendment window, the fencer's own registration, the response model. What it
does once those are settled is here, so the organizer's discipline correction
from the console (`discipline-amendment`) cannot drift away from the fencer's
own amendment. A second copy of "drop the selection, re-place, re-price, record
the event, write to the fencer" is where the drift would start, and a
correction that priced differently from the fencer's own amendment would be a
defect neither side could see alone.

What differs between the two callers is passed in rather than sniffed at:
whether a full discipline seats or queues, and which notice goes out.
"""

from dataclasses import dataclass
from datetime import UTC, datetime

from fastapi import HTTPException
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app import discount_codes, emails, placement, pricing, setup
from app.availability import claim_items, full_disciplines, team_waitlist_flags
from app.mail import Mailer
from app.models import (
    DisciplineKind,
    DiscountCode,
    ExtraCategory,
    PaymentEvent,
    RefundState,
    Registration,
    RegistrationDiscipline,
    RegistrationExtra,
    RegistrationState,
    Team,
    TeamMember,
    Tournament,
)


def _now() -> datetime:
    return datetime.now(UTC)


# Which notice the amendment sends.
#
# FENCER is the fencer amending their own entry: they expect an acknowledgement,
# so an amendment that leaves them owing writes a surcharge demand and one that
# does not writes a confirmation.
#
# SURCHARGE_ONLY is the organizer correcting the roster: a letter per corrected
# row would make the correction cost more than the error, while the surcharge
# notice carries information the fencer cannot get any other way (design
# edit-issued-disciplines Decision 3).
FENCER = "fencer"
SURCHARGE_ONLY = "surcharge_only"


@dataclass
class AmendmentResult:
    """What the amendment did to the money, and whether the fencer was told.

    Reported back to the console because it is the half of the edit the
    organizer cannot see in the cell: the disciplines are in front of them, the
    price and the letter are not (spec discipline-amendment)."""

    # whole units, as `Registration.total_amount` stores them; the console
    # schema widens them to Decimal on the wire
    previous_total: int
    total: int
    notified: bool


def apply_amendment(
    session: Session,
    tournament: Tournament,
    registration: Registration,
    selected: list | None,
    mailer: Mailer,
    *,
    seat_all: bool = False,
    notice: str,
    extras: list | None = None,
    team_entries: list | None = None,
    fields: dict | None = None,
    condition: set[str] | None = None,
    added_code: DiscountCode | None = None,
) -> AmendmentResult:
    """Replace a registration's selection, re-price it and tell whoever is owed
    telling. Commits.

    `selected` is the individual disciplines the registration is to hold, in
    full: an amendment states the selection rather than a difference from it.
    `None` leaves the individual entries as they stand, each seated or queued as
    it was: cancelling one team re-places nobody (spec team-disciplines,
    Cancelling one team).
    `extras`, `team_entries` and `fields` are the parts of a submission only the
    fencer's own path sends; `None` leaves each of them as it stands, which is
    what a discipline correction from the console means by not mentioning them.

    `seat_all` decides how a newly named discipline that is full is placed
    (design Decision 2): an issued registration's every discipline seats,
    because a substitute placement is not billed and queueing a correction to an
    imported roster would make that fencer free.

    `condition` is the participation condition the amendment states, by slug;
    `None` keeps the condition each kept discipline already carried, which is
    what a correction from the console means by not mentioning it. The
    registration is re-placed under it (`placement.place`), and a fencer's own
    amendment that would move a registration holding credit into the queue is
    refused: money is not put in the queue by a fencer's edit (spec
    registration, Participation condition).

    `added_code` is a discount code the fencer's amendment adds; `None` leaves
    what the registration carries as it stands.
    """
    was_paid = registration.settled
    previous_total = registration.total_amount
    # A discipline the amendment keeps keeps its queue moment, so restating a
    # selection never moves a demoted placement back to its registration time
    # (design demotion-hardening D1). A newly named one counts from the
    # registration time, as it always has (design Open Questions).
    previous_moments = {entry.discipline_id: entry.queued_since for entry in registration.entries}
    # and a seat a promotion gave that is still unpaid stays marked, so a
    # lapse still takes back that seat alone rather than the whole registration
    promoted_unpaid = {
        entry.discipline_id for entry in registration.entries if entry.promoted_unpaid
    }
    previous_condition = {
        entry.discipline_id for entry in registration.entries if entry.conditional
    }
    previously_seated = {
        entry.discipline_id for entry in registration.entries if not entry.is_substitute
    }
    # read before anything is replaced: a team's discipline may change below
    seated_teams = {
        (team.id, team.discipline_id) for team in registration.teams if not team.waitlisted
    }
    held_a_seat = not registration.fully_queued
    held_items = {s.extra_item_id: s.qty for s in registration.extra_selections}

    # drop the current selection before checking capacity, so the registration's
    # own existing seats are not counted as taken against itself
    if selected is not None:
        session.execute(
            delete(RegistrationDiscipline).where(
                RegistrationDiscipline.registration_id == registration.id
            )
        )
    if extras is not None:
        session.execute(
            delete(RegistrationExtra).where(RegistrationExtra.registration_id == registration.id)
        )
        # the caller may have read the selections to decide which of them to
        # carry over — a rentals correction keeps the afterparty — and the
        # collection it loaded now holds rows this delete has removed. Expired,
        # so the appends below build on what the database actually holds

    existing_teams: dict[int, Team] = {}
    keep_ids: set[int] = set()
    if team_entries is not None:
        # teams are replaced too, but selectively: a team whose id the client
        # resubmits keeps its roster (and row); one it does not is dropped with
        # its roster (design team-disciplines D6, task 4.3 — "editing the names
        # inside a team is not [an amendment]" but adding/removing a team is)
        existing_teams = {t.id: t for t in registration.teams}
        keep_ids = {e.id for _, e in team_entries if e.id is not None and e.id in existing_teams}
        remove_ids = [tid for tid in existing_teams if tid not in keep_ids]
        if remove_ids:
            session.execute(delete(TeamMember).where(TeamMember.team_id.in_(remove_ids)))
            session.execute(delete(Team).where(Team.id.in_(remove_ids)))
            # `registration.teams` was already loaded above (to build
            # `existing_teams`), so the ORM does not know to drop the deleted
            # rows from its cached collection on its own — same reasoning as
            # tournaments.delete_discipline's `tournament.disciplines.remove(...)`
            for tid in remove_ids:
                registration.teams.remove(existing_teams[tid])
    session.flush()

    # The deletes above went through Core, so a collection the caller had
    # already loaded still holds the rows they removed — and an organizer's
    # amendment does load them: it reads the entries to know what the
    # registration was issued with, and the selections to know which of them to
    # carry over. Appending to a stale collection resurrects what was deleted,
    # which is a registration billed twice for one discipline.
    session.expire(registration, ["entries"])
    if extras is not None:
        session.expire(registration, ["extra_selections"])

    # unlike register(), amendment never rejects for fullness: a discipline
    # that is full joins as a substitute placement in place, and every other
    # selected discipline is unaffected by it (design Decision 3 — rejecting
    # the whole submission would discard the parts that were fine). Teams
    # follow the same never-reject rule: a full team discipline waitlists the
    # team instead (design team-disciplines, spec "Team capacity and the team
    # waitlist"). `exclude_registration_id` keeps this registration's own
    # (soon-to-be-replaced) teams out of the capacity count, so a kept team is
    # not counted against itself.
    full: set[str] = set() if seat_all or selected is None else full_disciplines(session, selected)
    placed_teams = team_entries or []
    seating_closed = notice == FENCER and setup.seating_has_settled(tournament, _now())
    if seating_closed:
        # A free place is the organizer's to give once seating has settled: a
        # fencer's own edit keeps the seats it holds and takes no new one (spec
        # registration, Registration after seating has settled). The organizer's
        # correction is their own decision and is placed by capacity.
        full |= {d.slug for d in selected or [] if d.id not in previously_seated}
        placed_teams = [(d, t) for d, t in placed_teams if (t.id, d.id) in seated_teams]
    capacity_flags = iter(
        team_waitlist_flags(session, placed_teams, exclude_registration_id=registration.id)
    )
    team_flags = [
        True if seating_closed and (t.id, d.id) not in seated_teams else next(capacity_flags)
        for d, t in team_entries or []
    ]

    if fields is not None:
        for name, value in fields.items():
            setattr(registration, name, value)
    if selected is not None:
        for discipline in selected:
            registration.entries.append(
                RegistrationDiscipline(
                    discipline=discipline,
                    queued_since=previous_moments.get(discipline.id, registration.registered_at),
                    conditional=(
                        discipline.slug in condition
                        if condition is not None
                        else discipline.id in previous_condition
                    ),
                )
            )
        placement.place(registration.entries, full)
        for entry in registration.entries:
            entry.promoted_unpaid = (
                entry.discipline_id in promoted_unpaid and not entry.is_substitute
            )
    for selection in extras or []:
        value = (selection.option_value or "").strip()
        registration.extra_selections.append(
            RegistrationExtra(
                extra_item_id=selection.extra_item_id,
                qty=selection.qty,
                option_value=value or None,
            )
        )
    entered = _now()
    for (discipline, team_in), waitlisted in zip(team_entries or [], team_flags, strict=True):
        if team_in.id is not None and team_in.id in keep_ids:
            team = existing_teams[team_in.id]
            team.discipline = discipline
            team.name = team_in.name
            team.waitlisted = waitlisted
        else:
            registration.teams.append(
                Team(
                    tournament_id=tournament.id,
                    discipline=discipline,
                    name=team_in.name,
                    waitlisted=waitlisted,
                    # a team waitlists in entry order, and this is its entry
                    created_at=entered,
                    waitlisted_since=entered,
                )
            )
    session.flush()

    if (
        notice == FENCER
        and held_a_seat
        and registration.fully_queued
        and (registration.credited_in("local") > 0 or registration.credited_in("eur") > 0)
    ):
        session.rollback()
        raise HTTPException(status_code=409, detail="amendment_would_queue_paid")

    # the organizer's own correction records what they agreed and may overrun
    # (spec item-capacity); only the fencer's increase has to find room
    if notice == FENCER and extras is not None:
        claim_items(session, tournament, {e.extra_item_id: e.qty for e in extras}, held_items)

    if added_code is not None:
        registration.discount_code = added_code
        session.flush()
        discount_codes.claim(session, added_code)

    # vs and expires_at are read-only through this path: amending must not
    # renew the hold or reissue the QR (Decision 3, the load-bearing guarantee).
    # `registration_total` prices at `registered_at`, so a correction made after
    # an early-bird deadline is still priced at the fees that applied when the
    # fencer registered (spec imported-registrations, What an issued
    # registration is worth).
    pricing.reprice(registration, tournament)
    overpaid = registration.balance_cents(tournament)[0] < 0
    if was_paid and overpaid:
        registration.refund_state = RefundState.PENDING

    # A raise that leaves a settled registration owing more than the tolerance
    # allows unsettles it, because whether it is paid for is read from the
    # money against the total and there is no state to hold it where it was.
    # It then carries the deadline it was registered under, which has usually
    # long passed, and the next expiry pass would take a seat from a fencer who
    # had paid — over a correction they may not even have asked for. Money
    # newly requested gets a window to be paid in, by the one rule every path
    # that takes the paid reading away shares (`setup.reopen_window`).
    #
    # A registration that waited wholly in the queue owed nothing and carried no
    # window either, so a seat the amendment gives it is money newly requested
    # too, however it came to be in the queue (spec registration, Registration
    # amendment). A seat that costs nothing opens none.
    #
    # `expires_at` otherwise stays read-only through this path: amending must
    # not renew the hold of a registration that was already owing (Decision 3).
    seat_owed = not held_a_seat and registration.balance_cents(tournament)[0] > 0
    setup.reopen_window(tournament, registration, was_paid or seat_owed)
    # nothing is owed from the queue, so no window may keep running against it
    if registration.fully_queued:
        registration.expires_at = None

    session.add(
        PaymentEvent(
            tournament_id=tournament.id,
            registration_id=registration.id,
            kind="registration_amended",
            detail=f"{registration.audit_label}: {previous_total} -> {registration.total_amount}",
        )
    )
    session.commit()

    # asked of the one balance, not of both lanes: the uncredited lane always
    # holds its full price, so an `or` across the two made every amendment of
    # a paid registration send a surcharge demand for money nobody owed
    underpaid = registration.balance_cents(tournament)[0] > 0
    fencer = registration.fencer
    notified = False
    if notice == FENCER:
        if was_paid:
            if underpaid:
                emails.send_surcharge_due(mailer, tournament, fencer, registration)
                notified = True
        else:
            emails.send_amendment_confirmation(mailer, tournament, fencer, registration)
            notified = True
    elif notice == SURCHARGE_ONLY:
        # only where the correction costs the fencer: the total went up *and*
        # there is money outstanding to ask for. The second half matters —
        # a settled-by-hand registration owes nothing however its total moves,
        # and a demand for money nobody owes is the defect the fencer's own
        # path already guards against
        if underpaid and registration.total_amount > previous_total:
            # dormancy does not suppress it: what is dormant is the passage of
            # time, not a statement about money that has just changed
            # what the console is told went out. A tournament Squire collects
            # nothing for sends no payment mail at all, nor is a hand entry
            # written to, and reporting a letter that was never composed would
            # be worse than reporting none
            notified = emails.send_surcharge_due(
                mailer, tournament, fencer, registration, despite_dormancy=True
            )
    return AmendmentResult(
        previous_total=previous_total, total=registration.total_amount, notified=notified
    )


def dormant_by_origin(registration: Registration) -> bool:
    """Whether this registration was issued for a source row rather than made
    in the application or entered by hand.

    Read from what the registration itself stores rather than through
    `setup.dormancy_cause`, which also answers for tournament-wide causes that
    say nothing about where this registration came from (design Decision 2). A
    hand entry is dormant too but took no row's place, and capacity applies to
    it as to any registration (spec registration, A registration entered by
    hand), so it is not one of these."""
    return registration.clocks_dormant and registration.source_row_id is not None


def is_live(registration: Registration) -> bool:
    """Whether the registration still describes a competitor. One that has
    expired or been cancelled returns through re-registration with a new
    symbol, not through a cell.

    Asked of the lifecycle alone: whether the registration has been paid for
    says nothing about whether it still describes a competitor, and once
    `PAID` left the enum the reserved state is what both a paid and an unpaid
    live registration carry."""
    return registration.state is RegistrationState.RESERVED


def registration_for_row(
    session: Session, tournament: Tournament, target: str
) -> Registration | None:
    """The registration standing behind a fencer-list row, where one does.

    Addressed the way the sheet addresses it: an issued registration takes its
    source row's id, so the row is found by `source_row_id` first and only a
    registration with no row of its own answers to `reg:<id>` (`sheet.py`)."""
    registration = session.scalar(
        select(Registration).where(
            Registration.tournament_id == tournament.id,
            Registration.source_row_id == target,
            Registration.state != RegistrationState.CANCELLED,
        )
    )
    if registration is not None:
        return registration
    if target.startswith("reg:"):
        try:
            registration_id = int(target[len("reg:") :])
        except ValueError:
            return None
        registration = session.get(Registration, registration_id)
        if (
            registration is not None
            and registration.tournament_id == tournament.id
            and registration.state != RegistrationState.CANCELLED
        ):
            return registration
    return None


def resolve_slugs(tournament: Tournament, slugs: list[str]) -> list:
    """The tournament's individual disciplines named by a rule's slugs, in the
    order the rule names them. Unknown slugs are the caller's to have refused
    when the rule was created."""
    by_slug = {
        discipline.slug: discipline
        for discipline in tournament.disciplines
        if discipline.kind is DisciplineKind.INDIVIDUAL
    }
    return [by_slug[slug] for slug in slugs if slug in by_slug]


@dataclass
class ExtraSelectionSpec:
    """One extra-item selection, in the shape `apply_amendment` takes them.

    The fencer's own path passes the submission's own objects; the organizer's
    has no submission and states them here."""

    extra_item_id: int
    qty: int = 1
    option_value: str | None = None


def rental_selections(
    tournament: Tournament, registration: Registration, names: list[str]
) -> list[ExtraSelectionSpec]:
    """The whole extras set a rentals correction leaves behind: what the
    registration holds that is not lent, plus one selection per named item the
    tournament does lend.

    `apply_amendment` replaces the extras it is given in full, so a correction
    that passed only the rentals would drop the fencer's afterparty — a change
    nobody asked for, made by an edit about sabres. One of each named item,
    however often the name is repeated: a fencer borrows a sabre, not two.

    A name the tournament lends nothing by selects nothing and is billed
    nothing. It stays in the registration's own list of borrowed items, where
    `pricing.unpriced_rentals` finds it and the row states it (owner decision,
    2026-09-06)."""
    kept = [
        ExtraSelectionSpec(
            extra_item_id=selection.extra_item_id,
            qty=selection.qty,
            option_value=selection.option_value,
        )
        for selection in registration.extra_selections
        if selection.item.category is not ExtraCategory.RENTAL
    ]
    lent = {
        item.name: item for item in tournament.extra_items if item.category is ExtraCategory.RENTAL
    }
    return kept + [
        ExtraSelectionSpec(extra_item_id=lent[name].id)
        for name in dict.fromkeys(names)
        if name in lent
    ]


def reapply_amendments(
    session: Session,
    tournament: Tournament,
    registration: Registration,
    state: dict[str, list],
    mailer: Mailer,
) -> AmendmentResult:
    """Put the registration into the state the amendments that remain produce.

    Not an inverse of the operation just undone. Withdrawal is a replay, as it
    is for every other rule kind (spec edit-rules, Rule lifecycle): what the
    registration was issued with, with the remaining amendments applied over it.
    Each amendment states the whole of its own field, so the last one standing
    per field is the answer — and where none stands for a field, the issued
    value is (`rules.amended_state`).

    Every amendable field is rebuilt at once, whichever of them the rule that
    occasioned this touched. `apply_amendment` states a whole registration
    rather than a difference from one, so rebuilding a single field would
    reprice it against whatever the others happened to hold.

    Priced and placed on the same terms the amendment itself was, and silent
    unless the result leaves the fencer owing more."""
    rentals = state["weapon_rentals"]
    return apply_amendment(
        session,
        tournament,
        registration,
        resolve_slugs(tournament, state["disciplines"]),
        mailer,
        seat_all=dormant_by_origin(registration),
        notice=SURCHARGE_ONLY,
        extras=rental_selections(tournament, registration, rentals),
        # the list the fencer list displays and the confirmation mail reads,
        # and the only place a name nothing lends survives at all
        fields={"weapon_rentals": list(rentals)},
    )

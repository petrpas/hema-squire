import base64
from collections.abc import Sequence
from datetime import UTC, date, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal
from typing import Annotated, Protocol

from fastapi import APIRouter, Depends, Header, HTTPException, Request, Response
from sqlalchemy import delete, func, select, update
from sqlalchemy.exc import IntegrityError

from app import (
    accounts,
    amendment,
    discount_codes,
    emails,
    entrants,
    exclusivity,
    ledger,
    list_counts,
    managekey,
    matching,
    placement,
    pricing,
    roster,
    rownumbers,
    setup,
    spayd,
)
from app.auth import require_console_access, require_published
from app.availability import (
    ITEM_SOLD_OUT,
    claim_items,
    item_taken,
    queue_length,
    queue_position,
    queued_on_entry,
    sold_out_items,
    taken_seats,
    taken_team_slots,
    team_queue_length,
    teams_waitlisted_on_entry,
)
from app.fieldtypes import RowId
from app.mail import Mailer
from app.models import (
    Discipline,
    DisciplineKind,
    DiscountCode,
    ExtraItem,
    Fencer,
    ImportBatch,
    PaymentEvent,
    PaymentMode,
    RefundState,
    Registration,
    RegistrationDiscipline,
    RegistrationExtra,
    RegistrationsKeptBy,
    RegistrationState,
    Team,
    TeamMember,
    Tournament,
)
from app.outgoing import QueuedMailerDep
from app.ratelimit import limiter
from app.routers.tournaments import (
    FencerDep,
    OptionalFencerDep,
    SessionDep,
    TournamentDep,
    require_public,
    require_public_or_console,
)
from app.schemas import (
    AmendmentPlacementOut,
    AvailabilityOut,
    CodePreviewIn,
    DiscountBreakdownOut,
    DiscountEffect,
    EntrantsOut,
    ExtraSelectionIn,
    HeldCodePreviewIn,
    ItemAvailabilityOut,
    OrganizerCancelIn,
    PaymentInstructionsOut,
    PricePreviewIn,
    PricePreviewOut,
    RegisterIn,
    RegistrationOut,
    RosterUpdateIn,
    TeamEntryOut,
)

router = APIRouter(prefix="/api/tournaments/{slug}", tags=["registrations"])

# the weapons a legacy rental may name: the taxonomy as it stood when legacy
# rentals were closed, frozen so that widening the taxonomy does not widen
# what an old-style payload accepts (design widen-hr-weapon-coverage D5)
LEGACY_RENTAL_WEAPONS = frozenset({"LS", "SA", "RA", "RD", "SB"})

MailerDep = QueuedMailerDep

# marks where the legacy sequential range began; no longer allocated from,
# kept only so the gap between it and the structured range (design proposal
# "Risk of collision") stays documented in code
VS_START = 1000001


def _now() -> datetime:
    return datetime.now(UTC)


def _unavailable(tournament: Tournament, reason: str, now: datetime) -> HTTPException:
    """The 403 a closed window is refused with. A not-yet-open refusal carries
    the opening moment and this server's clock, so a client that jumped the
    gate — a fast finger, a wrong device clock — can go back to presenting the
    wait rather than showing a generic failure (spec: registration,
    fencer-home)."""
    detail: dict[str, object] = {"reason": reason}
    if reason == setup.NOT_YET_OPEN:
        opens_at = setup.registration_opens_at(tournament)
        detail["opens_at"] = opens_at.isoformat() if opens_at is not None else None
        detail["server_time"] = now.isoformat()
    return HTTPException(status_code=403, detail=detail)


def next_vs(session, tournament: Tournament) -> int:
    """Allocates the next structured VS for `tournament`: YYNNnnn from its
    series prefix and an atomically incremented per-tournament sequence
    (design Decision 3). The counter bump is committed on its own here,
    independent of whatever the caller does next, so a later rollback of the
    registration insert (a retry after a `Registration.vs` collision) cannot
    also undo the bump and hand out the same number twice."""
    seq = (
        session.execute(
            update(Tournament)
            .where(Tournament.id == tournament.id)
            .values(vs_next_seq=Tournament.vs_next_seq + 1)
            .returning(Tournament.vs_next_seq)
        ).scalar_one()
        - 1
    )
    session.commit()
    if seq > 999:
        raise HTTPException(status_code=409, detail=f"vs_sequence_exhausted: {tournament.slug}")
    return tournament.vs_prefix * 1000 + seq


def _cents_to_amount(cents: int) -> Decimal:
    return (Decimal(cents) / 100).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _team_out(team: Team, tournament: Tournament, at) -> dict:
    prefill = None
    if not team.members:
        # a UI convenience only while the roster is still empty; never
        # persisted as a role (design team-disciplines D5, task 4.6)
        fencer = team.registration.fencer
        prefill = {
            "name": fencer.display_name,
            "hr_id": fencer.hr_id,
            "club": fencer.club,
            "nationality": fencer.nationality,
        }
    return {
        "id": team.id,
        "slug": team.discipline.slug,
        "name": team.name,
        "waitlisted": team.waitlisted,
        "fee": pricing.discipline_fee(tournament, team.discipline, at, "local"),
        "fee_eur": (
            pricing.discipline_fee(tournament, team.discipline, at, "eur")
            if tournament.shows_eur
            else None
        ),
        "team_min": team.discipline.team_min,
        "team_max": team.discipline.team_max,
        "members": [
            {
                "id": m.id,
                "name": m.name,
                "hr_id": m.hr_id,
                "club": m.club,
                "nationality": m.nationality,
            }
            for m in team.members
        ],
        "prefill": prefill,
    }


def condition_waits_for(session, registration: Registration) -> list[str]:
    """The disciplines of a registration's unmet participation condition that
    have no free place, by slug — empty where there is no condition or it is
    met. What the fencer is told they are waiting for."""
    condition = [e for e in registration.entries if e.conditional]
    if not condition or not all(e.is_substitute for e in condition):
        return []
    return [
        e.discipline.slug
        for e in condition
        if taken_seats(session, e.discipline) >= e.discipline.capacity
    ]


def registration_out(session, registration: Registration, tournament: Tournament) -> dict:
    balance, balance_currency = registration.balance_cents(tournament)
    at = registration.registered_at.date()
    return {
        # composed from the lifecycle and the settled derivation, not read off
        # a column — `paid` left the stored enum (`Registration.wire_state`)
        "state": registration.wire_state,
        "vs": registration.vs,
        "total_amount": registration.total_amount,
        # one balance and the currency it is in, not a figure per lane: the
        # two lanes are alternative prices, and the uncredited one is not a
        # debt (see Registration.balance_cents)
        "outstanding_amount": _cents_to_amount(balance),
        "outstanding_currency": balance_currency,
        "total_eur": registration.total_eur,
        "expires_at": registration.expires_at,
        "registered_at": registration.registered_at,
        "paid_at": ledger.paid_at(registration, tournament),
        "weapon_rentals": registration.weapon_rentals,
        "afterparty": registration.afterparty,
        "aftersparring": registration.aftersparring,
        "accommodation": registration.accommodation,
        "notes": registration.notes,
        "refundable": registration.refundable,
        "refund_state": registration.refund_state,
        "extras": [
            {
                "extra_item_id": selection.extra_item_id,
                "name": selection.item.name,
                "category": selection.item.category,
                "qty": selection.qty,
                "option_label": selection.item.option_label,
                "option_value": selection.option_value,
            }
            for selection in registration.extra_selections
        ],
        "entries": [
            {
                "slug": entry.discipline.slug,
                "is_substitute": entry.is_substitute,
                "queue_position": queue_position(session, entry) if entry.is_substitute else None,
                "conditional": entry.conditional,
            }
            for entry in registration.entries
        ],
        "condition_waits_for": condition_waits_for(session, registration),
        "teams": [_team_out(team, tournament, at) for team in registration.teams],
        "discounts": [
            {
                "name": d.name,
                "effect": d.effect,
                "applied": d.applied,
                "deducted": d.deducted,
                "deducted_eur": d.deducted_eur,
            }
            for d in pricing.registration_discounts(registration, tournament)
        ],
        "applied_code": _code_out(pricing.registration_code(registration, tournament)),
    }


@router.get("/availability", response_model=list[AvailabilityOut])
def availability(tournament: TournamentDep, session: SessionDep, fencer: OptionalFencerDep):
    require_public_or_console(session, tournament, fencer)
    removed = entrants.removed_registration_ids(session, tournament)
    result = []
    for discipline in tournament.disciplines:
        if discipline.kind == DisciplineKind.TEAM:
            taken = taken_team_slots(session, discipline)
            result.append(
                AvailabilityOut(
                    slug=discipline.slug,
                    kind=discipline.kind,
                    capacity=discipline.capacity,
                    taken=taken,
                    entered=entrants.entered(session, discipline, removed),
                    free=max(discipline.capacity - taken, 0),
                    queue_length=team_queue_length(session, discipline),
                    team_min=discipline.team_min,
                    team_max=discipline.team_max,
                )
            )
        else:
            taken = taken_seats(session, discipline)
            result.append(
                AvailabilityOut(
                    slug=discipline.slug,
                    kind=discipline.kind,
                    capacity=discipline.capacity,
                    taken=taken,
                    entered=entrants.entered(session, discipline, removed),
                    free=max(discipline.capacity - taken, 0),
                    queue_length=queue_length(session, discipline),
                )
            )
    return result


@router.get("/item-availability", response_model=list[ItemAvailabilityOut])
def item_availability(tournament: TournamentDep, session: SessionDep, fencer: OptionalFencerDep):
    require_public_or_console(session, tournament, fencer)
    removed = {tournament.id: entrants.removed_registration_ids(session, tournament)}
    capped = [item for item in tournament.extra_items if item.capacity is not None]
    entered = list_counts.item_entrants(session, capped, removed)
    result = []
    for item in capped:
        # `capped` holds only these; narrowed here for the checker
        if item.capacity is None:
            continue
        taken = item_taken(session, item)
        result.append(
            ItemAvailabilityOut(
                id=item.id,
                capacity=item.capacity,
                taken=taken,
                entered=entered[item.id],
                free=max(item.capacity - taken, 0),
            )
        )
    return result


@router.get("/entrants", response_model=EntrantsOut)
def entrant_rosters(tournament: TournamentDep, session: SessionDep) -> EntrantsOut:
    """The public rosters, one per discipline, answered without a credential
    and identically for everyone (spec public-entrants, public-browsing)."""
    require_public(tournament)
    return EntrantsOut.model_validate(
        {
            "as_of": _roster_as_of(session, tournament),
            "rosters": entrants.rosters(session, tournament),
        }
    )


def _roster_as_of(session, tournament: Tournament) -> datetime | None:
    """When the roster last reached Squire, for a list Squire does not
    maintain. None where it does — a live list dating itself would be noise,
    and the date would invite a reader to wonder what it is warning about."""
    if tournament.registrations_kept_by is not RegistrationsKeptBy.ORGANIZER:
        return None
    return session.scalar(
        select(func.max(ImportBatch.uploaded_at)).where(ImportBatch.tournament_id == tournament.id)
    )


def _resolve_selection(tournament: Tournament, data) -> tuple[list, list[tuple]]:
    """Validate the billable subset of RegisterIn/PricePreviewIn against the
    tournament's disciplines/extras; shared by register() and price_preview()
    so both reject the same selections the same way."""
    by_slug = {d.slug: d for d in tournament.disciplines}
    unknown = [c for c in data.disciplines if c not in by_slug]
    if unknown:
        raise HTTPException(status_code=422, detail={"unknown_disciplines": unknown})
    wrong_kind = [c for c in data.disciplines if by_slug[c].kind != DisciplineKind.INDIVIDUAL]
    if wrong_kind:
        # a team discipline is entered through `teams`, not `disciplines`
        raise HTTPException(status_code=422, detail={"team_discipline_not_individual": wrong_kind})
    invalid_rentals = [w for w in data.weapon_rentals if w not in LEGACY_RENTAL_WEAPONS]
    if invalid_rentals:
        raise HTTPException(status_code=422, detail={"unknown_weapons": invalid_rentals})

    extras = resolve_extras(tournament, data.extras)
    selected = [by_slug[c] for c in data.disciplines]
    return selected, extras


def resolve_extras(
    tournament: Tournament, selections: Sequence[ExtraSelectionIn]
) -> list[tuple[ExtraItem, int]]:
    """The items a selection names, each with its quantity: an item the
    tournament offers, in a quantity within its maximum. Shared by every road
    that takes items in the form's shape — the submission, its preview, and the
    organizer's hand entry (design add-hand-entered-teams D2)."""
    extras_by_id = {item.id: item for item in tournament.extra_items}
    unknown_extras = [e.extra_item_id for e in selections if e.extra_item_id not in extras_by_id]
    if unknown_extras:
        raise HTTPException(status_code=422, detail={"unknown_extras": unknown_extras})
    over_limit = [
        e.extra_item_id for e in selections if e.qty > extras_by_id[e.extra_item_id].max_qty
    ]
    if over_limit:
        raise HTTPException(status_code=422, detail={"extras_over_limit": over_limit})
    return [(extras_by_id[e.extra_item_id], e.qty) for e in selections]


def enter_extras(registration: Registration, selections: Sequence[ExtraSelectionIn]) -> None:
    """Hold a new registration's items as the form named them, each answer
    trimmed and an empty one absent. The submission and the hand entry both
    call this, so an item entered at the console is held exactly as a
    submitted one (design add-hand-entered-teams D2)."""
    for selection in selections:
        value = (selection.option_value or "").strip()
        registration.extra_selections.append(
            RegistrationExtra(
                extra_item_id=selection.extra_item_id,
                qty=selection.qty,
                option_value=value or None,
            )
        )


def require_something(
    selected: list[Discipline], teams: Sequence[object], extras: list, items_suffice: bool
) -> None:
    """A registration must carry something: a discipline or a team (a team-only
    registration is valid — spec: "Registration consisting only of a team"), or
    items alone where nothing else is on offer (spec discipline-less-events)."""
    if not selected and not teams and not (extras and items_suffice):
        raise HTTPException(status_code=422, detail="nothing_selected")


class _TeamEntry(Protocol):
    """What `resolve_teams` reads off a team entry, and all it reads."""

    slug: str


def resolve_teams[Entry: _TeamEntry](
    tournament: Tournament, entries: Sequence[Entry]
) -> list[tuple[Discipline, Entry]]:
    """Validate team entries (RegisterIn/PricePreviewIn's `teams`) against the
    tournament's team disciplines. Works for both `TeamEntryIn` (register/
    amend, carries `id`/`name`) and `PreviewTeamIn` (preview, carries only
    `slug`) — nothing here reads more than `.slug`, and each caller gets its
    own entry type back rather than a widened one."""
    by_slug = {d.slug: d for d in tournament.disciplines}
    unknown = [e.slug for e in entries if e.slug not in by_slug]
    if unknown:
        raise HTTPException(status_code=422, detail={"unknown_disciplines": unknown})
    wrong_kind = [e.slug for e in entries if by_slug[e.slug].kind != DisciplineKind.TEAM]
    if wrong_kind:
        raise HTTPException(status_code=422, detail={"discipline_not_team_kind": wrong_kind})
    return [(by_slug[e.slug], e) for e in entries]


def validate_options(selections, extras_by_id: dict[int, ExtraItem]) -> None:
    """An item that declares an option must be answered, and one that declares
    none must not be. A half-filled t-shirt row is a support ticket, so the
    answer is required at submit time rather than defaulted.

    Enforced on registration only, never on the price preview: options do not
    affect price, and refusing to price an unanswered row would make the running
    total read zero while the fencer is still filling the form in."""
    missing: list[int] = []
    invalid: list[int] = []
    unexpected: list[int] = []
    for selection in selections:
        item = extras_by_id[selection.extra_item_id]
        value = (selection.option_value or "").strip()
        if not item.takes_option:
            if value:
                unexpected.append(item.id)
            continue
        if not value:
            missing.append(item.id)
        elif item.option_choices and value not in item.option_choices:
            invalid.append(item.id)
    if missing:
        raise HTTPException(status_code=422, detail={"option_required": missing})
    if invalid:
        raise HTTPException(status_code=422, detail={"option_not_a_choice": invalid})
    if unexpected:
        raise HTTPException(status_code=422, detail={"option_not_accepted": unexpected})


def _code_out(breakdown: pricing.DiscountBreakdown | None) -> DiscountBreakdownOut | None:
    if breakdown is None:
        return None
    return DiscountBreakdownOut(
        name=breakdown.name,
        effect=DiscountEffect.model_validate(breakdown.effect),
        applied=breakdown.applied,
        deducted=breakdown.deducted,
        deducted_eur=breakdown.deducted_eur,
    )


@router.post("/price-preview", response_model=PricePreviewOut)
def price_preview(
    data: PricePreviewIn, tournament: TournamentDep, session: SessionDep, fencer: OptionalFencerDep
):
    """Takes no code, so that it can stay unthrottled while a form calls it on
    every change; `/price-preview/code` is the route that does."""
    require_public_or_console(session, tournament, fencer)
    # the early-bird date and the date discount condition are dates the
    # organizer entered, so the preview asks which day it is where the
    # tournament is held (design unify-day-boundary-clocks D5)
    return _priced_preview(data, tournament, setup.local_date(tournament, _now()), None)


@router.post("/price-preview/code", response_model=PricePreviewOut)
@limiter.limit("60/minute")
def price_preview_with_code(
    request: Request,  # noqa: ARG001  # the limiter reads it
    data: CodePreviewIn,
    tournament: TournamentDep,
    session: SessionDep,
    fencer: OptionalFencerDep,
):
    """The preview with a code in it: an answer to whether a string is a code,
    so it is the one that is throttled, generously enough for a live form
    behind a club's shared address (design add-discount-codes D6)."""
    require_public_or_console(session, tournament, fencer)
    code = discount_codes.find_usable(session, tournament, data.discount_code)
    return _priced_preview(data, tournament, setup.local_date(tournament, _now()), code)


def _priced_preview(
    data: PricePreviewIn, tournament: Tournament, at: date, code: DiscountCode | None
) -> PricePreviewOut:
    selected, extras = _resolve_selection(tournament, data)
    team_entries = resolve_teams(tournament, data.teams)
    team_disciplines = [d for d, _ in team_entries]
    totals = pricing.selection_totals(
        tournament,
        disciplines=selected,
        extras=extras,
        weapon_rentals=data.weapon_rentals,
        afterparty=data.afterparty,
        at=at,
        team_disciplines=team_disciplines,
        code=code,
        items_stand_alone=tournament.is_event,
    )
    discounts = pricing.selection_discounts(
        tournament,
        disciplines=selected,
        extras=extras,
        at=at,
        team_disciplines=team_disciplines,
        code=code,
    )
    applied_code = None
    if code is not None:
        applied_code = pricing.selection_code(
            tournament,
            code=code,
            disciplines=selected,
            extras=extras,
            weapon_rentals=data.weapon_rentals,
            afterparty=data.afterparty,
            at=at,
            team_disciplines=team_disciplines,
            items_stand_alone=tournament.is_event,
        )
    return PricePreviewOut(
        total=totals.local,
        currency=tournament.local_currency,
        eur_total=totals.eur,
        discounts=[
            DiscountBreakdownOut(
                name=d.name,
                effect=DiscountEffect.model_validate(d.effect),
                applied=d.applied,
                deducted=d.deducted,
                deducted_eur=d.deducted_eur,
            )
            for d in discounts
        ],
        applied_code=_code_out(applied_code),
    )


@router.post("/register", response_model=RegistrationOut, status_code=201)
def register(
    data: RegisterIn,
    tournament: TournamentDep,
    session: SessionDep,
    fencer: FencerDep,
    mailer: MailerDep,
):
    registration = create_registration(session, tournament, fencer, data)
    send_confirmation(session, mailer, tournament, fencer, registration)
    return registration_out(session, registration, tournament)


def send_confirmation(
    session, mailer: Mailer, tournament: Tournament, fencer: Fencer, registration: Registration
) -> None:
    emails.send_registration_confirmation(
        mailer,
        tournament,
        fencer,
        registration,
        waits_for=condition_waits_for(session, registration),
    )


def create_registration(
    session,
    tournament: Tournament,
    fencer: Fencer,
    data: RegisterIn,
    *,
    contact_email: str | None = None,
    guest: bool = False,
) -> Registration:
    """Place, price and number a submitted registration, and commit it.

    The one core behind both ways in — an account's submission and a guest's
    (spec registration, In-app registration) — so the two cannot drift: a guest
    registration differs only in the fencer behind it, the contact address its
    identity resolution may have asked for, and the manage key it is given.
    Mailing is the caller's."""
    now = _now()
    reason = setup.registration_availability(tournament, now)
    if reason is not None:
        raise _unavailable(tournament, reason, now)

    existing = session.scalar(
        select(Registration).where(
            Registration.tournament_id == tournament.id,
            Registration.fencer_id == fencer.id,
        )
    )
    reusable_states = (RegistrationState.CANCELLED, RegistrationState.EXPIRED)
    if existing is not None and existing.state not in reusable_states:
        raise HTTPException(status_code=409, detail="already_registered")

    selected, extras = _resolve_selection(tournament, data)
    require_something(selected, data.teams, extras, tournament.is_event)
    team_entries = resolve_teams(tournament, data.teams)
    validate_options(data.extras, {item.id: item for item in tournament.extra_items})
    # a new submission holds no pair, and neither does one made again after
    # cancellation or expiry (spec discipline-exclusivity)
    exclusivity.refuse_new_pairs(session, selected, held=set())
    # refused here while nothing is written, so that a fencer never gets a total
    # higher than the one they submitted for; `claim` below is what holds under
    # a race
    code = (
        discount_codes.find_usable(session, tournament, data.discount_code)
        if data.discount_code
        else None
    )
    # also refused while nothing is written, which spares a variable symbol;
    # `claim_items` below is what holds under a race
    wanted_items = {e.extra_item_id: e.qty for e in data.extras}
    sold_out = sold_out_items(session, tournament, wanted_items)
    if sold_out:
        raise HTTPException(status_code=422, detail={ITEM_SOLD_OUT: sold_out})

    # `next_vs` durably commits its own counter bump, so a rollback below
    # (retrying after a `Registration.vs` collision) cannot also undo the
    # allocation and hand out the same number twice. Each attempt therefore
    # starts from a session with nothing else pending (design Decision 3).
    for _attempt in range(3):
        vs = next_vs(session, tournament)

        # Touching the tournament's row is the lock, as `discount_codes.claim`
        # has it, held until the registration is committed: free places are
        # counted under it, so of several submissions racing for the last one
        # each counts those before it. After `next_vs`, whose commit would
        # release it.
        session.execute(
            update(Tournament)
            .where(Tournament.id == tournament.id)
            .values(vs_next_seq=Tournament.vs_next_seq)
        )
        # Each discipline is placed against its own capacity, so a full one never
        # costs the fencer a seat in an open one (spec: "Capacity and substitutes").
        # The placement follows from capacity alone — there is nothing to negotiate,
        # and the fencer is told per discipline what was seated and what was queued.
        # Once seating has settled capacity stops deciding anything and every
        # placement joins the queue, free seats or not (spec: "Registration after
        # seating has settled"). Teams are placed by the same rule, in entry
        # order, never rejecting the submission (spec: "Team entered into a full
        # team discipline").
        full = queued_on_entry(session, tournament, selected, _now())
        team_waitlisted = teams_waitlisted_on_entry(session, tournament, team_entries, _now())

        if existing is not None:
            # Re-registering after a cancellation or an expiry: the
            # (tournament_id, fencer_id) unique constraint forbids a second
            # row, so the existing one is reused in place rather than
            # inserting a new registration.
            session.execute(
                delete(RegistrationDiscipline).where(
                    RegistrationDiscipline.registration_id == existing.id
                )
            )
            session.execute(
                delete(RegistrationExtra).where(RegistrationExtra.registration_id == existing.id)
            )
            # a previous cycle's teams (and their rosters) do not carry
            # forward into a fresh registration cycle, exactly as its
            # disciplines and extras do not
            stale_team_ids = session.scalars(
                select(Team.id).where(Team.registration_id == existing.id)
            ).all()
            if stale_team_ids:
                session.execute(delete(TeamMember).where(TeamMember.team_id.in_(stale_team_ids)))
                session.execute(delete(Team).where(Team.id.in_(stale_team_ids)))
            registration = existing
            registration.state = RegistrationState.RESERVED
            registration.cancelled_at = None
            registration.refundable = None
            registration.refund_state = RefundState.NOT_APPLICABLE
            # A new cycle starts from a clean balance, and it says so in the
            # journal rather than by zeroing a figure: every credit the
            # previous cycle held is reversed, naming the cycle as the reason,
            # so what was there and where it went both stay readable.
            #
            # Both lanes alike. The counter this replaces zeroed the local one
            # and left the EUR one standing, so a euro payment carried into a
            # new cycle against a new price — a defect that could only exist
            # while the balance was a figure somebody had to remember to reset
            # once per currency.
            for entry in list(registration.live_credits):
                ledger.reverse(
                    session,
                    entry,
                    by=(
                        ledger.guest_actor_label(registration)
                        if guest
                        else ledger.actor_label(fencer)
                    ),
                    reason="registration cycle restarted",
                )
        else:
            registration = Registration(tournament=tournament, fencer=fencer)
            session.add(registration)

        registration.registered_at = _now()
        # a fresh VS every cycle, deliberately not reused: the previous
        # cycle's VS may still be quoted on a payment in flight, and reusing
        # it would credit an old instruction against a new selection at a new
        # price
        registration.vs = vs
        registration.weapon_rentals = data.weapon_rentals
        registration.afterparty = data.afterparty
        registration.aftersparring = data.aftersparring
        registration.accommodation = data.accommodation
        registration.notes = data.notes
        # a new cycle carries what it submits, and only that
        registration.discount_code = code
        condition = set(data.condition)
        for discipline in selected:
            registration.entries.append(
                RegistrationDiscipline(
                    discipline=discipline,
                    queued_since=registration.registered_at,
                    conditional=discipline.slug in condition,
                )
            )
        placement.place(registration.entries, full)
        enter_extras(registration, data.extras)
        # every team entry is fresh on an initial registration — a team's `id`
        # (if the client sent one) is meaningless here and ignored (design
        # team-disciplines 4.2)
        placement.enter_teams(
            registration, team_entries, team_waitlisted, registration.registered_at
        )
        try:
            session.flush()
            break
        except IntegrityError:
            session.rollback()
    else:
        raise HTTPException(status_code=409, detail="vs_allocation_failed")

    claim_items(session, tournament, wanted_items)
    if code is not None:
        discount_codes.claim(session, code)
    pricing.reprice(registration, tournament)
    registration.expires_at = _initial_expires_at(tournament, registration)
    # the row enters the tournament's table here and takes its fixed number,
    # which it keeps for good (spec etl-console, Fixed fencer number). A
    # re-registration reuses the cancelled row's id, so it keeps its number too.
    rownumbers.allocate(session, tournament, [f"reg:{registration.id}"])
    if guest:
        # Written on every guest cycle, so a re-registration states its own: an
        # address-less record's seat is reached through the address it was
        # entered with now. A cancelled guest registration keeps its key, so a
        # new cycle on it keeps the link already mailed.
        registration.contact_email = contact_email
        if registration.manage_key_generation is None:
            registration.manage_key_generation = 1
    session.commit()
    return registration


def _initial_expires_at(tournament: Tournament, registration: Registration) -> datetime | None:
    """The payment window a fresh registration starts under — the interval
    between money being requested and money being due, so it exists exactly
    where money is requested at registration (Decision 2).

    A substitute placement is never billed, so a registration sitting entirely
    in the queue opens no window — `fully_queued` is the same question the
    confirmation email and the reminder pass ask, and it accounts for teams as
    well as individual entries. A registration holding a seat alongside a queued
    placement owes for the seat, so it opens a window like any other. In
    `reservation`
    mode nothing is owed until the seating deadline, so none opens there
    either; `taken_seats` already reads a null `expires_at` as holding, so the
    seat is held correctly with no change to the capacity predicate.

    With the payments feature off no money is requested at all, so no window
    opens whatever the stored payment mode says (spec payments,
    D6). The total is still computed and stored — it states what the
    tournament costs, settled outside Squire — and the null window is what
    makes the registration inert to expiry rather than a new state."""
    if not tournament.feature_payments:
        return None
    if registration.fully_queued:
        return None
    if setup.owing_mode(tournament, registration) == PaymentMode.RESERVATION and not (
        # items registered once the deadline is behind have no date left to be
        # owed by, and no queue to wait in: they owe as if at once
        registration.items_only and setup.seating_deadline_passed(tournament, _now())
    ):
        return None
    return registration.registered_at + timedelta(days=tournament.reservation_validity_days)


def _promotion_expires_at(tournament: Tournament) -> datetime | None:
    """The payment window a promotion opens. `setup.payment_window` decides it,
    since an amendment that leaves a settled registration owing a surcharge
    opens the same window for the same reason and the two must not drift."""
    return setup.payment_window(tournament, _now())


def get_my_registration(session, tournament: Tournament, fencer) -> Registration:
    registration = session.scalar(
        select(Registration).where(
            Registration.tournament_id == tournament.id,
            Registration.fencer_id == fencer.id,
            Registration.state != RegistrationState.CANCELLED,
        )
    )
    if registration is None:
        raise HTTPException(status_code=404, detail="not_registered")
    return registration


def _managed(
    tournament: Tournament,
    session,
    fencer: Fencer | None,
    manage_key: str | None,
    *,
    cancelled_too: bool,
) -> Registration:
    """The registration a request manages: the one its manage key names, or the
    signed-in account's own (spec guest-registration, A guest registration is
    managed through a link; design D5).

    The key is asked first and alone: a request presenting one manages that
    registration and nothing else, whoever is signed in. Every refusal of a key
    is the same `manage_key_invalid`, so it does not tell which registrations
    exist. A cancelled registration is read through its link, as the detail
    page shows an account holder theirs, and acted on through neither."""
    if manage_key is not None:
        registration = managekey.resolve(session, manage_key)
        if registration is None or registration.tournament_id != tournament.id:
            raise HTTPException(status_code=404, detail="manage_key_invalid")
        if registration.state is RegistrationState.CANCELLED and not cancelled_too:
            raise HTTPException(status_code=404, detail="not_registered")
        return registration
    if fencer is None:
        raise HTTPException(status_code=401, detail="not_authenticated")
    return get_my_registration(session, tournament, fencer)


ManageKeyHeader = Annotated[str | None, Header(alias="X-Manage-Key", max_length=200)]


def managed_registration(
    tournament: TournamentDep,
    session: SessionDep,
    fencer: OptionalFencerDep,
    manage_key: ManageKeyHeader = None,
) -> Registration:
    return _managed(tournament, session, fencer, manage_key, cancelled_too=False)


def managed_registration_to_read(
    tournament: TournamentDep,
    session: SessionDep,
    fencer: OptionalFencerDep,
    manage_key: ManageKeyHeader = None,
) -> Registration:
    return _managed(tournament, session, fencer, manage_key, cancelled_too=True)


ManagedRegistration = Annotated[Registration, Depends(managed_registration)]


@router.get("/my-registration", response_model=RegistrationOut)
def my_registration(
    tournament: TournamentDep,
    session: SessionDep,
    registration: Annotated[Registration, Depends(managed_registration_to_read)],
    manage_key: ManageKeyHeader = None,
):
    out = registration_out(session, registration, tournament)
    if manage_key is not None:
        out["language"] = registration.fencer.language
    return out


@router.post("/my-registration/amend", response_model=RegistrationOut)
def amend_registration(
    data: RegisterIn,
    tournament: TournamentDep,
    session: SessionDep,
    registration: ManagedRegistration,
    mailer: MailerDep,
):
    now = _now()
    reason = setup.amendment_availability(tournament, now)
    if reason is not None:
        raise _unavailable(tournament, reason, now)

    if registration.state is not RegistrationState.RESERVED:
        # expired or cancelled registrations return through re-registration
        # instead, a different operation with a different VS (Decision 3).
        # Asked of the lifecycle alone: a paid registration is a reserved one
        # whose money is in, and amending it is exactly what Decision 3 allows
        raise HTTPException(status_code=409, detail="amend_not_allowed")

    selected, extras = _resolve_selection(tournament, data)
    require_something(selected, data.teams, extras, tournament.is_event or registration.items_only)
    team_entries = resolve_teams(tournament, data.teams)
    validate_options(data.extras, {item.id: item for item in tournament.extra_items})
    # a pair the registration already holds may stay — an exception the
    # organizer granted, or a pair made exclusive after registering; only a
    # pair this amendment creates is refused (spec discipline-exclusivity)
    exclusivity.refuse_new_pairs(
        session, selected, held={entry.discipline_id for entry in registration.entries}
    )
    added_code = _code_to_add(session, tournament, registration, data.discount_code)
    sold_out = sold_out_items(
        session,
        tournament,
        {e.extra_item_id: e.qty for e in data.extras},
        {s.extra_item_id: s.qty for s in registration.extra_selections},
    )
    if sold_out:
        raise HTTPException(status_code=422, detail={ITEM_SOLD_OUT: sold_out})

    amendment.apply_amendment(
        session,
        tournament,
        registration,
        selected,
        mailer,
        seat_all=False,
        notice=amendment.FENCER,
        extras=data.extras,
        team_entries=team_entries,
        fields={
            "weapon_rentals": data.weapon_rentals,
            "afterparty": data.afterparty,
            "aftersparring": data.aftersparring,
            "accommodation": data.accommodation,
            "notes": data.notes,
        },
        condition=set(data.condition),
        added_code=added_code,
    )
    return registration_out(session, registration, tournament)


def _code_to_add(
    session, tournament: Tournament, registration: Registration, typed: str | None
) -> DiscountCode | None:
    """The code an amendment adds. A code can be added and never removed or
    swapped: leaving the field out keeps what is held, and repeating the held
    one changes nothing (spec registration, A code can be added by amending)."""
    if not typed:
        return None
    held = registration.discount_code
    if held is None:
        return discount_codes.find_usable(session, tournament, typed)
    if held.code != discount_codes.normalize(typed):
        raise HTTPException(status_code=409, detail="code_already_held")
    return None


@router.post("/my-registration/price-preview", response_model=PricePreviewOut)
@limiter.limit("60/minute")
def price_preview_for_amendment(
    request: Request,  # noqa: ARG001  # the limiter reads it
    data: HeldCodePreviewIn,
    tournament: TournamentDep,
    session: SessionDep,
    registration: ManagedRegistration,
):
    """What the amendment in `data` would cost: priced on the registration's own
    day, as the amendment prices it, and with the code it holds whether or not
    that has since run out for everybody else."""
    code = registration.discount_code
    if code is None and data.discount_code:
        code = discount_codes.find_usable(session, tournament, data.discount_code)
    return _priced_preview(data, tournament, pricing.priced_on(registration, tournament), code)


@router.post("/my-registration/amend/preview", response_model=AmendmentPlacementOut)
def preview_amendment(
    data: RegisterIn,
    tournament: TournamentDep,
    session: SessionDep,
    registration: ManagedRegistration,
):
    """Where the amendment in `data` would place the registration, so the form
    can say before submitting that it moves the registration into the queue
    (design participation-condition D5).

    Counted the way the amendment counts: the registration's own seats do not
    stand against it. Teams are read as the amendment leaves a kept team —
    where it stands — since only an individual placement answers to the
    condition."""
    selected, _extras = _resolve_selection(tournament, data)
    own = {e.discipline.slug for e in registration.entries if not e.is_substitute}
    full = {
        d.slug
        for d in selected
        if taken_seats(session, d) - (1 if d.slug in own else 0) >= d.capacity
    }
    if setup.seating_has_settled(tournament, _now()):
        # only a seat already held is kept once seating has settled
        full |= {d.slug for d in selected if d.slug not in own}
    condition = set(data.condition)
    queued = (
        {d.slug for d in selected}
        if any(slug in full for slug in condition)
        else {d.slug for d in selected if d.slug in full}
    )
    kept_teams = {team.id: team for team in registration.teams}
    keeps_a_team_seat = any(
        team_in.id in kept_teams and not kept_teams[team_in.id].waitlisted
        for team_in in data.teams
        if team_in.id is not None
    )
    moves = not registration.fully_queued and len(queued) == len(selected) and not keeps_a_team_seat
    holds_credit = registration.credited_in("local") > 0 or registration.credited_in("eur") > 0
    return AmendmentPlacementOut(
        queued=sorted(queued),
        moves_to_queue=moves,
        refusal="amendment_would_queue_paid" if moves and holds_credit else None,
    )


@router.get("/my-registration/payment", response_model=PaymentInstructionsOut)
def my_registration_payment(
    tournament: TournamentDep, session: SessionDep, registration: ManagedRegistration
):
    """Same content as the confirmation email (design D3): owner-only, and
    only for a reservation that actually owes money right now."""
    if not tournament.feature_payments:
        # nothing is being asked for: no account to quote, no VS in use and no
        # expiry to state, and a partial set would tell the fencer to do
        # something the tournament is not asking of them (fencer-home)
        raise HTTPException(status_code=409, detail="payments_disabled")
    if registration.state is not RegistrationState.RESERVED or registration.settled:
        # two conditions where the state used to say both: a registration that
        # has been paid for is `reserved` like any other, and instructions for
        # money already in would be a demand aimed at nobody
        raise HTTPException(status_code=409, detail="not_unpaid")
    # a registration waiting wholly in the queue owes nothing — unless the
    # tournament lets paying substitutes take free places, when it is told its
    # claim instead (spec payments)
    claim = pricing.ensure_claim(registration, tournament)
    if registration.fully_queued and not claim:
        raise HTTPException(status_code=409, detail="no_payment_due")
    if claim and pricing.claim_covered(registration):
        # the queue never reads as settled by money, but a claim already paid
        # asks for nothing more, and an overpayment is not a sum to send
        raise HTTPException(status_code=409, detail="not_unpaid")
    if not tournament.bank_account:
        raise HTTPException(status_code=404, detail="no_bank_account")
    vs = registration.vs
    if vs is None:
        # a symbol is allocated with the registration wherever Squire collects;
        # without one there is no payment instruction to give
        raise HTTPException(status_code=409, detail="no_payment_symbol")

    # built by the same helpers the confirmation email uses, so the two can
    # never drift apart
    message = emails.payment_message(tournament, registration)
    if claim:
        session.commit()  # a claim computed on this read is stored with it
        local_due, eur_due = emails.claim_due(registration)
        primary, eur = emails.payment_codes(
            tournament, registration, local_amount=local_due, eur_amount=eur_due
        )
        return PaymentInstructionsOut(
            amount=_plain(local_due),
            currency=tournament.local_currency,
            iban=tournament.bank_account,
            account_domestic=accounts.to_domestic(tournament.bank_account),
            vs=vs,
            message=message,
            expires_at=None,
            spayd=primary,
            qr_png_base64=_qr_base64(primary),
            eur_amount=None if eur_due is None else _plain(eur_due),
            eur_spayd=eur,
            eur_qr_png_base64=_qr_base64(eur),
            claim=True,
        )
    # what is still owed in each currency, which for a first payment is the
    # stored total; never negative, since an overpaid lane reads as settled
    local_due = _cents_to_amount(registration.outstanding_cents)
    eur_cents = registration.outstanding_eur_cents
    eur_due = None if eur_cents is None else _cents_to_amount(eur_cents)
    primary, eur = emails.payment_codes(
        tournament, registration, local_amount=local_due, eur_amount=eur_due
    )
    return PaymentInstructionsOut(
        amount=_plain(local_due),
        currency=tournament.local_currency,
        iban=tournament.bank_account,
        account_domestic=accounts.to_domestic(tournament.bank_account),
        vs=vs,
        message=message,
        expires_at=registration.expires_at,
        spayd=primary,
        qr_png_base64=_qr_base64(primary),
        eur_amount=None if eur_due is None else _plain(eur_due),
        eur_spayd=eur,
        eur_qr_png_base64=_qr_base64(eur),
    )


def _qr_base64(code: str | None) -> str | None:
    return base64.b64encode(spayd.qr_png(code)).decode() if code else None


def _plain(amount: Decimal) -> int | float:
    """A money figure as the instructions state it: whole where it is whole."""
    return int(amount) if amount == amount.to_integral_value() else float(amount)


def cancel(registration: Registration, tournament: Tournament, cancelled_at: datetime) -> None:
    """Cancel a registration: whoever asks, this is all a cancellation does.

    The fencer's own and the organizer's are one act reached by two people
    (spec registration, An organizer may cancel a registration): the state
    leaves every count that reads live registrations, so the seat and any
    queue place are freed and no clock runs on, and money already credited is
    noted for a refund the organizer settles outside Squire. Nobody is
    promoted; a freed seat waits for the organizer."""
    # a total a code covered settled with no money, and there is none to return
    was_paid = registration.waived or registration.settling_lane is not None
    registration.cancelled_at = cancelled_at
    registration.state = RegistrationState.CANCELLED
    if was_paid:
        refundable = (
            tournament.refundable_until is not None
            and cancelled_at.date() <= tournament.refundable_until
        )
        registration.refundable = refundable
        registration.refund_state = (
            RefundState.PENDING if refundable else RefundState.NOT_APPLICABLE
        )


@router.post("/my-registration/cancel", response_model=RegistrationOut)
def cancel_registration(
    tournament: TournamentDep, session: SessionDep, registration: ManagedRegistration
):
    cancel(registration, tournament, _now())
    session.commit()
    return registration_out(session, registration, tournament)


@router.post("/registrations/{registration_id}/cancel", response_model=RegistrationOut)
def cancel_as_organizer(
    registration_id: RowId,
    data: OrganizerCancelIn,
    tournament: TournamentDep,
    session: SessionDep,
    fencer: FencerDep,
    mailer: MailerDep,
):
    """The organizer's cancellation: the fencer's own, plus a mail telling
    them so (spec registration, An organizer may cancel a registration).

    Irreversible, and offered in deletion's place on a live registration's
    row — a deletion would only have hidden the row and left the seat held and
    the clocks running (spec etl-console, Reversible row deletion). The mail
    goes after the commit, so a failed send cannot undo what was decided."""
    require_console_access(session, tournament, fencer)
    require_published(tournament)
    registration = session.scalar(
        select(Registration).where(
            Registration.tournament_id == tournament.id,
            Registration.id == registration_id,
        )
    )
    if registration is None:
        raise HTTPException(status_code=404, detail="registration_not_found")
    if registration.state is not RegistrationState.RESERVED:
        raise HTTPException(status_code=409, detail="registration_not_live")
    cancel(registration, tournament, _now())
    session.commit()
    note = (data.note or "").strip() or None
    emails.send_cancelled_by_organizer(mailer, tournament, registration, note)
    return registration_out(session, registration, tournament)


@router.post("/registrations/{registration_id}/manage-link", status_code=204)
def resend_manage_link(
    registration_id: RowId,
    tournament: TournamentDep,
    session: SessionDep,
    fencer: FencerDep,
    mailer: MailerDep,
) -> Response:
    """Send a guest their registration's manage link again (spec
    guest-registration, A guest registration is managed through a link).

    The organizer's, never the guest's: a self-service resend would be a
    form anybody could aim at any address. Refused on a registration that is
    not a guest's, which has no link to send."""
    require_console_access(session, tournament, fencer)
    registration = session.scalar(
        select(Registration).where(
            Registration.tournament_id == tournament.id,
            Registration.id == registration_id,
        )
    )
    if registration is None:
        raise HTTPException(status_code=404, detail="registration_not_found")
    if registration.manage_key_generation is None:
        raise HTTPException(status_code=409, detail="not_a_guest_registration")
    emails.send_manage_link(mailer, tournament, registration)
    return Response(status_code=204)


MARK_SETTLED = "settled_by_hand"
UNMARK_SETTLED = "unsettled_by_hand"


@router.post("/registrations/{registration_id}/settled", response_model=RegistrationOut)
def mark_settled(
    registration_id: RowId,
    tournament: TournamentDep,
    session: SessionDep,
    fencer: FencerDep,
    settled: bool = True,
    reason: str | None = None,
):
    """Record that a registration is settled with **nothing passing through
    Squire**, on any tournament.

    One mark meaning one thing in both places. Where Squire handles no
    payments, that is the organizer's word that they collected the money
    themselves, and it is the only way a registration reaches the paid state
    there. Where Squire handles the payments, it is a waiver — a free place, a
    comped entrant — standing beside the money that reaches such a tournament
    by transaction and by recorded payment.

    **Writes the verdict, not an amount.** A waiver carries no amount and
    appends nothing to the credit journal, which is why it is its own journal
    and not a credit of the outstanding balance. A mark that credited what was
    owed would put money into every sum of what the tournament received that
    nobody ever paid, and it would afterwards be indistinguishable from money
    Squire observed (design add-manual-payment-entry D5, derive-balances-from-
    credits D1).

    So a hand-settled registration reads as paid while what it is owed remains
    what it always was, and every surface showing both states the balance as
    *waived* rather than owed.

    This used to be refused wherever Squire collected, on the reasoning that
    the paid state has one writer per tournament and a mark could be
    contradicted by the next statement with neither knowing
    (`add-manual-paid-marking` D2). What that forbade was a **silent** second
    writer. This one leaves a stored mark, a reason and an event naming a
    person, and a statement arriving afterwards is flagged rather than credited
    (`matching.py`, the branch on a registration that is not reserved) — so a
    person decides, which is all the old refusal was protecting.

    The reason is required where Squire handles the payments and optional where
    it does not: where a live ledger is read, a paid row holding nothing beside
    rows holding credits is a puzzle a reader will otherwise solve as a fault,
    and one short phrase answers it. Where no ledger exists, every row is that
    row (design D4).

    The mark is a row in the waiver journal, not a pair of fields on the
    registration. Marking, unmarking and marking again for a different reason
    therefore leaves every reason it was ever given readable, where the two
    fields this replaces kept only the last.

    The day such a registration became paid is the day the waiver was granted,
    and this is the one path where that day is a clock reading. Everywhere else
    it is the day money arrived — a transaction's statement date, a recorded
    payment's `received_on` (spec `payments`). Here no money arrived: there is
    no statement day to read and no date anybody typed, and the day this became
    settled is the day somebody said so (`ledger.paid_at`)."""
    require_console_access(session, tournament, fencer)
    require_published(tournament)
    reason = (reason or "").strip() or None
    if settled and tournament.feature_payments and reason is None:
        raise HTTPException(status_code=422, detail="reason_required")
    registration = session.scalar(
        select(Registration).where(
            Registration.tournament_id == tournament.id,
            Registration.id == registration_id,
        )
    )
    if registration is None:
        raise HTTPException(status_code=404, detail="registration_not_found")
    # this marks money received; it is not the way back from a state the
    # lifecycle or the fencer chose
    if registration.state is not RegistrationState.RESERVED:
        raise HTTPException(status_code=409, detail="registration_not_live")
    # nor is it the way to touch a registration the money settled: unsetting a
    # mark nobody made would strand its credit (spec payments). Asked of the
    # derivation, since such a registration is `reserved` too
    if settled and registration.settled:
        raise HTTPException(status_code=409, detail="registration_not_live")

    # unmarking is this mark's to reverse and nothing else's. Where Squire
    # collects, a registration paid by a credited transaction or a recorded
    # payment carries no mark, and clearing one it never had would return it to
    # reserved with its credit stranded — a state no reader could explain
    if not settled and tournament.feature_payments and not registration.waived:
        raise HTTPException(status_code=409, detail="not_settled_by_hand")

    # No state is assigned. Whether the registration reads as paid follows from
    # the waiver standing over it, exactly as it follows from money everywhere
    # else (design derive-balances-from-credits D5).
    if settled:
        ledger.grant_waiver(
            session,
            tournament,
            registration,
            reason=reason,
            granted_by=ledger.actor_label(fencer),
        )
    else:
        ledger.revoke_waiver(session, registration, revoked_by=ledger.actor_label(fencer))
    session.add(
        PaymentEvent(
            tournament_id=tournament.id,
            registration_id=registration.id,
            kind=MARK_SETTLED if settled else UNMARK_SETTLED,
            # who said so: a roster stating that someone has paid can always
            # answer who said it and when (design add-manual-paid-marking D3)
            detail=(
                f"{registration.audit_label}: {fencer.display_name} <{fencer.email}>"
                + (f" — {reason}" if settled and reason else "")
            ),
        )
    )
    session.commit()
    return registration_out(session, registration, tournament)


def _lock_places(session, tournament: Tournament) -> None:
    """Hold the tournament's places until the caller commits or is refused.

    Touching the tournament's row is the lock, as `discount_codes.claim` has
    it. Taken before the registration is read, so that of several promotions
    racing for the last place each counts those before it."""
    session.execute(
        update(Tournament)
        .where(Tournament.id == tournament.id)
        .values(vs_next_seq=Tournament.vs_next_seq)
    )


@router.post(
    "/registrations/{registration_id}/admit/{discipline_slug}", response_model=RegistrationOut
)
def admit_substitute(
    registration_id: RowId,
    discipline_slug: str,
    tournament: TournamentDep,
    session: SessionDep,
    fencer: FencerDep,
    mailer: MailerDep,
):
    require_console_access(session, tournament, fencer)
    require_published(tournament)
    _lock_places(session, tournament)
    registration = session.get(Registration, registration_id)
    if registration is None or registration.tournament_id != tournament.id:
        raise HTTPException(status_code=404, detail="registration_not_found")
    entry = next(
        (
            e
            for e in registration.entries
            if e.discipline.slug == discipline_slug and e.is_substitute
        ),
        None,
    )
    if entry is None:
        raise HTTPException(status_code=404, detail="no_substitute_entry")
    # Cancelled and expired registrations cannot hold a seat. Having been paid
    # is not such a state: a registration that settled a seated placement may
    # still hold a queued one beside it, and refusing that would leave the one
    # action that resolves it upward permanently unavailable (design D4).
    if registration.state in (RegistrationState.CANCELLED, RegistrationState.EXPIRED):
        raise HTTPException(status_code=409, detail="registration_not_active")
    # A registration waiting on its participation condition is seated as one:
    # every discipline of the condition together with the one promoted, and
    # only while each has a free place — never part of a condition (spec
    # seating-queue, A conditional registration moves as one)
    to_seat = _promotion_set(registration, entry)
    for placement_ in to_seat:
        if taken_seats(session, placement_.discipline) >= placement_.discipline.capacity:
            if len(to_seat) == 1:
                raise HTTPException(status_code=409, detail="discipline_full")
            raise HTTPException(
                status_code=409,
                detail={"condition_discipline_full": placement_.discipline.slug},
            )

    was_paid = registration.settled
    previous_total = registration.total_amount

    for placement_ in to_seat:
        placement_.is_substitute = False
    bill_promotion(session, tournament, registration, to_seat)
    if was_paid:
        session.add(
            PaymentEvent(
                tournament_id=tournament.id,
                registration_id=registration.id,
                kind="registration_promoted",
                detail=(
                    f"{registration.audit_label}: {previous_total} -> {registration.total_amount}"
                ),
            )
        )
    session.commit()
    # The news is the place, not the bill: the mail names the discipline that
    # opened and states what is due *now* rather than the registration's total.
    # With payments off it opens no window, so the same mail states the total as
    # information (seating-queue) — a promotion that opens no window cannot
    # lapse, so such a registration never returns to the queue on a clock.
    emails.send_promoted(
        mailer,
        tournament,
        registration.fencer,
        registration,
        ", ".join(placement_.discipline.name for placement_ in to_seat),
    )
    return registration_out(session, registration, tournament)


def bill_promotion(
    session,
    tournament: Tournament,
    registration: Registration,
    seated: Sequence[RegistrationDiscipline | Team],
) -> None:
    """What follows a promotion once its placements or its team are seated —
    the individual one and a team's alike, so the two cannot drift (design
    team-queue D2).

    Fees are frozen to the original registration date; the promotion bills what
    it seated and opens a fresh window. Nothing about payment is assigned: a
    registration that now owes more reads that off its credits against the new
    total, exactly as an amendment leaves it, and the window is what it has to
    pay in."""
    pricing.reprice(registration, tournament)
    # A dormant registration's promotion bills it but opens no window: it never
    # acquires a due date, whatever happens to it later. Asked of the one
    # predicate the lifecycle passes ask, so the promotion path cannot come to
    # disagree with them about what a dormant registration is (design
    # unify-lifecycle-dormancy D1)
    if setup.clocks_run(tournament, registration):
        registration.expires_at = _promotion_expires_at(tournament)
    # Money the fencer sent while sitting entirely in the queue was held rather
    # than credited; it is credited now, against the place it pays for, so the
    # letter states what is still due after it (spec seating-queue).
    session.flush()
    matching.credit_held_for(session, tournament, registration)
    # A promotion not yet paid for is marked, so a lapse of the window it opens
    # takes back what it seated alone and never a seat already paid for. A
    # promotion that opens no window cannot lapse and is not marked.
    if registration.expires_at is not None and not registration.settled:
        for item in seated:
            item.promoted_unpaid = True
    elif registration.settled:
        registration.expires_at = None


def _promotion_set(
    registration: Registration, entry: RegistrationDiscipline
) -> list[RegistrationDiscipline]:
    """What promoting `entry` seats: the entry alone, or — where the
    registration's condition is not met — every discipline of the condition
    with it (design participation-condition D3)."""
    condition = [e for e in registration.entries if e.conditional]
    if condition and all(e.is_substitute for e in condition):
        return [entry, *(e for e in condition if e is not entry)]
    return [entry]


@router.post(
    "/registrations/{registration_id}/return-to-queue/{discipline_slug}",
    response_model=RegistrationOut,
)
def return_to_queue(
    registration_id: RowId,
    discipline_slug: str,
    tournament: TournamentDep,
    session: SessionDep,
    fencer: FencerDep,
):
    """The inverse of `admit_substitute`: put a seated placement back below the
    line, freeing its seat and closing any payment window the registration was
    under.

    The placement's queue moment is left as it stands. Promotion never moves
    it, so the fencer returns to the place they held before — their
    registration time if they were never queued, the moment of their demotion
    if they were demoted and promoted since — rather than the back of the
    queue. This is a correction, not a demotion for non-payment: it neither
    moves the moment nor sends the demotion notice (spec seating-queue,
    Organizer return to the queue).

    Refused on a paid registration: demoting one would leave money in the
    queue, which the queue deliberately never holds (design D5). The
    organizer's route for a paid registration is cancellation, which carries
    the refund path."""
    require_console_access(session, tournament, fencer)
    require_published(tournament)
    registration = session.get(Registration, registration_id)
    if registration is None or registration.tournament_id != tournament.id:
        raise HTTPException(status_code=404, detail="registration_not_found")
    entry = next(
        (
            e
            for e in registration.entries
            if e.discipline.slug == discipline_slug and not e.is_substitute
        ),
        None,
    )
    if entry is None:
        raise HTTPException(status_code=404, detail="no_seated_entry")
    if registration.state is not RegistrationState.RESERVED:
        raise HTTPException(status_code=409, detail="registration_not_active")
    if registration.settled:
        raise HTTPException(status_code=409, detail="registration_paid_cancel_instead")

    # a placement of a met condition returns the whole registration, since the
    # fencer does not come without the condition; one outside it moves alone
    # (spec seating-queue, A conditional registration moves as one)
    returned = (
        [e for e in registration.entries if not e.is_substitute] if entry.conditional else [entry]
    )
    for placement_ in returned:
        placement_.is_substitute = True
        # the promotion that seated it, if one did, is withdrawn with it
        placement_.promoted_unpaid = False
    pricing.reprice(registration, tournament)
    # nothing is owed from the queue, so no window may keep running against it
    registration.expires_at = None
    session.add(
        PaymentEvent(
            tournament_id=tournament.id,
            registration_id=registration.id,
            kind="returned_to_queue",
            detail=f"{registration.audit_label}: "
            + ", ".join(placement_.discipline.slug for placement_ in returned),
        )
    )
    session.commit()
    return registration_out(session, registration, tournament)


def _organizer_team(session, tournament: Tournament, registration_id: int, team_id: int) -> Team:
    registration = session.get(Registration, registration_id)
    if registration is None or registration.tournament_id != tournament.id:
        raise HTTPException(status_code=404, detail="registration_not_found")
    team = next((t for t in registration.teams if t.id == team_id), None)
    if team is None:
        raise HTTPException(status_code=404, detail="team_not_found")
    return team


@router.post(
    "/registrations/{registration_id}/teams/{team_id}/admit", response_model=RegistrationOut
)
def admit_team(
    registration_id: RowId,
    team_id: RowId,
    tournament: TournamentDep,
    session: SessionDep,
    fencer: FencerDep,
    mailer: MailerDep,
):
    """Admit a waitlisted team into a free slot: the individual promotion,
    applied to a team. Its fee is billed to the entering fencer's registration
    as the difference it adds, a window opens where the registration's clocks
    run, and the entering fencer is told the team has a place and what is due.
    An admission not paid for is taken back alone when its window lapses
    (spec seating-queue, The team waitlist in the Queue phase)."""
    require_console_access(session, tournament, fencer)
    require_published(tournament)
    _lock_places(session, tournament)
    team = _organizer_team(session, tournament, registration_id, team_id)
    registration = team.registration
    if not team.waitlisted:
        raise HTTPException(status_code=404, detail="no_waitlisted_team")
    if registration.state in (RegistrationState.CANCELLED, RegistrationState.EXPIRED):
        raise HTTPException(status_code=409, detail="registration_not_active")
    if taken_team_slots(session, team.discipline) >= team.discipline.capacity:
        raise HTTPException(status_code=409, detail="team_discipline_full")

    previous_total = registration.total_amount
    team.waitlisted = False
    bill_promotion(session, tournament, registration, [team])
    session.add(
        PaymentEvent(
            tournament_id=tournament.id,
            registration_id=registration.id,
            kind="team_promoted",
            detail=(
                f"{registration.audit_label}: {team.name} ({team.discipline.slug}), "
                f"{previous_total} -> {registration.total_amount}"
            ),
        )
    )
    session.commit()
    emails.send_team_promoted(mailer, tournament, registration.fencer, registration, team)
    return registration_out(session, registration, tournament)


@router.post(
    "/registrations/{registration_id}/teams/{team_id}/return-to-waitlist",
    response_model=RegistrationOut,
)
def return_team_to_waitlist(
    registration_id: RowId,
    team_id: RowId,
    tournament: TournamentDep,
    session: SessionDep,
    fencer: FencerDep,
):
    """The inverse of `admit_team`: a seated team back on the waitlist, at the
    place its moment gives it, its slot freed and its fee off the bill. Refused
    on a paid registration, whose route is cancellation, as for a fencer's
    return to the queue."""
    require_console_access(session, tournament, fencer)
    require_published(tournament)
    team = _organizer_team(session, tournament, registration_id, team_id)
    registration = team.registration
    if team.waitlisted:
        raise HTTPException(status_code=404, detail="no_seated_team")
    if registration.state is not RegistrationState.RESERVED:
        raise HTTPException(status_code=409, detail="registration_not_active")
    if registration.settled:
        raise HTTPException(status_code=409, detail="registration_paid_cancel_instead")

    team.waitlisted = True
    team.promoted_unpaid = False
    pricing.reprice(registration, tournament)
    # no window keeps running where nothing seated is left owed under it
    if registration.fully_queued or registration.outstanding_cents <= 0:
        registration.expires_at = None
    session.add(
        PaymentEvent(
            tournament_id=tournament.id,
            registration_id=registration.id,
            kind="team_returned",
            detail=f"{registration.audit_label}: {team.name} ({team.discipline.slug})",
        )
    )
    session.commit()
    return registration_out(session, registration, tournament)


def roster_editor(
    tournament: TournamentDep,
    session: SessionDep,
    fencer: OptionalFencerDep,
    manage_key: ManageKeyHeader = None,
) -> Registration | Fencer:
    """Who is editing a roster: the registration a manage key opens, or the
    signed-in account. Not `ManagedRegistration`, which refuses a cancelled
    registration before the roster can say why it is not editable: a roster is
    refused on a cancelled registration as not active, whoever asks."""
    if manage_key is not None:
        return _managed(tournament, session, None, manage_key, cancelled_too=True)
    if fencer is None:
        raise HTTPException(status_code=401, detail="not_authenticated")
    return fencer


def _team_for_roster_edit(
    session, tournament: Tournament, editor: Registration | Fencer, team_id: int
) -> Team:
    """The entering fencer's own team, on a registration that may still be
    edited — never gated by amendment_availability (design team-disciplines
    D6): refused only on a cancelled or expired registration."""
    team = session.get(Team, team_id)
    if team is None or team.tournament_id != tournament.id:
        raise HTTPException(status_code=404, detail="team_not_found")
    registration = team.registration
    owns = (
        registration.id == editor.id
        if isinstance(editor, Registration)
        else registration.fencer_id == editor.id
    )
    if not owns:
        raise HTTPException(status_code=404, detail="team_not_found")
    if registration.state in (RegistrationState.CANCELLED, RegistrationState.EXPIRED):
        raise HTTPException(status_code=409, detail="registration_not_active")
    return team


@router.put("/my-registration/teams/{team_id}/roster", response_model=TeamEntryOut)
def update_roster(
    team_id: RowId,
    data: RosterUpdateIn,
    tournament: TournamentDep,
    session: SessionDep,
    editor: Annotated[Registration | Fencer, Depends(roster_editor)],
):
    """The whole roster, stated and applied as a difference against the roster
    stored: a member sent with its id is updated, one sent without is added,
    one the request omits is removed, and ordinals are rewritten from the order
    sent (`app.roster`, design roster-identity-and-history D1). A member
    therefore keeps its identity across every save, and every change is logged
    with the entering fencer as its actor.

    Deliberately untouched here: price, VS, email, refund state, and capacity
    (design D6) — this endpoint does not import pricing, emails, or
    availability, and does not consult `setup.amendment_availability`, so a
    roster save succeeds even after the amendment window has closed (design
    team-disciplines 4.4/4.5), and after the composition deadline."""
    team = _team_for_roster_edit(session, tournament, editor, team_id)
    roster.apply_roster_save(
        session,
        tournament,
        team,
        data.members,
        actor_fencer_id=team.registration.fencer_id,
        by_organizer=False,
    )
    session.commit()
    session.refresh(team)
    return _team_out(team, tournament, team.registration.registered_at.date())

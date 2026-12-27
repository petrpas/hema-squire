import decimal
import io
import logging
from collections.abc import Callable, Iterable
from datetime import UTC, datetime
from decimal import ROUND_HALF_UP, Decimal
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, UploadFile
from PIL import Image, ImageOps, UnidentifiedImageError
from sqlalchemy import false, func, or_, select
from sqlalchemy.orm import Session, selectinload
from sqlalchemy.sql.elements import ColumnElement

from app import (
    amendment,
    bank,
    contact_email,
    discount_codes,
    emails,
    entrants,
    exclusivity,
    hr_sync,
    list_counts,
    money_bounds,
    qualification,
    roster,
    scheduler,
    secretbox,
    setup,
    taxonomy,
    tournament_delete,
)
from app import familiar as familiar_mod
from app.auth import (
    current_fencer,
    has_console_access,
    optional_fencer,
    require_console_access,
    require_published,
    require_role,
    require_tournament_owner,
)
from app.availability import (
    LapsedTeam,
    lapsed_teams,
    live_teams,
    queue_length,
    taken_seats,
    taken_team_slots,
    team_queue_length,
)
from app.board import store as board_store
from app.db import get_session
from app.errors import FieldValidationError
from app.fieldtypes import RowId
from app.logo_tint import logo_hue_band
from app.models import (
    ACTION_CATEGORIES,
    BoardSource,
    Currency,
    Discipline,
    DisciplineKind,
    ExtraItem,
    Fencer,
    PaymentCredit,
    PaymentMode,
    Registration,
    RegistrationDiscipline,
    RegistrationExtra,
    RegistrationState,
    Role,
    Team,
    Tournament,
    TournamentOrganizer,
)
from app.outgoing import QueuedMailerDep
from app.schemas import (
    AdminOwnerAssignIn,
    ConsoleTeamDisciplineOut,
    ConsoleTeamOut,
    CriterionOut,
    DisciplineExclusionsIn,
    DisciplineIn,
    DisciplineOut,
    ExtraItemIn,
    ExtraItemOut,
    FamiliarOut,
    FamiliarPersonOut,
    FencerTournamentOut,
    FioTokenIn,
    FioTokenOut,
    LapsedTeamOut,
    MyRegistrationState,
    OpenDisciplineOut,
    OpenTournamentOut,
    OrganizerOut,
    OwnerTransferIn,
    PairHeldOut,
    ProgramMeterOut,
    QueueDisciplineOut,
    QueueOut,
    QueueTeamOut,
    RegistrationsKeptByIn,
    RemovedRosterMemberOut,
    RosterChangeOut,
    RosterMemberOut,
    RosterUpdateIn,
    SettleSeatingOut,
    SetupSuggestionsOut,
    TeamAdd,
    TeamCancelledOut,
    TeamEntryIn,
    TeamMemberOut,
    TournamentCreate,
    TournamentFeaturesIn,
    TournamentFeaturesOut,
    TournamentOut,
    TournamentUpdate,
    tolerant_organizers,
)

router = APIRouter(prefix="/api/tournaments", tags=["tournaments"])

SessionDep = Annotated[Session, Depends(get_session)]
FencerDep = Annotated[Fencer, Depends(current_fencer)]
# the public endpoints' dependency: `None` only where no credential was
# presented, refusing a rejected one exactly as FencerDep does
OptionalFencerDep = Annotated[Fencer | None, Depends(optional_fencer)]


def get_tournament(session: SessionDep, slug: str) -> Tournament:
    tournament = session.scalar(
        select(Tournament)
        .where(Tournament.slug == slug)
        .options(selectinload(Tournament.disciplines), selectinload(Tournament.extra_items))
    )
    if tournament is None:
        raise HTTPException(status_code=404, detail="tournament_not_found")
    return tournament


TournamentDep = Annotated[Tournament, Depends(get_tournament)]


def require_public(tournament: Tournament) -> None:
    """Publication is the line for every public read (spec public-browsing).
    A draft or a cancelled tournament answers exactly as an unknown slug does,
    so the URL discloses nothing about which tournaments exist."""
    if tournament.published_at is None or tournament.cancelled_at is not None:
        raise HTTPException(status_code=404, detail="tournament_not_found")


def require_public_or_console(
    session: Session, tournament: Tournament, fencer: Fencer | None
) -> None:
    """A public read the Setup preview also makes before publication: the
    tournament's own organizers read their draft through it, and everyone else
    is answered exactly as `require_public` answers (spec public-browsing)."""
    if tournament.published_at is not None and tournament.cancelled_at is None:
        return
    if fencer is not None and has_console_access(session, tournament, fencer):
        return
    raise HTTPException(status_code=404, detail="tournament_not_found")


FioClientDep = Annotated[bank.FioClient, Depends(bank.get_fio_client)]


def _lowest_free_series(session: Session, year: int) -> int:
    """The lowest 1..99 not already taken by another tournament in `year`
    (design Decision 2); a year needing a hundredth is refused outright."""
    taken = set(
        session.scalars(select(Tournament.vs_series).where(Tournament.vs_year == year)).all()
    )
    for series in range(1, 100):
        if series not in taken:
            return series
    raise HTTPException(status_code=422, detail=f"vs_series_exhausted_for_year_{year}")


def _in_app_registrations(session: Session, tournament: Tournament) -> int:
    """How many live registrations fencers made in the application themselves.

    Registrations issued from an imported row are excluded — they carry a
    `source_row_id` and stand in for a row the organizer already keeps, so they
    are not what Squire would stop managing. This is the number the console
    states when the organizer moves the tournament out of Squire's keeping: the
    people whose registration Squire is handling today."""
    return (
        session.scalar(
            select(func.count(Registration.id)).where(
                Registration.tournament_id == tournament.id,
                Registration.source_row_id.is_(None),
                Registration.state != RegistrationState.CANCELLED,
            )
        )
        or 0
    )


def _has_registrations(session: Session, tournament: Tournament) -> bool:
    return (
        session.scalar(
            select(Registration.id).where(Registration.tournament_id == tournament.id).limit(1)
        )
        is not None
    )


@router.post("", response_model=TournamentOut, status_code=201)
def create_tournament(data: TournamentCreate, session: SessionDep, fencer: FencerDep):
    require_role(fencer, Role.ORGANIZER)
    if session.scalar(select(Tournament.id).where(Tournament.slug == data.slug)):
        raise HTTPException(status_code=409, detail="slug_taken")
    # the VS year comes from the tournament date, not today (design Decision 1)
    vs_year = data.date.year
    # the creator becomes the Tournament Owner; ownership implies console
    # access, so no team row is added
    tournament = Tournament(
        **data.model_dump(),
        # mail falls back to the creator's language until the owner changes it
        # on Setup's OTHER tab (spec `localization`)
        language=fencer.language,
        owner=fencer,
        vs_year=vs_year,
        vs_series=_lowest_free_series(session, vs_year),
    )
    session.add(tournament)
    session.commit()
    session.refresh(tournament)
    return tournament


def _open_discipline_out(
    session: Session, discipline: Discipline, removed: set[int]
) -> OpenDisciplineOut:
    """Fencer-facing counts for one discipline. A team discipline counts teams,
    an individual one counts fencers (team-disciplines D1/2.6) — the counting
    pairs are mutually exclusive by kind and assert on the wrong kind, so the
    dispatch cannot be skipped."""
    if discipline.kind == DisciplineKind.TEAM:
        taken = taken_team_slots(session, discipline)
        queued = team_queue_length(session, discipline)
    else:
        taken = taken_seats(session, discipline)
        queued = queue_length(session, discipline)
    return OpenDisciplineOut(
        slug=discipline.slug,
        name=discipline.name,
        fee=discipline.fee,
        fee_eur=discipline.fee_eur,
        taken=taken,
        entered=entrants.entered(session, discipline, removed),
        capacity=discipline.capacity,
        queue_length=queued,
    )


@router.get("", response_model=list[TournamentOut])
def list_tournaments(session: SessionDep, fencer: FencerDep):
    """The tournament picker's listing: the caller's own tournaments, drafts
    included, in the console's full shape.

    Behind a credential, and narrowed to what the caller may actually open:
    the console refuses every other one at the door (`require_console_access`,
    which no global role bypasses), so a wider listing was rows that answer
    403 when followed. The fencer-facing lists are the public ones (`/open`,
    `/held`); this is the organizer's own index and is not (spec
    `public-browsing`).

    Cancelled tournaments are retired: hidden from listings, but their
    detail/console stay reachable by slug (design D5)."""
    organized = _organized_tournament_ids(session, fencer)
    tournaments = session.scalars(
        select(Tournament)
        .where(
            Tournament.cancelled_at.is_(None),
            or_(Tournament.owner_id == fencer.id, Tournament.id.in_(organized)),
        )
        .options(
            selectinload(Tournament.disciplines).selectinload(Discipline.criteria),
            selectinload(Tournament.extra_items),
        )
        .order_by(Tournament.date)
    ).all()
    outs = [TournamentOut.model_validate(tournament) for tournament in tournaments]
    for tournament, out in zip(tournaments, outs, strict=True):
        _complete_console_disciplines(session, tournament, out)
    return outs


def _my_registration_state(
    session: Session, tournament: Tournament, fencer: Fencer
) -> MyRegistrationState:
    """The caller's own standing on one tournament, as the fencer-facing lists
    report it. A reservation waiting entirely in the queue — every entry a
    substitute and every team waitlisted — reads as `substitute`; a cancelled
    or scheduler-expired one reads as `cancelled`."""
    registration = session.scalar(
        select(Registration).where(
            Registration.tournament_id == tournament.id,
            Registration.fencer_id == fencer.id,
        )
    )
    if registration is None:
        return "none"
    if registration.state is RegistrationState.RESERVED:
        if registration.settled:
            return "paid"
        return "substitute" if registration.waiting_in_queue else "reserved"
    return "cancelled"


def _fencer_tournament_out(
    session: Session,
    tournament: Tournament,
    fencer: Fencer | None,
    *,
    organized: bool | None,
    removed: set[int],
    counts: tuple[int, int],
    meters: list[list_counts.ProgramMeter],
    familiar: familiar_mod.Familiar | None = None,
) -> OpenTournamentOut:
    """One entry of a fencer-facing list. The three scopes (upcoming, held,
    own) share this body so their payloads cannot drift apart — a trimmed DTO
    so drafts and organizer-only config never leak, with per-discipline counts
    and the caller's own bonds folded in to avoid N+1 calls from the
    frontend.

    `fencer` is `None` on a request that carried no credential at all (spec
    `public-browsing`). The two bond fields are then left unset and drop out of
    the answer, and the registration-state query is not issued — which makes
    the anonymous entry cheaper than the signed-in one rather than merely
    equivalent to it. `organized` is passed as `None` in that case for the same
    reason: the caller's side of it is what there is none of."""
    reason = setup.registration_availability(tournament, datetime.now(UTC))
    if reason == setup.ORGANIZER_KEPT:
        # Not `closed`: `closed` means a window has passed, and this tournament
        # never had one here. A client presenting it as closed would tell the
        # fencer they were too late for something that never existed (design
        # add-registrations-kept-by D4). Where its registration *is* held is
        # attached to this status by add-external-registration
        status_, opens_on, opens_at = "elsewhere", None, None
    elif reason == setup.NOT_YET_OPEN:
        # the day and the moment: the first for a client written before the
        # opening hour existed, the second so no client has to resolve this
        # tournament's zone itself (design add-registration-open-time D6)
        status_ = "opens_on"
        opens_on = tournament.registration_opens
        opens_at = setup.registration_opens_at(tournament)
    elif reason == setup.CLOSED:
        status_, opens_on, opens_at = "closed", None, None
    else:
        status_, opens_on, opens_at = "open", None, None

    return OpenTournamentOut(
        slug=tournament.slug,
        display_name=tournament.display_name,
        external_registration_url=(
            tournament.external_registration_url if status_ == "elsewhere" else None
        ),
        subtitle=tournament.subtitle,
        has_logo=tournament.has_logo,
        logo_tint=tournament.logo_tint if tournament.has_logo else None,
        cover_tint=tournament.cover_tint,
        has_cover_photo=tournament.has_cover_photo,
        short_code=tournament.short_code,
        date=tournament.date,
        is_event=tournament.is_event,
        city=tournament.city,
        description=tournament.description,
        qualification_open=tournament.qualification_open,
        qualification_criteria=tournament.qualification_criteria,
        local_currency=tournament.local_currency,
        organizers=tournament.organizers,
        registration_status=status_,
        registration_opens_on=opens_on,
        registration_opens_at=opens_at,
        timezone=tournament.timezone,
        registration_closes_on=(
            setup.registration_closes_on(tournament) if status_ != "elsewhere" else None
        ),
        entrant_count=counts[0],
        club_count=counts[1],
        program_meters=[
            ProgramMeterOut(
                id=meter.item_id, name=meter.name, entered=meter.entered, capacity=meter.capacity
            )
            for meter in meters
        ],
        disciplines=[_open_discipline_out(session, d, removed) for d in tournament.disciplines],
        my_registration_state=(
            _my_registration_state(session, tournament, fencer) if fencer is not None else None
        ),
        organized=organized,
        familiar=(
            FamiliarOut(
                basis=familiar.basis,
                country=familiar.country,
                total=familiar.total,
                ranked=familiar.ranked,
                people=[
                    FamiliarPersonOut(initials=p.initials, label=p.label) for p in familiar.people
                ],
            )
            if familiar is not None
            else None
        ),
    )


def _fencer_list(
    session: Session,
    tournaments: list[Tournament],
    fencer: Fencer | None,
    organized: Callable[[Tournament], bool | None],
) -> list[OpenTournamentOut]:
    """A fencer-facing list's entries, with the aggregates every entry states
    computed for the whole list at once rather than per entry."""
    removed = {t.id: entrants.removed_registration_ids(session, t) for t in tournaments}
    seated = list_counts.seated_entrants(session, tournaments, removed)
    counts = list_counts.entrant_counts(seated)
    meters = list_counts.program_meters(session, tournaments, removed)
    familiar = (
        familiar_mod.familiar_entrants(session, tournaments, seated, fencer)
        if fencer is not None
        else {}
    )
    return [
        _fencer_tournament_out(
            session,
            tournament,
            fencer,
            organized=organized(tournament),
            removed=removed[tournament.id],
            counts=counts[tournament.id],
            meters=meters.get(tournament.id, []),
            familiar=familiar.get(tournament.id),
        )
        for tournament in tournaments
    ]


def _published_tournaments(session: Session, *, upcoming: bool | None) -> list[Tournament]:
    """Published, non-cancelled tournaments. `upcoming` True keeps those dated
    today or later (ascending), False those before today (descending), None
    every one of them (descending)."""
    today = datetime.now(UTC).date()
    conditions: list[ColumnElement[bool]] = [
        Tournament.cancelled_at.is_(None),
        Tournament.published_at.is_not(None),
    ]
    if upcoming is True:
        conditions.append(Tournament.date >= today)
    elif upcoming is False:
        conditions.append(Tournament.date < today)
    order = Tournament.date if upcoming is True else Tournament.date.desc()
    return list(
        session.scalars(
            select(Tournament)
            .where(*conditions)
            .options(selectinload(Tournament.disciplines))
            .order_by(order)
        ).all()
    )


def _organized_by(
    tournament: Tournament, fencer: Fencer | None, organizer_ids: set[int]
) -> bool | None:
    """Whether the caller may manage this tournament — as its owner or through
    its console team. `None` where there is no caller: the question has no
    subject, and the field is then absent from the answer rather than false
    (spec `public-browsing`)."""
    if fencer is None:
        return None
    return tournament.owner_id == fencer.id or tournament.id in organizer_ids


def _organized_tournament_ids(session: Session, fencer: Fencer) -> set[int]:
    """Tournaments the caller sits on the console team of. Ownership is held on
    the tournament itself and is checked alongside this set, never in it."""
    return set(
        session.scalars(
            select(TournamentOrganizer.tournament_id).where(
                TournamentOrganizer.fencer_id == fencer.id
            )
        ).all()
    )


@router.get("/open", response_model=list[OpenTournamentOut])
def open_tournaments(session: SessionDep, fencer: OptionalFencerDep):
    """Upcoming scope of the fencer-facing list: published, non-cancelled
    tournaments dated today or later, soonest first.

    Public: answered without a credential, with the same tournaments in the
    same order, minus the caller's bonds (spec `public-browsing`)."""
    organizer_ids = _organized_tournament_ids(session, fencer) if fencer is not None else set()
    return _fencer_list(
        session,
        _published_tournaments(session, upcoming=True),
        fencer,
        lambda tournament: _organized_by(tournament, fencer, organizer_ids),
    )


@router.get("/held", response_model=list[OpenTournamentOut])
def held_tournaments(session: SessionDep, fencer: OptionalFencerDep):
    """Held scope: every published, non-cancelled tournament dated before
    today, newest first, listed for every visitor whether or not they were
    involved — the Past tab is a public archive, not a personal history, and
    since `public-browsing` it is public in the literal sense too."""
    organizer_ids = _organized_tournament_ids(session, fencer) if fencer is not None else set()
    return _fencer_list(
        session,
        _published_tournaments(session, upcoming=False),
        fencer,
        lambda tournament: _organized_by(tournament, fencer, organizer_ids),
    )


@router.get("/mine", response_model=list[OpenTournamentOut])
def my_tournaments(session: SessionDep, fencer: FencerDep):
    """Own scope: tournaments in either direction of today that the caller is
    bound to — holding or having held a registration in any state, cancelled
    included, or organizing it as owner or console team member. Newest first.
    Declared ahead of `/{slug}` so "mine" is never captured as a slug."""
    organizer_ids = _organized_tournament_ids(session, fencer)
    registered_ids = set(
        session.scalars(
            select(Registration.tournament_id).where(Registration.fencer_id == fencer.id)
        ).all()
    )

    def organized(tournament: Tournament) -> bool:
        return tournament.owner_id == fencer.id or tournament.id in organizer_ids

    mine = [
        tournament
        for tournament in _published_tournaments(session, upcoming=None)
        if organized(tournament) or tournament.id in registered_ids
    ]
    return _fencer_list(session, mine, fencer, organized)


# how many values one Setup field offers at once. Bounded so an organizer with a
# long history gets a list that is read at a glance rather than scrolled.
SUGGESTION_CAP = 8


def _suggestion_scope(session: Session, fencer: Fencer) -> list[Tournament]:
    """The caller's own tournaments, most recent first. Ownership and console
    membership both count, checked as the pair the rest of this module uses
    (`_organized_tournament_ids` deliberately holds only the latter). Drafts and
    cancelled tournaments are included: they are still the organizer's own work,
    and a draft is exactly where a value about to be reused tends to sit.

    Ordered by `Tournament.date` descending — the tournament carries no creation
    stamp, so the date of the event is the available proxy for "used recently"."""
    organizer_ids = _organized_tournament_ids(session, fencer)
    return list(
        session.scalars(
            select(Tournament)
            .where(
                or_(
                    Tournament.owner_id == fencer.id,
                    Tournament.id.in_(organizer_ids) if organizer_ids else false(),
                )
            )
            .order_by(Tournament.date.desc())
        ).all()
    )


def _distinct_recent(values: Iterable[str | None], cap: int = SUGGESTION_CAP) -> list[str]:
    """Distinct non-empty values in the order given, capped. The caller supplies
    them most-recent-first, so the first occurrence is the one that survives."""
    seen: set[str] = set()
    result: list[str] = []
    for value in values:
        if value is None:
            continue
        value = value.strip()
        if not value or value in seen:
            continue
        seen.add(value)
        result.append(value)
        if len(result) == cap:
            break
    return result


def _holder_by_account(tournaments: list[Tournament]) -> dict[str, str]:
    """Each recalled account's holder, as its most recent tournament recording
    one stated it — what choosing that account fills into an empty holder
    field (design eur-payment-qr-epc D3)."""
    result: dict[str, str] = {}
    for tournament in tournaments:
        account = (tournament.bank_account or "").strip()
        holder = (tournament.bank_account_holder or "").strip()
        if account and holder and account not in result:
            result[account] = holder
    return result


def _distinct_organizers(
    tournaments: list[Tournament], cap: int = SUGGESTION_CAP
) -> list[OrganizerOut]:
    """Distinct organizer name+link pairs, most recent first. The pair is the
    identity: one club used with two links is two entries, so the organizer can
    tell them apart. An absent link and an empty one are the same thing, so a
    club never appears twice over that difference alone.

    Entries pass through `tolerant_organizers` because `Tournament.organizers`
    may still hold bare strings on a restored-from-old-export deployment
    (models.py:210); a bare string yields the name with no link."""
    seen: set[tuple[str, str | None]] = set()
    result: list[OrganizerOut] = []
    for tournament in tournaments:
        for entry in tolerant_organizers(tournament.organizers or []):
            if not isinstance(entry, dict):
                continue
            name = (entry.get("name") or "").strip()
            if not name:
                continue
            link = (entry.get("link") or "").strip() or None
            key = (name, link)
            if key in seen:
                continue
            seen.add(key)
            result.append(OrganizerOut(name=name, link=link))
            if len(result) == cap:
                return result
    return result


@router.get("/suggestions", response_model=SetupSuggestionsOut)
def setup_suggestions(session: SessionDep, fencer: FencerDep):
    """The values this account has used on its own earlier tournaments, offered
    back on the Setup fields that recall them. Read-only and derived per
    request — nothing is stored, so correcting a value at its source is all it
    takes to stop it being suggested.

    Scoped to the caller's tournaments, which is what keeps one organizer's
    venues and account numbers away from another's. Carries no slug: these
    belong to the account, not to the tournament being edited. Declared ahead of
    `/{slug}` so "suggestions" is never captured as a slug."""
    tournaments = _suggestion_scope(session, fencer)
    return SetupSuggestionsOut(
        cities=_distinct_recent(t.city for t in tournaments),
        addresses=_distinct_recent(t.address for t in tournaments),
        bank_accounts=_distinct_recent(t.bank_account for t in tournaments),
        bank_account_holders=_distinct_recent(t.bank_account_holder for t in tournaments),
        holder_by_account=_holder_by_account(tournaments),
        organizers=_distinct_organizers(tournaments),
    )


@router.get("/{slug}", response_model=TournamentOut)
def tournament_detail(tournament: TournamentDep, session: SessionDep, fencer: FencerDep):
    """The console's view of a tournament: every field, drafts included.

    Behind console access. It used to be open to anyone who asked — which was
    survivable only while nothing pointed a logged-out visitor at it, and it
    stopped being survivable the moment the fencer-facing pages became public.
    The fencer's own view is `/{slug}/public` below (spec `public-browsing`)."""
    require_console_access(session, tournament, fencer)
    out = TournamentOut.model_validate(tournament)
    out.setup_missing = setup.setup_missing(tournament)
    out.in_app_registrations = _in_app_registrations(session, tournament)
    out.vs_series_editable = not _has_registrations(session, tournament)
    out.accepts_discount_codes = discount_codes.accepts_codes(session, tournament)
    _complete_console_disciplines(session, tournament, out)
    return out


@router.get("/{slug}/public", response_model=FencerTournamentOut)
def fencer_tournament_detail(
    tournament: TournamentDep, session: SessionDep, fencer: OptionalFencerDep
):
    """A tournament as a fencer reads it — no credential required, and no
    organizer configuration in the answer (spec `public-browsing`).

    A draft or a cancelled tournament answers not-found, worded exactly as an
    unknown slug does: the URL discloses nothing about which tournaments exist
    (spec `routing`, Unknown URLs end at a not-found screen). Not the 409 that
    `require_published` raises — that answer is for a console write, whose
    caller is entitled to know why."""
    require_public(tournament)
    out = FencerTournamentOut.model_validate(tournament)
    out.accepts_discount_codes = discount_codes.accepts_codes(session, tournament)
    out.has_results = bool(board_store.published_ids(session, tournament))
    # only the conditions in force: with the feature off a fencer's client
    # receives none at all (spec qualification-criteria)
    for discipline, discipline_out in zip(tournament.disciplines, out.disciplines, strict=True):
        discipline_out.qualification = _criteria_in_force(tournament, discipline)
    # what the form greys rows by; the detail states nothing from it (spec
    # discipline-exclusivity)
    out.exclusive_pairs = exclusivity.pairs(session, tournament.disciplines)
    # the one bond the detail states, for its Spravovat control; absent with
    # no caller (spec public-browsing)
    if fencer is not None:
        out.organized = _organized_by(
            tournament, fencer, _organized_tournament_ids(session, fencer)
        )
    return out


def _apply_currency_invariants(tournament: Tournament) -> None:
    """Reconcile the currency fields after a patch has been merged, so the
    stored combination is always one of the three meaningful modes (design
    Decision 2). Runs on the merged state rather than the payload because
    enabling EUR payments in one request and switching local_currency in
    another must still be caught.

    eur_rate is a Setup convenience only and is never required to enable EUR
    (design Decision 3) — pydantic already rejects a non-positive one.
    A tournament still pricing through the legacy fixed weapon-rental/
    afterparty parameters cannot enable EUR, because those parameters carry
    no EUR column (design Decision 9)."""
    if tournament.local_currency == Currency.EUR:
        # an EUR-priced tournament's local figure already is the EUR one
        if setup.uses_legacy_fixed_fees(tournament):
            raise HTTPException(status_code=422, detail="legacy_fixed_fees_block_eur")
        tournament.eur_payments_enabled = True
        tournament.eur_rate = None
        return
    if not tournament.eur_payments_enabled:
        tournament.eur_rate = None
        return
    if setup.uses_legacy_fixed_fees(tournament):
        raise HTTPException(status_code=422, detail="legacy_fixed_fees_block_eur")


def _apply_opening_moment_rules(tournament: Tournament, updates: dict) -> None:
    """The three rules the opening moment is written under (design
    add-registration-open-time D4, D9), run on the merged state so that a date
    and a time arriving in separate requests are still judged together.

    The opening time is a child of its date: clearing the date clears the time
    in the same save, and a time left standing with no date is refused rather
    than stored where the organizer can neither see nor correct it.
    """
    if not setup.is_known_timezone(tournament.timezone):
        raise HTTPException(status_code=422, detail="unknown_timezone")

    if tournament.registration_opens is None:
        if "registration_opens" in updates:
            # the date was explicitly cleared: the time goes with it, even if
            # this same request also sent one
            tournament.registration_opens_time = None
        elif tournament.registration_opens_time is not None:
            raise HTTPException(status_code=422, detail="opening_time_without_date")
        return

    if tournament.registration_opens_time is not None and not setup.local_time_exists(
        tournament.timezone, tournament.registration_opens, tournament.registration_opens_time
    ):
        # the hour the zone skips on a spring-forward morning. Resolving it
        # forward would announce an hour the organizer did not choose, on the
        # one day they are least likely to expect it
        raise HTTPException(status_code=422, detail="opening_time_does_not_exist")


# the settings a registration's paid reading is derived from: the tolerance it
# is judged within, and which currencies have a lane for its credit to count in
_SETTLEMENT_FIELDS = frozenset(
    {"amount_tolerance_percent", "eur_payments_enabled", "local_currency", "feature_payments"}
)


def _settled_registrations(session: Session, tournament: Tournament) -> list[Registration]:
    return list(
        session.scalars(
            select(Registration).where(
                Registration.tournament_id == tournament.id,
                Registration.state == RegistrationState.RESERVED,
                Registration.settled,
            )
        )
    )


def _refuse_orphaning_eur_credit(session: Session, tournament: Tournament) -> None:
    """Refuse a change that leaves live EUR credit with no lane to count in
    (spec payments, EUR payments cannot be withdrawn from under EUR money).

    Every fencer who paid in euros would read as owing in full, with nothing
    left to settle against the money they sent. Raised before the commit, so
    nothing in the update is saved."""
    holders = session.scalar(
        select(func.count(func.distinct(PaymentCredit.registration_id))).where(
            PaymentCredit.tournament_id == tournament.id,
            PaymentCredit.currency == Currency.EUR,
            PaymentCredit.reversed_at.is_(None),
        )
    )
    if holders:
        raise HTTPException(status_code=409, detail=f"eur_credits_present: {holders}")


@router.patch("/{slug}", response_model=TournamentOut)
def update_tournament(
    data: TournamentUpdate, tournament: TournamentDep, session: SessionDep, fencer: FencerDep
):
    require_console_access(session, tournament, fencer)
    updates = data.model_dump(exclude_unset=True)
    if updates.get("language", tournament.language) != tournament.language:
        # offered only on OTHER, which only the owner is shown (design
        # mail-language-follows-recipient D5)
        require_tournament_owner(tournament, fencer)
    requested_series = updates.pop("vs_series", None)
    has_registrations = _has_registrations(session, tournament)
    # the series is frozen from the first registration on: no explicit change,
    # and a date change never renumbers it (design Decision 2)
    if requested_series is not None:
        if has_registrations:
            raise HTTPException(status_code=409, detail="vs_series_frozen")
        if requested_series != tournament.vs_series:
            collision = session.scalar(
                select(Tournament.id).where(
                    Tournament.vs_year == tournament.vs_year,
                    Tournament.vs_series == requested_series,
                    Tournament.id != tournament.id,
                )
            )
            if collision is not None:
                raise HTTPException(
                    status_code=409,
                    detail=f"vs_series_taken: year {tournament.vs_year} series {requested_series}",
                )
            tournament.vs_series = requested_series
    elif not has_registrations and "date" in updates:
        new_year = updates["date"].year
        if new_year != tournament.vs_year:
            tournament.vs_year = new_year
            tournament.vs_series = _lowest_free_series(session, new_year)

    # the cover may wear a photo only while one is stored (spec
    # tournament-admin, The organizer chooses the cover ground)
    if updates.get("cover_tint") == "photo" and not tournament.has_cover_photo:
        raise HTTPException(status_code=422, detail="cover_photo_missing")
    took_eur = tournament.takes_eur
    # what was paid before the settings moved, so that whoever they unsettle
    # is put under a fresh window rather than the long-passed one (spec
    # payments, Losing the paid reading opens a fresh payment window). Read
    # only where a field that weighs in the derivation is touched
    paid_before = (
        _settled_registrations(session, tournament)
        if _SETTLEMENT_FIELDS.intersection(updates)
        else []
    )
    for field, value in updates.items():
        setattr(tournament, field, value)
    # reopening clears any previously recorded criteria (design D7)
    if updates.get("qualification_open") is True:
        tournament.qualification_criteria = None
    if not tournament.qualification_open and not (tournament.qualification_criteria or "").strip():
        raise HTTPException(status_code=422, detail="qualification_criteria_required")
    _apply_opening_moment_rules(tournament, updates)
    if (
        tournament.amendments_close is not None
        and tournament.registration_closes is not None
        and tournament.amendments_close > tournament.registration_closes
    ):
        # a later value would never be reached (registration itself closes first)
        raise HTTPException(status_code=422, detail="amendments_close_after_registration_closes")
    if (
        tournament.team_composition_deadline is not None
        and tournament.team_composition_deadline > tournament.date
    ):
        # deliberately no ordering constraint against registration_closes or
        # amendments_close in either direction (design team-disciplines D7) —
        # only the tournament date bounds it, since a deadline after the event
        # could never be meaningfully checked
        raise HTTPException(status_code=422, detail="composition_deadline_after_tournament_date")
    if tournament.seating_deadline is not None:
        # the seating deadline is a soft boundary *inside* the hard close: one
        # set later than registration_closes could never be reached, and the
        # two are easy to conflate (design Risks), so the message names both
        closes = setup.registration_closes_on(tournament)
        if tournament.seating_deadline > closes:
            raise HTTPException(
                status_code=422,
                detail=(
                    f"seating_deadline_after_registration_closes: "
                    f"seating_deadline={tournament.seating_deadline} "
                    f"registration_closes={closes}"
                ),
            )
    if tournament.payment_mode == PaymentMode.DEPOSIT and not tournament.is_event:
        # a deposit mode with no deposit holds seats with nothing while
        # claiming to hold them with money. The EUR figure is required
        # alongside it on the same terms as every other price — independent,
        # never derived (design D4)
        if not tournament.deposit_amount:
            raise HTTPException(status_code=422, detail="deposit_amount_required")
        if tournament.shows_eur and not tournament.deposit_amount_eur:
            raise HTTPException(status_code=422, detail="deposit_amount_eur_required")
    if tournament.reminder_day >= tournament.reservation_validity_days:
        # expiry runs before reminders (scheduler.run_tournament_tick): a
        # reservation would always be expired before its reminder was due,
        # and no reminder would ever be sent (design harden-payment-matching
        # Decision 8) — checked on every edit, whichever field changed
        raise HTTPException(
            status_code=422,
            detail=(
                f"reminder_day_not_before_validity: reminder_day={tournament.reminder_day} "
                f"reservation_validity_days={tournament.reservation_validity_days}"
            ),
        )
    _apply_currency_invariants(tournament)
    if took_eur and not tournament.takes_eur:
        _refuse_orphaning_eur_credit(session, tournament)
    for registration in paid_before:
        setup.reopen_window(tournament, registration, was_settled=True)
    # local-currency money: ceiling resolved from the currency now in effect
    # (design 2.4a); checked only for fields this request actually touches —
    # an untouched stored value is never re-validated (design Risks)
    money_fields = {
        field: updates[field]
        for field in (
            "weapon_rental_fee",
            "weapon_rental_fee_early",
            "afterparty_fee",
            "afterparty_fee_early",
            "deposit_amount",
        )
        if field in updates
    }
    money_errors = money_bounds.collect_local_money_errors(tournament, money_fields)
    if "discounts" in updates:
        for index, discount in enumerate(updates["discounts"] or []):
            effect = discount.get("effect") or {}
            if effect.get("kind") == "fixed":
                error = money_bounds.local_money_error(
                    tournament, f"discounts.{index}.effect.value", effect.get("value")
                )
                if error:
                    money_errors.append(error)
    if money_errors:
        raise FieldValidationError(money_errors)
    setup.guard_published_completeness(tournament)
    session.commit()
    session.refresh(tournament)
    out = TournamentOut.model_validate(tournament)
    out.vs_series_editable = not _has_registrations(session, tournament)
    _complete_console_disciplines(session, tournament, out)
    return out


@router.put("/{slug}/fio-token", response_model=FioTokenOut)
def set_fio_token(
    data: FioTokenIn,
    tournament: TournamentDep,
    session: SessionDep,
    fencer: FencerDep,
    fio: FioClientDep,
):
    """Record the bank feed token, verifying it against the bank first.

    Its own endpoint rather than a field of the tournament PATCH, so that there
    is exactly one way a token reaches the database and it is the one that
    checks it (design fio-token-in-setup Decision 2). Without that, a mistyped
    token is discovered weeks later by a scheduler sweep the organizer never
    sees, on a tournament whose reservations were expiring against a feed that
    was never arriving.

    A token the bank refuses is refused here and nothing is stored. A bank that
    cannot be reached is not evidence about the token, so the token is stored
    and the answer says the check did not happen — refusing on an outage would
    make recording a correct token depend on Fio being up that minute.

    The account beside it is deliberately not consulted. The console offers this
    only on a Fio account, but it offers it against the account being *typed*,
    which may not be saved yet; checking the stored one here would refuse the
    very case the console is designed to allow.

    A deployment with no key of its own for the token cannot keep one, and is
    refused before the bank is asked: a token is stored sealed or not at all
    (spec tournament-admin, A feed token is kept encrypted)."""
    require_console_access(session, tournament, fencer)
    if not secretbox.can_seal():
        raise HTTPException(status_code=409, detail="fio_token_key_missing")
    verified = True
    try:
        fio.verify(data.token)
    except bank.FioTokenRejected as error:
        raise HTTPException(status_code=422, detail="fio_token_rejected") from error
    except bank.FioUnreachable:
        verified = False
    tournament.fio_token = secretbox.seal(data.token)
    session.commit()
    return FioTokenOut(configured=True, verified=verified)


@router.delete("/{slug}/fio-token", response_model=FioTokenOut)
def clear_fio_token(tournament: TournamentDep, session: SessionDep, fencer: FencerDep):
    """Remove the token. A tournament left without one behaves exactly as one
    that never had one: no poll action, no deposit mode (spec
    tournament-admin)."""
    require_console_access(session, tournament, fencer)
    tournament.fio_token = None
    session.commit()
    # nothing was checked, and nothing is configured to check
    return FioTokenOut(configured=False, verified=False)


@router.get("/{slug}/features", response_model=TournamentFeaturesOut)
def tournament_features(tournament: TournamentDep, session: SessionDep, fencer: FencerDep):
    require_console_access(session, tournament, fencer)
    return tournament


@router.patch("/{slug}/features", response_model=TournamentOut)
def set_tournament_features(
    data: TournamentFeaturesIn, tournament: TournamentDep, session: SessionDep, fencer: FencerDep
):
    """Write the tournament's five stored flags and nothing else: a feature
    turned off hides its settings and never clears, resets or deletes one
    (spec tournament-features), which is what makes them safe to experiment
    with. Turning qualification criteria off writes no condition either; it
    only takes them out of force, and turning it on brings them back.

    Four of the five are features in that sense. The fifth, payments,
    suspends machinery rather than hiding controls (spec payments); it shares
    this request because it shares storage, not because it is the same kind of
    setting. The tournament's mode is neither and has its own endpoint.

    Completeness is deliberately not guarded here. Turning payments on for a
    published, priced tournament with no account recorded is accepted, and the
    account is then reported as missing on PUBLISH — this endpoint is how the
    organizer reaches the field that fixes it, so refusing the change would
    leave them nowhere to go."""
    require_console_access(session, tournament, fencer)
    tournament.feature_schedule = data.feature_schedule
    tournament.feature_payments = data.feature_payments
    tournament.feature_teams = data.feature_teams
    tournament.feature_extras = data.feature_extras
    tournament.feature_qualification = data.feature_qualification
    session.commit()
    session.refresh(tournament)
    out = TournamentOut.model_validate(tournament)
    out.setup_missing = setup.setup_missing(tournament)
    out.in_app_registrations = _in_app_registrations(session, tournament)
    out.vs_series_editable = not _has_registrations(session, tournament)
    _complete_console_disciplines(session, tournament, out)
    return out


@router.put("/{slug}/discipline-exclusions", response_model=TournamentOut)
def set_discipline_exclusions(
    data: DisciplineExclusionsIn, tournament: TournamentDep, session: SessionDep, fencer: FencerDep
):
    """Replace the tournament's exclusive pairs with exactly these (design
    add-discipline-exclusivity D4). Accepted at any point in the tournament's
    life and in either mode: no registration is moved, refused, flagged or
    mailed by it (spec discipline-exclusivity), and on a manual tournament the
    pairs merely stay stored for a switch back."""
    require_console_access(session, tournament, fencer)
    exclusivity.replace(session, tournament.disciplines, data.pairs)
    session.commit()
    session.refresh(tournament)
    out = TournamentOut.model_validate(tournament)
    out.setup_missing = setup.setup_missing(tournament)
    out.in_app_registrations = _in_app_registrations(session, tournament)
    out.vs_series_editable = not _has_registrations(session, tournament)
    out.accepts_discount_codes = discount_codes.accepts_codes(session, tournament)
    _complete_console_disciplines(session, tournament, out)
    return out


@router.patch("/{slug}/registrations-kept-by", response_model=TournamentOut)
def set_registrations_kept_by(
    data: RegistrationsKeptByIn,
    tournament: TournamentDep,
    session: SessionDep,
    fencer: FencerDep,
):
    """Set the tournament's mode: automatic, in which Squire keeps the list of
    entrants, or manual, in which the organizer does.

    Its own endpoint rather than a field among the flags, because it is its own
    axis: those decide what the console shows, and this decides whether Squire
    owns the roster at all (spec tournament-mode).

    Settled by publication (spec tournament-mode). A draft switches freely in
    either direction; a published tournament is refused, because publication is
    where the promise was made — a published manual tournament has told the
    world where to register, a published automatic one has opened its own form,
    and both statements become false the moment the mode moves. The refusal
    lives here as well as in the console because this endpoint is the authority
    and the console is not its only caller (design Decision 2).

    A request naming the mode the tournament already has is accepted rather
    than refused. It asks for nothing, and refusing it would turn an idempotent
    write into an error.

    Writes the value and nothing else. No registration is deleted, expired,
    cancelled or demoted by the change — what it alters is what Squire will do
    next, never what has already happened. On a draft there is in any case
    nothing to move: the registration gate requires publication, and the
    registrations an import issues are dormant by origin and unaffected by the
    mode."""
    require_console_access(session, tournament, fencer)
    if (
        tournament.published_at is not None
        and data.registrations_kept_by is not tournament.registrations_kept_by
    ):
        raise HTTPException(status_code=409, detail="mode_frozen")
    tournament.registrations_kept_by = data.registrations_kept_by
    session.commit()
    session.refresh(tournament)
    out = TournamentOut.model_validate(tournament)
    out.setup_missing = setup.setup_missing(tournament)
    out.in_app_registrations = _in_app_registrations(session, tournament)
    out.vs_series_editable = not _has_registrations(session, tournament)
    _complete_console_disciplines(session, tournament, out)
    return out


logger = logging.getLogger(__name__)

# logo upload bounds: reject oversized inputs, then re-encode to a bounded PNG
# so the stored blob stays small (design D1). The cap only needs to bound
# decode work since every accepted image is re-encoded to LOGO_MAX_DIMENSION.
LOGO_MAX_UPLOAD_BYTES = 8 * 1024 * 1024
LOGO_MAX_DIMENSION = 512


@router.post("/{slug}/logo", response_model=TournamentOut)
async def upload_logo(
    tournament: TournamentDep, file: UploadFile, session: SessionDep, fencer: FencerDep
):
    require_console_access(session, tournament, fencer)
    raw = await file.read()
    if len(raw) > LOGO_MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="logo_too_large")
    try:
        image = Image.open(io.BytesIO(raw))
        image.load()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        logger.warning("logo upload could not be decoded as an image", exc_info=exc)
        raise HTTPException(status_code=422, detail="logo_not_an_image") from exc
    image = image.convert("RGBA")
    # downscale in place so the longest side is at most LOGO_MAX_DIMENSION
    image.thumbnail((LOGO_MAX_DIMENSION, LOGO_MAX_DIMENSION))
    buffer = io.BytesIO()
    image.save(buffer, format="PNG", optimize=True)
    tournament.logo_bytes = buffer.getvalue()
    tournament.logo_mime = "image/png"
    tournament.logo_tint = logo_hue_band(image)
    session.commit()
    session.refresh(tournament)
    out = TournamentOut.model_validate(tournament)
    out.setup_missing = setup.setup_missing(tournament)
    out.in_app_registrations = _in_app_registrations(session, tournament)
    _complete_console_disciplines(session, tournament, out)
    return out


@router.delete("/{slug}/logo", status_code=204)
def delete_logo(tournament: TournamentDep, session: SessionDep, fencer: FencerDep):
    require_console_access(session, tournament, fencer)
    tournament.logo_bytes = None
    tournament.logo_mime = None
    tournament.logo_tint = None
    session.commit()


@router.get("/{slug}/logo")
def get_logo(tournament: TournamentDep):
    # public so plain <img src> tags (which cannot send the auth header) can
    # display it; a tournament logo is public-facing information
    if tournament.logo_mime is None or tournament.logo_bytes is None:
        raise HTTPException(status_code=404, detail="no_logo")
    return Response(content=tournament.logo_bytes, media_type=tournament.logo_mime)


# cover photo bounds: the logo's cap, then a JPEG bounded on its longer side —
# a photograph at this size is several times smaller as JPEG than as PNG
# (design cover-photo-and-red-tint D2)
COVER_PHOTO_MAX_DIMENSION = 1600
COVER_PHOTO_JPEG_QUALITY = 82


@router.post("/{slug}/cover-photo", response_model=TournamentOut)
async def upload_cover_photo(
    tournament: TournamentDep, file: UploadFile, session: SessionDep, fencer: FencerDep
):
    require_console_access(session, tournament, fencer)
    raw = await file.read()
    if len(raw) > LOGO_MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="cover_photo_too_large")
    try:
        image = Image.open(io.BytesIO(raw))
        image.load()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        logger.warning("cover photo upload could not be decoded as an image", exc_info=exc)
        raise HTTPException(status_code=422, detail="cover_photo_not_an_image") from exc
    # upright as the camera meant it, then bare: a new image carries no EXIF,
    # and the JPEG is saved without any, so no location is published (spec
    # tournament-admin, The cover photo is stored bounded and bare)
    upright = ImageOps.exif_transpose(image) or image
    bare = upright.convert("RGB")
    bare.thumbnail((COVER_PHOTO_MAX_DIMENSION, COVER_PHOTO_MAX_DIMENSION))
    buffer = io.BytesIO()
    bare.save(buffer, format="JPEG", quality=COVER_PHOTO_JPEG_QUALITY, optimize=True)
    tournament.cover_photo_bytes = buffer.getvalue()
    tournament.cover_photo_mime = "image/jpeg"
    session.commit()
    session.refresh(tournament)
    out = TournamentOut.model_validate(tournament)
    out.setup_missing = setup.setup_missing(tournament)
    out.in_app_registrations = _in_app_registrations(session, tournament)
    _complete_console_disciplines(session, tournament, out)
    return out


@router.delete("/{slug}/cover-photo", status_code=204)
def delete_cover_photo(tournament: TournamentDep, session: SessionDep, fencer: FencerDep):
    require_console_access(session, tournament, fencer)
    tournament.cover_photo_bytes = None
    tournament.cover_photo_mime = None
    # the cover never points at a missing picture: it follows the logo again
    if tournament.cover_tint == "photo":
        tournament.cover_tint = None
    session.commit()


@router.get("/{slug}/cover-photo")
def get_cover_photo(tournament: TournamentDep):
    # public for the same reason the logo is: plain <img src> cannot send the
    # auth header, and the photo was uploaded to be shown
    if tournament.cover_photo_mime is None or tournament.cover_photo_bytes is None:
        raise HTTPException(status_code=404, detail="no_cover_photo")
    return Response(content=tournament.cover_photo_bytes, media_type=tournament.cover_photo_mime)


def generate_slug(
    tournament: Tournament, kind: DisciplineKind, weapon: str, gender: str, material: str
) -> str:
    """The taxonomy code, `Team-`-prefixed for a team discipline so it is
    distinguishable from its individual counterpart, normalized, and
    disambiguated against the tournament's existing slugs with a `-2`, `-3`,
    ... suffix (design discipline-identity-modal D5, discipline-identity D3)."""
    base = taxonomy.normalize_slug(taxonomy.taxonomy_code(weapon, gender, material)) or "Discipline"
    if kind == DisciplineKind.TEAM:
        base = f"Team-{base}"
    existing = {d.slug for d in tournament.disciplines}
    if base not in existing:
        return base
    counter = 2
    while f"{base}-{counter}" in existing:
        counter += 1
    return f"{base}-{counter}"


@router.post("/{slug}/disciplines", response_model=DisciplineOut, status_code=201)
def add_discipline(
    data: DisciplineIn, tournament: TournamentDep, session: SessionDep, fencer: FencerDep
):
    require_console_access(session, tournament, fencer)
    money_errors = money_bounds.collect_local_money_errors(
        tournament, {"fee": data.fee, "fee_early": data.fee_early}
    )
    if money_errors:
        raise FieldValidationError(money_errors)
    if data.gender not in ("", "W", "M") or data.material not in ("", "Plastic"):
        # already enforced by the schema's Literal types; kept as a guard
        # since the closed sets are the domain invariant, not the schema
        raise HTTPException(status_code=422, detail="invalid_classification")
    name = data.name
    is_team = data.kind == DisciplineKind.TEAM
    if not taxonomy.is_taxonomy_weapon(data.weapon):
        if not name:
            raise HTTPException(status_code=422, detail="discipline_name_required")
    else:
        name = name or taxonomy.discipline_name(data.weapon, data.gender, data.material, is_team)
    if data.slug is None:
        # the schema's own BeforeValidator already normalized an override, and
        # maps an empty result to None (design D6, task 8a.1) — this branch is
        # therefore "no override given" or "override normalized to nothing"
        discipline_slug = generate_slug(
            tournament, data.kind, data.weapon, data.gender, data.material
        )
    else:
        if any(d.slug == data.slug for d in tournament.disciplines):
            raise HTTPException(status_code=409, detail=f"discipline_slug_taken: {data.slug}")
        discipline_slug = data.slug
    conditions = qualification.conditions(data.qualification or [])
    qualification.validate(
        tournament,
        data.kind,
        taxonomy.taxonomy_code(data.weapon, data.gender, data.material),
        conditions,
    )
    discipline = Discipline(
        tournament=tournament,
        slug=discipline_slug,
        name=name,
        weapon=data.weapon,
        gender=data.gender,
        material=data.material,
        kind=data.kind,
        team_min=data.team_min,
        team_max=data.team_max,
        capacity=data.capacity,
        fee=data.fee,
        fee_early=data.fee_early,
        fee_eur=data.fee_eur,
        fee_early_eur=data.fee_early_eur,
        schedule_when=data.schedule_when,
        schedule_where=data.schedule_where,
        ruleset=data.ruleset,
        criteria=qualification.rows(conditions),
    )
    if data.ordinal is not None:
        discipline.ordinal = data.ordinal
    session.add(discipline)
    # the seed, once, at creation: every path that creates a discipline gets it
    # without knowing (design add-discipline-exclusivity D2)
    session.flush()
    exclusivity.seed(session, discipline)
    setup.guard_published_completeness(tournament)
    session.commit()
    session.refresh(discipline)
    # not frozen: nothing can reference a discipline created in this request
    return _console_discipline_out(tournament, discipline, frozen=False)


def _discipline_referenced(session: Session, discipline: Discipline) -> bool:
    """Whether any registration already references this discipline, individual
    or team — a discipline's kind is frozen once this is true (design
    team-disciplines: "A discipline's kind SHALL NOT change once any
    registration references it"). A source loaded into Board references it
    too: Board's rules name the discipline by its slug (design add-board D5)."""
    return (
        session.scalar(
            select(RegistrationDiscipline.id)
            .where(RegistrationDiscipline.discipline_id == discipline.id)
            .limit(1)
        )
        is not None
        or session.scalar(select(Team.id).where(Team.discipline_id == discipline.id).limit(1))
        is not None
        or session.scalar(
            select(BoardSource.id).where(BoardSource.discipline_id == discipline.id).limit(1)
        )
        is not None
    )


def _disciplines_frozen(session: Session, tournament: Tournament) -> dict[int, bool]:
    """`_discipline_referenced`, for every discipline of the tournament at
    once: two grouped queries rather than two per discipline, so serializing
    a tournament detail does not cost 2N queries (design
    discipline-identity-modal D6)."""
    discipline_ids = [d.id for d in tournament.disciplines]
    if not discipline_ids:
        return {}
    referenced = (
        set(
            session.scalars(
                select(RegistrationDiscipline.discipline_id).where(
                    RegistrationDiscipline.discipline_id.in_(discipline_ids)
                )
            )
        )
        | set(
            session.scalars(
                select(Team.discipline_id).where(Team.discipline_id.in_(discipline_ids))
            )
        )
        | set(
            session.scalars(
                select(BoardSource.discipline_id).where(
                    BoardSource.discipline_id.in_(discipline_ids)
                )
            )
        )
    )
    return {discipline_id: discipline_id in referenced for discipline_id in discipline_ids}


def _criteria_in_force(tournament: Tournament, discipline: Discipline) -> list[CriterionOut]:
    return [
        CriterionOut.model_validate(criterion)
        for criterion in qualification.in_force(tournament, discipline)
    ]


def _complete_console_discipline(
    tournament: Tournament, discipline: Discipline, out: DisciplineOut, *, frozen: bool
) -> None:
    """Fill what a console discipline carries beyond its columns: whether its
    identity is frozen, the qualification conditions in force, and the HEMA
    Ratings category the qualification dialog names (design
    add-qualification-criteria D4)."""
    out.identity_frozen = frozen
    out.qualification = _criteria_in_force(tournament, discipline)
    out.hr_category = hr_sync.category_keyword(tournament, discipline.taxonomy_code) or None


def _console_discipline_out(
    tournament: Tournament, discipline: Discipline, *, frozen: bool
) -> DisciplineOut:
    out = DisciplineOut.model_validate(discipline)
    _complete_console_discipline(tournament, discipline, out, frozen=frozen)
    return out


def _complete_console_disciplines(
    session: Session, tournament: Tournament, out: TournamentOut
) -> None:
    frozen = _disciplines_frozen(session, tournament)
    for discipline, discipline_out in zip(tournament.disciplines, out.disciplines, strict=True):
        _complete_console_discipline(
            tournament, discipline, discipline_out, frozen=frozen.get(discipline.id, False)
        )
    # every console construction site comes through here, so the pairs and
    # what registrations hold travel with the disciplines they name
    out.exclusive_pairs = exclusivity.pairs(session, tournament.disciplines)
    out.pairs_held = [
        PairHeldOut(a=a, b=b, count=count)
        for a, b, count in exclusivity.pairs_held(session, tournament.disciplines)
    ]


@router.patch("/{slug}/disciplines/{discipline_slug}", response_model=DisciplineOut)
def update_discipline(
    discipline_slug: str,
    data: DisciplineIn,
    tournament: TournamentDep,
    session: SessionDep,
    fencer: FencerDep,
):
    require_console_access(session, tournament, fencer)
    discipline = next((d for d in tournament.disciplines if d.slug == discipline_slug), None)
    if discipline is None:
        raise HTTPException(status_code=404, detail="discipline_not_found")
    money_errors = money_bounds.collect_local_money_errors(
        tournament, {"fee": data.fee, "fee_early": data.fee_early}
    )
    if money_errors:
        raise FieldValidationError(money_errors)
    # already normalized (and, if it normalized to nothing, mapped to None) by
    # the schema's own BeforeValidator (design D6, task 8a.1)
    normalized_slug = data.slug
    referenced = _discipline_referenced(session, discipline)
    slug_changed = normalized_slug is not None and normalized_slug != discipline.slug
    classification_changed = (
        data.weapon != discipline.weapon
        or data.gender != discipline.gender
        or data.material != discipline.material
    )
    if (slug_changed or classification_changed) and referenced:
        raise HTTPException(status_code=409, detail="discipline_slug_frozen")
    if data.kind != discipline.kind and referenced:
        raise HTTPException(status_code=409, detail="discipline_kind_frozen")
    if slug_changed and normalized_slug is not None:
        if any(d.slug == normalized_slug for d in tournament.disciplines if d.id != discipline.id):
            raise HTTPException(status_code=409, detail=f"discipline_slug_taken: {normalized_slug}")
    if not taxonomy.is_taxonomy_weapon(data.weapon) and not data.name:
        raise HTTPException(status_code=422, detail="discipline_name_required")
    # on the discipline as it will be: a kind or weapon change that leaves a
    # stored rating condition where none is accepted is refused like the
    # condition itself, before anything of the save is written (spec
    # qualification-criteria, Changing the weapon under a rating condition)
    conditions = qualification.conditions(
        discipline.criteria if data.qualification is None else data.qualification
    )
    qualification.validate(
        tournament,
        data.kind,
        taxonomy.taxonomy_code(data.weapon, data.gender, data.material),
        conditions,
    )
    if slug_changed and normalized_slug is not None:
        discipline.slug = normalized_slug
    discipline.weapon = data.weapon
    discipline.gender = data.gender
    discipline.material = data.material
    discipline.name = (
        data.name
        or taxonomy.discipline_name(
            data.weapon, data.gender, data.material, data.kind == DisciplineKind.TEAM
        )
        or discipline.name
    )
    if data.ordinal is not None:
        discipline.ordinal = data.ordinal
    discipline.kind = data.kind
    discipline.team_min = data.team_min
    discipline.team_max = data.team_max
    discipline.capacity = data.capacity
    discipline.fee = data.fee
    discipline.fee_early = data.fee_early
    discipline.fee_eur = data.fee_eur
    discipline.fee_early_eur = data.fee_early_eur
    discipline.schedule_when = data.schedule_when
    discipline.schedule_where = data.schedule_where
    discipline.ruleset = data.ruleset
    if data.qualification is not None:
        # replaced whole, in the given order; None left them as they were
        discipline.criteria = qualification.rows(conditions)
    if discipline.kind is DisciplineKind.TEAM:
        # a team discipline holds no pair. No classification edit seeds or
        # clears one otherwise: the seed is written at creation only (owner,
        # option a; spec discipline-exclusivity)
        exclusivity.clear(session, [discipline.id])
    setup.guard_published_completeness(tournament)
    session.commit()
    session.refresh(discipline)
    # `referenced` was computed above, before this edit — an edit changes
    # nothing about whether the discipline is referenced
    return _console_discipline_out(tournament, discipline, frozen=referenced)


@router.delete("/{slug}/disciplines/{discipline_slug}", status_code=204)
def delete_discipline(
    discipline_slug: str, tournament: TournamentDep, session: SessionDep, fencer: FencerDep
):
    require_console_access(session, tournament, fencer)
    discipline = next((d for d in tournament.disciplines if d.slug == discipline_slug), None)
    if discipline is None:
        raise HTTPException(status_code=404, detail="discipline_not_found")
    # A registration referencing it is what the edit path already refuses to
    # change the identity of; deleting it outright was not refused at all, and
    # the delete failed on the foreign key as a 500 instead (found by the
    # contract fuzzer). Same question, same helper, an answer this time.
    if _discipline_referenced(session, discipline):
        raise HTTPException(status_code=409, detail="discipline_referenced")
    exclusivity.clear(session, [discipline.id])
    session.delete(discipline)
    # the in-memory collection does not drop the row on delete()/flush() alone
    # (only a commit + expire would); guard_published_completeness reads it
    # directly, so it must reflect the deletion before that check runs
    tournament.disciplines.remove(discipline)
    setup.guard_published_completeness(tournament)
    session.commit()


def _item_label(selection: RegistrationExtra) -> str:
    """One bought item as the teams view states it: the name, the answer to its
    option where it declares one, and the quantity where it is more than one —
    the "x2" the fencer list's rentals cell writes."""
    label = selection.item.name
    if selection.option_value:
        label = f"{label} ({selection.option_value})"
    return f"{label} x{selection.qty}" if selection.qty > 1 else label


def _console_team_out(
    session: Session, team: Team, *, waitlist_position: int | None, below_minimum: bool
) -> ConsoleTeamOut:
    """One team as the organizer reads it: the live roster, the members off it,
    and the roster's whole log. The removed and the log are what let the view
    restore a member and say who changed what."""
    return ConsoleTeamOut(
        id=team.id,
        name=team.name,
        entering_fencer=team.registration.fencer.display_name,
        entering_email=emails.recipient(team.registration, team.registration.fencer),
        entrant_written_to=emails.team_cancellation_writes(
            team.registration.tournament, team.registration
        ),
        items=[_item_label(selection) for selection in team.registration.extra_selections],
        items_shared_with=[
            other.name
            for other in sorted(team.registration.teams, key=lambda other: other.id)
            if other.id != team.id
        ],
        paid=team.registration.settled,
        waitlisted=team.waitlisted,
        waitlist_position=waitlist_position,
        members=[
            RosterMemberOut(
                id=m.id,
                name=m.name,
                hr_id=m.hr_id,
                club=m.club,
                nationality=m.nationality,
            )
            for m in team.members
        ],
        removed_members=[
            RemovedRosterMemberOut(
                id=m.id,
                name=m.name,
                hr_id=m.hr_id,
                club=m.club,
                nationality=m.nationality,
                # a `Mapped[datetime | None]` the relationship's own filter has
                # already settled: `removed_members` is exactly the rows whose
                # moment is set
                removed_at=removed_at,
                removed_by=m.removed_by.display_name if m.removed_by else None,
            )
            for m in team.removed_members
            if (removed_at := m.removed_at) is not None
        ],
        log=[
            RosterChangeOut(
                id=entry.id,
                member_id=entry.member_id,
                member_name=entry.member_name,
                kind=entry.kind.value,
                field=entry.field,
                before=entry.before,
                after=entry.after,
                actor=entry.actor.display_name,
                by_organizer=entry.by_organizer,
                after_deadline=entry.after_deadline,
                created_at=entry.created_at,
            )
            for entry in roster.roster_log(session, team)
        ],
        below_minimum=below_minimum,
    )


def _lapsed_team_out(tournament: Tournament, lapsed: LapsedTeam) -> LapsedTeamOut:
    """A team gone with its registration, as the Teams and Queue phases list it
    below the live teams. The money it states is what the registration still
    holds, read as the fencer table reads an expiry holding money: the local
    lane first, the EUR one where only it was paid into."""
    team = lapsed.team
    registration = team.registration
    held: tuple[int, Currency] | None = None
    for lane, currency in (("local", tournament.local_currency), ("eur", Currency.EUR)):
        cents = registration.credited_in(lane)
        if cents:
            held = (cents, currency)
            break
    return LapsedTeamOut(
        id=team.id,
        name=team.name,
        entering_fencer=registration.fencer.display_name,
        entering_email=emails.recipient(registration, registration.fencer),
        members=[
            RosterMemberOut(
                id=m.id, name=m.name, hr_id=m.hr_id, club=m.club, nationality=m.nationality
            )
            for m in team.members
        ],
        reason=lapsed.reason,
        lapsed_at=lapsed.lapsed_at,
        held_amount=(
            str((Decimal(held[0]) / 100).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
            if held
            else None
        ),
        held_currency=held[1] if held else None,
    )


@router.get("/{slug}/teams", response_model=list[ConsoleTeamDisciplineOut])
def console_teams(tournament: TournamentDep, session: SessionDep, fencer: FencerDep):
    """Per team discipline: every team with its entering fencer, the payment
    standing of the registration it was entered on, its ordered roster, member
    count, waitlist position, below-minimum flag, the members removed from it
    and its roster log. The roster is editable from here
    (`console_update_roster`) and one team may be cancelled
    (`console_cancel_team`); admission is the Queue phase's (spec:
    "Organizer's teams view")."""
    require_console_access(session, tournament, fencer)
    # a date the organizer entered, so the whole of that day where the
    # tournament is held — the same rule the registration close follows, and
    # not the UTC day this used to read (design unify-day-boundary-clocks D1)
    today = setup.local_date(tournament, datetime.now(UTC))
    deadline = tournament.team_composition_deadline
    deadline_passed = deadline is not None and today > deadline

    result = []
    for discipline in tournament.disciplines:
        if discipline.kind != DisciplineKind.TEAM:
            continue
        # a team discipline always carries both bounds (`DisciplineIn` enforces
        # it on every write, `setup.guard_published_completeness` before
        # publishing); read as no bound rather than refuse the view, since
        # nothing is below a minimum that was never recorded
        team_min = discipline.team_min or 0
        team_max = discipline.team_max or 0
        teams = live_teams(session, discipline)
        waitlist_position = 0
        team_rows = []
        for team in teams:
            if team.waitlisted:
                waitlist_position += 1
                position = waitlist_position
            else:
                position = None
            team_rows.append(
                _console_team_out(
                    session,
                    team,
                    waitlist_position=position,
                    below_minimum=deadline_passed and len(team.members) < team_min,
                )
            )
        result.append(
            ConsoleTeamDisciplineOut(
                slug=discipline.slug,
                name=discipline.name,
                team_min=team_min,
                team_max=team_max,
                teams=team_rows,
                lapsed=[
                    _lapsed_team_out(tournament, lapsed)
                    for lapsed in lapsed_teams(session, discipline)
                ],
            )
        )
    return result


def _waitlist_position(session: Session, team: Team) -> int | None:
    """Where a waitlisted team stands among the discipline's waiting teams;
    None for a seated one. Read from the same ordering the teams view lists,
    so one team's row cannot disagree with the list it came from."""
    if not team.waitlisted:
        return None
    waiting = [t for t in live_teams(session, team.discipline) if t.waitlisted]
    return next((i for i, t in enumerate(waiting, 1) if t.id == team.id), None)


@router.put("/{slug}/teams/{team_id}/roster", response_model=ConsoleTeamOut)
def console_update_roster(
    team_id: RowId,
    data: RosterUpdateIn,
    tournament: TournamentDep,
    session: SessionDep,
    fencer: FencerDep,
):
    """The organizer's own roster save, which the entering fencer's route
    cannot serve: that one is about *my* registration and exists to refuse
    anybody else (design roster-identity-and-history D6). Same diff and same
    log as `update_roster`, with the organizer recorded as the actor.

    A team arrives at the venue and the fencer who entered it cannot reach
    their manage link; the organizer acting for them is the remedy, and a safe
    one — a roster edit moves no money, sends no mail, and consumes no
    capacity (spec team-disciplines, Roster editing changes no money). Neither
    the amendment window nor the composition deadline gates it: the whole
    point is the day of the event.
    """
    require_console_access(session, tournament, fencer)
    team = session.get(Team, team_id)
    if team is None or team.tournament_id != tournament.id:
        raise HTTPException(status_code=404, detail="team_not_found")
    roster.apply_roster_save(
        session,
        tournament,
        team,
        data.members,
        actor_fencer_id=fencer.id,
        by_organizer=True,
    )
    session.commit()
    session.refresh(team)
    today = setup.local_date(tournament, datetime.now(UTC))
    deadline = tournament.team_composition_deadline
    return _console_team_out(
        session,
        team,
        waitlist_position=_waitlist_position(session, team),
        below_minimum=(
            deadline is not None
            and today > deadline
            and len(team.members) < (team.discipline.team_min or 0)
        ),
    )


@router.post("/{slug}/teams/{team_id}/cancel", response_model=TeamCancelledOut)
def console_cancel_team(
    team_id: RowId,
    tournament: TournamentDep,
    session: SessionDep,
    fencer: FencerDep,
    mailer: QueuedMailerDep,
):
    """Cancel one team of a registration, leaving the registration and every
    other team and entry on it standing (spec team-disciplines, Cancelling one
    team).

    A registration may carry several teams, in one discipline or several, so
    cancelling the registration is too blunt an instrument for a team that has
    withdrawn. It is an amendment of the registration, which is where the
    machinery already lives: the team's fee leaves the total, the registration
    is repriced on its own frozen prices, and what that leaves owed or overpaid
    is stated as any amendment's result is. The team's roster goes with it and
    its members leave the fencer list, since they will not fight.

    The place a seated team held is freed by the team ceasing to exist, and
    nothing is promoted into it: a freed place waits for the organizer, as a
    freed individual seat does. Admission stays the Queue phase's.

    Refused on a registration that is cancelled or expired — there is nothing
    live to amend — and where the team disciplines feature is off, since the
    teams a hidden feature holds are retained untouched.
    """
    require_console_access(session, tournament, fencer)
    require_published(tournament)
    if not tournament.feature_teams:
        raise HTTPException(status_code=409, detail="team_disciplines_off")
    team = session.get(Team, team_id)
    if team is None or team.tournament_id != tournament.id:
        raise HTTPException(status_code=404, detail="team_not_found")
    registration = team.registration
    # cancelled and expired are both lifecycle states, so one test covers the
    # two the requirement names: there is nothing live to amend in either
    if registration.state is not RegistrationState.RESERVED:
        raise HTTPException(status_code=409, detail="registration_not_live")
    # the name and the discipline are read before the row goes, because the
    # letter names both and the row will not be there to ask
    team_name = team.name
    discipline_name = team.discipline.name or team.discipline.slug
    # The amendment states the selection rather than a difference from it: the
    # individual entries this registration holds, and every team but this one,
    # each by its own id so that its roster is kept (`amendment`,
    # `team_entries`). The extras are not mentioned, which leaves them as they
    # stand.
    kept = [
        (other.discipline, TeamEntryIn(id=other.id, slug=other.discipline.slug, name=other.name))
        for other in registration.teams
        if other.id != team.id
    ]
    result = amendment.apply_amendment(
        session,
        tournament,
        registration,
        [entry.discipline for entry in registration.entries],
        mailer,
        seat_all=True,
        # the amendment itself says nothing: a cancellation is not a surcharge,
        # and what the fencer is told is the letter below, which names the team
        notice=amendment.SURCHARGE_ONLY,
        team_entries=kept,
    )
    # after the commit `apply_amendment` makes, so a failed send cannot undo
    # what was decided — the rule the organizer's cancellation already follows
    notified = emails.send_team_cancelled(
        mailer, tournament, registration, team_name, discipline_name
    )
    return TeamCancelledOut(
        previous_total=decimal.Decimal(result.previous_total),
        total=decimal.Decimal(result.total),
        notified=notified,
    )


@router.get("/{slug}/queue", response_model=QueueOut)
def console_queue(tournament: TournamentDep, session: SessionDep, fencer: FencerDep):
    """The seating summary the Queue phase reads beside its rosters: the
    deadline, whether and when seating settled, what settling now would move,
    and each individual discipline's free places.

    The rows are not here. They are the discipline's export table, ordered by
    the same `rosterOrder` Export uses, so the Queue roster and the Export
    roster draw one line by construction (design queue-rosters D1). A discipline
    nobody entered is still listed, with all its places free."""
    require_console_access(session, tournament, fencer)
    pending = scheduler.pending_settlement(session, tournament)
    disciplines = []
    for discipline in tournament.disciplines:
        if discipline.kind != DisciplineKind.INDIVIDUAL:
            continue
        taken = taken_seats(session, discipline)
        disciplines.append(
            QueueDisciplineOut(
                slug=discipline.slug,
                name=discipline.name,
                capacity=discipline.capacity,
                taken=taken,
                free=max(discipline.capacity - taken, 0),
                queued=queue_length(session, discipline),
            )
        )
    team_disciplines = []
    for discipline in tournament.disciplines:
        if discipline.kind != DisciplineKind.TEAM:
            continue
        taken = taken_team_slots(session, discipline)
        team_disciplines.append(
            QueueDisciplineOut(
                slug=discipline.slug,
                name=discipline.name,
                capacity=discipline.capacity,
                taken=taken,
                free=max(discipline.capacity - taken, 0),
                queued=team_queue_length(session, discipline),
            )
        )
    return QueueOut(
        seating_deadline=setup.seating_deadline_for(tournament),
        seating_settled_at=tournament.seating_settled_at,
        pending_demotions=pending.registrations,
        pending_team_waitlistings=pending.teams,
        disciplines=disciplines,
        team_disciplines=team_disciplines,
    )


@router.get("/{slug}/queue/teams/{discipline_slug}", response_model=list[QueueTeamOut])
def console_queue_teams(
    discipline_slug: str, tournament: TournamentDep, session: SessionDep, fencer: FencerDep
):
    """A team discipline's roster for the Queue phase: seated teams, then the
    waitlist in its order, each with the money of its entering fencer's
    registration (design team-queue D1). Teams are not rows of the fencer
    list, so this is its own projection rather than a sheet table."""
    require_console_access(session, tournament, fencer)
    discipline = next(
        (
            d
            for d in tournament.disciplines
            if d.slug == discipline_slug and d.kind == DisciplineKind.TEAM
        ),
        None,
    )
    if discipline is None:
        raise HTTPException(status_code=404, detail="team_discipline_not_found")
    teams = live_teams(session, discipline)
    ordered = [team for team in teams if not team.waitlisted] + [
        team for team in teams if team.waitlisted
    ]
    rows = []
    position = 0
    for team in ordered:
        registration = team.registration
        if team.waitlisted:
            position += 1
        balance, currency = registration.balance_cents(tournament)
        rows.append(
            QueueTeamOut(
                team_id=team.id,
                registration_id=registration.id,
                name=team.name,
                entering_fencer=registration.fencer.display_name,
                members=len(team.members),
                team_min=discipline.team_min or 0,
                team_max=discipline.team_max or 0,
                waitlisted=team.waitlisted,
                waitlist_position=position if team.waitlisted else None,
                waitlisted_since=team.waitlisted_since,
                # entered at registration or by an amendment, or demoted since
                demoted=team.waitlisted_since not in (registration.registered_at, team.created_at),
                paid=registration.settled,
                settled_by_hand=registration.waived,
                outstanding_amount=str(
                    (Decimal(balance) / 100).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
                ),
                outstanding_currency=currency,
                expires_at=registration.expires_at,
            )
        )
    return rows


@router.get("/{slug}/queue/teams/{discipline_slug}/lapsed", response_model=list[LapsedTeamOut])
def console_queue_lapsed_teams(
    discipline_slug: str, tournament: TournamentDep, session: SessionDep, fencer: FencerDep
):
    """The teams of a team discipline gone with their registrations, for the
    Queue phase to list below the waitlist. Its own read beside the roster's,
    which stays a list of live rows whose order is the waitlist's (design
    show-lapsed-teams D3)."""
    require_console_access(session, tournament, fencer)
    discipline = next(
        (
            d
            for d in tournament.disciplines
            if d.slug == discipline_slug and d.kind == DisciplineKind.TEAM
        ),
        None,
    )
    if discipline is None:
        raise HTTPException(status_code=404, detail="team_discipline_not_found")
    return [_lapsed_team_out(tournament, lapsed) for lapsed in lapsed_teams(session, discipline)]


@router.post("/{slug}/settle-seating", response_model=SettleSeatingOut)
def settle_seating(
    tournament: TournamentDep,
    session: SessionDep,
    fencer: FencerDep,
    mailer: QueuedMailerDep,
):
    """Close seating early, once the roster looks the way the organizer wants
    it. The same pass the deadline runs, through the same stamp, so a manual
    settlement and a scheduled one can never both happen — whichever fires
    first is the one that ever runs (design D6).

    Available in every mode, including `immediate`, where it demotes nobody but
    still closes seating so later registrations join the queue instead of
    taking seats. Not reversible: the organizer's route to correct an
    individual case afterwards is promotion."""
    require_console_access(session, tournament, fencer)
    require_published(tournament)
    if tournament.seating_settled_at is not None:
        raise HTTPException(status_code=409, detail="seating_already_settled")
    demoted = scheduler.settle_seating(session, tournament, mailer)
    settled_at = tournament.seating_settled_at
    if settled_at is None:  # pragma: no cover - settle_seating stamps it
        raise AssertionError("settle_seating stamps the tournament")
    return SettleSeatingOut(demoted=demoted, seating_settled_at=settled_at)


def _normalized_extra_item_fields(data: ExtraItemIn) -> dict:
    """Enforce the action/item kind split (design D4): action categories
    (seminar, afterparty, other_action) always store a max_qty of 1; item
    categories (rental, merch, other_item) carry no schedule fields."""
    fields = data.model_dump()
    if data.category in ACTION_CATEGORIES:
        fields["max_qty"] = 1
    elif data.schedule_when or data.schedule_where:
        raise HTTPException(status_code=422, detail="schedule_fields_not_allowed_for_item_category")
    return fields


@router.post("/{slug}/extra-items", response_model=ExtraItemOut, status_code=201)
def add_extra_item(
    data: ExtraItemIn, tournament: TournamentDep, session: SessionDep, fencer: FencerDep
):
    require_console_access(session, tournament, fencer)
    money_errors = money_bounds.collect_local_money_errors(tournament, {"price": data.price})
    if money_errors:
        raise FieldValidationError(money_errors)
    item = ExtraItem(tournament=tournament, **_normalized_extra_item_fields(data))
    session.add(item)
    setup.guard_published_completeness(tournament)
    session.commit()
    session.refresh(item)
    return item


@router.patch("/{slug}/extra-items/{item_id}", response_model=ExtraItemOut)
def update_extra_item(
    item_id: RowId,
    data: ExtraItemIn,
    tournament: TournamentDep,
    session: SessionDep,
    fencer: FencerDep,
):
    require_console_access(session, tournament, fencer)
    item = next((i for i in tournament.extra_items if i.id == item_id), None)
    if item is None:
        raise HTTPException(status_code=404, detail="extra_item_not_found")
    money_errors = money_bounds.collect_local_money_errors(tournament, {"price": data.price})
    if money_errors:
        raise FieldValidationError(money_errors)
    fields = _normalized_extra_item_fields(data)
    item.name = fields["name"]
    item.category = fields["category"]
    item.price = fields["price"]
    item.price_eur = fields["price_eur"]
    item.max_qty = fields["max_qty"]
    item.capacity = fields["capacity"]
    item.schedule_when = fields["schedule_when"]
    item.schedule_where = fields["schedule_where"]
    item.remark = fields["remark"]
    item.option_label = fields["option_label"]
    item.option_choices = fields["option_choices"]
    setup.guard_published_completeness(tournament)
    session.commit()
    session.refresh(item)
    return item


@router.delete("/{slug}/extra-items/{item_id}", status_code=204)
def delete_extra_item(
    item_id: RowId, tournament: TournamentDep, session: SessionDep, fencer: FencerDep
):
    require_console_access(session, tournament, fencer)
    item = next((i for i in tournament.extra_items if i.id == item_id), None)
    if item is None:
        raise HTTPException(status_code=404, detail="extra_item_not_found")
    session.delete(item)
    tournament.extra_items.remove(item)
    setup.guard_published_completeness(tournament)
    session.commit()


@router.get("/{slug}/team", response_model=list[TeamMemberOut])
def list_team(tournament: TournamentDep, session: SessionDep, fencer: FencerDep):
    require_tournament_owner(tournament, fencer)
    rows = session.scalars(
        select(TournamentOrganizer)
        .where(TournamentOrganizer.tournament_id == tournament.id)
        .options(selectinload(TournamentOrganizer.fencer))
    ).all()
    return [
        TeamMemberOut(
            fencer_id=row.fencer_id, email=row.fencer.email, display_name=row.fencer.display_name
        )
        for row in rows
    ]


@router.post("/{slug}/team", response_model=TeamMemberOut, status_code=201)
def add_team_member(
    data: TeamAdd, tournament: TournamentDep, session: SessionDep, fencer: FencerDep
):
    require_tournament_owner(tournament, fencer)
    new_member = session.scalar(select(Fencer).where(Fencer.email == data.email))
    if new_member is None:
        raise HTTPException(status_code=404, detail="account_not_found")
    already = session.scalar(
        select(TournamentOrganizer.id).where(
            TournamentOrganizer.tournament_id == tournament.id,
            TournamentOrganizer.fencer_id == new_member.id,
        )
    )
    if already:
        raise HTTPException(status_code=409, detail="already_organizer")
    session.add(TournamentOrganizer(tournament=tournament, fencer=new_member))
    session.commit()
    return TeamMemberOut(
        fencer_id=new_member.id, email=new_member.email, display_name=new_member.display_name
    )


@router.delete("/{slug}/team/{fencer_id}", status_code=204)
def remove_team_member(
    fencer_id: RowId, tournament: TournamentDep, session: SessionDep, fencer: FencerDep
):
    require_tournament_owner(tournament, fencer)
    row = session.scalar(
        select(TournamentOrganizer).where(
            TournamentOrganizer.tournament_id == tournament.id,
            TournamentOrganizer.fencer_id == fencer_id,
        )
    )
    if row is None:
        raise HTTPException(status_code=404, detail="not_a_team_member")
    session.delete(row)
    session.commit()


@router.post("/{slug}/transfer-ownership", response_model=TournamentOut)
def transfer_ownership(
    data: OwnerTransferIn, tournament: TournamentDep, session: SessionDep, fencer: FencerDep
):
    """Owner-initiated handover to an existing team member; the previous
    owner joins the team so they keep access (design D3)."""
    require_tournament_owner(tournament, fencer)
    target = session.scalar(select(Fencer).where(Fencer.email == data.email))
    if target is None:
        raise HTTPException(status_code=404, detail="account_not_found")
    membership = session.scalar(
        select(TournamentOrganizer).where(
            TournamentOrganizer.tournament_id == tournament.id,
            TournamentOrganizer.fencer_id == target.id,
        )
    )
    if membership is None:
        raise HTTPException(status_code=409, detail="not_a_team_member")
    previous_owner_id = tournament.owner_id
    session.delete(membership)
    tournament.owner_id = target.id
    if previous_owner_id is not None:
        session.add(TournamentOrganizer(tournament_id=tournament.id, fencer_id=previous_owner_id))
    contact_email.end_pending(session, tournament)
    session.commit()
    session.refresh(tournament)
    out = TournamentOut.model_validate(tournament)
    _complete_console_disciplines(session, tournament, out)
    return out


@router.post("/{slug}/assign-owner", response_model=TournamentOut)
def assign_owner(
    data: AdminOwnerAssignIn, tournament: TournamentDep, session: SessionDep, fencer: FencerDep
):
    """Global-Admin fallback: assign/reassign a tournament's owner outright —
    for a departed owner or a NULL owner left by the migration backfill."""
    require_role(fencer, Role.ADMIN)
    target = session.scalar(select(Fencer).where(Fencer.email == data.email))
    if target is None:
        raise HTTPException(status_code=404, detail="account_not_found")
    tournament.owner_id = target.id
    contact_email.end_pending(session, tournament)
    session.commit()
    session.refresh(tournament)
    out = TournamentOut.model_validate(tournament)
    _complete_console_disciplines(session, tournament, out)
    return out


@router.post("/{slug}/cancel", response_model=TournamentOut)
def cancel_tournament(tournament: TournamentDep, session: SessionDep, fencer: FencerDep):
    """Retire a tournament with history: hidden from public listings,
    registration gate rejects (closed), console and data remain (design D5)."""
    require_tournament_owner(tournament, fencer)
    tournament.cancelled_at = datetime.now(UTC)
    session.commit()
    session.refresh(tournament)
    out = TournamentOut.model_validate(tournament)
    _complete_console_disciplines(session, tournament, out)
    return out


@router.post("/{slug}/publish", response_model=TournamentOut)
def publish_tournament(tournament: TournamentDep, session: SessionDep, fencer: FencerDep):
    """One-time, irreversible: stamps the publication record so the
    tournament becomes visible to fencers and open within its registration
    window (design D4). Open to any console team member, not owner-only."""
    require_console_access(session, tournament, fencer)
    if tournament.published_at is not None:
        raise HTTPException(status_code=409, detail="already_published")
    if tournament.cancelled_at is not None:
        raise HTTPException(status_code=409, detail="cancelled")
    missing = setup.setup_missing(tournament)
    if missing:
        raise HTTPException(
            status_code=422, detail={"reason": "setup_incomplete", "missing": missing}
        )
    tournament.published_at = datetime.now(UTC)
    tournament.published_by_id = fencer.id
    session.commit()
    session.refresh(tournament)
    out = TournamentOut.model_validate(tournament)
    out.setup_missing = setup.setup_missing(tournament)
    out.in_app_registrations = _in_app_registrations(session, tournament)
    _complete_console_disciplines(session, tournament, out)
    return out


@router.delete("/{slug}", status_code=204)
def delete_tournament(tournament: TournamentDep, session: SessionDep, fencer: FencerDep):
    """Hard delete only while empty (design D5); once registrations exist the
    owner must cancel instead — financial history is never deletable."""
    require_tournament_owner(tournament, fencer)
    has_registrations = session.scalar(
        select(Registration.id).where(Registration.tournament_id == tournament.id)
    )
    if has_registrations:
        raise HTTPException(status_code=409, detail="has_registrations")
    tournament_delete.delete_tournament(session, tournament)
    session.commit()

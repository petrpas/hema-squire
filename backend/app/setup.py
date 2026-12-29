"""Setup completeness: the single source of truth for which mandatory Setup
items a tournament is still missing. Drives the PUBLISH tab and is the
precondition for publication; the registration gate reads the publication
record instead, since a published tournament is guaranteed complete (see
guard_published_completeness)."""

import datetime
import zoneinfo

from fastapi import HTTPException

from app.constraints import DEFAULT_TIMEZONE
from app.models import (
    DisciplineKind,
    PaymentMode,
    Registration,
    RegistrationsKeptBy,
    RegistrationState,
    Tournament,
)

# the closed set of reasons a registration's lifecycle clocks are dormant.
# One predicate answers for every lifecycle pass (design unify-lifecycle-
# dormancy D1); a pass that grows a condition of its own is the defect this
# set exists to prevent.
DORMANT_UNPUBLISHED = "unpublished"
DORMANT_PAYMENTS_OFF = "payments_off"
DORMANT_ORGANIZER_KEPT = "organizer_kept"
DORMANT_ISSUED_FROM_IMPORT = "issued_from_import"
DORMANT_ENTERED_BY_HAND = "entered_by_hand"

# distinct 4xx reasons a registration submission can be rejected with
ORGANIZER_KEPT = "organizer_kept"
NOT_PUBLISHED = "not_published"
NOT_YET_OPEN = "not_yet_open"
CLOSED = "closed"

# stable item keys, referenced by the frontend checklist and i18n catalogues
MISSING_CITY = "city"
MISSING_ORGANIZERS = "organizers"
MISSING_DISCIPLINE_PRICES = "discipline_prices"
MISSING_EXTRA_ITEM_PRICES = "extra_item_prices"
MISSING_DISCOUNT_PRICES = "discount_prices"
# a tournament still pricing through the legacy fixed weapon-rental/
# afterparty parameters cannot enable EUR — those parameters are
# single-currency and gain no EUR counterpart (design Decision 9)
MISSING_LEGACY_BLOCKS_EUR = "legacy_fixed_fees_block_eur"
# a team discipline lacking valid roster bounds (design team-disciplines 3.2)
MISSING_TEAM_BOUNDS = "team_bounds"
# the account payments are collected into, mandatory only once the
# tournament can produce a nonzero total (design Decision 2)
MISSING_BANK_ACCOUNT = "bank_account"
# the account's holder, mandatory where such a tournament takes EUR: every EUR
# code is an EPC code, which must name its beneficiary (design
# eur-payment-qr-epc D4)
MISSING_BANK_ACCOUNT_HOLDER = "bank_account_holder"
# where a tournament the organizer keeps sends its fencers. Publishing one with
# no address leaves a fencer nowhere to go, which is the failure the branch
# exists to prevent (design add-external-registration D3)
MISSING_EXTERNAL_REGISTRATION = "external_registration_url"
# the deposit payment mode expires a seat on a per-registration clock, which
# only a feed arriving by itself can answer (design D5)
MISSING_PAYMENT_FEED = "payment_feed"
# the flat deposit, mandatory only in deposit mode — where it is a price like
# any other, EUR figure included (design add-payment-modes D4)
MISSING_DEPOSIT_AMOUNT = "deposit_amount"


def uses_legacy_fixed_fees(tournament: Tournament) -> bool:
    """Whether pricing still depends on the fixed weapon-rental/afterparty
    parameters — incompatible with EUR because they carry no EUR column."""
    return (
        bool(tournament.weapon_rental_fee)
        or tournament.weapon_rental_fee_early is not None
        or bool(tournament.afterparty_fee)
        or tournament.afterparty_fee_early is not None
    )


def charges_money(tournament: Tournament) -> bool:
    """Whether the tournament can produce a nonzero total from any priced
    field, in either currency — the bank account is mandatory only when this
    is true (design Decision 2). Discounts are excluded: they only reduce a
    total, so they cannot make a free tournament charge."""
    if any(
        (d.fee or 0) > 0
        or (d.fee_early or 0) > 0
        or (d.fee_eur or 0) > 0
        or (d.fee_early_eur or 0) > 0
        for d in tournament.disciplines
    ):
        return True
    if any((item.price or 0) > 0 or (item.price_eur or 0) > 0 for item in tournament.extra_items):
        return True
    return (
        (tournament.weapon_rental_fee or 0) > 0
        or (tournament.weapon_rental_fee_early or 0) > 0
        or (tournament.afterparty_fee or 0) > 0
        or (tournament.afterparty_fee_early or 0) > 0
    )


def owing_mode(tournament: Tournament, registration: Registration | None = None) -> PaymentMode:
    """The payment mode money is actually asked under. A deposit holds a seat, so
    a registration holding none is asked for no deposit and owes in full at once;
    the stored mode is not rewritten and applies again once a discipline makes
    the event a tournament (design events D5). `immediate` and `reservation` say
    only when the total is due, and hold for items as for seats. Without a
    registration, the question is asked of the tournament's next one."""
    holds_no_seat = tournament.is_event if registration is None else registration.items_only
    if holds_no_seat and tournament.payment_mode == PaymentMode.DEPOSIT:
        return PaymentMode.IMMEDIATE
    return tournament.payment_mode


def setup_missing(tournament: Tournament) -> list[str]:
    missing = []
    if not (tournament.city or "").strip():
        missing.append(MISSING_CITY)
    if not tournament.organizers:
        missing.append(MISSING_ORGANIZERS)
    if tournament.disciplines:
        incomplete = any(d.fee is None for d in tournament.disciplines)
        if tournament.shows_eur:
            incomplete = incomplete or any(d.fee_eur is None for d in tournament.disciplines)
        if incomplete:
            missing.append(MISSING_DISCIPLINE_PRICES)
        if any(
            d.kind == DisciplineKind.TEAM
            and (
                d.team_min is None
                or d.team_max is None
                or d.team_min < 1
                or d.team_max < d.team_min
            )
            for d in tournament.disciplines
        ):
            missing.append(MISSING_TEAM_BOUNDS)

    # the composition deadline checks, it never enforces (design D7): a
    # tournament may offer team disciplines with no deadline set, so it is
    # deliberately not a completeness item

    # completeness follows from the form: a rendered price field left empty is
    # incomplete, whether it belongs to an extra item or a fixed discount
    # (design Decision 2) — no separate EUR-completeness rule
    if tournament.shows_eur:
        if any(item.price_eur is None for item in tournament.extra_items):
            missing.append(MISSING_EXTRA_ITEM_PRICES)
        if any(
            (discount.get("effect") or {}).get("kind") == "fixed"
            and (discount.get("effect") or {}).get("value_eur") is None
            for discount in [
                *(tournament.discounts or []),
                *({"effect": code.effect} for code in tournament.discount_codes),
            ]
        ):
            missing.append(MISSING_DISCOUNT_PRICES)
        if uses_legacy_fixed_fees(tournament):
            missing.append(MISSING_LEGACY_BLOCKS_EUR)

    # the deposit belongs to a payment mode, and no payment mode applies while
    # payments are off: the item could not be resolved (its editor is
    # concealed) and need not be, since nothing holds a seat with money that
    # is never requested (spec payments, setup-navigation)
    if (
        tournament.feature_payments
        and owing_mode(tournament) == PaymentMode.DEPOSIT
        and (
            not tournament.deposit_amount
            or (tournament.shows_eur and not tournament.deposit_amount_eur)
        )
    ):
        missing.append(MISSING_DEPOSIT_AMOUNT)

    # A tournament the organizer keeps needs the address its fencers are sent
    # to, and needs no account, because Squire collects nothing for it. Its
    # registration window is not mandatory either: the dates still say when the
    # organizer's own registration runs, but the gate they would guard refuses
    # every submission already (design add-external-registration D3). Every
    # other item above is untouched — an organizer-kept tournament is no less a
    # tournament, and still has a place, organizers, disciplines and prices
    if tournament.registrations_kept_by is RegistrationsKeptBy.ORGANIZER:
        if not (tournament.external_registration_url or "").strip():
            missing.append(MISSING_EXTERNAL_REGISTRATION)
        return missing

    # the deposit mode holds a seat on a deposit and expires it on a sliding
    # per-registration window. Only a feed that arrives by itself can answer
    # one; a statement uploaded by hand answers a single question after a
    # single date. Reported rather than rewritten: switching the mode on the
    # organizer's behalf would hand them a mode they did not choose (design D5)
    if (
        tournament.feature_payments
        and owing_mode(tournament) == PaymentMode.DEPOSIT
        and not (tournament.fio_token or "").strip()
    ):
        missing.append(MISSING_PAYMENT_FEED)

    # only a tournament Squire collects money for needs an account to collect
    # it into (spec payments). Every other item above is
    # unaffected by the feature, because the rest of completeness is about what
    # the tournament offers rather than about collecting for it — a hidden team
    # discipline is still checked for roster bounds, an unpriced hidden extra
    # item is still reported (design D4)
    if tournament.feature_payments and charges_money(tournament):
        if not (tournament.bank_account or "").strip():
            missing.append(MISSING_BANK_ACCOUNT)
        if tournament.takes_eur and not (tournament.bank_account_holder or "").strip():
            missing.append(MISSING_BANK_ACCOUNT_HOLDER)
    return missing


def guard_published_completeness(tournament: Tournament) -> None:
    """Raise 422 when a save would leave a published tournament missing a
    mandatory item (design D3): called after the mutation is applied to the
    ORM objects and before commit, so the session rolls back and nothing is
    written. No-op on a draft, which stays freely editable into
    incompleteness."""
    if tournament.published_at is None:
        return
    missing = setup_missing(tournament)
    if missing:
        raise HTTPException(
            status_code=422, detail={"reason": "setup_incomplete", "missing": missing}
        )


def is_known_timezone(name: str | None) -> bool:
    """Whether the zone database knows this identifier. The write path's test
    (routers.tournaments); reads use `_zone`, which never rejects. A missing
    name is not known: the column is non-null, so clearing it is refused on
    the same terms as naming a zone that does not exist."""
    if not isinstance(name, str):
        return False
    try:
        zoneinfo.ZoneInfo(name)
    except zoneinfo.ZoneInfoNotFoundError, ValueError:
        return False
    return True


def _zone(name: str | None) -> zoneinfo.ZoneInfo:
    """A zone to read a stored value in. Reads never fail on it: the write path
    is what validates the name (routers.tournaments), so an unresolvable one
    here means the zone database dropped an identifier that was valid when it
    was saved — a reason to fall back to the default and keep serving, not to
    fail every fencer's tournament list with a 500."""
    try:
        return zoneinfo.ZoneInfo(name or DEFAULT_TIMEZONE)
    except zoneinfo.ZoneInfoNotFoundError, ValueError:
        return zoneinfo.ZoneInfo(DEFAULT_TIMEZONE)


def zone_for(tournament: Tournament) -> zoneinfo.ZoneInfo:
    """This tournament's own zone."""
    return _zone(tournament.timezone)


def local_time_exists(timezone: str, day: datetime.date, clock: datetime.time) -> bool:
    """Whether that wall clock occurs at all on that day in that zone. False on
    the spring-forward morning for the hour the zone skips — the one case the
    write path refuses rather than resolving to an hour the organizer did not
    choose (design add-registration-open-time D4).

    A time that occurs *twice* (the autumn repeat) exists, and is accepted:
    `opening_instant` takes the first of the two.
    """
    zone = _zone(timezone)
    naive = datetime.datetime.combine(day, clock)
    aware = naive.replace(tzinfo=zone)
    # PEP 495: a skipped local time is exactly one that does not survive the
    # round trip through UTC
    return aware.astimezone(datetime.UTC).astimezone(zone).replace(tzinfo=None) == naive


def local_date(tournament: Tournament, now: datetime.datetime) -> datetime.date:
    """`now` as a calendar day in the tournament's own zone. Every whole-day
    boundary in the registration path is measured with this and never against
    a UTC day: a tournament that closes on the 30th is open until the end of
    the 30th where it is held (design add-registration-open-time D2)."""
    return now.astimezone(zone_for(tournament)).date()


def start_of_local_day(day: datetime.date, timezone: str) -> datetime.datetime:
    """The instant a calendar day begins in that zone, in UTC.

    The one conversion from a bare day to an instant. Two callers need it and
    for the same reason: a date nobody attached a clock to belongs to the place
    the tournament is held, not to UTC. Registration opens on a day with no
    stated time, and a bank statement gives a payment a day and never an hour
    (design paid-at-is-value-date D1).

    `fold=0` takes the *first* of an ambiguous local midnight, the one the
    autumn clock change repeats — the same choice `opening_instant` has always
    made, kept here so it is made once. A zone identifier that no longer
    resolves falls back to the default rather than raising (`_zone`)."""
    local = datetime.datetime.combine(day, datetime.time(0, 0), tzinfo=_zone(timezone))
    return local.astimezone(datetime.UTC)


def opening_instant(
    opens: datetime.date | None,
    opens_time: datetime.time | None,
    timezone: str,
) -> datetime.datetime | None:
    """The instant registration opens, in UTC — the single place the opening
    date, the opening time and the zone are folded together (design
    add-registration-open-time D1). None when no opening date is set, which
    means registration opens on publication.

    An unset time means the start of the local day, which is what a tournament
    carrying only a date has always meant. `fold=0` takes the *first* of an
    ambiguous local time (the hour the autumn clock change repeats): opening a
    little early is harmless, opening an hour after the announced time is the
    failure that matters (D4). A local time the zone skips cannot be stored —
    the write path rejects it — so this never has to resolve one.

    Takes the three values rather than a tournament so that the DTOs can fold
    their own fields with it (app.schemas) without a second implementation.
    """
    if opens is None:
        return None
    if opens_time is None:
        return start_of_local_day(opens, timezone)
    local = datetime.datetime.combine(opens, opens_time, tzinfo=_zone(timezone))
    return local.astimezone(datetime.UTC)


def registration_opens_at(tournament: Tournament) -> datetime.datetime | None:
    """This tournament's opening instant — `opening_instant` over its own
    stored values."""
    return opening_instant(
        tournament.registration_opens,
        tournament.registration_opens_time,
        tournament.timezone,
    )


def registration_availability(tournament: Tournament, now: datetime.datetime) -> str | None:
    """None when a new registration submission may proceed; otherwise the
    reason it is rejected (gate order: organizer-kept -> cancelled -> published
    -> opens -> closes). Completeness is not
    re-checked here: a published tournament is guaranteed complete by
    guard_published_completeness.

    The two edges are measured differently, and the asymmetry is the point
    (design add-registration-open-time D3). Opening is a starting gun — an
    instant, to the minute the organizer named. Closing is a deadline — the
    whole of its local day, so every stored close keeps meaning what it meant
    before an opening time existed.

    Takes an instant rather than a date so that no caller can pass a UTC day
    and get the old, subtly-wrong answer.

    Applies only to new submissions — never to cancellation, payment
    matching, or admission of substitutes on existing registrations.
    """
    # First, and with a reason of its own rather than CLOSED: it is not that
    # this tournament's window is shut but that it has no window here, and
    # telling a fencer they were too late for a window that never existed is a
    # falsehood the client would then present (design
    # add-registrations-kept-by D4)
    if tournament.registrations_kept_by is RegistrationsKeptBy.ORGANIZER:
        return ORGANIZER_KEPT
    if tournament.cancelled_at is not None:
        return CLOSED
    if tournament.published_at is None:
        return NOT_PUBLISHED
    opens_at = registration_opens_at(tournament)
    if opens_at is not None and now < opens_at:
        return NOT_YET_OPEN
    if local_date(tournament, now) > registration_closes_on(tournament):
        return CLOSED
    return None


def registration_closes_on(tournament: Tournament) -> datetime.date:
    """The last day registration is open, in the tournament's zone: the closing
    date the organizer set, else the tournament's own date. The one place the
    fallback is spelled; the gate, the seating deadline and the public list all
    read it here."""
    return tournament.registration_closes or tournament.date


def seating_deadline_for(tournament: Tournament) -> datetime.date:
    """The date this tournament's seating settles on. Unset, `seating_deadline`
    resolves to `registration_closes`, which itself resolves to the tournament
    date (Decision 7) — a tournament with no explicit deadline settles when
    registration closes and has no organizer-managed tail. The chain lives
    here alone; no caller spells it out a second time."""
    if tournament.seating_deadline is not None:
        return tournament.seating_deadline
    return registration_closes_on(tournament)


def seating_deadline_passed(tournament: Tournament, now: datetime.datetime) -> bool:
    """Whether the seating deadline itself is behind, the whole of its local day
    included. Items reserved without a deposit are owed by this date and not by
    settlement: they hold no seat, so an organizer settling seating early does
    not bring forward the day their holder was told (spec
    discipline-less-events)."""
    return local_date(tournament, now) > seating_deadline_for(tournament)


def seating_has_settled(tournament: Tournament, now: datetime.datetime) -> bool:
    """Whether seating is closed — asked by post-deadline registration, the
    reminder anchor, and the expiry branch alike (Decision 6a).

    Both disjuncts are needed. The stamp alone leaves the gap between the
    deadline passing at midnight and the next scheduler tick, during which
    registrations would still be seated; the deadline alone ignores an
    organizer who settled early by hand.

    Takes an instant rather than a date, and resolves it here, so that no
    caller can pass a UTC day — or the day of whatever zone its process runs
    in — and get a boundary hours from the one the organizer typed (design
    unify-day-boundary-clocks D2). The deadline is a date an organizer entered,
    so it is the whole of that day where the tournament is held."""
    if tournament.seating_settled_at is not None:
        return True
    return seating_deadline_passed(tournament, now)


def dormancy_cause(tournament: Tournament, registration: Registration) -> str | None:
    """Why Squire does not run its lifecycle clocks against this registration,
    or None where it does.

    **The single decision point.** The reminder pass, the expiry pass, the
    demotion carried out at seating settlement and the count of pending
    demotions the console states before the organizer confirms one all consult
    this and nothing else. Two conditions used to answer it separately and with
    different reach — a `feature_payments` branch wrapping two of the four
    passes, and a `clocks_dormant` term inside each pass's query — and the gap
    between them demoted every registration on a payments-off tournament to the
    substitute queue on the day after registration closed. A condition added to
    a pass instead of here is that defect returning.

    A live setting is read live, so turning payments on starts the clocks from
    that instant with no registration rewritten. An origin is stored, because it
    is not recomputable from what the registration presently holds.

    Where both hold, the tournament-wide cause is reported: it explains every
    registration rather than one, which is what a reader asking "why is nothing
    moving?" needs first.

    What is dormant is the passage of time, never the money. A dormant
    registration is matched, linked and credited like any other.

    The organizer-kept and unpublished causes are here even though the
    scheduler never selects such a tournament at all (design
    add-registrations-kept-by D3, and this change's D4). The exclusion covers
    the scheduler's own pass; it does not cover the paths a human reaches — the
    count the console states before settling, and the settlement an organizer
    triggers by hand. Those ask this."""
    if tournament.published_at is None:
        # first because it is the broadest and the cheapest to decide: a draft
        # holds nobody at all (spec tournament-publication)
        return DORMANT_UNPUBLISHED
    if not tournament.feature_payments:
        return DORMANT_PAYMENTS_OFF
    if tournament.registrations_kept_by is RegistrationsKeptBy.ORGANIZER:
        return DORMANT_ORGANIZER_KEPT
    if registration.clocks_dormant:
        # one stored origin, told apart by what else is stored: an issued
        # registration took the place of a source row and names it, and a
        # hand entry on an automatic tournament never had one (design
        # manual-entry-registers D2)
        if registration.source_row_id is None:
            return DORMANT_ENTERED_BY_HAND
        return DORMANT_ISSUED_FROM_IMPORT
    return None


def clocks_run(tournament: Tournament, registration: Registration) -> bool:
    """The positive reading of `dormancy_cause`, for the call sites that filter
    rather than report. One function decides; this only spells it the way a
    comprehension reads."""
    return dormancy_cause(tournament, registration) is None


def amendment_availability(tournament: Tournament, now: datetime.datetime) -> str | None:
    """None when an amendment submission may proceed; otherwise the reason it
    is rejected. Amendment is closed by every reason registration is, plus its
    own `amendments_close` boundary when set — unset means "same window as
    registration" (Decision 4), which this reduces to exactly.

    `amendments_close` stays a whole day, like the registration close it
    mirrors, and is measured in the tournament's own zone."""
    reason = registration_availability(tournament, now)
    if reason is not None:
        return reason
    if (
        tournament.amendments_close is not None
        and local_date(tournament, now) > tournament.amendments_close
    ):
        return CLOSED
    return None


def payment_window(tournament: Tournament, now: datetime.datetime) -> datetime.datetime | None:
    """The payment window opened when money is newly requested of a
    registration that was not owing anything before, clamped to the tournament
    itself (design seating-queue Decision 8).

    Both rules apply at once: money requested always gets a payment window, and
    no reservation outlives the event it is for — a fencer promoted three days
    out on a seven-day window would otherwise be holding a seat past the
    tournament.

    None with the payments feature off: the placement is seated and that is
    all, since no money is requested.

    Two callers open it, for the same reason. A promotion out of the queue
    bills the admitted discipline; an amendment that raises a settled
    registration's total beyond tolerance leaves it owing a surcharge, and
    since `derive-balances-from-credits` such a registration reads reserved
    again — with the deadline it was registered under, which has usually long
    passed. Without a fresh window the next expiry pass would take a seat from
    a fencer who had paid, over an amendment they may not have asked for.
    """
    if not tournament.feature_payments:
        return None
    window = now + datetime.timedelta(days=tournament.reservation_validity_days)
    end_of_tournament = datetime.datetime.combine(
        tournament.date + datetime.timedelta(days=1), datetime.time.min, tzinfo=datetime.UTC
    )
    return min(window, end_of_tournament)


def reopen_window(tournament: Tournament, registration: Registration, was_settled: bool) -> None:
    """Put a registration that has just stopped reading as paid under a fresh
    payment window (spec payments, Losing the paid reading opens a fresh
    payment window).

    Paid is derived, so more things can take it away than were written knowing
    that: an amendment upward, a reversed credit, a removed link or recorded
    payment, a revoked waiver, a tightened tolerance. A paid registration
    carries no window (the tick closes it), and without this one it would carry
    none at all, or — before the tick ran — the one it was registered under,
    usually long past, and the next expiry pass would take the seat of a fencer
    who paid. One rule for every such path, so they cannot drift.

    The reminder is re-armed rather than a mail sent here: the flip is often a
    step in a correction (remove a recorded payment, record it right), and the
    fencer hears about a real debt before the new window closes.

    No window where the clocks do not run or where the registration sits
    entirely in the queue, which owes nothing; `payment_window` itself answers
    None with payments off."""
    if not was_settled or registration.settled:
        return
    if registration.state != RegistrationState.RESERVED:
        return
    if not clocks_run(tournament, registration) or registration.fully_queued:
        return
    registration.expires_at = payment_window(tournament, datetime.datetime.now(datetime.UTC))
    registration.reminded_at = None


def bank_poll_window(
    tournament: Tournament, today: datetime.date
) -> tuple[datetime.date, datetime.date]:
    """The days a poll of the bank asks about: from the day registration opened
    to the day the tournament is held.

    The money a tournament is owed arrives inside its own window and nowhere
    else, so that window is what the poll asks for. A rolling fortnight — which
    this replaces on the console's own poll — is right only for a tournament
    whose registration is open now: pointed at a tournament whose window has
    passed it asks the bank about a fortnight in which, by definition, nothing
    was paid, and reports nothing found. That is what it did.

    The start is the day registration opened, or the day the tournament was
    published where no opening date is set, that being when it could first be
    registered for. Neither known leaves the tournament's own date, which asks
    for one day rather than for nothing.

    The end is the tournament's date, never later than today: a poll asks about
    days that have happened. Money arriving after the event is therefore
    outside the window and reaches the console by a statement import, which is
    the same route every payment Squire's bank feed cannot see already takes.

    A window running backwards — an opening date after the tournament — is
    read as the single day the tournament is held, rather than as an empty
    range the bank would refuse.
    """
    end = min(tournament.date, today)
    opens = tournament.registration_opens
    if opens is None and tournament.published_at is not None:
        published = tournament.published_at
        # SQLite hands back what it stored, which may carry no zone; a bare
        # stamp on this column is UTC, as everywhere else it is read
        if published.tzinfo is None:
            published = published.replace(tzinfo=datetime.UTC)
        opens = local_date(tournament, published)
    start = opens if opens is not None else end
    return (min(start, end), end)

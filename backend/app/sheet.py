"""Base projection of the fencer table: source records as rows, before rules.

Row ids are stable references: in-app registrations are "reg:<id>", imported
rows are "imp:<fingerprint>" (stable across re-uploads of unchanged rows),
fencers the organizer entered by hand are "man:<id>", and a member of a team's
roster is "mem:<member_id>".
Phase views select columns over this same projection; the Import view selects
the "imp:" rows of it.

The list is the tournament's start field: everyone who will fight, which on a
team tournament is the rosters rather than the registrations that bought them
(spec etl-console, The fencer list is the tournament's start field). A member
row carries a fighter's facts and states a contract's as absent, and a
registration whose whole content is team entries is not a fencer at all.

A row the rules removed carries "_removed_in", the phase of the rule that
deleted or absorbed it. It is a replay product, not a base field: this module
never writes it, and it lives exactly as long as its causing rule.

The projection is returned in the order the fencer list displays: by
registration moment across all four populations together, rows without a readable
moment last (spec etl-console, Order of the fencer list). Each row carries the
fixed number allocated to it, or None where none has been.
"""

import datetime
import decimal
from collections import defaultdict

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app import (
    hr_match,
    hr_sync,
    importer,
    ledger,
    manualrows,
    matching,
    pricing,
    rownumbers,
    setup,
    taxonomy,
)
from app.hr_index import (
    DbHRIndex,
    HRIndex,
    HRRating,
    RatingLookup,
    RatingMaps,
    evidence_fields,
)
from app.models import (
    BankTransaction,
    CreditSource,
    Currency,
    ExtraCategory,
    ImportedRow,
    ManualRow,
    PaymentCredit,
    Registration,
    RegistrationExtra,
    RegistrationState,
    Team,
    TeamMember,
    Tournament,
)
from app.rules import Row


def _extras_summary(registration: Registration) -> tuple[list[str], bool]:
    """A registration's extra-item selections in the two slots the fencer table
    still has cells for: the rental names an organizer amends, and the
    afterparty tick the console and deduplication both read.

    The third slot this produced — seminar and merch labels appended to the
    notes column as freetext — is gone with the v1 worksheet that was its only
    reader. What a fencer bought is `_extras_by_category`, stated per category
    on its own tab, and the notes column is the organizer's own text again."""
    rentals: list[str] = []
    afterparty = False
    for selection in registration.extra_selections:
        label = (
            f"{selection.item.name} x{selection.qty}" if selection.qty > 1 else selection.item.name
        )
        if selection.item.category == ExtraCategory.RENTAL:
            rentals.append(label)
        elif selection.item.category == ExtraCategory.AFTERPARTY:
            afterparty = True
    return rentals, afterparty


def _extras_by_category(registration: Registration) -> dict[str, list[dict]]:
    """A registration's extra-item selections, per category, as the item tabs
    read them: the item, how many, and the answer to its option where it
    declares one.

    Beside the v1 slots `_extras_summary` produces rather than instead of them:
    a rental is both a name in `weapon_rentals`, which an organizer amends, and
    a row on the Rentals tab. The categories a registration selected nothing in
    are absent, so a tab's population is the rows holding its key.
    """
    by_category: dict[str, list[dict]] = defaultdict(list)
    for selection in registration.extra_selections:
        by_category[selection.item.category.value].append(
            {
                # the item it is a selection of, by identity: the summary counts
                # per offered item, and two items may share a name
                "item_id": selection.item.id,
                "name": selection.item.name,
                "qty": selection.qty,
                "option": selection.option_value,
            }
        )
    return dict(by_category)


def rating_lookup(session: Session, tournament: Tournament) -> RatingLookup:
    """What the latest snapshot holds for an HR ID, per discipline slug — for
    `rules.replay` to reseed a row a rule has bound to another profile."""
    _taken_at, snapshot_ratings = hr_sync.latest_ratings(session, tournament)
    return lambda hr_id: _rating_maps(tournament, snapshot_ratings, hr_id)


def _rating_maps(
    tournament: Tournament,
    ratings: dict[tuple[int, str], HRRating],
    hr_id: int | None,
) -> RatingMaps:
    """What HEMA Ratings currently says about one fencer, per discipline slug.

    Keyed by slug rather than by taxonomy code because that is what every
    reader of the row holds: tiers of one weapon share a fetched rating
    (spec hr-integration, Ratings snapshots) and each carries it under its own
    slug, so an organizer correcting one tier does not move the other. A
    discipline the snapshot has nothing for is absent from the maps rather than
    present as null — the export states the absence itself, from the missing
    key.

    Every discipline the tournament offers, team disciplines among them: a team
    discipline derives a taxonomy code the way an individual one does, and what
    its category rates is its fighters (spec team-disciplines, A team discipline
    carries a rating category for its fighters). A team carries no rating of its
    own and nothing here computes one — these are the ratings of the fighter
    whose row this is.

    `inactive` lists the slugs whose fetched page states a rating and no rank,
    which is how HEMA Ratings shows a fencer who has not competed for 24 months
    (spec export-tables, An inactive fencer's rank reads as inactive). Decided
    on the fetched figures, so a typed rating never makes a fencer inactive.
    """
    if hr_id is None:
        return RatingMaps({}, {}, [])
    rating_by_slug: dict[str, float | None] = {}
    rank_by_slug: dict[str, int | None] = {}
    inactive: list[str] = []
    for discipline in tournament.disciplines:
        found = ratings.get((hr_id, discipline.taxonomy_code))
        if found is None:
            continue
        rating_by_slug[discipline.slug] = found.rating
        rank_by_slug[discipline.slug] = found.rank
        if found.rating is not None and found.rank is None:
            inactive.append(discipline.slug)
    return RatingMaps(rating_by_slug, rank_by_slug, inactive)


def _wall_clock(value: object, zone: datetime.tzinfo) -> str | None:
    """A registration moment as the wall clock the table shows it as, in a form
    two rows can be compared by.

    An in-app registration states an instant with a zone and is read in the
    tournament's own; an imported row states whatever clock its file did and is
    shown unshifted (spec etl-console, Registration moment in the fencer table).
    Comparing them raw would rank the two kinds against different frames. A
    moment the parser produced that does not read as one is treated as absent —
    it sorts with the rows that state none, rather than somewhere arbitrary.
    """
    if not isinstance(value, str) or not value:
        return None
    try:
        moment = datetime.datetime.fromisoformat(value)
    except ValueError:
        return None
    if moment.tzinfo is not None:
        moment = moment.astimezone(zone).replace(tzinfo=None)
    return moment.isoformat()


def _instant(moment: datetime.datetime) -> str:
    """A stored instant as the row states it: with its zone, so the console
    reads it in the tournament's own. Every such column holds UTC, and SQLite
    hands it back without the zone — stated bare, it would be read as a wall
    clock and shown unshifted, as an imported row's stamp is."""
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=datetime.UTC)
    return moment.isoformat()


def _display_order(
    rows: dict[str, Row],
    zone: datetime.tzinfo,
    places: dict[str, tuple[float, int, int]] | None = None,
) -> dict[str, Row]:
    """Every population interleaved by registration moment, earliest first;
    rows stating none after them, in the order they were numbered — which for
    an imported batch is the order of its file.

    `places` overrides the tiebreak for the rows that need one of their own:
    a member row takes the moment of the team's registration, so a whole team
    shares one moment and the number a member happens to carry would scatter the
    roster. Its place is `(the entering registration's number, the team, the
    member's place in the roster)` — the team stands under the row of the
    registration that entered it, and its members stand in roster order (spec
    etl-console, Order of the fencer list).
    """
    places = places or {}

    def key(row: Row) -> tuple:
        moment = _wall_clock(row.get("registered_at"), zone)
        number = row.get("number")
        # an unnumbered row cannot jump ahead of numbered ones on the tiebreak
        rank = number if number is not None else float("inf")
        place = places.get(row["id"], (rank, 0, 0))
        return (moment is None, moment or "", *place, row["id"])

    return {row["id"]: row for row in sorted(rows.values(), key=key)}


def _evidence(index: HRIndex | None, hr_id: int | None, payload: dict | None = None) -> Row:
    """The evidence register: what HEMA Ratings holds for this id.

    Every row carries the three fields, empty where there is no id or the index
    does not know it — an absence is stated, not omitted (spec etl-console, The
    ledger idiom).

    The index is authoritative. A stored match payload answers only where the
    index cannot, and only for the name and the club: its `nationality` is the
    registration's own where the registration had one, so carrying it here
    would show the claim register's value back as though the profile had
    confirmed it.
    """
    profile = index.get(hr_id) if index is not None and hr_id is not None else None
    if profile is not None:
        return evidence_fields(profile)
    if payload is not None:
        return {
            "hr_name": payload.get("matched_name"),
            "hr_nationality": None,
            "hr_club": payload.get("matched_club"),
        }
    return evidence_fields(None)


def _hr_proposal(
    session: Session, tournament: Tournament, index, name, club, nationality, hr_id
) -> tuple[int | None, dict | None, str]:
    """A row's standing HEMA Ratings match: the id it is bound to or proposed,
    the evidence payload behind a proposal, and the verdict to show.

    A fencer-provided hr_id is a verdict at birth. A cached match binds its id
    and fills the evidence register, and nothing else: the name, club and
    nationality on the row stay the fencer's words until an organizer reaches a
    verdict, or the review has nothing to compare against (spec etl-console,
    The ledger idiom).

    Shared with the registration branch of `base_rows`, because a registration
    issued for a fencer-list row stands in that row's place and has to show what
    the row showed. Issuing binds only a confirmed match, so an unratified
    proposal would otherwise vanish the moment the roster became billable —
    taking with it the only surface that could ratify it.
    """
    if hr_id is not None:
        return hr_id, None, "confirmed"
    if not name:
        return None, None, "unknown"
    match = importer.get_decision(
        session, tournament, "hr_match", hr_match.identity_key(name, club)
    )
    if match is None:
        return None, None, "unknown"
    if match.payload.get("hr_id") is None:
        return None, None, "none_found"
    payload = match.payload
    proposed = payload["hr_id"]
    return proposed, payload, hr_match.derive_tier(name, nationality, proposed, index)


def _add_source_rows(rows: dict[str, Row], source: dict[str, Row]) -> None:
    """Add the rows nothing has issued yet, and carry what the parser doubted
    onto the ones something has.

    A registration issued for a fencer-list row takes that row's id and stands
    in its place, so without this the source row is computed and thrown away —
    and with it every problem the parser recorded. What was doubtful about a row
    does not stop being true because the row became billable: an organizer who
    imported a roster with an unreadable email would otherwise lose the flag at
    the moment they load a statement, which is before they have read it.

    Only the problems come across. Everything else about an issued row is the
    registration's to state, and the registration is what the reader is looking
    at."""
    for row_id, row in source.items():
        if row_id in rows:
            rows[row_id]["problems"] = row["problems"]
        else:
            rows[row_id] = row


def _member_row(
    member: TeamMember,
    team: Team,
    moment: str,
    ratings: RatingMaps,
    hr: tuple[int | None, dict | None, str],
    index: HRIndex | None,
) -> Row:
    """One member of a team's roster as a row of the fencer list.

    It carries what a fighter has — a name, nationality, club, the identifier
    claimed for it with the evidence and verdict standing against that claim,
    the team it fights for and that team's discipline — and states a contract's
    facts as absent: no variable symbol, total, balance, payment state, expiry,
    seat or queue place, since a member holds no registration (spec etl-console,
    The fencer list is the tournament's start field).

    The absences are the ones an imported row already states, cell for cell, so
    no new empty-cell idiom is invented: `vs` and `total_amount` null, `paid`
    false, no `outstanding_amount` key at all (design D1).
    """
    hr_id, payload, verdict = hr
    return {
        "id": f"mem:{member.id}",
        "name": member.name,
        "reg_name": None,
        "nationality": member.nationality,
        "club": member.club,
        "hr_id": hr_id,
        **_evidence(index, hr_id, payload),
        "match_verdict": verdict,
        # a roster records no address: a member is a name on somebody else's
        # contract, and what Squire has to say about that contract it says to
        # the fencer who entered it
        "email": None,
        # the discipline a member fights is its team's, stated by the team cell;
        # `disciplines` is what a row entered, and a member entered nothing
        "disciplines": [],
        "substitute_for": [],
        "queued_since": {},
        "conditional": [],
        # the one team this member fights for — its place in the tournament
        # (spec etl-console, The teams a row entered)
        "teams": [{"name": team.name, "discipline": team.discipline.slug}],
        "ratings": ratings.ratings,
        "ranks": ratings.ranks,
        "inactive": ratings.inactive,
        "extras": {},
        # a fourth population, named so that every reader selecting by state
        # keeps its own: issuing and deduplication take "imported" and "manual"
        # and a member row is neither (`source_rows`)
        "state": "member",
        # a fighter, not a contract: the list states it and the phases that work
        # money do not
        "fights": True,
        "registration_id": None,
        "vs": None,
        "paid": False,
        "settled_by_hand": False,
        "settled_by_hand_reason": None,
        "waived_amount": None,
        # the moment the team entered, shared by the whole roster
        "registered_at": moment,
        "total_amount": None,
        "expires_at": None,
        "paid_at": None,
        "weapon_rentals": [],
        "unpriced_rentals": [],
        "afterparty": False,
        "aftersparring": False,
        "notes": None,
        "problems": None,
        "_deleted": False,
    }


# The reasons `matching` flags a payment with because the reservation it names
# had already expired: outside the grace period, or into a discipline that has
# filled since. The money awaiting the organizer's reinstate-or-refund decision
# (spec payments, Payments arriving after expiry).
LATE_REASONS = ("expired_outside_grace", "expired_seat_taken")


def _late_flagged_by_vs(
    session: Session, tournament: Tournament
) -> dict[int, list[BankTransaction]]:
    """The tournament's payments flagged as arriving after expiry and still
    holding no live credit, by the VS they name, most recent first.

    Resolved by `matching.effective_vs`, the resolution the reinstate action
    uses, so a row's late stamp leads to exactly the payments on which that
    action is offered (design mark-late-payments D2). One read per projection,
    normally returning nothing."""
    live_credit = (
        select(PaymentCredit.id)
        .where(
            PaymentCredit.tournament_id == tournament.id,
            PaymentCredit.source_kind == CreditSource.BANK_TRANSACTION,
            PaymentCredit.source_id == BankTransaction.id,
            PaymentCredit.reversed_at.is_(None),
        )
        .exists()
    )
    flagged = session.scalars(
        select(BankTransaction)
        .where(
            BankTransaction.tournament_id == tournament.id,
            BankTransaction.status == "flagged",
            BankTransaction.status_reason.in_(LATE_REASONS),
            ~live_credit,
        )
        .order_by(BankTransaction.date.desc(), BankTransaction.id.desc())
    ).all()
    by_vs: dict[int, list[BankTransaction]] = defaultdict(list)
    for transaction in flagged:
        vs = matching.effective_vs(transaction)
        if vs is not None:
            by_vs[vs].append(transaction)
    return by_vs


def _late_payment(
    registration: Registration,
    expiry_held: tuple[int, Currency] | None,
    late_flagged: dict[int, list[BankTransaction]],
) -> dict[str, object] | None:
    """Where the money standing against an expired registration lies, so the
    registration table can mark the row late and lead to it (spec
    payments-console, An expired registration holding money is marked late).

    A flagged payment wins over held credit: it is the one awaiting a decision.
    Held credit points at its latest live entry, the one most likely to be the
    question (design mark-late-payments D3)."""
    flagged = late_flagged.get(registration.vs, []) if registration.vs is not None else []
    newest = flagged[0] if flagged else None
    if newest is not None:
        return {
            "table": "uncredited",
            "key": str(newest.id),
            "amount": _money(newest.amount_cents),
            "currency": newest.currency.upper(),
            "day": newest.date.isoformat(),
            "count": len(flagged),
        }
    credits = registration.live_credits
    latest = credits[-1] if credits else None
    if latest is None or expiry_held is None:
        return None
    return {
        "table": "credited",
        "key": f"{latest.source_kind.value}-{latest.source_id}",
        "amount": _money(expiry_held[0]),
        "currency": str(expiry_held[1]),
        # the expiry day is the row's own `expires_at`, read in the
        # tournament's zone by the console as everywhere else
        "day": None,
        "count": 1,
    }


def base_rows(
    session: Session, tournament: Tournament, index: HRIndex | None = None
) -> dict[str, Row]:
    # The evidence register needs the fighters index. Callers holding the
    # request's own index pass it, so a test's stub reaches the rows; the rest
    # get the deployment's (spec etl-console, The ledger idiom).
    if index is None:
        index = DbHRIndex(session)
    # One read of the latest snapshot for the whole projection. Ratings are
    # seeded on every phase, not only Export: a rating some phases have and
    # others do not is worse to reason about than one extra indexed read
    # (design export-tables, Risks).
    _taken_at, snapshot_ratings = hr_sync.latest_ratings(session, tournament)
    registrations = session.scalars(
        select(Registration)
        .where(
            Registration.tournament_id == tournament.id,
            Registration.state != RegistrationState.CANCELLED,
        )
        .options(
            selectinload(Registration.fencer),
            selectinload(Registration.entries),
            selectinload(Registration.extra_selections).selectinload(RegistrationExtra.item),
            selectinload(Registration.teams).selectinload(Team.discipline),
            selectinload(Registration.teams).selectinload(Team.members),
        )
        .order_by(Registration.registered_at)
    ).all()

    held = matching.held_symbols(session, tournament)
    late_flagged = _late_flagged_by_vs(session, tournament)

    rows: dict[str, Row] = {}
    # (the row id of the registration that entered the team, the team, the
    # member): collected while the registrations are read and projected below,
    # once the registration rows exist to anchor each roster to.
    rostered: list[tuple[str, Team, TeamMember]] = []
    for registration in registrations:
        # A registration issued for a fencer-list row stands in that row's
        # place, under the row's own id: the fencer keeps the fixed number the
        # row was born with (spec etl-console, Fixed fencer number), and the
        # list shows them once rather than once as a row and once as a
        # registration. The source rows below are added with `setdefault`, so
        # claiming the id here is what removes the duplicate.
        row_id = registration.source_row_id or f"reg:{registration.id}"
        # A registration issued for a fencer-list row keeps the row's standing
        # match proposal. Issuing binds only a confirmed one, so without this a
        # roster matched but not yet ratified reads as wholly unmatched the
        # moment it becomes billable — and the proposals are unreachable, since
        # ratifying happens on this table.
        row_hr_id, row_hr_payload, row_verdict = _hr_proposal(
            session,
            tournament,
            index,
            registration.fencer.display_name,
            registration.fencer.club,
            registration.fencer.nationality,
            registration.fencer.hr_id,
        )
        extra_rentals, extra_afterparty = _extras_summary(registration)
        row_rating_maps = _rating_maps(tournament, snapshot_ratings, row_hr_id)
        row_extras = _extras_by_category(registration)
        balance, balance_currency = registration.balance_cents(tournament)
        # What a waiver forgave, where money had already arrived against the
        # price. A waiver owes nothing, so `balance` is zero on such a row and
        # cannot say how much was written off; the console states the figure
        # rather than the bare word wherever a payment stands behind it (owner
        # decision, 2026-09-06). Null where nothing was credited — the whole
        # price was forgiven, and the cell says so in words.
        remaining, _lane = registration.remaining_cents(tournament)
        credited = registration.credited_in("eur" if balance_currency == Currency.EUR else "local")
        # the day the money that settled this registration arrived, derived
        # from the credit that completed the balance rather than stamped on the
        # registration when it did
        settled_on = ledger.paid_at(registration, tournament)
        waived = _money(remaining) if registration.waived and credited else None
        # money a lapsed reservation still holds: the scheduler recorded it as
        # an expiry holding a payment, and the console states it on the row so
        # the organizer tells it from an ordinary expiry (spec payments, Expiry
        # holding money is recorded distinctly). The balance's own lane first,
        # the other where only it was paid into
        expiry_held: tuple[int, Currency] | None = None
        if registration.state is RegistrationState.EXPIRED:
            for lane, currency in (
                ("local", tournament.local_currency),
                ("eur", Currency.EUR),
            ):
                cents = registration.credited_in(lane)
                if cents and (expiry_held is None or currency == balance_currency):
                    expiry_held = (cents, currency)
        rows[row_id] = {
            "id": row_id,
            "name": registration.fencer.display_name,
            "reg_name": None,
            "nationality": registration.fencer.nationality,
            "club": registration.fencer.club,
            "hr_id": row_hr_id,
            **_evidence(index, row_hr_id, row_hr_payload),
            "match_verdict": row_verdict,
            # the seat's own address where it carries one, the account
            # holder's otherwise — the same order every message about this
            # registration is addressed in (`emails.recipient`)
            "email": registration.contact_email or registration.fencer.email,
            "disciplines": [e.discipline.slug for e in registration.entries if not e.is_substitute],
            # the teams this registration entered, each with the discipline it
            # was entered into — what the fencer list's team column states
            # (spec etl-console, The teams a row entered). Never the rosters
            # this fencer is named on: a member is a name local to someone
            # else's team and not an identity (design team-disciplines D4).
            # Ordered by id, which is entry order; the relationship declares no
            # order of its own.
            "teams": [
                {"name": team.name, "discipline": team.discipline.slug}
                for team in sorted(registration.teams, key=lambda team: team.id)
            ],
            "substitute_for": [e.discipline.slug for e in registration.entries if e.is_substitute],
            # the participation condition: disciplines attended only together
            "conditional": [e.discipline.slug for e in registration.entries if e.conditional],
            # a payment sent from the queue that is held for the organizer
            "payment_held": registration.vs is not None and registration.vs in held,
            # each queued placement's queue moment, which orders the rows below
            # a discipline tab's line (spec seating-queue, export-tables)
            "queued_since": {
                e.discipline.slug: _instant(e.queued_since)
                for e in registration.entries
                if e.is_substitute
            },
            # what HEMA Ratings says, per discipline slug, before a correction.
            # An organizer's typed rating is a rule replayed over this map, so
            # a refresh reseeds it and the correction is written again on top
            # (design export-tables D2)
            "ratings": row_rating_maps.ratings,
            "ranks": row_rating_maps.ranks,
            # the slugs whose fetched page states a rating and no rank: the rank
            # cell reads "inactive" rather than empty (design
            # check-qualification-criteria D3)
            "inactive": row_rating_maps.inactive,
            # what the fencer bought, per extra-item category, for the tabs
            # that list one category each (spec export-tables, Each tab states
            # its own columns and order)
            "extras": row_extras,
            # composed from the lifecycle and the settled derivation rather
            # than read off a column: `paid` left the stored enum, and this is
            # where the four values a reader knows are put back together
            # (`Registration.wire_state`)
            "state": registration.wire_state,
            # Whether this row is a fighter. A registration whose whole content
            # is team entries holds none: entering a team is not fighting, and
            # the roster's prefill marks no role (spec team-disciplines). Such a
            # row is not on the fencer list and is fully present where its
            # agenda is — Teams, Payments and the Queue (spec etl-console, The
            # fencer list is the tournament's start field). A registration that
            # entered no team at all is a fighter whatever it bought: an event's
            # registration names no discipline and is still a person coming.
            "fights": bool(registration.entries) or not registration.teams,
            # the registration behind this row, where one is behind it. The row
            # id cannot stand in: an issued registration takes its source row's
            # id, so `reg:<id>` is only sometimes the shape (see above). Read by
            # the settled mark, which addresses the registration itself
            "registration_id": registration.id,
            # a guest's registration, managed through a mailed link: the
            # console offers to send that link again (spec guest-registration)
            "guest": registration.manage_key_generation is not None,
            "vs": registration.vs,
            "paid": registration.settled,
            # settled with nothing passing through Squire, and why. Carried as
            # a row value rather than deduced from a paid state with empty
            # credits, which a waiver holding a recorded payment defeats
            # (design add-manual-payment-entry D4). The outstanding column
            # reads it and states the balance as waived rather than owed
            "settled_by_hand": registration.waived,
            "settled_by_hand_reason": registration.waiver_reason,
            # what the waiver forgave, where it forgave only part; null where
            # it forgave the whole price
            "waived_amount": waived,
            "registered_at": _instant(registration.registered_at),
            "total_amount": registration.total_amount,
            # what is still owed, as a decimal string exactly as
            # RegistrationOut states it — the same quantity, so the same shape.
            # A row value, not a panel: it reruns, sorts and exports with the
            # rest of the table (design add-payments-console-ui D5).
            #
            # One figure and the currency it is in, decided by
            # `balance_cents`: the two currency lanes are alternative prices,
            # and the row used to carry both as though the second were a
            # conversion of the first.
            "outstanding_amount": _money(balance),
            "outstanding_currency": balance_currency,
            "expires_at": _instant(registration.expires_at) if registration.expires_at else None,
            "held_amount": _money(expiry_held[0]) if expiry_held else None,
            "held_currency": expiry_held[1] if expiry_held else None,
            "late_payment": (
                _late_payment(registration, expiry_held, late_flagged)
                if registration.state is RegistrationState.EXPIRED
                else None
            ),
            "paid_at": settled_on.isoformat() if settled_on else None,
            "weapon_rentals": registration.weapon_rentals or extra_rentals,
            # of those, the ones this tournament lends nothing by that name and
            # therefore billed nothing for. Stated on the row, because a total
            # that is quietly short is not something an organizer can find
            "unpriced_rentals": pricing.unpriced_rentals(
                tournament, registration.weapon_rentals or []
            ),
            "afterparty": registration.afterparty or extra_afterparty,
            "aftersparring": registration.aftersparring,
            "notes": registration.notes,
            "problems": None,
            "_deleted": False,
        }
        # The fighters of every team this registration entered. They hold no
        # registration of their own, which is why they are rows: without them
        # the list would state eighteen contracts for sixty-seven fighters
        # (spec etl-console, The fencer list is the tournament's start field).
        # Teams in entry order, as the team column reads them. Only a team
        # that will fight puts its fighters here: an expired registration's
        # row stays, stating its state, but its teams fight nobody, and their
        # rosters are read in the Teams and Queue phases instead (spec
        # etl-console, The fencer list is the tournament's start field). A
        # registration reinstated by a late payment brings them back under the
        # numbers they already hold.
        if registration.state is not RegistrationState.RESERVED:
            continue
        for team in sorted(registration.teams, key=lambda team: team.id):
            rostered += [(row_id, team, member) for member in team.members]
    for entry_row_id, team, member in rostered:
        member_hr = _hr_proposal(
            session,
            tournament,
            index,
            member.name,
            member.club,
            member.nationality,
            member.hr_id,
        )
        rows[f"mem:{member.id}"] = _member_row(
            member,
            team,
            # the team's own moment, which is its registration's: a member has
            # none of its own that means anything, and the instant it was typed
            # in would scatter a team across the list (design D2)
            rows[entry_row_id]["registered_at"],
            _rating_maps(tournament, snapshot_ratings, member_hr[0]),
            member_hr,
            index,
        )
    # A source row that has been issued a registration is already present
    # above, as that registration, and must not be drawn a second time as the
    # row it came from
    # A source row whose registration was cancelled stays out as well. The
    # registration stood in the row's place under the row's own id, and the
    # cancelled one is not drawn above, so without this the row would return
    # as unissued and the next intake pass would recreate the person just
    # cancelled (spec imported-registrations, A cancelled issued registration
    # keeps its row out)
    withdrawn = set(
        session.scalars(
            select(Registration.source_row_id).where(
                Registration.tournament_id == tournament.id,
                Registration.state == RegistrationState.CANCELLED,
                Registration.source_row_id.is_not(None),
            )
        )
    )
    for source in (
        _imported_rows(session, tournament, index),
        _manual_rows(session, tournament, index),
    ):
        # a snapshot asks for every identifier the fencer list carries, a source
        # row's included, so what it found is read for them too (spec
        # hr-integration, Ratings snapshots)
        for row in source.values():
            row["ratings"], row["ranks"], row["inactive"] = _rating_maps(
                tournament, snapshot_ratings, row["hr_id"]
            )
        _add_source_rows(rows, {k: v for k, v in source.items() if k not in withdrawn})
    numbers = rownumbers.numbers_for(session, tournament)
    for row_id, row in rows.items():
        # None rather than a positional fallback: a visible gap beats a number
        # that lies (design, Allocation happens where a row is born)
        row["number"] = numbers.get(row_id)
    # A team stands where the team entered, in roster order, under the row of
    # the registration that entered it (spec etl-console, Order of the fencer
    # list). The member's own number cannot do it: a roster may be reordered
    # after its members were numbered, and a member added later would otherwise
    # sort away from the rest of its team.
    places = {
        f"mem:{member.id}": (
            number if (number := numbers.get(entry_row_id)) is not None else float("inf"),
            team.id,
            member.ordinal,
        )
        for entry_row_id, team, member in rostered
    }
    return _display_order(rows, setup.zone_for(tournament), places)


def _money(cents: int | None) -> str | None:
    """Cents to the decimal string the API states money in; None stays None,
    which is how a tournament that prices in no EUR says so."""
    if cents is None:
        return None
    return str((decimal.Decimal(cents) / 100).quantize(decimal.Decimal("0.01")))


def _resolve_discipline_slugs(tournament: Tournament, entries: list) -> tuple[list[str], list[str]]:
    """A stored parse decision's `disciplines` entries, resolved to slugs.

    New-shape entries already are slugs (design discipline-identity D7). Old
    entries — decisions stored before disciplines carried slugs — describe a
    discipline as a `{weapon, gender, material}` dict; each resolves through
    `taxonomy.taxonomy_code` to the offered disciplines sharing that
    classification: to the one when there is exactly one, and to a reported
    problem when the weapon was since split into several (design D8, Risks).
    This shim expires per row at its next re-upload, once it is reparsed into
    the new shape — it is not a permanent fork.
    """
    by_taxonomy_code: dict[str, list] = defaultdict(list)
    for d in tournament.disciplines:
        by_taxonomy_code[d.taxonomy_code].append(d)

    slugs: list[str] = []
    problems: list[str] = []
    for entry in entries:
        if isinstance(entry, str):
            slugs.append(entry)
            continue
        code = taxonomy.taxonomy_code(
            entry.get("weapon", ""), entry.get("gender", ""), entry.get("material", "")
        )
        matches = by_taxonomy_code.get(code, [])
        if len(matches) == 1:
            slugs.append(matches[0].slug)
        else:
            problems.append(
                f"legacy discipline {code!r} is ambiguous among this tournament's disciplines"
            )
    return slugs, problems


def _imported_rows(
    session: Session, tournament: Tournament, index: HRIndex | None = None
) -> dict[str, Row]:
    """Every row the tournament has imported, from every upload it was given.

    Not the latest batch alone: uploads accumulate, and a row that arrived in an
    earlier file is as much an imported row as one that arrived in the newest
    (spec etl-console, Import view of everything imported). Ordered by id, which
    is arrival — a row is taken in once, when its content first appears.
    """
    imported = session.scalars(
        select(ImportedRow)
        .where(ImportedRow.tournament_id == tournament.id)
        .options(selectinload(ImportedRow.batch))
        .order_by(ImportedRow.id)
    ).all()

    rows: dict[str, Row] = {}
    for row in imported:
        decision = importer.get_decision(session, tournament, "parse", row.key)
        record = decision.payload if decision else None
        row_id = f"imp:{row.key}"
        if record is None:
            # intake succeeded but the parse did not run (e.g. LLM unconfigured)
            rows[row_id] = _unparsed_row(row_id, row)
            continue
        disciplines, discipline_problems = _resolve_discipline_slugs(
            tournament, record.get("disciplines", [])
        )
        name = record.get("name")
        reg_name = record.get("reg_name")
        club = record.get("club")
        nationality = record.get("nationality") or None
        hr_id = record.get("hr_id")
        hr_id, payload, verdict = _hr_proposal(
            session, tournament, index, name, club, nationality, hr_id
        )
        problems = record.get("problems")
        if discipline_problems:
            extra = "; ".join(discipline_problems)
            problems = f"{problems} | {extra}" if problems else extra
        rows[row_id] = {
            "id": row_id,
            "name": name,
            "reg_name": reg_name,
            "nationality": nationality,
            "club": club,
            "hr_id": hr_id,
            **_evidence(index, hr_id, payload),
            "match_verdict": verdict,
            "email": record.get("email"),
            "disciplines": disciplines,
            "substitute_for": [],
            "queued_since": {},
            "conditional": [],
            # a team is entered through a registration, so no source row can
            # carry one (design team-disciplines D1)
            "teams": [],
            # seeded in `base_rows`, as every row's are
            "ratings": {},
            "ranks": {},
            "inactive": [],
            "extras": {},
            "state": "imported",
            "fights": True,
            "vs": None,
            "paid": False,
            "settled_by_hand": False,
            "settled_by_hand_reason": None,
            "waived_amount": None,
            "registration_id": None,
            "registered_at": record.get("registration_time"),
            "total_amount": None,
            "expires_at": None,
            "paid_at": None,
            "weapon_rentals": record.get("borrow", []),
            # named before the row is issued anything, so the item list can be
            # put right while the row is still a row
            "unpriced_rentals": pricing.unpriced_rentals(
                tournament, record.get("borrow", []) or []
            ),
            "afterparty": record.get("after_party") == "Yes",
            "aftersparring": record.get("aftersparring") == "Yes",
            "accommodation": record.get("accommodation"),
            "notes": record.get("notes"),
            "problems": problems,
            "_source": {"file": row.batch.filename, "row": row.row_number},
            "_deleted": False,
        }
    return rows


def _unparsed_row(row_id: str, row: ImportedRow) -> Row:
    return {
        "id": row_id,
        "name": None,
        "reg_name": None,
        "nationality": None,
        "club": None,
        "hr_id": None,
        **_evidence(None, None),
        "match_verdict": "unknown",
        "email": None,
        "disciplines": [],
        "substitute_for": [],
        "queued_since": {},
        "conditional": [],
        "teams": [],
        "ratings": {},
        "ranks": {},
        "inactive": [],
        "extras": {},
        "state": "imported",
        "fights": True,
        "vs": None,
        "paid": False,
        "settled_by_hand": False,
        "settled_by_hand_reason": None,
        "waived_amount": None,
        "registration_id": None,
        "registered_at": None,
        "total_amount": None,
        "expires_at": None,
        "paid_at": None,
        "weapon_rentals": [],
        "unpriced_rentals": [],
        "afterparty": False,
        "aftersparring": False,
        "accommodation": None,
        "notes": None,
        "problems": "unparsed",
        "_source": {"file": row.batch.filename, "row": row.row_number},
        "_deleted": False,
    }


def _manual_rows(
    session: Session, tournament: Tournament, index: HRIndex | None = None
) -> dict[str, Row]:
    """The fencers the organizer entered by hand.

    Structured at birth — every field was chosen from the tournament's own
    structure — but unmatched unless the organizer supplied an hr_id, the same
    rule an imported row's fencer-provided id follows (spec etl-console, Per-row
    phase status). No `_source`: nothing here came from a file.
    """
    rows: dict[str, Row] = {}
    for row in manualrows.rows_for(session, tournament):
        rows[manualrows.row_id(row)] = _manual_row(row, index)
    return rows


def _manual_row(row: ManualRow, index: HRIndex | None = None) -> Row:
    return {
        "id": f"man:{row.id}",
        "name": row.name,
        "reg_name": None,
        "nationality": row.nationality,
        "club": row.club,
        "hr_id": row.hr_id,
        **_evidence(index, row.hr_id),
        "match_verdict": "confirmed" if row.hr_id is not None else "unknown",
        "email": row.email,
        "disciplines": list(row.disciplines),
        "substitute_for": [],
        "queued_since": {},
        "conditional": [],
        "teams": [],
        "ratings": {},
        "ranks": {},
        "inactive": [],
        "extras": {},
        "state": "manual",
        "fights": True,
        "vs": None,
        "paid": False,
        "settled_by_hand": False,
        "settled_by_hand_reason": None,
        "waived_amount": None,
        "registration_id": None,
        "registered_at": row.registered_at.isoformat(),
        "total_amount": None,
        "expires_at": None,
        "paid_at": None,
        "weapon_rentals": list(row.weapon_rentals),
        # a hand-entered row's rentals are checked against the lent items as it
        # is written (`routers.manual_api`), so none of them can be unnamed here
        "unpriced_rentals": [],
        "afterparty": row.afterparty,
        "aftersparring": False,
        "accommodation": None,
        "notes": row.notes,
        "problems": None,
        "_deleted": False,
    }


def source_rows(
    session: Session, tournament: Tournament, index: HRIndex | None = None
) -> list[Row]:
    """The rows matching, deduplication and issuing work on: the ones that
    entered unmatched. An in-app registration is HR-bound at birth and stays out
    of it; an imported row and a hand-entered one both traverse the operations
    (spec etl-console, Per-row phase status).

    Replayed, so what this returns is what the organizer sees — every manual
    edit, deletion and merge applied. Callers filter `_deleted` themselves,
    because what a deleted row means differs by caller: deduplication still has
    to see one to know it was absorbed, and issuing must not give it a
    registration.

    Selected on `state` rather than on the `imp:`/`man:` id prefix, which no
    longer distinguishes them: a registration issued for a source row takes that
    row's id, so the prefix now says where a row came from and the state says
    what it is now. A row that has become a registration has left this
    population — it has been matched, deduplicated and now billed, and handing
    it back to those operations would have them work it a second time.
    """
    from app import rules

    base = base_rows(session, tournament, index)
    replayed, _ = rules.replay(base, rules.active_rules(session, tournament))
    return [row for row in replayed.values() if row["state"] in ("imported", "manual")]


def unmatched_rows(
    session: Session, tournament: Tournament, index: HRIndex | None = None
) -> list[Row]:
    """The rows HEMA Ratings matching works on: the source rows, and every
    member of a team's roster.

    A member holds no registration and so is not HR-bound at birth the way an
    in-app registration is; the identifier the entrant typed into the roster is
    a claim, and matching is where it is answered (spec etl-console, The fencer
    list is the tournament's start field). Wider than `source_rows`, which is
    the population issuing and deduplication take: a member row is neither
    billed nor a duplicate of anything (design D4).
    """
    from app import rules

    base = base_rows(session, tournament, index)
    replayed, _ = rules.replay(base, rules.active_rules(session, tournament))
    return [row for row in replayed.values() if row["state"] in ("imported", "manual", "member")]

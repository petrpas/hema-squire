"""Canonical JSON export and restore.

The versioned document carries everything the replay architecture needs to
reconstruct the fencer table on an empty deployment: source records
(registrations, import batches), cached decisions, and the rule set. Fencers
travel by email; registration ids are remapped on restore, and rule targets
"reg:<id>" and "man:<id>" are rewritten accordingly (imp:* targets are
content-stable), as is the fencer-list row an issued registration stands in for.

Since v24 it also carries every setting that decides what Squire does with the
tournament — its mode, payment mode, deposits, deadlines and features — so a
restored tournament behaves as the exported one did once it is published again.
A document older than that states no mode and restores manual, so nothing it
restores can start a clock nobody decided on (design export-tournament-settings
D2).

Since v25 each discipline carries its qualification conditions in order, and
the tournament its qualification feature. A restore accepts them only as a
discipline save would (`qualification.validate`); an older document restores
with none and with the feature off (design add-qualification-criteria D9).

Since v26 the tournament carries its exclusive pairs of individual disciplines,
as slug pairs. A restore accepts them only as a save of the pairs would
(`exclusivity.replace`); an older document restores with the pairs the seed
names, which is what the migration wrote for every tournament existing then
(design add-discipline-exclusivity D8).

Since v28 each extra item carries whether its attendees are listed publicly; an
older document restores every item listed, as it was before there was a choice.

What stays behind, by design: password hashes; the logo and the cover photo,
which the organizer uploads again; and what belongs to the deployment rather
than the tournament — the owner, the publication moment and author, the
cancellation moment, the bank feed token, the export destination, the
retention stamp, and the generation of guest links, so an old manage link does
not open the restored registration.
"""

import datetime
import decimal
from typing import Any

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app import exclusivity, qualification, rownumbers, taxonomy
from app.constraints import DEFAULT_TIMEZONE
from app.hr_index import country_code
from app.models import (
    BankTransaction,
    BoardPublication,
    BoardSource,
    CreditSource,
    CriterionBound,
    CriterionKind,
    Discipline,
    DisciplineCriterion,
    DisciplineKind,
    DiscountCode,
    ExtraItem,
    Fencer,
    ImportBatch,
    ImportDecision,
    ImportedRow,
    ManualPayment,
    ManualRow,
    PaymentCredit,
    PaymentWaiver,
    Registration,
    RegistrationDiscipline,
    RegistrationExtra,
    RegistrationsKeptBy,
    RosterChange,
    RosterChangeKind,
    Rule,
    SheetRowNumber,
    Team,
    TeamMember,
    Tournament,
    TournamentOrganizer,
)
from app.routers.tournaments import _lowest_free_series

SCHEMA_VERSION = 28

_TOURNAMENT_FIELDS = [
    "slug",
    "display_name",
    "date",
    "language",
    "reservation_validity_days",
    "reminder_day",
    "amount_tolerance_percent",
    "refundable_until",
    "bank_account",
    "early_bird_until",
    "weapon_rental_fee",
    "weapon_rental_fee_early",
    "afterparty_fee",
    "afterparty_fee_early",
    "city",
    "address",
    "description",
    "qualification_open",
    "qualification_criteria",
    "registration_instructions",
    "local_currency",
    "eur_payments_enabled",
    "eur_rate",
    "organizers",
    "discounts",
    "registration_opens",
    "registration_opens_time",
    "registration_closes",
    "timezone",
    "vs_year",
    "vs_series",
    "vs_next_seq",
    "team_composition_deadline",
    # v17: whether paying substitutes take free places (off before it existed)
    "queue_payment_seats",
    # v19: the account's holder, which a EUR code names (absent before: none)
    "bank_account_holder",
    # v24: the settings that decide what Squire does with the tournament. A
    # document before it states none of them; it restores manual and every
    # other one takes the value a new tournament takes (_V23_TOURNAMENT_DEFAULTS)
    "registrations_kept_by",
    "payment_mode",
    "deposit_amount",
    "deposit_amount_eur",
    "seating_deadline",
    "seating_settled_at",
    "amendments_close",
    "expiry_grace_hours",
    "external_registration_url",
    "feature_payments",
    "feature_teams",
    "feature_extras",
    "feature_schedule",
    # v25: whether the disciplines' qualification conditions are in force
    # (absent before: off, which every tournament then was)
    "feature_qualification",
    "subtitle",
    "short_code",
    "logo_tint",
    "cover_tint",
    "hr_category_map",
]

# v24: a document written before the mode travelled cannot say whether Squire
# kept the tournament's registrations. It restores as one the organizer keeps:
# no lifecycle runs against it, no lifecycle mail goes out, and the
# completeness rule refuses to publish it until it is given an external
# registration address, which is the decision about its mode it could not state
_V23_TOURNAMENT_DEFAULTS = {"registrations_kept_by": RegistrationsKeptBy.ORGANIZER.value}

# v6 addition, defaulted when restoring an older file so a v1-v5 export lands
# with no composition deadline (design team-disciplines D8)
_V6_TOURNAMENT_DEFAULTS = {"team_composition_deadline": None}

# v8 additions. A v1-v7 export carries no opening time — it was written when
# the only opening moment was the start of a day — and no zone, so it lands
# with the default one, exactly as the migration backfilled the tournaments
# that file was taken from (change add-registration-open-time)
_V7_TOURNAMENT_DEFAULTS = {
    "registration_opens_time": None,
    "timezone": DEFAULT_TIMEZONE,
}

# v3 additions, defaulted when restoring an older file so a v1/v2 export lands
# as the CZK, EUR-off, option-less tournament it was
_V3_TOURNAMENT_DEFAULTS = {
    "registration_instructions": None,
    "local_currency": "CZK",
    "eur_payments_enabled": False,
    "eur_rate": None,
}

# an account's fields as the document carries them; `deleted_at` travels
# beside them in its own encoding
_FENCER_FIELDS = ["email", "display_name", "hr_id", "nationality", "club"]

_REGISTRATION_FIELDS = [
    "registered_at",
    "state",
    "vs",
    "total_amount",
    "total_eur",
    "expires_at",
    "reminded_at",
    "cancelled_at",
    "refundable",
    "refund_state",
    "weapon_rentals",
    "afterparty",
    "aftersparring",
    "accommodation",
    "notes",
    # v17: the stored claim, null before it existed
    "claim_total",
    "claim_total_eur",
    # v20: whether a discount code covered the total (absent before: none did)
    "code_covered",
    # v24: dormancy by origin, the row an issued registration stands in for,
    # and the seat's own address (absent before: clocks ran, no row, none)
    "clocks_dormant",
    "source_row_id",
    "contact_email",
]

# A payment the organizer recorded by hand. Removed ones are not exported:
# what the document reconstructs is the state, and a reversed payment credits
# nothing (spec data-export). The credited counters travel with the
# registration, so a restore must not replay these as fresh credits on top of
# them.
_MANUAL_PAYMENT_FIELDS = [
    "amount_cents",
    "currency",
    "received_on",
    "method",
    "note",
    "recorded_by",
    "created_at",
]

# One credit, as the journal holds it. Carried since v14, when the credited
# counters stopped existing: what a registration has been credited is the sum
# of these, so a document without them restores a tournament in which nobody
# has paid. `source_ref` is resolved on restore the way every other reference
# is; a credit whose source did not travel is not restored, because a credit
# that cannot say where it came from is the one thing the journal forbids.
_CREDIT_FIELDS = [
    "amount_cents",
    "currency",
    "value_date",
    "origin",
    "created_at",
    "reversed_at",
    "reversed_by",
    "reversed_reason",
]

# One waiver. Carried since v14 in place of the two fields on the registration:
# the paid state may stand on nothing but a person's word, and a document
# restoring that state without its cause would leave a registration nobody can
# explain, correct or reverse.
_WAIVER_FIELDS = [
    "reason",
    "granted_by",
    "created_at",
    "revoked_at",
    "revoked_by",
]

_TRANSACTION_FIELDS = [
    "external_id",
    "source",
    "date",
    "amount_cents",
    "currency",
    "vs",
    "message",
    "payer_name",
    "payer_account",
    "status",
    "status_reason",
]


_MANUAL_ROW_FIELDS = [
    "name",
    "nationality",
    "club",
    "hr_id",
    "email",
    "registered_at",
    "disciplines",
    "weapon_rentals",
    "afterparty",
    "notes",
    "created_at",
]


def _author_email(session: Session, fencer_id: int) -> str | None:
    author = session.get(Fencer, fencer_id)
    return author.email if author else None


def _plain(value: Any) -> Any:
    if isinstance(value, datetime.datetime | datetime.date):
        return value.isoformat()
    if hasattr(value, "value"):  # StrEnum
        return value.value
    # exchange rates are Decimal; a string keeps the exact value through JSON
    if isinstance(value, decimal.Decimal):
        return str(value)
    return value


def _record(obj: Any, fields: list[str]) -> dict:
    return {field: _plain(getattr(obj, field)) for field in fields}


def export_tournament(session: Session, tournament: Tournament) -> dict:
    registrations = session.scalars(
        select(Registration)
        .where(Registration.tournament_id == tournament.id)
        .options(
            selectinload(Registration.fencer),
            selectinload(Registration.entries),
            selectinload(Registration.extra_selections).selectinload(RegistrationExtra.item),
            selectinload(Registration.teams).selectinload(Team.discipline),
            selectinload(Registration.teams).selectinload(Team.members),
            selectinload(Registration.teams).selectinload(Team.removed_members),
        )
        .order_by(Registration.id)
    ).all()
    # v22: the roster log, so a restore does not quietly erase a roster's
    # history (design roster-identity-and-history D5)
    roster_changes: dict[int, list[RosterChange]] = {}
    for change in session.scalars(
        select(RosterChange)
        .join(Team, Team.id == RosterChange.team_id)
        .where(Team.tournament_id == tournament.id)
        .order_by(RosterChange.id)
    ).all():
        roster_changes.setdefault(change.team_id, []).append(change)
    transactions = session.scalars(
        select(BankTransaction)
        .where(BankTransaction.tournament_id == tournament.id)
        .order_by(BankTransaction.id)
    ).all()
    credits = session.scalars(
        select(PaymentCredit)
        .where(PaymentCredit.tournament_id == tournament.id)
        .order_by(PaymentCredit.id)
    ).all()
    waivers = session.scalars(
        select(PaymentWaiver)
        .where(PaymentWaiver.tournament_id == tournament.id)
        .order_by(PaymentWaiver.id)
    ).all()
    manual_payments = session.scalars(
        select(ManualPayment)
        .where(
            ManualPayment.tournament_id == tournament.id,
            ManualPayment.removed_at.is_(None),
        )
        .order_by(ManualPayment.id)
    ).all()
    batches = session.scalars(
        select(ImportBatch)
        .where(ImportBatch.tournament_id == tournament.id)
        .order_by(ImportBatch.id)
    ).all()
    rows = session.scalars(
        select(ImportedRow)
        .where(ImportedRow.tournament_id == tournament.id)
        .order_by(ImportedRow.id)
    ).all()
    manual = session.scalars(
        select(ManualRow).where(ManualRow.tournament_id == tournament.id).order_by(ManualRow.id)
    ).all()
    decisions = session.scalars(
        select(ImportDecision)
        .where(ImportDecision.tournament_id == tournament.id)
        .order_by(ImportDecision.id)
    ).all()
    rules = session.scalars(
        select(Rule)
        .where(Rule.tournament_id == tournament.id, Rule.deleted_at.is_(None))
        .options(selectinload(Rule.author))
        .order_by(Rule.id)
    ).all()
    board_sources = session.scalars(
        select(BoardSource)
        .where(BoardSource.tournament_id == tournament.id)
        .options(selectinload(BoardSource.loader))
        .order_by(BoardSource.id)
    ).all()
    board_publications = session.scalars(
        select(BoardPublication)
        .where(BoardPublication.tournament_id == tournament.id)
        .options(
            selectinload(BoardPublication.publisher), selectinload(BoardPublication.withdrawer)
        )
        .order_by(BoardPublication.id)
    ).all()
    slug_by_id = {d.id: d.slug for d in tournament.disciplines}

    row_numbers = session.scalars(
        select(SheetRowNumber)
        .where(SheetRowNumber.tournament_id == tournament.id)
        .order_by(SheetRowNumber.number)
    ).all()

    # keyed by id, not by address. A fencer record the organizer enrolled may
    # hold no address at all (spec `fencer-accounts`), and a dictionary keyed on
    # one would collapse every such record onto a single `None` — exporting one
    # fencer where the tournament has three, and pointing every one of their
    # registrations at whichever survived. Schema 12 carries `ref` for exactly
    # this; `email` stays in the payload because it is worth reading.
    fencers = {r.fencer.id: r.fencer for r in registrations}
    # an organizer who edited a roster is an actor of this tournament's history
    # without being an entrant of it, so the document has to carry them too
    for entries in roster_changes.values():
        for change in entries:
            fencers.setdefault(change.actor.id, change.actor)
    for registration in registrations:
        for team in registration.teams:
            for gone in team.removed_members:
                if gone.removed_by is not None:
                    fencers.setdefault(gone.removed_by.id, gone.removed_by)
    reg_by_id = {r.id: r for r in registrations}

    return {
        "schema_version": SCHEMA_VERSION,
        "exported_at": datetime.datetime.now(datetime.UTC).isoformat(),
        "tournament": _record(tournament, _TOURNAMENT_FIELDS),
        "disciplines": [
            _record(
                d,
                [
                    "slug",
                    "name",
                    "weapon",
                    "gender",
                    "material",
                    "kind",
                    "team_min",
                    "team_max",
                    "capacity",
                    "fee",
                    "fee_early",
                    "fee_eur",
                    "fee_early_eur",
                ],
            )
            # v25: the stored conditions, in order, whether in force or not —
            # the feature travels beside them and decides that on restore
            | {"qualification": [_criterion_record(c) for c in d.criteria]}
            for d in tournament.disciplines
        ],
        # v26: the pairs a fencer may not enter together, by slug
        "exclusive_pairs": [
            list(pair) for pair in exclusivity.pairs(session, tournament.disciplines)
        ],
        "extra_items": [
            _record(
                i,
                [
                    "name",
                    "category",
                    "price",
                    "price_eur",
                    "max_qty",
                    "capacity",
                    "public_roster",
                    "option_label",
                    "option_choices",
                ],
            )
            for i in tournament.extra_items
        ],
        "fencers": [
            {
                "ref": f.id,
                **_record(f, _FENCER_FIELDS),
                # v23: a deleted account, whose row states no payment on a
                # held roster; absent before, when none existed
                "deleted_at": _plain(f.deleted_at),
            }
            for f in fencers.values()
        ],
        # v20; served only behind console access, as the whole document is
        "discount_codes": [
            {
                "code": code.code,
                "name": code.name,
                "max_uses": code.max_uses,
                "effect": code.effect,
                "scope": code.scope,
            }
            for code in tournament.discount_codes
        ],
        "registrations": [
            {
                "ref": r.id,
                "fencer_ref": r.fencer_id,
                # kept for a reader's sake, and for restoring an export written
                # before schema 12; `fencer_ref` is what the link is made on
                "fencer_email": r.fencer.email,
                **_record(r, _REGISTRATION_FIELDS),
                # v20: by its text, which is what is unique within a tournament
                "discount_code": r.discount_code.code if r.discount_code else None,
                # the queue moment and the promotion mark arrived in v15
                # (design demotion-hardening D7)
                "entries": [
                    {
                        "slug": e.discipline.slug,
                        "is_substitute": e.is_substitute,
                        "queued_since": e.queued_since.isoformat(),
                        "promoted_unpaid": e.promoted_unpaid,
                        # v16: the participation condition
                        "conditional": e.conditional,
                    }
                    for e in r.entries
                ],
                "extras": [
                    {
                        "item_name": sel.item.name,
                        "item_category": sel.item.category.value,
                        "qty": sel.qty,
                        "option_value": sel.option_value,
                    }
                    for sel in r.extra_selections
                ],
                "teams": [
                    {
                        "name": team.name,
                        "discipline_slug": team.discipline.slug,
                        "waitlisted": team.waitlisted,
                        "waitlisted_since": team.waitlisted_since.isoformat(),
                        "promoted_unpaid": team.promoted_unpaid,
                        # v22: `ref` is the member's identity, which the log
                        # below points at and which a restore re-anchors
                        "members": [
                            {
                                "ref": m.id,
                                "name": m.name,
                                "hr_id": m.hr_id,
                                "club": m.club,
                                "nationality": m.nationality,
                            }
                            for m in team.members
                        ],
                        "removed_members": [
                            {
                                "ref": m.id,
                                "name": m.name,
                                "hr_id": m.hr_id,
                                "club": m.club,
                                "nationality": m.nationality,
                                "removed_at": _plain(m.removed_at),
                                "removed_by_ref": m.removed_by_fencer_id,
                            }
                            for m in team.removed_members
                        ],
                        "roster_log": [
                            {
                                "member_ref": change.member_id,
                                "member_name": change.member_name,
                                "kind": change.kind.value,
                                "field": change.field,
                                "before": change.before,
                                "after": change.after,
                                "actor_ref": change.actor_fencer_id,
                                "by_organizer": change.by_organizer,
                                "after_deadline": change.after_deadline,
                                "created_at": _plain(change.created_at),
                            }
                            for change in roster_changes.get(team.id, [])
                        ],
                    }
                    for team in r.teams
                ],
            }
            for r in registrations
        ],
        "bank_transactions": [
            {
                "ref": t.id,
                **_record(t, _TRANSACTION_FIELDS),
                "matched_registration_ref": t.matched_registration_id
                if t.matched_registration_id in reg_by_id
                else None,
            }
            for t in transactions
        ],
        "manual_payments": [
            {
                "ref": p.id,
                "registration_ref": p.registration_id,
                **_record(p, _MANUAL_PAYMENT_FIELDS),
            }
            for p in manual_payments
            if p.registration_id in reg_by_id
        ],
        "payment_credits": [
            {
                "registration_ref": c.registration_id,
                "source_kind": c.source_kind.value,
                "source_ref": c.source_id,
                "rule_ref": c.rule_id,
                **_record(c, _CREDIT_FIELDS),
            }
            for c in credits
            if c.registration_id in reg_by_id
        ],
        "payment_waivers": [
            {
                "registration_ref": w.registration_id,
                **_record(w, _WAIVER_FIELDS),
            }
            for w in waivers
            if w.registration_id in reg_by_id
        ],
        "import_batches": [
            {
                "ref": b.id,
                **_record(b, ["filename", "uploaded_at", "row_count"]),
                "rows": [
                    _record(row, ["row_number", "key", "raw"])
                    for row in rows
                    if row.batch_id == b.id
                ],
            }
            for b in batches
        ],
        # the hand-entered fencers, by the id their row id is built from, so
        # their numbers and the rules over them can be rewritten on restore (v10)
        "manual_rows": [
            {
                "ref": m.id,
                **_record(m, _MANUAL_ROW_FIELDS),
                "author_email": _author_email(session, m.created_by),
            }
            for m in manual
        ],
        "decisions": [_record(d, ["kind", "key", "payload", "source"]) for d in decisions],
        # the fixed numbers, so a restored tournament keeps the numbers its
        # fencers were given rather than renumbering everyone (v9)
        "row_numbers": [{"row_id": n.row_id, "number": n.number} for n in row_numbers],
        "rules": [
            {
                **_record(r, ["phase", "kind", "target", "payload", "created_at"]),
                "author_email": r.author.email,
            }
            for r in rules
        ],
        # Board (v27): every source, superseded ones too, and every
        # publication; its rules travel above under phase `board`
        "board": {
            "sources": [
                {
                    "discipline": slug_by_id[b.discipline_id],
                    **_record(b, ["layer", "kind", "label", "rows", "roles", "loaded_at"]),
                    "superseded_at": _plain(b.superseded_at),
                    "loaded_by_email": b.loader.email,
                }
                for b in board_sources
            ],
            "published": [
                {
                    "discipline": slug_by_id[p.discipline_id],
                    "published_at": _plain(p.published_at),
                    "published_by_email": p.publisher.email,
                    "withdrawn_at": _plain(p.withdrawn_at),
                    "withdrawn_by_email": p.withdrawer.email if p.withdrawer else None,
                }
                for p in board_publications
            ],
        },
    }


def _restore_exclusive_pairs(
    session: Session,
    tournament: Tournament,
    disciplines: list[Discipline],
    data: dict,
    version: int,
) -> None:
    """v26 states the pairs and they are accepted only as a save of them would
    be, a refusal refusing the whole document. An older document is given the
    seed, as the migration gave every tournament existing then (design
    add-discipline-exclusivity D8)."""
    if version < 26:
        exclusivity.seed_all(session, tournament.id)
        return
    stated = data.get("exclusive_pairs", [])
    if not isinstance(stated, list) or not all(
        isinstance(pair, list) and all(isinstance(slug, str) for slug in pair) for pair in stated
    ):
        raise HTTPException(status_code=422, detail="exclusion_malformed")
    exclusivity.replace(session, disciplines, stated)


def _criterion_record(criterion: DisciplineCriterion) -> dict:
    return _record(criterion, ["kind", "bound", "threshold", "text"])


def _restored_criteria(entries: object) -> list[qualification.Condition]:
    """A discipline's conditions as the document states them, in order. A
    shape no save could have produced is refused outright; whether the shape
    may stand on this discipline is `qualification.validate`'s, as on a save."""
    if not isinstance(entries, list):
        raise HTTPException(status_code=422, detail="qualification_malformed")
    restored: list[qualification.Condition] = []
    for entry in entries:
        if not isinstance(entry, dict):
            raise HTTPException(status_code=422, detail="qualification_malformed")
        bound = entry.get("bound")
        threshold = entry.get("threshold")
        text = entry.get("text")
        if (
            threshold is not None
            and (isinstance(threshold, bool) or not isinstance(threshold, int))
        ) or (text is not None and not isinstance(text, str)):
            raise HTTPException(status_code=422, detail="qualification_malformed")
        try:
            kind = CriterionKind(entry.get("kind"))
            parsed_bound = CriterionBound(bound) if bound is not None else None
        except ValueError as exc:
            raise HTTPException(status_code=422, detail="qualification_malformed") from exc
        restored.append(qualification.Condition(kind, parsed_bound, threshold, text))
    return restored


def _parse_dt(value: str | None) -> datetime.datetime | None:
    return datetime.datetime.fromisoformat(value) if value else None


def _parse_date(value: str | None) -> datetime.date | None:
    return datetime.date.fromisoformat(value) if value else None


def _parse_time(value: str | None) -> datetime.time | None:
    return datetime.time.fromisoformat(value) if value else None


def _guard_uncomposable_payment_state(data: dict) -> None:
    """Refuse a pre-v14 document that carries a payment state nothing in it can
    account for.

    Up to v13 a registration carried `amount_paid_cents` — a running sum whose
    composition was never recorded — and a settled-by-hand mark as two fields.
    Since `derive-balances-from-credits` what a registration has been credited
    is the sum of its credit journal, and there is no honest way to turn a bare
    total into the rows it was the sum of: which payment, from where, arriving
    when. Inventing one would restore money whose provenance the journal exists
    to guarantee.

    So such a document is refused rather than restored with the payments
    silently dropped. Every other older document still loads, exactly as this
    spec has promised at each version: one that records no credit and no mark
    held none, and restores holding none.
    """
    for entry in data.get("registrations", []):
        if (
            (entry.get("amount_paid_cents") or 0) > 0
            or (entry.get("amount_paid_eur_cents") or 0) > 0
            or entry.get("settled_by_hand_at") is not None
        ):
            raise HTTPException(status_code=422, detail="payment_state_not_restorable")


def restore_tournament(session: Session, data: dict, actor: Fencer) -> Tournament:
    version = data.get("schema_version")
    if version not in (*range(1, SCHEMA_VERSION), SCHEMA_VERSION):
        raise HTTPException(status_code=422, detail="unsupported_schema_version")
    if version != SCHEMA_VERSION:
        _guard_uncomposable_payment_state(data)
    doc = dict(data["tournament"])
    if version == 1:
        # v1 carried organizer_names: list[str]; normalize to the v2 shape
        names = doc.pop("organizer_names", [])
        doc["organizers"] = [{"name": name, "link": None} for name in names]
        doc.setdefault("description", None)
        doc.setdefault("qualification_open", True)
        doc.setdefault("qualification_criteria", None)
    if version < 4:
        for field, default in _V3_TOURNAMENT_DEFAULTS.items():
            doc.setdefault(field, default)
    if version < 5 and "primary_currency" in doc:
        # the field was renamed local_currency in v5; a v2-v4 export still
        # carries the old key (design Decision 2)
        doc["local_currency"] = doc.pop("primary_currency")
    if version < 6:
        for field, default in _V6_TOURNAMENT_DEFAULTS.items():
            doc.setdefault(field, default)
    if version < 8:
        for field, default in _V7_TOURNAMENT_DEFAULTS.items():
            doc.setdefault(field, default)
    if version < 18:
        # the unpaid-list treatment left in v18: unpaid entrants are always
        # shown faded on the public rosters (spec public-entrants), so a
        # document still carrying the choice restores without it
        doc.pop("unpaid_list_treatment", None)
    if version < 24:
        for field, default in _V23_TOURNAMENT_DEFAULTS.items():
            doc.setdefault(field, default)
    # only what an export writes is read back: a key the format does not carry
    # (an owner, a feed token, a publication moment, a cancellation, the export
    # destination, the retention stamp) is not the document's to set
    doc = {field: doc[field] for field in _TOURNAMENT_FIELDS if field in doc}
    # The images stay behind, so neither value that only means something beside
    # one may come back on its own: the logo's band is read from the logo and
    # cleared with it, and the photo ground may be chosen only while a photo is
    # stored. Without them the cover follows the chosen tint, else the slug
    doc.pop("logo_tint", None)
    if doc.get("cover_tint") == "photo":
        doc["cover_tint"] = None
    if session.scalar(select(Tournament).where(Tournament.slug == doc["slug"])):
        raise HTTPException(status_code=409, detail="slug_taken")

    if version < 4:
        # a pre-v4 export predates the series entirely; its registrations
        # carry only legacy sequential VS, so a fresh series consumes none of
        # their range — same reasoning as the migration's backfill (design
        # Decision 7)
        restored_date = _parse_date(doc["date"])
        if restored_date is None:
            raise HTTPException(status_code=422, detail="missing_date")
        restore_year = restored_date.year
        doc["vs_year"] = restore_year
        doc["vs_series"] = _lowest_free_series(session, restore_year)
        doc["vs_next_seq"] = 1
    elif session.scalar(
        select(Tournament.id).where(
            Tournament.vs_year == doc["vs_year"], Tournament.vs_series == doc["vs_series"]
        )
    ):
        # the series is unique across the deployment and taken here, as it is
        # when a copy is restored beside its original. Matching resolves a VS
        # whole and never parses the series out of it, so the restored
        # registrations keep the symbols they were given and new ones are drawn
        # from a fresh series (design export-tournament-settings D6)
        doc["vs_series"] = _lowest_free_series(session, doc["vs_year"])
        doc["vs_next_seq"] = 1
    # a symbol is unique across the deployment too, and unlike a series it is
    # one a fencer has been told to quote, so it is never renumbered: a
    # document whose registrations hold one already held here is refused
    symbols = {entry["vs"] for entry in data.get("registrations", []) if entry.get("vs")}
    if symbols and session.scalar(select(Registration.id).where(Registration.vs.in_(symbols))):
        raise HTTPException(status_code=409, detail="vs_taken")

    tournament = Tournament(
        **{
            **doc,
            "date": _parse_date(doc["date"]),
            "refundable_until": _parse_date(doc.get("refundable_until")),
            "early_bird_until": _parse_date(doc.get("early_bird_until")),
            "registration_opens": _parse_date(doc.get("registration_opens")),
            "registration_opens_time": _parse_time(doc.get("registration_opens_time")),
            "registration_closes": _parse_date(doc.get("registration_closes")),
            "team_composition_deadline": _parse_date(doc.get("team_composition_deadline")),
            "seating_deadline": _parse_date(doc.get("seating_deadline")),
            "amendments_close": _parse_date(doc.get("amendments_close")),
            # what the exported tournament held: settlement is one-shot, and a
            # restore reproduces it rather than deciding it again
            "seating_settled_at": _parse_dt(doc.get("seating_settled_at")),
        }
    )
    session.add(tournament)
    session.flush()
    session.add(TournamentOrganizer(tournament_id=tournament.id, fencer_id=actor.id))

    disciplines: dict[str, Discipline] = {}
    for entry in data.get("disciplines", []):
        # kind/team_min/team_max arrived in v6; an older file's disciplines
        # are all individual (design team-disciplines D8)
        fields = {"kind": "individual", "team_min": None, "team_max": None, **entry}
        # v25: the conditions; an older document's disciplines state none
        stated = fields.pop("qualification", []) if version >= 25 else []
        fields.pop("qualification", None)
        if "code" in fields:
            # a pre-split document carries a discipline's identity and
            # classification packed into one "code" — that value becomes the
            # slug verbatim, and the classification is parsed back out of it,
            # exactly as the migration backfills stored rows (design
            # discipline-identity Migration Plan)
            code = fields.pop("code")
            weapon, gender, material = taxonomy.parse_code(code)
            fields = {
                **fields,
                "slug": code,
                "weapon": weapon,
                "gender": gender,
                "material": material,
            }
        conditions = _restored_criteria(stated)
        try:
            discipline_kind = DisciplineKind(fields["kind"])
        except ValueError as exc:
            raise HTTPException(status_code=422, detail="invalid_discipline_kind") from exc
        # accepted only as a discipline save would accept them: a document a
        # save would refuse is refused whole, before anything is committed
        qualification.validate(
            tournament,
            discipline_kind,
            taxonomy.taxonomy_code(fields["weapon"], fields["gender"], fields["material"]),
            conditions,
        )
        discipline = Discipline(
            tournament_id=tournament.id, **fields, criteria=qualification.rows(conditions)
        )
        session.add(discipline)
        disciplines[fields["slug"]] = discipline

    extra_items: dict[tuple[str, str], ExtraItem] = {}
    for entry in data.get("extra_items", []):
        # option fields arrived in v3, capacity in v21, public_roster in v28; an
        # older file's items declare no option and no limit, and are listed
        fields = {
            "capacity": None,
            "public_roster": True,
            "option_label": None,
            "option_choices": [],
            **entry,
        }
        item = ExtraItem(tournament_id=tournament.id, **fields)
        session.add(item)
        extra_items[(entry["name"], entry["category"])] = item
    # a document before v20 holds none
    discount_codes = {
        entry["code"]: DiscountCode(tournament_id=tournament.id, **entry)
        for entry in data.get("discount_codes", [])
    }
    session.add_all(discount_codes.values())
    session.flush()
    _restore_exclusive_pairs(session, tournament, list(disciplines.values()), data, version)

    # Keyed by the document's own reference, which every fencer has. Before
    # schema 12 the address was the key, and a record without one could not be
    # restored at all; an older document is keyed by address as it was written.
    fencers: dict[object, Fencer] = {}
    for record in data.get("fencers", []):
        key = record.get("ref")
        if key is None:
            key = record["email"]
        # an account is rebuilt from the fields an export writes and nothing
        # else, so a document cannot hand it a role or a password
        entry = {field: record[field] for field in _FENCER_FIELDS if field in record}
        entry["deleted_at"] = _parse_dt(record.get("deleted_at"))
        # an address that exists still identifies an account, so a restore
        # rejoins one that is already here rather than making a second
        address = entry.get("email")
        fencer = session.scalar(select(Fencer).where(Fencer.email == address)) if address else None
        if fencer is None:
            fencer = Fencer(**entry)  # restored accounts carry no password
            session.add(fencer)
        fencers[key] = fencer
    session.flush()

    reg_map: dict[int, Registration] = {}
    # an issued registration standing in for a hand-entered row, by that row's
    # id in the document; rewritten once the manual rows below have their ids
    manual_sources: dict[Registration, int] = {}
    for entry in data.get("registrations", []):
        # total_eur arrived in v5; an older file's registrations priced in
        # local currency only.
        #
        # The credited counters and the settled-by-hand mark were carried on
        # the registration up to v13 and are dropped here: what a registration
        # has been credited is the sum of `payment_credits` below, and whether
        # it was waived is `payment_waivers`.
        entry = {"total_eur": None, **entry}
        entry.pop("amount_paid_cents", None)
        entry.pop("amount_paid_eur_cents", None)
        entry.pop("settled_by_hand_at", None)
        entry.pop("settled_by_hand_reason", None)
        entry.pop("paid_at", None)
        # a registration that read `paid` in an older document restores as
        # reserved; whether it reads paid afterwards is the credits below
        if entry.get("state") == "paid":
            entry["state"] = "reserved"
        # a document before v17 carries no claim; the next repricing computes
        # one where it applies
        entry.setdefault("claim_total", None)
        entry.setdefault("claim_total_eur", None)
        entry.setdefault("code_covered", False)
        # a document before v24 carries no origin: its clocks ran, it stood in
        # for no row, and the account's address was the seat's. A manual
        # tournament is a cause of dormancy of its own, so nothing needs
        # marking for the pre-v24 restore to start no clock
        entry.setdefault("clocks_dormant", False)
        entry.setdefault("source_row_id", None)
        entry.setdefault("contact_email", None)
        payload = {k: entry[k] for k in _REGISTRATION_FIELDS}
        # an imported row's id is a fingerprint of its content and carries over
        # as it stands; a manual one names a row that gets a new id below, and
        # is left unset until then so no interim value can collide
        source_row_id = payload["source_row_id"]
        if isinstance(source_row_id, str) and source_row_id.startswith("man:"):
            payload["source_row_id"] = None
        for field in (
            "registered_at",
            "expires_at",
            "reminded_at",
            "cancelled_at",
        ):
            payload[field] = _parse_dt(payload[field])
        registration = Registration(
            tournament_id=tournament.id,
            fencer_id=fencers[
                entry["fencer_ref"] if "fencer_ref" in entry else entry["fencer_email"]
            ].id,
            discount_code=discount_codes.get(entry.get("discount_code", "")),
            **payload,
        )
        session.add(registration)
        session.flush()
        if isinstance(source_row_id, str) and source_row_id.startswith("man:"):
            manual_sources[registration] = int(source_row_id.removeprefix("man:"))
        for item in entry["entries"]:
            # "code" is the pre-v7 key; a v7+ document carries "slug"
            slug = item.get("slug", item.get("code"))
            if slug not in disciplines:
                raise HTTPException(status_code=422, detail=f"unknown_discipline_slug: {slug}")
            session.add(
                RegistrationDiscipline(
                    registration_id=registration.id,
                    discipline_id=disciplines[slug].id,
                    is_substitute=item["is_substitute"],
                    # before v15 every placement queued by its registration
                    # time, so that is the moment it restores with
                    queued_since=(
                        _parse_dt(item.get("queued_since")) or registration.registered_at
                    ),
                    promoted_unpaid=item.get("promoted_unpaid", False),
                    # before v16 no registration carried a condition
                    conditional=item.get("conditional", False),
                )
            )
        for extra in entry.get("extras", []):
            key = (extra["item_name"], extra["item_category"])
            if key in extra_items:
                session.add(
                    RegistrationExtra(
                        registration_id=registration.id,
                        extra_item_id=extra_items[key].id,
                        qty=extra["qty"],
                        option_value=extra.get("option_value"),
                    )
                )
        # teams arrived in v6; an older file's registrations carry none
        # (design team-disciplines D8). A member is restored as the plain
        # record it is — never as a Fencer (design D4)
        for team_entry in entry.get("teams", []):
            # "discipline_code" is the pre-v7 key; a v7+ document carries
            # "discipline_slug"
            slug = team_entry.get("discipline_slug", team_entry.get("discipline_code"))
            if slug not in disciplines:
                raise HTTPException(status_code=422, detail=f"unknown_discipline_slug: {slug}")
            team = Team(
                tournament_id=tournament.id,
                registration_id=registration.id,
                discipline_id=disciplines[slug].id,
                name=team_entry["name"],
                waitlisted=team_entry["waitlisted"],
                waitlisted_since=(
                    _parse_dt(team_entry.get("waitlisted_since")) or registration.registered_at
                ),
                promoted_unpaid=team_entry.get("promoted_unpaid", False),
            )
            session.add(team)
            session.flush()
            # the member's identity in the document, so the log below can name
            # the row it belongs to after that row has been given a new id
            member_map: dict[object, TeamMember] = {}
            removed_entries = team_entry.get("removed_members", [])
            for ordinal, member in enumerate([*team_entry.get("members", []), *removed_entries]):
                gone = ordinal >= len(team_entry.get("members", []))
                row = TeamMember(
                    team_id=team.id,
                    # a removed member keeps an ordinal, which means nothing
                    # once it is off the roster
                    ordinal=ordinal,
                    name=member["name"],
                    hr_id=member.get("hr_id"),
                    club=member.get("club"),
                    # read like any other write of a member (spec
                    # team-disciplines): a document written before the
                    # column spoke one vocabulary restores into rows that
                    # do, as an older document's discipline code restores
                    # with its classification parsed out of it
                    nationality=(
                        country_code(member.get("nationality")) or member.get("nationality")
                    ),
                    # a pre-v22 document states no removal, so every member it
                    # carries arrives live
                    removed_at=_parse_dt(member.get("removed_at")) if gone else None,
                    removed_by_fencer_id=(
                        removed_by.id
                        if (removed_by := fencers.get(member.get("removed_by_ref"))) is not None
                        else None
                    ),
                )
                session.add(row)
                if "ref" in member:
                    member_map[member["ref"]] = row
            session.flush()
            for change in team_entry.get("roster_log", []):
                by = fencers.get(change.get("actor_ref"))
                anchor = member_map.get(change.get("member_ref"))
                # an entry naming a member or an actor the document does not
                # carry has nothing to hang on. Dropped rather than refusing
                # the restore: a log is a record, and one unanchorable line is
                # a smaller loss than the tournament
                if by is None or anchor is None:
                    continue
                session.add(
                    RosterChange(
                        team_id=team.id,
                        member_id=anchor.id,
                        member_name=change["member_name"],
                        kind=RosterChangeKind(change["kind"]),
                        field=change.get("field"),
                        before=change.get("before"),
                        after=change.get("after"),
                        actor_fencer_id=by.id,
                        by_organizer=change.get("by_organizer", False),
                        after_deadline=change.get("after_deadline", False),
                        created_at=_parse_dt(change.get("created_at")),
                    )
                )
        reg_map[entry["ref"]] = registration

    # a transaction's own id in the document, so the credits below can name the
    # row that carried them after it has been given a new id here
    transaction_map: dict[object, int] = {}
    for index, entry in enumerate(data.get("bank_transactions", [])):
        entry = dict(entry)
        ref = entry.pop("matched_registration_ref", None)
        own_ref = entry.pop("ref", index)
        entry["date"] = _parse_date(entry["date"])
        transaction = BankTransaction(
            tournament_id=tournament.id,
            matched_registration_id=reg_map[ref].id if ref in reg_map else None,
            **entry,
        )
        session.add(transaction)
        session.flush()
        transaction_map[own_ref] = transaction.id

    # a recorded payment's own id in the document, so the credits below can
    # name the row that carried them after it has been given a new id here
    manual_map: dict[object, int] = {}
    for index, entry in enumerate(data.get("manual_payments", [])):
        entry = dict(entry)
        ref = entry.pop("registration_ref", None)
        ref_id = entry.pop("ref", index)
        if ref not in reg_map:
            continue
        entry["received_on"] = _parse_date(entry["received_on"])
        entry["created_at"] = _parse_dt(entry["created_at"])
        # the credit this payment made travels as its own journal row below and
        # is not replayed from here; restoring both would double every recorded
        # payment in the document (spec data-export)
        payment = ManualPayment(
            tournament_id=tournament.id,
            registration_id=reg_map[ref].id,
            **entry,
        )
        session.add(payment)
        session.flush()
        manual_map[ref_id] = payment.id

    # The journals. A credit names the row that carried it, so it is restored
    # only where that row travelled too: a credit whose source did not is a
    # payment that cannot say where it came from, which is the one thing the
    # journal exists to prevent.
    for entry in data.get("payment_credits", []):
        entry = dict(entry)
        registration_ref = entry.pop("registration_ref", None)
        source_kind = entry.pop("source_kind", None)
        source_ref = entry.pop("source_ref", None)
        entry.pop("rule_ref", None)
        if registration_ref not in reg_map:
            continue
        source_id = (
            transaction_map.get(source_ref)
            if source_kind == CreditSource.BANK_TRANSACTION.value
            else manual_map.get(source_ref)
        )
        if source_id is None:
            continue
        entry["value_date"] = _parse_date(entry["value_date"])
        entry["created_at"] = _parse_dt(entry["created_at"])
        entry["reversed_at"] = _parse_dt(entry["reversed_at"])
        session.add(
            PaymentCredit(
                tournament_id=tournament.id,
                registration_id=reg_map[registration_ref].id,
                source_kind=CreditSource(source_kind),
                source_id=source_id,
                **entry,
            )
        )

    for entry in data.get("payment_waivers", []):
        entry = dict(entry)
        registration_ref = entry.pop("registration_ref", None)
        if registration_ref not in reg_map:
            continue
        entry["created_at"] = _parse_dt(entry["created_at"])
        entry["revoked_at"] = _parse_dt(entry["revoked_at"])
        session.add(
            PaymentWaiver(
                tournament_id=tournament.id,
                registration_id=reg_map[registration_ref].id,
                **entry,
            )
        )

    for entry in data.get("import_batches", []):
        batch = ImportBatch(
            tournament_id=tournament.id,
            filename=entry["filename"],
            uploaded_by=actor.id,
            uploaded_at=_parse_dt(entry["uploaded_at"]),
            row_count=entry["row_count"],
        )
        session.add(batch)
        session.flush()
        for row in entry["rows"]:
            session.add(ImportedRow(batch_id=batch.id, tournament_id=tournament.id, **row))
    man_map: dict[int, ManualRow] = {}
    for entry in data.get("manual_rows", []):
        fields = {field: entry[field] for field in _MANUAL_ROW_FIELDS if field in entry}
        fields["registered_at"] = _parse_dt(fields.get("registered_at"))
        fields["created_at"] = _parse_dt(fields.get("created_at"))
        author = fencers.get(entry.get("author_email")) or session.scalar(
            select(Fencer).where(Fencer.email == entry.get("author_email"))
        )
        row = ManualRow(tournament_id=tournament.id, created_by=(author or actor).id, **fields)
        session.add(row)
        session.flush()
        man_map[entry["ref"]] = row
    # a registration whose manual row the document omits stands in for nothing,
    # and is listed as its own row
    for registration, ref in manual_sources.items():
        if ref in man_map:
            registration.source_row_id = f"man:{man_map[ref].id}"
    session.flush()

    if "row_numbers" in data:
        # registration ids are remapped on restore, so their row ids are
        # rewritten the way rules over them are; imported keys are content
        # fingerprints and carry over as they stand
        pairs = []
        for entry in data["row_numbers"]:
            row_id = entry["row_id"]
            if row_id.startswith("reg:"):
                ref = int(row_id.removeprefix("reg:"))
                if ref not in reg_map:
                    continue  # a number for a registration this document omits
                row_id = f"reg:{reg_map[ref].id}"
            elif row_id.startswith("man:"):
                ref = int(row_id.removeprefix("man:"))
                if ref not in man_map:
                    continue  # a number for a manual row this document omits
                row_id = f"man:{man_map[ref].id}"
            pairs.append((row_id, entry["number"]))
        rownumbers.restore(session, tournament, pairs)
    else:
        # a document written before numbers existed: allocate in the order the
        # rows would have arrived in
        rownumbers.allocate(session, tournament, rownumbers.arrival_order(session, tournament))

    for entry in data.get("decisions", []):
        session.add(ImportDecision(tournament_id=tournament.id, **entry))

    for entry in data.get("rules", []):
        target = entry["target"]
        if target.startswith("reg:"):
            ref = int(target.removeprefix("reg:"))
            if ref not in reg_map:
                continue  # rule over a registration absent from the document
            target = f"reg:{reg_map[ref].id}"
        elif target.startswith("man:"):
            ref = int(target.removeprefix("man:"))
            if ref not in man_map:
                continue  # rule over a manual row absent from the document
            target = f"man:{man_map[ref].id}"
        author = fencers.get(entry["author_email"]) or session.scalar(
            select(Fencer).where(Fencer.email == entry["author_email"])
        )
        session.add(
            Rule(
                tournament_id=tournament.id,
                phase=entry["phase"],
                kind=entry["kind"],
                target=target,
                payload=entry["payload"],
                created_by=(author or actor).id,
                created_at=_parse_dt(entry["created_at"]),
            )
        )

    _restore_board(session, tournament, disciplines, data.get("board") or {}, fencers, actor)

    session.commit()
    return tournament


def _restore_board(
    session: Session,
    tournament: Tournament,
    disciplines: dict[str, Discipline],
    board: dict,
    fencers: dict[object, Fencer],
    actor: Fencer,
) -> None:
    """Board's sources and publications (v27). A document before v27 carries
    none, and the restored tournament has no Board data. A discipline the
    document does not hold refuses the restore, as other slug references do."""

    def who(email: str | None) -> Fencer:
        if email is None:
            return actor
        return (
            fencers.get(email)
            or session.scalar(select(Fencer).where(Fencer.email == email))
            or actor
        )

    def discipline_id(slug: str) -> int:
        if slug not in disciplines:
            raise HTTPException(status_code=422, detail="unknown_discipline")
        return disciplines[slug].id

    for entry in board.get("sources", []):
        session.add(
            BoardSource(
                tournament_id=tournament.id,
                discipline_id=discipline_id(entry["discipline"]),
                layer=entry["layer"],
                kind=entry["kind"],
                label=entry["label"],
                rows=entry["rows"],
                roles=entry.get("roles") or {},
                loaded_by=who(entry.get("loaded_by_email")).id,
                loaded_at=_parse_dt(entry["loaded_at"]),
                superseded_at=_parse_dt(entry["superseded_at"])
                if entry.get("superseded_at")
                else None,
            )
        )
    for entry in board.get("published", []):
        withdrawn = entry.get("withdrawn_at")
        session.add(
            BoardPublication(
                tournament_id=tournament.id,
                discipline_id=discipline_id(entry["discipline"]),
                published_by=who(entry.get("published_by_email")).id,
                published_at=_parse_dt(entry["published_at"]),
                withdrawn_by=who(entry.get("withdrawn_by_email")).id if withdrawn else None,
                withdrawn_at=_parse_dt(withdrawn) if withdrawn else None,
            )
        )

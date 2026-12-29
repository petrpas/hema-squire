"""Core multi-tenant data model.

Money amounts are whole units of the tournament's local currency, stored as
integers. A tournament that also accepts EUR stores a second, independent
whole-unit EUR figure alongside each local one — never derived from it.
Fencer accounts are global; everything else is tournament-scoped.
"""

import enum
from datetime import date, datetime, time
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    JSON,
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    LargeBinary,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    and_,
    case,
    exists,
    false,
    func,
    literal,
    not_,
    or_,
    select,
    text,
)
from sqlalchemy.ext.hybrid import hybrid_property
from sqlalchemy.orm import InstrumentedAttribute, Mapped, mapped_column, relationship
from sqlalchemy.sql.elements import ColumnElement

from app import constraints, secretbox, taxonomy
from app.db import Base
from app.logo_tint import CoverGround, LogoBand


class Role(enum.StrEnum):
    """Global role ladder; capabilities are rank-based (see app.auth). The
    deployment Owner is not a role — it is computed from settings.owner_email."""

    FENCER = "fencer"
    ORGANIZER = "organizer"
    ADMIN = "admin"


class RequestState(enum.StrEnum):
    PENDING = "pending"
    GRANTED = "granted"
    DENIED = "denied"
    CANCELLED = "cancelled"


class RegistrationsKeptBy(enum.StrEnum):
    """Who keeps a tournament's list of entrants.

    `SQUIRE` is the product as it has always worked: fencers register in the
    application and Squire manages what follows — the window, the clocks, the
    mail, the queue. `ORGANIZER` says the list is maintained somewhere else and
    reaches Squire by import, so Squire cleans, matches, prices and exports it
    and runs nothing against it.

    **This is the tournament's mode, and the only thing so called.** It
    qualifies because it is stored, has two values and changes what the system
    does. The `feature_*` flags are not a mode: three of them govern which
    controls Setup offers and change nothing a fencer experiences, the
    qualification feature also decides whether the disciplines' criteria are
    in force, and the payments setting stands beside this one (spec
    tournament-mode, tournament-features).

    Never derived from what the tournament holds. A tournament that has been
    imported into is not organizer-kept on that evidence, and one that has been
    registered for is not Squire-kept on that evidence; the guarantee has to
    hold from the moment the tournament exists, before either has happened."""

    SQUIRE = "squire"
    ORGANIZER = "organizer"


class Currency(enum.StrEnum):
    """A tournament's local currency — the unit every configured price and
    computed total is expressed in. Closed enum so widening it stays a code
    change; EUR is singled out because it is the one currency a tournament may
    additionally price and accept alongside its local currency (see
    Tournament.eur_payments_enabled) — never derived from it."""

    CZK = "CZK"
    EUR = "EUR"


class RegistrationState(enum.StrEnum):
    """The registration's **lifecycle** — what a person or a clock decided.

    There is deliberately no `PAID` here. Whether a registration is settled is
    not a decision anybody makes; it is a reading of the money against the
    total, and while it was stored as a fourth state three separate code paths
    could each produce a paid registration that owed something. It is derived
    now (`Registration.settled`), and the state a reader is shown is composed
    from this enum and that derivation (`Registration.wire_state`).

    Removing the value rather than merely ceasing to assign it is deliberate:
    every one of the twenty-five sites that compared against it becomes an
    error the type checker reports, instead of a comparison that keeps checking
    out and quietly matches nothing (design `derive-balances-from-credits` D5).
    """

    RESERVED = "reserved"
    EXPIRED = "expired"
    CANCELLED = "cancelled"


class PaymentMode(enum.StrEnum):
    """How a tournament's seat is held until the seating deadline.

    `immediate` is the behaviour every tournament had before the mode existed —
    the full amount is owed at registration and an unpaid reservation expires
    when its payment window closes — so it is the default and the value every
    pre-mode tournament carries.

    `deposit` holds the seat with a flat deposit: the deposit opens a payment
    window, crediting it closes that window (app.matching), and the balance is
    owed by the seating deadline. `reservation` holds the seat with nothing at
    all: no money is owed and no payment window opens until the seating
    deadline, by which the full amount is due.
    """

    IMMEDIATE = "immediate"
    DEPOSIT = "deposit"
    RESERVATION = "reservation"


class DisciplineKind(enum.StrEnum):
    """Whether a discipline is entered by one fencer or by a team (design
    team-disciplines D1). Frozen once any registration references it."""

    INDIVIDUAL = "individual"
    TEAM = "team"


class CriterionKind(enum.StrEnum):
    """What a discipline's qualification condition measures (design
    add-qualification-criteria D1). The two HEMA Ratings metrics are read from
    the category the discipline's taxonomy code maps to; free text is whatever
    Squire cannot measure, and is only ever read."""

    HR_RATING = "hr_rating"
    HR_RANK = "hr_rank"
    TEXT = "text"


class CriterionBound(enum.StrEnum):
    """A HEMA Ratings condition's bound, named by what it means for either
    metric rather than by a comparison (design add-qualification-criteria D2).
    Half-open, so two tiers cut at one number leave nobody in both and nobody
    in neither:

    | | reaches X | short_of X |
    |---|---|---|
    | rating (higher is better) | rating >= X | rating < X |
    | rank (lower is better) | rank <= X | rank > X |
    """

    REACHES = "reaches"
    SHORT_OF = "short_of"


class RefundState(enum.StrEnum):
    NOT_APPLICABLE = "not_applicable"
    PENDING = "pending"
    REFUNDED = "refunded"


class ExtraCategory(enum.StrEnum):
    """Categories of billable extra items; discount scopes reference these
    (plus the implicit "discipline" category), so they form a closed enum.

    Divides into "action" categories (SEMINAR, AFTERPARTY, OTHER_ACTION —
    happen at a time and place) and "item" categories (RENTAL, MERCH,
    OTHER_ITEM — goods); see ACTION_CATEGORIES below."""

    SEMINAR = "seminar"
    RENTAL = "rental"
    AFTERPARTY = "afterparty"
    MERCH = "merch"
    OTHER_ACTION = "other_action"
    OTHER_ITEM = "other_item"


# action categories offer `when`/`where` and no quantity limit (stored as 1);
# item categories offer a quantity limit and no `when`/`where` (design D4)
ACTION_CATEGORIES = frozenset(
    {ExtraCategory.SEMINAR, ExtraCategory.AFTERPARTY, ExtraCategory.OTHER_ACTION}
)


class OperationKind(enum.StrEnum):
    """The kinds of console work that run as a recorded operation. Each is a
    run of one LLM-backed step of the ETL console; the HR index refresh is not
    among them, being a property of the deployment rather than of a
    tournament."""

    PARSE = "parse"
    MATCH = "match"
    DEDUP = "dedup"
    # interpreting a bank statement no exact reader recognises
    # (design add-payments-intake D3)
    STATEMENT = "statement"


class OperationStatus(enum.StrEnum):
    """DONE and FAILED are how work ends of its own accord. INTERRUPTED is how
    it ends when the process running it did not survive: the startup sweep
    writes it, and it is not an error — the work stopped partway and running it
    again finishes it (design D5)."""

    RUNNING = "running"
    DONE = "done"
    FAILED = "failed"
    INTERRUPTED = "interrupted"


def str_enum(enum_cls: type[enum.StrEnum], length: int = 30) -> Enum:
    return Enum(
        enum_cls,
        native_enum=False,
        values_callable=lambda e: [m.value for m in e],
        length=length,
    )


class Fencer(Base):
    """Global, portable fencer account, ideally bound to a HEMA Ratings profile.

    Two records wearing one name. For a fencer who signs up it is a login — an
    address and a password hash, portable between tournaments. For a fencer the
    organizer enrols on the tournament's behalf it is only a person on a roster:
    no credentials, never written to, not something anyone can log into (spec
    `fencer-accounts`, "A fencer record may exist without an account").
    """

    __tablename__ = "fencers"

    id: Mapped[int] = mapped_column(primary_key=True)
    # Nullable, because an address identifies an *account* and a record that
    # cannot be logged into needs none. Requiring one made the organizer write
    # an address that was not the fencer's — a parent's, a club
    # representative's, entered once for several people — and refused to enrol
    # the second and third of them at all.
    #
    # Still unique where present: an address that exists is still a login, and
    # NULL is not equal to NULL in either SQLite or Postgres, so the index
    # admits any number of them.
    email: Mapped[str | None] = mapped_column(String(320), unique=True)
    password_hash: Mapped[str | None] = mapped_column(String(200))
    display_name: Mapped[str] = mapped_column(String(200))
    hr_id: Mapped[int | None] = mapped_column(index=True)
    nationality: Mapped[str | None] = mapped_column(String(100))
    club: Mapped[str | None] = mapped_column(String(200))
    language: Mapped[str] = mapped_column(String(10), default="en")
    role: Mapped[Role] = mapped_column(str_enum(Role), default=Role.FENCER)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    # Sessions issued before this moment are refused (spec `password-reset`,
    # "Changing the password ends every other session"). A session token is a
    # signed JWT the server keeps no record of, so ending one early needs a
    # watermark on the account rather than a row per session. `None`: the
    # password was never changed that way, and every unexpired session stands —
    # which is also what introducing the column did to every existing one.
    sessions_valid_from: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # The organizer data terms this account last accepted, and when (spec
    # `privacy`, "A tournament owner accepts the organizer data terms"). Both
    # `None` until a tournament owner first accepts; a version other than
    # `privacy.ORGANIZER_TERMS_VERSION` asks again.
    organizer_terms_version: Mapped[str | None] = mapped_column(String(20))
    organizer_terms_accepted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Account deletion (spec `account-deletion`). `deletion_requested_at` is
    # set when the holder confirms with their password and cleared by a
    # withdrawal; the scheduler executes it seven days later. `deleted_at`
    # marks a record that was an account and no longer is: it holds no
    # address and no password, like any credential-less record, and this is
    # what tells the two apart — for the Paid mark on held rosters, the shared
    # HR IDs and the admin list (design account-deletion D1).
    deletion_requested_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    registrations: Mapped[list[Registration]] = relationship(back_populates="fencer")


class PendingSignup(Base):
    """A signup whose address has not been verified yet (spec `fencer-accounts`,
    "An account exists only once its address is verified").

    Its own table rather than an unverified `Fencer`, so that a `Fencer` is only
    ever a verified account or a record without credentials: an unverified one
    would be a third kind every query touching fencers — familiar faces,
    matching, the admin list — would have to remember to exclude (design
    guest-registration D9). Every account that existed before verification was
    introduced is therefore verified by construction.

    One row per address: a second signup on a pending address replaces the
    first, so a mistyped address, or somebody else's, cannot hold it against its
    owner for as long as the first link lives."""

    __tablename__ = "pending_signups"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(320), unique=True)
    password_hash: Mapped[str] = mapped_column(String(200))
    display_name: Mapped[str] = mapped_column(String(200))
    hr_id: Mapped[int | None]
    nationality: Mapped[str | None] = mapped_column(String(100))
    club: Mapped[str | None] = mapped_column(String(200))
    language: Mapped[str] = mapped_column(String(10), default="en")
    # where the signup was started from, a relative path validated on the way in
    return_to: Mapped[str | None] = mapped_column(String(500))
    # SHA-256 of the mailed key; the key itself is never stored
    key_hash: Mapped[str] = mapped_column(String(64), unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class PasswordReset(Base):
    """A mailed password-reset link that has not been followed yet (spec
    `password-reset`, design D1).

    One row per account, so a newer request replaces the key and the earlier
    link stops working. The key is mailed once and never again, so only its
    hash is kept — unlike a guest's manage key, which later messages must be
    able to carry and is therefore derived (`app.managekey`)."""

    __tablename__ = "password_resets"

    id: Mapped[int] = mapped_column(primary_key=True)
    fencer_id: Mapped[int] = mapped_column(ForeignKey("fencers.id"), unique=True)
    # SHA-256 of the mailed key; the key itself is never stored
    key_hash: Mapped[str] = mapped_column(String(64), unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    fencer: Mapped[Fencer] = relationship()


class PendingEmailChange(Base):
    """An address change asked for on the Profile page and not yet confirmed
    from the new mailbox (spec `profile-page`, Address change).

    Shaped as `PasswordReset` is: one row per account, so a newer request
    replaces the key, and only the key's hash is kept. The account's own
    address does not move until the link is followed, because every grant
    Squire makes by address — a console team, an ownership transfer, the
    deployment Owner, a reset link — would otherwise reach a mailbox nobody
    has shown is theirs."""

    __tablename__ = "pending_email_changes"

    id: Mapped[int] = mapped_column(primary_key=True)
    fencer_id: Mapped[int] = mapped_column(ForeignKey("fencers.id"), unique=True)
    new_email: Mapped[str] = mapped_column(String(320))
    # SHA-256 of the mailed key; the key itself is never stored
    key_hash: Mapped[str] = mapped_column(String(64), unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    fencer: Mapped[Fencer] = relationship()


class PendingContactEmail(Base):
    """A contact address asked for on a tournament and not yet confirmed from
    its mailbox (spec `tournament-contact-email`, Another address is confirmed
    from its mailbox).

    Shaped as `PendingEmailChange` is and kept apart from it: that one moves an
    account's identity, this one a parameter of a tournament. One row per
    tournament, so a newer request replaces the key."""

    __tablename__ = "pending_contact_emails"

    id: Mapped[int] = mapped_column(primary_key=True)
    tournament_id: Mapped[int] = mapped_column(ForeignKey("tournaments.id"), unique=True)
    new_email: Mapped[str] = mapped_column(String(320))
    # SHA-256 of the mailed key; the key itself is never stored
    key_hash: Mapped[str] = mapped_column(String(64), unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    tournament: Mapped[Tournament] = relationship()


class TokenArea(enum.StrEnum):
    """What a personal access token may touch (spec `api-tokens`). Payments
    are fencer data: there is no third area."""

    SETUP = "setup"
    DATA = "data"


class TokenLevel(enum.StrEnum):
    """How far a token may go in an area. `WRITE` includes `READ`; an area a
    token may not touch has no grant at all, so there is no `OFF`."""

    READ = "read"
    WRITE = "write"


class ApiToken(Base):
    """A personal access token: a long-lived, individually revocable credential
    for an organizer's own tools (spec `api-tokens`, design add-api-tokens D1,
    D2).

    The token itself is shown once and never stored; `token_hash` is its
    SHA-256. A fast hash is enough because the secret carries 256 bits of
    randomness, and it keeps the per-request lookup cheap. `hint` is the last
    four characters, so the owner can tell two tokens apart.

    Belongs to the account, not to a tournament, so it is no part of the
    tournament export. It ends when revoked, when `expires_at` passes, and when
    the account's sessions are ended (`Fencer.sessions_valid_from`), the same
    watermark sessions are held to; nothing is stamped then, the state is read
    from the account at every request."""

    __tablename__ = "api_tokens"

    id: Mapped[int] = mapped_column(primary_key=True)
    fencer_id: Mapped[int] = mapped_column(ForeignKey("fencers.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(100))
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    hint: Mapped[str] = mapped_column(String(4))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # written at most once a minute, so a read does not take SQLite's write
    # lock on every request (design D7)
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    fencer: Mapped[Fencer] = relationship()
    grants: Mapped[list[ApiTokenGrant]] = relationship(
        back_populates="token", cascade="all, delete-orphan", passive_deletes=True
    )


class ApiTokenGrant(Base):
    """One area a token may touch, and how far (design D2). A `NULL`
    tournament means every tournament the account can open in the console,
    those made later included; a row naming one tournament is how
    per-tournament grants will arrive, as data rather than a migration. Only
    `NULL` rows are written today. The account's own console access is checked
    as well on every request: a grant never reaches past it (D4)."""

    __tablename__ = "api_token_grants"

    id: Mapped[int] = mapped_column(primary_key=True)
    token_id: Mapped[int] = mapped_column(ForeignKey("api_tokens.id", ondelete="CASCADE"))
    tournament_id: Mapped[int | None] = mapped_column(
        ForeignKey("tournaments.id", ondelete="CASCADE")
    )
    area: Mapped[TokenArea] = mapped_column(str_enum(TokenArea, length=10))
    level: Mapped[TokenLevel] = mapped_column(str_enum(TokenLevel, length=10))

    token: Mapped[ApiToken] = relationship(back_populates="grants")

    # NULL is distinct from NULL in a unique index, so this does not stop two
    # all-tournament rows for one area; the one writer makes one per area
    __table_args__ = (
        UniqueConstraint(
            "token_id", "tournament_id", "area", name="uq_api_token_grants_token_tournament_area"
        ),
    )


class ApiTokenActivity(Base):
    """A write made with a token, shown with the token on the Profile page
    (design D8). Reads are not recorded. `path` is the route's template, not
    the requested path, so no query value or identifier other than the
    tournament is kept; the tournament is `tournament_id`, emptied rather than
    deleted with its tournament. Kept 90 days (spec `data-retention`)."""

    __tablename__ = "api_token_activity"

    id: Mapped[int] = mapped_column(primary_key=True)
    token_id: Mapped[int] = mapped_column(
        ForeignKey("api_tokens.id", ondelete="CASCADE"), index=True
    )
    tournament_id: Mapped[int | None] = mapped_column(
        ForeignKey("tournaments.id", ondelete="SET NULL")
    )
    method: Mapped[str] = mapped_column(String(10))
    path: Mapped[str] = mapped_column(String(300))
    status: Mapped[int]
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class OutgoingMail(Base):
    """A message waiting for the transport, or the record that it went (spec
    `outgoing-mail`, design fix-email-findings D8).

    Written in the transaction of the action that caused it, so a message
    exists exactly when its cause took effect, and delivered after the commit
    by `mail.deliver_pending`. No foreign key to anything it is about: a message
    outlives that. The one it has is to its record, and `mailrecords.delete_records`
    clears it before the record goes.

    `raw` is nulled once the row is sent or given up on. Verification,
    password-reset and guest messages carry keys the database otherwise holds
    only as hashes; a key sits here in clear only while its message waits."""

    __tablename__ = "outgoing_mail"

    id: Mapped[int] = mapped_column(primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    recipient: Mapped[str] = mapped_column(String(320))
    subject: Mapped[str] = mapped_column(String(500))
    raw: Mapped[bytes | None] = mapped_column(LargeBinary)
    attempts: Mapped[int] = mapped_column(default=0)
    last_error: Mapped[str | None] = mapped_column(String(1000))
    # a delivery in progress; a claim older than the lease is taken over
    claimed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    failed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # what the console shows of it; None for a message about no registration
    record_id: Mapped[int | None] = mapped_column(ForeignKey("mail_records.id"), index=True)

    record: Mapped[MailRecord | None] = relationship()

    __table_args__ = (Index("ix_outgoing_mail_pending", "sent_at", "failed_at"),)


class MailRecord(Base):
    """What Squire wrote about a registration, as its organizer may read it
    (specs `mail-console`, `outgoing-mail`; design add-mail-tab D1).

    Apart from `OutgoingMail`, which is a delivery queue: that one holds the
    message with its keys and only until it is sent, this one holds the text
    without them and until twelve months after the tournament. The delivery
    columns are copied from the queue row in the commit that writes them.

    `text` never holds a personal link or key, and `attachments` is names
    alone. The registration is null once an import clear has removed it."""

    __tablename__ = "mail_records"

    id: Mapped[int] = mapped_column(primary_key=True)
    tournament_id: Mapped[int] = mapped_column(ForeignKey("tournaments.id"), index=True)
    registration_id: Mapped[int | None] = mapped_column(ForeignKey("registrations.id"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    recipient: Mapped[str] = mapped_column(String(320))
    subject: Mapped[str] = mapped_column(String(500))
    text: Mapped[str] = mapped_column(Text)
    attachments: Mapped[list[str]] = mapped_column(JSON, default=list)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    failed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_error: Mapped[str | None] = mapped_column(String(1000))


class AccountErasure(Base):
    """That a record was erased, and how — never who: no name, no address
    (spec `account-deletion`, A restore reapplies erasures). A point-in-time
    restore reads this table from the latest replica and erases again every
    record it lists, so going back in time cannot bring a person back."""

    __tablename__ = "account_erasures"

    id: Mapped[int] = mapped_column(primary_key=True)
    fencer_id: Mapped[int] = mapped_column(ForeignKey("fencers.id"), index=True)
    # "account": an executed account deletion; "identity": an Admin's erasure
    # of the name, HR ID, club and nationality as well
    kind: Mapped[str] = mapped_column(String(20))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class FencerProfileAudit(Base):
    """Audit trail of fencer profile changes (spec: profile changes are audited)."""

    __tablename__ = "fencer_profile_audit"

    id: Mapped[int] = mapped_column(primary_key=True)
    fencer_id: Mapped[int] = mapped_column(ForeignKey("fencers.id"))
    field: Mapped[str] = mapped_column(String(50))
    old_value: Mapped[str | None] = mapped_column(Text)
    new_value: Mapped[str | None] = mapped_column(Text)
    changed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Tournament(Base):
    __tablename__ = "tournaments"
    __table_args__ = (UniqueConstraint("vs_year", "vs_series"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(100), unique=True)
    display_name: Mapped[str] = mapped_column(String(200))
    # optional free-text subtitle; may be longer than display_name, often empty
    subtitle: Mapped[str | None] = mapped_column(String(400))
    # optional logo stored inline (bounded/re-encoded on upload — see the logo
    # endpoints); kept in the DB so the deployment stays a single SQLite file.
    # Deferred so list queries never drag the blob; presence is read from the
    # always-loaded logo_mime via has_logo.
    logo_bytes: Mapped[bytes | None] = mapped_column(LargeBinary, deferred=True)
    logo_mime: Mapped[str | None] = mapped_column(String(100))
    # the logo's hue band — blue, green or warm — read once on upload and
    # cleared with the logo; null for no logo or an achromatic one. Chooses the
    # card's cover tint among the three pastel tokens (spec tournament-admin)
    logo_tint: Mapped[LogoBand | None] = mapped_column(String(10))
    # the cover ground the organizer chose — a tint, or "photo" while a cover
    # photo is stored — which wins over the logo's band and outlives the logo;
    # null follows the logo, then the slug (spec tournament-admin, The
    # organizer chooses the cover ground)
    cover_tint: Mapped[CoverGround | None] = mapped_column(String(10))
    # the cover photo, stored inline and deferred as the logo is: re-encoded
    # on upload to a bounded JPEG carrying no metadata (spec tournament-admin,
    # The cover photo is stored bounded and bare). Independent of the logo.
    cover_photo_bytes: Mapped[bytes | None] = mapped_column(LargeBinary, deferred=True)
    cover_photo_mime: Mapped[str | None] = mapped_column(String(100))
    # what the card's plate reads where there is no logo, set by the organizer
    # only where the monogram derived from the name will not do; null follows
    # the name (spec tournament-admin, Tournament short code)
    short_code: Mapped[str | None] = mapped_column(String(3))
    date: Mapped[date]
    # the single Tournament Owner (creator, until transferred); nullable only
    # for pre-role tournaments that had no organizers to backfill from
    owner_id: Mapped[int | None] = mapped_column(ForeignKey("fencers.id"))
    # where replies to this tournament's messages go, once its mailbox has
    # confirmed it; null means the owner's account address, derived on every
    # read so that it follows a transfer and an address change. Read through
    # `emails.contact_address` (spec tournament-contact-email)
    contact_email: Mapped[str | None] = mapped_column(String(320))
    # set when the Tournament Owner cancels; a cancelled tournament is hidden
    # from public listings and rejects new registrations, data retained
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # null means draft: invisible to fencers, closed to registration, freely
    # editable into incompleteness. Publication is one-way — no action ever
    # clears this (design D1 of add-explicit-publishing)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    published_by_id: Mapped[int | None] = mapped_column(ForeignKey("fencers.id"))
    # when the 12-month pass removed this tournament's bank text, contact
    # addresses and free-text details (spec data-retention); null until then.
    # The pass selects on it, so each tournament is pruned once
    personal_data_pruned_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    language: Mapped[str] = mapped_column(String(10), default="cs")
    # the town the tournament is held in, plain text: everyone knows where
    # Berlin is, and a card has room for the name and nothing more
    city: Mapped[str | None] = mapped_column(String(120))
    # where in that town, inline markdown so a venue can carry a map link;
    # read on the tournament's own page, never on a card
    address: Mapped[str | None] = mapped_column(String(300))
    # optional free-form plain text, presented with line breaks preserved;
    # never interpreted as markup
    description: Mapped[str | None] = mapped_column(Text)
    # informational only; never gates registration (design D7)
    qualification_open: Mapped[bool] = mapped_column(default=True)
    qualification_criteria: Mapped[str | None] = mapped_column(Text)
    # optional plain text shown only on the registration form — the place for
    # registration/payment notes that do not belong on the public info screen
    registration_instructions: Mapped[str | None] = mapped_column(Text)
    # where this tournament's registration is held when Squire does not hold it
    # (spec external-registration). Mandatory to publish a tournament the
    # organizer keeps, optional otherwise. Squire never fetches it, never checks
    # that it resolves and never reports it as dead: what it points at is not
    # Squire's to know, and a check made at save time proves nothing about the
    # moment a fencer follows it (design add-external-registration D1)
    external_registration_url: Mapped[str | None] = mapped_column(
        String(constraints.EXTERNAL_REGISTRATION_URL_MAX_LENGTH)
    )
    # public-facing titular organizers (clubs/entities), each {"name", "link"};
    # independent of the account-based console access in TournamentOrganizer.
    # Entries may still be bare strings from a partially-migrated or
    # restored-from-old-export deployment; read via organizers_list().
    organizers: Mapped[list] = mapped_column(JSON, default=list)
    registration_opens: Mapped[date | None]
    # the wall-clock time registration opens on `registration_opens`, read in
    # this tournament's `timezone`. Unset means the start of that local day,
    # which is what a tournament carrying only the date has always meant. It is
    # a child of the date, never a value of its own: clearing the date clears
    # it (design add-registration-open-time D9)
    registration_opens_time: Mapped[time | None]
    registration_closes: Mapped[date | None]
    # freezes the roster for amendments independently of registration close;
    # unset means "same window as registration" (setup.amendment_availability)
    amendments_close: Mapped[date | None]
    # the date by which team rosters are expected to reach their disciplines'
    # minimum size; meaningful only when a team discipline exists. Checks, it
    # never enforces — no roster is locked, no team is cancelled or waitlisted,
    # and no capacity is freed on account of it (design team-disciplines D7)
    team_composition_deadline: Mapped[date | None]

    # this tournament's own local zone, as an IANA identifier. Every date on
    # the timeline is read as a day in it and the opening time as a wall clock
    # in it — not just the opening, or a tournament would open at 18:00 local
    # and close at 01:59 local (design add-registration-open-time D2). Non-null
    # with a default: a nullable zone would leave every read site to decide
    # what NULL means, and they would drift
    timezone: Mapped[str] = mapped_column(String(64), default=constraints.DEFAULT_TIMEZONE)

    # Five stored flags, of two kinds — and the difference is the point.
    #
    # `feature_schedule`, `feature_teams` and `feature_extras` are features in
    # the sense `tournament-features` fixes: each governs which controls Setup
    # offers and changes nothing a fencer experiences. A hidden extra item is
    # still sold, a hidden team discipline still takes teams.
    #
    # `feature_qualification` is the fourth feature and the one named
    # exception: it hides Setup's controls like the others, and it also decides
    # whether the disciplines' qualification criteria are in force at all, so
    # turning it off withdraws them from fencers (`qualification.in_force`).
    # The stored criteria are kept either way.
    #
    # `feature_payments` is not one of those. It suspends the payment
    # machinery — no window, no mail, no reconciliation (spec payments) — and
    # so stands beside the tournament's mode, `registrations_kept_by` below,
    # as the second setting that changes what Squire does rather than what it
    # shows. It is stored here because it always has been, not because it is
    # the same kind of thing.
    #
    # No name is derived from how many are enabled. There is no easy or
    # advanced mode: that named a state nothing stored, and every surface had
    # to compute it (spec tournament-features). And none is re-derived from
    # the tournament's contents — adding a team discipline does not turn
    # feature_teams on. They record what the organizer asked to see.
    feature_schedule: Mapped[bool] = mapped_column(default=False)
    feature_payments: Mapped[bool] = mapped_column(default=False)
    feature_teams: Mapped[bool] = mapped_column(default=False)
    feature_extras: Mapped[bool] = mapped_column(default=False)
    feature_qualification: Mapped[bool] = mapped_column(default=False, server_default=false())

    # The tournament's **mode**, and the only thing in the product so called
    # (spec tournament-mode): `SQUIRE` is automatic mode, `ORGANIZER` manual.
    # Stored under this name rather than as `mode` because a column reading
    # `manual` would not say manual what; every surface an organizer reads
    # calls it the mode.
    #
    # Manual mode closes in-app registration and takes the tournament out of
    # the scheduler's pass entirely — a structural exclusion rather than a
    # per-registration check, so a registration created by any path is safe by
    # construction. Every tournament predating this is `SQUIRE`, which is what
    # all of them were
    registrations_kept_by: Mapped[RegistrationsKeptBy] = mapped_column(
        str_enum(RegistrationsKeptBy), default=RegistrationsKeptBy.SQUIRE
    )

    # payment and reservation parameters
    # how a seat is held (see PaymentMode); `immediate` is what every
    # tournament created before the mode existed does, so it is the default
    payment_mode: Mapped[PaymentMode] = mapped_column(
        str_enum(PaymentMode), default=PaymentMode.IMMEDIATE
    )
    # the date the tournament's seating settles: after it, registration is
    # still accepted but grants only a queue position, and money still owed on
    # a seated registration is overdue. Optional — unset it resolves to
    # registration_closes, which itself resolves to `date`
    # (setup.seating_deadline_for), mirroring amendments_close
    seating_deadline: Mapped[date | None]
    # flat deposit owed at registration in `deposit` mode, in whole units of
    # local_currency, with the independent EUR figure alongside it like every
    # other price. Never a percentage: a percentage would move when a
    # registration is amended, after it had already been paid (design D4)
    deposit_amount: Mapped[int | None]
    deposit_amount_eur: Mapped[int | None]
    # Substitutes who pay take free places by themselves (spec tournament-admin,
    # Paying substitutes may take free places). Off, money sent from the queue
    # waits for the organizer; on, a registration waiting wholly in the queue is
    # told its claim and a payment of it seats it where every discipline it
    # waits for has a free place (spec seating-queue).
    queue_payment_seats: Mapped[bool] = mapped_column(default=False)
    # set by the settlement pass, by the deadline tick or by the organizer
    # settling early. Settlement is one-shot: its predicate is "reserved and
    # seated", which is exactly what admit_substitute produces, so without
    # this stamp every later tick would demote the fencers the organizer had
    # just promoted (design D6)
    seating_settled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # the shipped default was 10, before the 2-7 range existed; live
    # tournaments that predate it still carry 10 (design add-payment-modes
    # Decision 9, enforced on write only). A tournament created since then
    # gets the range's max instead, so the field it lands on already matches
    # the hint text a new organizer reads next to it.
    reservation_validity_days: Mapped[int] = mapped_column(
        default=constraints.RESERVATION_VALIDITY_DAYS_MAX
    )
    reminder_day: Mapped[int] = mapped_column(default=5)
    amount_tolerance_percent: Mapped[int] = mapped_column(default=5)
    refundable_until: Mapped[date | None]
    bank_account: Mapped[str | None] = mapped_column(String(50))
    # the account's holder as the bank knows it: the beneficiary name an EPC
    # (EUR) payment code must carry, and without which no EUR code is drawn
    bank_account_holder: Mapped[str | None] = mapped_column(String(70))
    # how long after expiry a VS-matched payment may still reinstate a
    # reservation, subject to capacity (matching.py); 0 disables automatic
    # reinstatement and routes every post-expiry payment to organizer action
    expiry_grace_hours: Mapped[int] = mapped_column(default=48)

    # variable-symbol series: the YY and NN of every VS this tournament issues
    # (design Decision 1). The prefix is documentation only — matching never
    # parses it to pick a tournament, it only resolves the whole VS value
    # (design Decision 4). vs_next_seq is the next `nnn` to allocate.
    vs_year: Mapped[int]
    vs_series: Mapped[int]
    vs_next_seq: Mapped[int] = mapped_column(default=1)

    # currency: every configured price and every computed total is in whole
    # units of local_currency. When eur_payments_enabled and local_currency is
    # not already EUR, every priced thing additionally carries an independent,
    # organizer-typed EUR price (Discipline.fee_eur etc.) — never derived from
    # the local one. eur_rate is a Setup convenience only: local-currency units
    # per 1 EUR, read by exactly one thing, the recalculate-missing action that
    # fills empty price fields from filled ones. It is read by no pricing,
    # matching, email, or QR path — see pricing.selection_total and
    # matching.match_new_transactions, neither of which consults it.
    local_currency: Mapped[Currency] = mapped_column(str_enum(Currency), default=Currency.CZK)
    eur_payments_enabled: Mapped[bool] = mapped_column(default=False)
    # 2 decimal places — what an organizer actually types, not a computed
    # figure needing extra precision (schemas.TournamentUpdate quantizes on write)
    eur_rate: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))

    # the bank feed token, sealed under the deployment's own key and never
    # stored readable (app.secretbox; spec tournament-admin, A feed token is
    # kept encrypted). Read through `fio_token_plain`, nowhere else
    fio_token: Mapped[str | None] = mapped_column(String(400))

    @property
    def fio_token_configured(self) -> bool:
        """Whether a token is on file. The token itself never leaves the
        server; the console offers the poll action and deposit mode on this, so
        a key going missing does not change the tournament's payment rules
        behind the organizer's back (design encrypt-fio-token D3)."""
        return bool(self.fio_token)

    @property
    def fio_token_plain(self) -> str | None:
        """The token as the bank wants it, or `None` where none is on file or
        the deployment's key no longer opens the stored one."""
        return secretbox.open_(self.fio_token) if self.fio_token else None

    @property
    def fio_token_readable(self) -> bool:
        """Whether the token on file can be read: false where it was sealed
        under a key this deployment no longer has, and has to be entered
        again."""
        return self.fio_token_plain is not None

    output_sheet_url: Mapped[str | None] = mapped_column(String(300))
    # taxonomy code (design discipline-identity D5) -> HR category keyword,
    # overriding the built-in default. Keyed by classification, not by
    # discipline identity, so disciplines sharing a classification (tiers)
    # share one entry and cannot drift apart.
    hr_category_map: Mapped[dict] = mapped_column(JSON, default=dict)

    # legacy billable extras; early-bird prices apply within the optional
    # window. Kept for pre-itemized tournaments so their totals stay
    # reproducible; tournaments with extra_items/discounts ignore these.
    early_bird_until: Mapped[date | None]
    weapon_rental_fee: Mapped[int] = mapped_column(default=0)
    weapon_rental_fee_early: Mapped[int | None]
    afterparty_fee: Mapped[int] = mapped_column(default=0)
    afterparty_fee_early: Mapped[int | None]

    # ordered pricing discounts: [{name, condition, effect, scope}], where a
    # `fixed` effect is {kind, value, value_eur} — value_eur is the EUR amount,
    # an independent organizer decision like every other EUR price, present
    # only in local + EUR mode; a `percent` effect is currency-neutral and
    # carries only {kind, value}. Shape is validated in schemas and
    # interpreted in pricing.py
    discounts: Mapped[list] = mapped_column(JSON, default=list)

    @property
    def has_logo(self) -> bool:
        # reads the always-loaded mime, never the deferred blob
        return self.logo_mime is not None

    @property
    def has_cover_photo(self) -> bool:
        # as has_logo: the mime, never the deferred blob
        return self.cover_photo_mime is not None

    @property
    def vs_prefix(self) -> int:
        """The YYNN an issued variable symbol starts with; display only."""
        return (self.vs_year % 100) * 100 + self.vs_series

    @property
    def is_event(self) -> bool:
        """Whether this is an event rather than a tournament: it has no
        discipline of either kind. Derived and never stored, so adding the
        first one is all it takes (spec discipline-less-events)."""
        return not self.disciplines

    @property
    def shows_eur(self) -> bool:
        """Whether EUR is an accepted second currency alongside the local one.
        False for an EUR-priced tournament (its local figure already is the
        EUR one) — the single condition every EUR presentation, pricing, and
        matching path consults. Does not depend on eur_rate, which is a Setup
        convenience only and plays no part in whether EUR applies."""
        return self.eur_payments_enabled and self.local_currency != Currency.EUR

    @property
    def takes_eur(self) -> bool:
        """Whether any payment is asked for in EUR — as the only currency or as
        the second. Where it is, the account holder is mandatory, since every
        EUR code is an EPC code and that format requires a beneficiary name."""
        return self.local_currency == Currency.EUR or self.shows_eur

    owner: Mapped[Fencer | None] = relationship(foreign_keys=[owner_id])
    disciplines: Mapped[list[Discipline]] = relationship(
        back_populates="tournament", order_by=lambda: [Discipline.ordinal, Discipline.id]
    )
    extra_items: Mapped[list[ExtraItem]] = relationship(back_populates="tournament")
    discount_codes: Mapped[list[DiscountCode]] = relationship(
        order_by=lambda: DiscountCode.id, viewonly=False
    )
    registrations: Mapped[list[Registration]] = relationship(back_populates="tournament")
    # account-based console access rows (exposed via the /team API); distinct
    # from `organizers`, the public-facing titular-organizer name+link list
    console_organizers: Mapped[list[TournamentOrganizer]] = relationship(
        back_populates="tournament"
    )


class Discipline(Base):
    """A competition category offered by one tournament.

    Identity is the slug: short, stable, organizer-visible, unique within the
    tournament. Classification is the three facets — weapon, gender,
    material — carried separately, so several disciplines MAY share a
    classification (tiers, or individual-plus-team in one weapon). No field
    here is called `code`: that name is what collapsed identity and
    classification together before this split (design discipline-identity D5).
    """

    __tablename__ = "disciplines"
    __table_args__ = (UniqueConstraint("tournament_id", "slug"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    tournament_id: Mapped[int] = mapped_column(ForeignKey("tournaments.id"))
    # display order among the tournament's disciplines, organizer-set via the
    # Setup table's up arrow; ties (e.g. a row created without one) fall back
    # to `id`, which is what an unordered tournament already sorted by
    ordinal: Mapped[int] = mapped_column(default=0)
    slug: Mapped[str] = mapped_column(String(30))
    name: Mapped[str] = mapped_column(String(100))
    # classification: the five taxonomy weapons are offered as suggestions,
    # but any weapon is accepted (design discipline-identity D4); gender and
    # material stay closed sets
    weapon: Mapped[str] = mapped_column(String(30))
    gender: Mapped[str] = mapped_column(String(1))
    material: Mapped[str] = mapped_column(String(10))
    # individual or team (design team-disciplines D1); frozen once any
    # RegistrationDiscipline or Team references this row (enforced in the
    # router, not here). For a TEAM discipline, capacity counts teams and fee/
    # fee_early/fee_eur/fee_early_eur are per team, not per member (design D2)
    kind: Mapped[DisciplineKind] = mapped_column(
        str_enum(DisciplineKind), default=DisciplineKind.INDIVIDUAL
    )
    team_min: Mapped[int | None]
    team_max: Mapped[int | None]
    capacity: Mapped[int]
    # unit price; nullable so a Setup row can exist before pricing is decided
    # (setup_missing gates registration until every discipline is priced)
    fee: Mapped[int | None]
    fee_early: Mapped[int | None]
    # EUR prices, present only in local + EUR mode. Authoritative organizer
    # decisions, never derived from fee/fee_early (design Decision 1) — see
    # Tournament.eur_rate for the one place a rate is allowed to touch money.
    fee_eur: Mapped[int | None]
    fee_early_eur: Mapped[int | None]
    # optional schedule (mainly multi-day events) and ruleset reference; purely
    # informational, never touches pricing. The ruleset is inline markdown
    # (`organizer-prose`), so one field carries the name and any links to the
    # rules — several, when they are published in several languages.
    schedule_when: Mapped[str | None] = mapped_column(String(200))
    schedule_where: Mapped[str | None] = mapped_column(String(300))
    ruleset: Mapped[str | None] = mapped_column(String(500))

    @property
    def taxonomy_code(self) -> str:
        """The join key to everything outside this discipline — HR category
        mapping, ratings snapshots (design discipline-identity D5). Never this
        discipline's identity: several disciplines MAY derive the same code."""
        return taxonomy.taxonomy_code(self.weapon, self.gender, self.material)

    tournament: Mapped[Tournament] = relationship(back_populates="disciplines")
    # the conditions stated for whom this discipline is meant, in the
    # organizer's order. Stored whatever the qualification feature says; which
    # of them are in force is `qualification.in_force`, never this list
    criteria: Mapped[list[DisciplineCriterion]] = relationship(
        order_by=lambda: [DisciplineCriterion.ordinal, DisciplineCriterion.id],
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class DisciplineCriterion(Base):
    """One qualification condition of one discipline (spec
    qualification-criteria, design add-qualification-criteria D1).

    A row rather than an entry in a JSON list, so that each one's invariant is
    the schema's to hold: a HEMA Ratings condition carries a bound and a whole
    threshold and no text, a free-text one carries text and nothing else. The
    rules that need the discipline or the tournament to decide — which kinds a
    discipline accepts, one condition per bound, a non-empty range — are
    `qualification.validate`, run on every save.

    A statement, not a check: nothing reads these rows against a registration
    (spec qualification-criteria)."""

    __tablename__ = "discipline_criteria"
    __table_args__ = (
        CheckConstraint(
            "(kind IN ('hr_rating', 'hr_rank')"
            " AND bound IS NOT NULL AND threshold IS NOT NULL AND text IS NULL)"
            " OR (kind = 'text' AND bound IS NULL AND threshold IS NULL AND text IS NOT NULL)",
            name="kind_columns",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    discipline_id: Mapped[int] = mapped_column(
        ForeignKey("disciplines.id", ondelete="CASCADE"), index=True
    )
    # the condition's place in the sentence, as the organizer ordered it
    ordinal: Mapped[int]
    kind: Mapped[CriterionKind] = mapped_column(str_enum(CriterionKind, length=20))
    bound: Mapped[CriterionBound | None] = mapped_column(str_enum(CriterionBound, length=10))
    # a whole number: organizers write 1000 and 1400, and it reads as typed
    threshold: Mapped[int | None]
    text: Mapped[str | None] = mapped_column(String(constraints.QUALIFICATION_TEXT_MAX_LENGTH))


class DisciplineExclusion(Base):
    """Two individual disciplines a fencer may not enter together on a
    registration of their own making (spec discipline-exclusivity, design
    add-discipline-exclusivity D1).

    Only exclusive pairs are stored; every other pair combines. The ids are
    stored in ascending order, so the relation is symmetric by construction and
    a pair cannot be stored twice. There is no tournament column: both
    disciplines belong to one tournament, and every writer
    (`exclusivity.seed`, `exclusivity.replace`, the restore) takes them from
    the tournament it acts on.

    A statement for the fencer's form and the fencer's submissions only. The
    organizer's paths never read it (spec discipline-exclusivity, The organizer
    is not bound by exclusive pairs)."""

    __tablename__ = "discipline_exclusions"
    __table_args__ = (
        CheckConstraint("discipline_a_id < discipline_b_id", name="ordered_pair"),
        UniqueConstraint("discipline_a_id", "discipline_b_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    # the unique pair leads with this column, so it needs no index of its own
    discipline_a_id: Mapped[int] = mapped_column(ForeignKey("disciplines.id", ondelete="CASCADE"))
    discipline_b_id: Mapped[int] = mapped_column(
        ForeignKey("disciplines.id", ondelete="CASCADE"), index=True
    )


class ExtraItem(Base):
    """An organizer-defined billable extra service ("afterparty saturday",
    "t-shirt"), freely named, categorized for discount scoping."""

    __tablename__ = "extra_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    tournament_id: Mapped[int] = mapped_column(ForeignKey("tournaments.id"))
    name: Mapped[str] = mapped_column(String(200))
    category: Mapped[ExtraCategory] = mapped_column(str_enum(ExtraCategory))
    price: Mapped[int]
    # EUR price, present only in local + EUR mode. Authoritative, never
    # derived from `price` (design Decision 1).
    price_eur: Mapped[int | None]
    # per-registration quantity limit; 1 renders as a checkbox
    max_qty: Mapped[int] = mapped_column(default=1)
    # pieces the tournament has to give across all registrations; null is
    # unlimited. A full item is sold out and has no queue (spec item-capacity)
    capacity: Mapped[int | None]
    # the organizer lists the item's attendees publicly. Kept as set whatever
    # the category, and read only together with it (`entrants.has_public_roster`)
    public_roster: Mapped[bool] = mapped_column(default=True)
    # optional descriptive fields shown when the item is presented
    # informationally; never affect pricing
    schedule_when: Mapped[str | None] = mapped_column(String(200))
    schedule_where: Mapped[str | None] = mapped_column(String(300))
    remark: Mapped[str | None] = mapped_column(String(500))
    # optional single option the fencer answers when selecting this item (e.g.
    # label "size"). With choices the answer must be one of them; without, it is
    # free text. No label means the item takes no option. Never affects pricing.
    option_label: Mapped[str | None] = mapped_column(String(50))
    option_choices: Mapped[list] = mapped_column(JSON, default=list)

    @property
    def takes_option(self) -> bool:
        return bool(self.option_label)

    tournament: Mapped[Tournament] = relationship(back_populates="extra_items")


class DiscountCode(Base):
    """A private discount an organizer hands out: whoever types `code` gets
    `effect`, and nobody else learns it exists (spec discount-codes).

    Its own table and not more rows of `Tournament.discounts`, which is served
    to every visitor and offers nothing to count against or to lock (design
    add-discount-codes D1). `effect` has the shape of a discount's. An empty
    `scope` is the whole total; a fixed effect always has one.

    Uses are not stored: they are the live registrations carrying the code
    (`discount_codes.uses`)."""

    __tablename__ = "discount_codes"
    __table_args__ = (UniqueConstraint("tournament_id", "code"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    tournament_id: Mapped[int] = mapped_column(ForeignKey("tournaments.id"))
    # normalized (`discount_codes.normalize`), as the organizer's slug is
    code: Mapped[str] = mapped_column(String(32))
    name: Mapped[str] = mapped_column(String(200))
    # None is unlimited
    max_uses: Mapped[int | None]
    effect: Mapped[dict] = mapped_column(JSON)
    scope: Mapped[list] = mapped_column(JSON, default=list)


class OrganizerRequest(Base):
    """A plea for the global Organizer role. At most one pending per account;
    decided pleas are kept as history, so re-pleading creates a new row."""

    __tablename__ = "organizer_requests"

    id: Mapped[int] = mapped_column(primary_key=True)
    fencer_id: Mapped[int] = mapped_column(ForeignKey("fencers.id"))
    message: Mapped[str | None] = mapped_column(Text)
    state: Mapped[RequestState] = mapped_column(
        str_enum(RequestState), default=RequestState.PENDING
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    decided_by: Mapped[int | None] = mapped_column(ForeignKey("fencers.id"))

    fencer: Mapped[Fencer] = relationship(foreign_keys=[fencer_id])


class TournamentOrganizer(Base):
    __tablename__ = "tournament_organizers"
    __table_args__ = (UniqueConstraint("tournament_id", "fencer_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    tournament_id: Mapped[int] = mapped_column(ForeignKey("tournaments.id"))
    fencer_id: Mapped[int] = mapped_column(ForeignKey("fencers.id"))

    tournament: Mapped[Tournament] = relationship(back_populates="console_organizers")
    fencer: Mapped[Fencer] = relationship()


class Registration(Base):
    """One fencer's entry to one tournament; starts life as a reservation."""

    __tablename__ = "registrations"
    __table_args__ = (
        UniqueConstraint("tournament_id", "fencer_id"),
        # one registration per fencer-list row of a tournament: the backstop
        # that makes issuing idempotent. Per tournament, because a row's id is
        # only unique within it — an `imp:` key is a content fingerprint, and
        # two tournaments importing the same row, or a restored copy beside its
        # original, carry the same one (design export-tournament-settings D3).
        # Named, because the convention would give it the name the constraint
        # above already holds
        UniqueConstraint(
            "tournament_id", "source_row_id", name="uq_registrations_tournament_id_source_row_id"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    tournament_id: Mapped[int] = mapped_column(ForeignKey("tournaments.id"))
    fencer_id: Mapped[int] = mapped_column(ForeignKey("fencers.id"))
    registered_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    state: Mapped[RegistrationState] = mapped_column(
        str_enum(RegistrationState), default=RegistrationState.RESERVED
    )
    # unique across the whole deployment, not just this tournament (design
    # Decision 4); the backstop that turns a counter race into a retry
    # instead of two registrations sharing one VS
    vs: Mapped[int | None] = mapped_column(unique=True)
    total_amount: Mapped[int] = mapped_column(default=0)
    # the EUR total, stored at registration exactly as total_amount is, and
    # NULL for a tournament that does not price in EUR (design Decision 1) —
    # never recomputed on read, never moved by a later price or rate change
    total_eur: Mapped[int | None]
    # The claim: what this registration would be priced at with every queued
    # individual placement seated, stored beside the totals and recomputed with
    # them (`pricing.reprice`), so every instruction and QR code states one
    # stored amount. Set only while the tournament lets paying substitutes take
    # places and the registration waits wholly in the queue with its clocks
    # running; null otherwise. What is still to pay of it is derived, as every
    # outstanding figure is (spec seating-queue, A paying substitute takes free
    # places).
    claim_total: Mapped[int | None]
    claim_total_eur: Mapped[int | None]
    # The code this registration was priced with. Stays on an expired or
    # cancelled row, whose revival keeps the price it was quoted; a new cycle
    # overwrites it (design add-discount-codes D3).
    discount_code_id: Mapped[int | None] = mapped_column(ForeignKey("discount_codes.id"))
    # Whether that code brought a lane's total to zero: a fact about the price,
    # written by `pricing.reprice` alone, which `settled` reads. Not derivable
    # from the columns: a code on a selection that was free anyway leaves the
    # same zero behind and has covered nothing (design add-discount-codes D4).
    code_covered: Mapped[bool] = mapped_column(default=False)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Both lifecycle clocks are dormant for this registration, by virtue of its
    # origin: it was issued for a row that states who is competing rather than
    # taken from someone registering now (spec imported-registrations, "An
    # issued registration's clocks never start"). It carries no due date, opens
    # no payment window, never expires for non-payment, is never reminded, and
    # is never demoted when seating settles — permanently, whatever the
    # tournament's payments feature, payment mode or seating deadline later
    # says.
    #
    # `registration` already knows this idea: both clocks are dormant while the
    # payments feature is off. This is the same dormancy reached by a second
    # cause, so it is a property of the registration rather than a test the
    # scheduler makes — a stored fact is one thing to get right in one place,
    # and forgetting an origin test in one of four passes mails people who
    # registered a season ago (design Decision 3).
    #
    # What is dormant is the passage of time, not the money: an issued
    # registration is matched, linked and credited like any other.
    clocks_dormant: Mapped[bool] = mapped_column(default=False)
    # The fencer-list row this registration was issued for — `imp:<key>` or
    # `man:<id>` — where it was issued rather than made by someone registering.
    #
    # It is the row's identity, not a back-reference: the registration takes the
    # row's place in the fencer list under this id, so the fencer keeps the
    # fixed number they were given when the row was born (spec etl-console,
    # Fixed fencer number) and the list does not show them twice, once as a row
    # and once as a registration. Unique within the tournament (see
    # `__table_args__`).
    source_row_id: Mapped[str | None] = mapped_column(String(80))
    # The seat's own address, where it differs from the address of the account
    # holding it. Written by a substitution that kept the address the seat came
    # with: a club that entered three people under one address keeps that
    # address when one of the three is replaced, and it cannot be written onto
    # the substitute's fencer record, which is a different person's and carries
    # an address of its own (spec `registration`, "A registration may carry a
    # contact address of its own").
    #
    # **It is not credentials.** Nothing can be signed in with it, no account is
    # created for it, and it is not unique — several seats may share one. Every
    # message Squire sends about this registration goes here where it is set;
    # `emails.recipient` is the one place that decides.
    contact_email: Mapped[str | None] = mapped_column(String(320))
    # Whether this is a guest registration, and which manage key is current
    # (spec `guest-registration`). `None`: entered by an account, issued or
    # entered by hand — there is no manage link and no message carries one. A
    # number: the generation the link's key is derived from (design D4). The
    # key is an HMAC over the registration's id and this number, so it can be
    # mailed again by any later message without being stored, and incrementing
    # the number kills every link mailed so far.
    manage_key_generation: Mapped[int | None]
    reminded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    refundable: Mapped[bool | None]
    refund_state: Mapped[RefundState] = mapped_column(
        str_enum(RefundState), default=RefundState.NOT_APPLICABLE
    )
    # What this registration has been credited is **not stored**. It is the sum
    # of its live `PaymentCredit` rows in one currency lane, and every figure
    # built on it — what is owed, whether it is settled, when it became paid —
    # is derived below.
    #
    # Two counters stood here and were moved by `+=` and `-=` at six call
    # sites. Nothing recorded what they were the sum of, so the figure could
    # not be recomputed, could not be checked, and could not say what it was
    # made of: a clear was refused outright rather than unwind one, a withdrawn
    # link could orphan money inside one, and a fresh registration cycle zeroed
    # the local one while leaving the EUR one standing. See the `PaymentCredit`
    # docstring and design `derive-balances-from-credits`.
    #
    # A registration settled by hand credits **nothing**. That mark is a
    # waiver, not a payment, and is a row in `PaymentWaiver`.
    credits: Mapped[list[PaymentCredit]] = relationship(
        back_populates="registration",
        order_by=lambda: [PaymentCredit.created_at, PaymentCredit.id],
    )
    waivers: Mapped[list[PaymentWaiver]] = relationship(
        back_populates="registration",
        order_by=lambda: [PaymentWaiver.created_at, PaymentWaiver.id],
    )

    @property
    def items_only(self) -> bool:
        """Whether it holds items and neither a placement nor a team: what an
        event sells (spec discipline-less-events). Read off the row and not the
        tournament, so a registration keeps its terms after the event gains its
        first discipline."""
        return not self.entries and not self.teams and bool(self.extra_selections)

    @property
    def fully_queued(self) -> bool:
        """Whether this registration sits entirely below the line — every
        individual entry a substitute placement and every team waitlisted.
        Vacuously true on whichever axis carries nothing, so a team-only
        registration is judged on its teams alone (design team-disciplines
        task 5.2). Items alone are no place in any queue, and owe.

        Nothing is owed from the queue (design add-payment-modes D5), so this
        is what the confirmation email, the payment-instructions endpoint and
        the reminder pass all ask before offering or chasing money."""
        return (
            not self.items_only
            and all(entry.is_substitute for entry in self.entries)
            and all(team.waitlisted for team in self.teams)
        )

    @property
    def waiting_in_queue(self) -> bool:
        """Whether this registration sits entirely in the substitute queue: it
        holds at least one placement, and every one of them is below the line.

        Not `fully_queued`, which is vacuously true of a registration holding
        nothing. This is the question money asks — such a registration holds
        no place, so it is not credited (`matching`) and never reads as paid
        whatever it has been credited (`settled`) — and a registration with
        nothing in it is not waiting for anything."""
        return bool(self.entries or self.teams) and self.fully_queued

    @property
    def holds_queued_placement(self) -> bool:
        """Whether any part of this registration sits below the line — one
        substitute entry or one waitlisted team is enough.

        Distinct from `fully_queued`, which asks whether *everything* is below
        it. This is the question a lapsing payment window asks: a registration
        with anything in the queue is demoted rather than expired, so that
        money owed for a seat never costs a queue place that owed nothing
        (spec: registration, "Reservation lifecycle")."""
        return any(entry.is_substitute for entry in self.entries) or any(
            team.waitlisted for team in self.teams
        )

    @property
    def audit_label(self) -> str:
        """How this registration names itself in an audit line or an event.

        Its variable symbol where it has one, because that is what an organizer
        reading a bank statement sees. Where it has none — a registration on a
        tournament whose organizer keeps the roster, which Squire never gave a
        symbol to quote — the fencer, which is what identifies it there. Never
        "VS None", which is a line that says the symbol is missing rather than
        that there was never one to miss."""
        if self.vs is not None:
            return f"VS {self.vs}"
        return f"registrace {self.id} ({self.fencer.display_name})"

    # ---- money: every figure below is derived, none is stored ---------------
    #
    # Each is recomputed from the live rows in `credits` and `waivers`, so a
    # reversal is reflected by the next reading with nothing anywhere to
    # adjust. `settled` and the two credited sums carry SQL expressions beside
    # their Python bodies, so that counting seats and selecting the
    # registrations a lifecycle pass acts on stay single queries.

    @property
    def live_credits(self) -> list[PaymentCredit]:
        """This registration's credits that still count, oldest first — the
        order they were appended, which is the order Squire learned of them."""
        return [credit for credit in self.credits if credit.reversed_at is None]

    @property
    def active_waiver(self) -> PaymentWaiver | None:
        """The waiver standing over this registration, if one is. The latest
        live entry: granting, revoking and granting again leaves three rows,
        and it is the last that says what is true now."""
        live = [waiver for waiver in self.waivers if waiver.revoked_at is None]
        return live[-1] if live else None

    def lane_of(self, currency: Currency) -> str | None:
        """Which currency lane a credit in this currency counts toward, or None
        where the tournament does not price in it. The same judgement
        `matching.match_currency` makes of a transaction, asked here of a
        credit that has already been written."""
        if currency == self.tournament.local_currency:
            return "local"
        if currency == Currency.EUR and self.tournament.shows_eur:
            return "eur"
        return None

    def credited_in(self, which: str) -> int:
        """What has been credited in one lane, in cents: the sum of the live
        credits that count toward it. The two lanes are never summed."""
        return sum(
            credit.amount_cents
            for credit in self.live_credits
            if self.lane_of(credit.currency) == which
        )

    @hybrid_property
    def credited_local_cents(self) -> int:
        return self.credited_in("local")

    @credited_local_cents.inplace.expression
    @classmethod
    def _credited_local_expression(cls) -> ColumnElement[int]:
        return _credited_sql(cls, _tournament_value(cls, Tournament.local_currency))

    @hybrid_property
    def credited_eur_cents(self) -> int:
        return self.credited_in("eur")

    @credited_eur_cents.inplace.expression
    @classmethod
    def _credited_eur_expression(cls) -> ColumnElement[int]:
        # zero where EUR is not a second currency, so that an EUR-priced
        # tournament — whose local lane already is the EUR one — never counts
        # the same money in both
        return case(
            (_shows_eur_sql(cls), _credited_sql(cls, literal(Currency.EUR))),
            else_=literal(0),
        )

    @property
    def outstanding_cents(self) -> int:
        """What is owed in the local lane: the total less what the live credits
        sum to. A registration settled by hand is the one case this figure does
        not answer on its own — nothing was credited and nothing is due — and
        the surfaces read `waived` beside it and say *waived*."""
        return self.total_amount * 100 - self.credited_in("local")

    @property
    def outstanding_eur_cents(self) -> int | None:
        """None when this registration has no EUR total to owe against."""
        if self.total_eur is None:
            return None
        return self.total_eur * 100 - self.credited_in("eur")

    def outstanding_in(self, which: str) -> int:
        """The lane's outstanding as a number. A registration carrying no EUR
        total owes nothing in EUR rather than owing an unknown — the same
        reading `tolerance_cents` below takes of a missing total."""
        if which == "local":
            return self.outstanding_cents
        return self.outstanding_eur_cents or 0

    def tolerance_cents(self, tournament: Tournament, which: str) -> float:
        """Tolerance as a percentage of the registration's stable total in this
        currency lane — not of a shrinking remainder, which would tighten with
        every partial payment already credited."""
        total = self.total_amount if which == "local" else (self.total_eur or 0)
        return total * 100 * tournament.amount_tolerance_percent / 100

    @property
    def paid_lane(self) -> str:
        """The lane the money came in, which decides what the balance is stated
        in and which total settles the registration. EUR only where the EUR
        lane holds credit, the local one holds none, and there is an EUR total
        to owe against; the local lane otherwise, that being the price the
        tournament quotes first."""
        if self.credited_in("eur") and not self.credited_in("local") and self.total_eur is not None:
            return "eur"
        return "local"

    def settles_in(self, which: str) -> bool:
        """Whether this lane's credits cover this lane's own total within
        tolerance. The lanes are asked separately and never summed."""
        return self.credited_in(which) > 0 and self.outstanding_in(which) <= self.tolerance_cents(
            self.tournament, which
        )

    @property
    def settling_lane(self) -> str | None:
        """The lane that settled this registration, or None if none did.

        **Either lane settles it** — a registration owing 1100 Kč or 45 € part
        paid in both is not settled, and a further credit reaching one lane's
        own total is (spec payments, Amount tolerance). This is not
        `paid_lane`, which decides what the *balance* is stated in and is a
        different question with a different answer whenever money came in both.
        """
        for which in ("local", "eur"):
            if self.settles_in(which):
                return which
        return None

    @hybrid_property
    def waived(self) -> bool:
        """Settled by a person saying so, with no money passing."""
        return self.active_waiver is not None

    @waived.inplace.expression
    @classmethod
    def _waived_expression(cls) -> ColumnElement[bool]:
        return exists(
            select(PaymentWaiver.id).where(
                PaymentWaiver.registration_id == cls.id,
                PaymentWaiver.revoked_at.is_(None),
            )
        )

    @property
    def waiver_reason(self) -> str | None:
        waiver = self.active_waiver
        return waiver.reason if waiver is not None else None

    @hybrid_property
    def settled(self) -> bool:
        """Whether this registration has been paid for, derived and never
        assigned: a live waiver, a lane that **holds credit** whose outstanding
        balance is within tolerance, or a discount code that brought a lane's
        total to zero.

        **The credit test is load-bearing and is not a rounding guard.** A
        registration that was never asked for anything has an outstanding of
        zero and a tolerance of zero, so without it every such row would read
        as paid — and there are two kinds in quantity: one sitting entirely in
        the substitute queue, whose queued placements `pricing` does not price,
        and any registration on a tournament that charges nothing. A fencer
        waiting in a queue would appear on the roster as having paid. Owing
        nothing and having paid are different statements.

        It tests the credit and not the total so that an amendment removing
        everything a paid fencer bought leaves them paid, their balance stating
        the overpayment, which is what happens today (design D5).

        **A registration waiting entirely in the queue is never settled by
        money**, however much it holds (spec payment-ledger). The queue holds
        no money: its credit — a deposit forfeited at settlement, a partial
        payment on a registration a lapsed window demoted — stays recorded and
        counts once it is promoted, but repricing it to nothing must not turn
        it into a paid fencer sitting in the queue. A waiver still settles it:
        that is a person's word that nothing is owed, not money in the queue.

        **A code that covered the price settles with no money and no journal
        row**: somebody decided that price, as a waiver decides, and the seat
        would otherwise expire for want of a payment nobody is asked to make. It
        stops as soon as a reprice leaves anything owed (`code_covered`), and a
        registration waiting in the queue has no priced place for it to cover.

        This does **not** say what state a reader is shown; `wire_state` does,
        and the lifecycle wins over this wherever the two meet."""
        if self.waived:
            return True
        if self.waiting_in_queue:
            return False
        return self.code_covered or self.settling_lane is not None

    @settled.inplace.expression
    @classmethod
    def _settled_expression(cls) -> ColumnElement[bool]:
        percent = _tournament_value(cls, Tournament.amount_tolerance_percent)
        local_credited = cls.credited_local_cents
        eur_credited = cls.credited_eur_cents
        eur_total = func.coalesce(cls.total_eur, 0) * 100
        local_total = cls.total_amount * 100
        return or_(
            cls.waived,
            and_(
                not_(_waiting_in_queue_sql(cls)),
                or_(
                    cls.code_covered,
                    and_(
                        local_credited > 0,
                        local_total - local_credited <= local_total * percent / 100,
                    ),
                    and_(
                        cls.total_eur.is_not(None),
                        eur_credited > 0,
                        eur_total - eur_credited <= eur_total * percent / 100,
                    ),
                ),
            ),
        )

    @property
    def wire_state(self) -> str:
        """The state a reader is shown, composed rather than stored.

        The lifecycle wins over the money. A registration credited after it
        expired reads expired — which is what happens today, and why the
        expired-holding queue exists — and a cancelled one reads cancelled
        however much stands against it."""
        if self.state is RegistrationState.CANCELLED:
            return "cancelled"
        if self.state is RegistrationState.EXPIRED:
            return "expired"
        return "paid" if self.settled else "reserved"

    def balance_cents(self, tournament: Tournament) -> tuple[int, Currency]:
        """What is still owed — or, negative, what is over — and the currency
        that figure is stated in. One number, never two.

        The local and EUR totals are two prices for one place, not two halves
        of a debt: whichever lane the money arrives in settles the
        registration, and the other lane's untouched total is then not a
        balance at all. Printed side by side they read as a conversion, and a
        fencer who had paid 1 100 Kč in full was shown "0 Kč (45 €)" — a
        demand aimed at someone who owed nothing. So the lane the money
        actually came in decides, and where none has come the local one does,
        that being the price the tournament quotes first.

        **The tolerance decides the state, not this figure.** A settled
        registration short of its total still says how short: a euro transfer
        the payer's bank converted lands twenty or forty crowns under the local
        price, the tolerance accepts it as payment and the registration becomes
        paid — and the organizer is still owed the truth about what reached the
        account. Zeroing it here left nine such rows on one tournament reading
        "0 Kč" with money missing behind every one of them, and nothing
        anywhere that could add it up (owner decision, 2026-09-06).

        So what is quoted is what is quoted, and whether to chase it is the
        organizer's to decide rather than this method's to pre-empt. An
        overpayment is the same figure gone negative, for the same reason —
        this is the arithmetic, and how a console names it is the console's
        (spec payments, the balance is presented as an overpayment rather than
        as a sign).

        A waiver is the one exception and owes nothing at all, whatever its
        credits hold, because no money was ever supposed to pass.
        """
        remaining, currency = self.remaining_cents(tournament)
        if self.waived:
            return 0, currency
        return remaining, currency

    def remaining_cents(self, tournament: Tournament) -> tuple[int, Currency]:
        """The same figure `balance_cents` states, before the waiver is applied
        to it: what the credits leave uncovered, in the lane the money came in.

        A waiver forgives whatever stood at the moment it was given, and that
        is not always the whole price — a fencer who paid part and had the rest
        written off is owed a console cell saying which part (owner decision,
        2026-09-06). `balance_cents` cannot say it, because a waiver owes
        nothing and its figure is therefore zero; this is where the amount the
        waiver forgave is still readable.
        """
        if self.paid_lane == "eur":
            return self.outstanding_eur_cents or 0, Currency.EUR
        return self.outstanding_cents, tournament.local_currency

    # legacy billable extras (pre-itemized tournaments) and free-text fields
    weapon_rentals: Mapped[list[str]] = mapped_column(JSON, default=list)
    afterparty: Mapped[bool] = mapped_column(default=False)
    aftersparring: Mapped[bool] = mapped_column(default=False)
    accommodation: Mapped[str | None] = mapped_column(Text)
    notes: Mapped[str | None] = mapped_column(Text)

    tournament: Mapped[Tournament] = relationship(back_populates="registrations")
    discount_code: Mapped[DiscountCode | None] = relationship()
    fencer: Mapped[Fencer] = relationship(back_populates="registrations")
    entries: Mapped[list[RegistrationDiscipline]] = relationship(back_populates="registration")
    extra_selections: Mapped[list[RegistrationExtra]] = relationship(back_populates="registration")
    teams: Mapped[list[Team]] = relationship(back_populates="registration")


class RegistrationExtra(Base):
    """One registration's selection of one extra item, with quantity and the
    answer to the item's option when it declares one."""

    __tablename__ = "registration_extras"
    __table_args__ = (UniqueConstraint("registration_id", "extra_item_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    registration_id: Mapped[int] = mapped_column(ForeignKey("registrations.id"))
    extra_item_id: Mapped[int] = mapped_column(ForeignKey("extra_items.id"))
    qty: Mapped[int] = mapped_column(default=1)
    # answer to the item's option; null for items that declare none, and also
    # for selections stored before their item gained an option label
    option_value: Mapped[str | None] = mapped_column(String(100))

    registration: Mapped[Registration] = relationship(back_populates="extra_selections")
    item: Mapped[ExtraItem] = relationship()


class BankTransaction(Base):
    """An ingested bank transaction. Natural identity is the bank's transaction
    id (external_id); ingestion is idempotent per tournament on that key.
    Amounts are stored in haléře (cents) — bank amounts carry decimals."""

    __tablename__ = "bank_transactions"
    __table_args__ = (UniqueConstraint("tournament_id", "external_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    tournament_id: Mapped[int] = mapped_column(ForeignKey("tournaments.id"))
    external_id: Mapped[str] = mapped_column(String(50))
    source: Mapped[str] = mapped_column(String(10))  # "fio_api" | "csv"
    date: Mapped[date]
    amount_cents: Mapped[int]
    currency: Mapped[str] = mapped_column(String(3))
    vs: Mapped[int | None]
    message: Mapped[str | None] = mapped_column(Text)
    payer_name: Mapped[str | None] = mapped_column(String(200))
    payer_account: Mapped[str | None] = mapped_column(String(50))
    # Who this payment is *for*, as the row's own text named them — read out of
    # the statement at parse time and never the payer (spec
    # name-assisted-matching). One person routinely pays for another: the payer
    # names who paid, this names who it is for, and conflating them credits the
    # wrong fencer precisely when the payer is competing too. Null where the
    # text named nobody, which is an honest answer the resolver weighs.
    named_person: Mapped[str | None] = mapped_column(Text)
    # additional Fio text fields that may carry a SEPA reference (design
    # harden-payment-matching Decision 4); NULL on every historical row, which
    # the VS scan treats as absent. Deliberately not payer_name/payer_account,
    # which searchable_text below excludes.
    user_identification: Mapped[str | None] = mapped_column(Text)
    comment: Mapped[str | None] = mapped_column(Text)
    specification: Mapped[str | None] = mapped_column(Text)
    specific_symbol: Mapped[str | None] = mapped_column(String(50))
    ingested_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    # matching outcome; None until the matcher has processed the transaction.
    # `likely` is a *proposal* and not an outcome: the resolver read a fencer's
    # name in the payer's own words and is asking a person. No money moves, no
    # balance changes and no mail is sent while a transaction sits in it —
    # crediting is by variable symbol alone, whether the payer quoted one or the
    # organizer supplied it by confirming (spec name-assisted-matching).
    status: Mapped[str | None] = mapped_column(
        String(20)
    )  # matched|unmatched|flagged|partial|likely
    status_reason: Mapped[str | None] = mapped_column(String(50))
    matched_registration_id: Mapped[int | None] = mapped_column(ForeignKey("registrations.id"))
    # the fencer a `likely` proposal names. Points at the person, not their
    # registration: what the resolver read was a name, and the registration is
    # looked up when the organizer confirms
    proposed_fencer_id: Mapped[int | None] = mapped_column(ForeignKey("fencers.id"))
    # fencers the organizer has refused for *this* payment, so the resolver does
    # not offer the same wrong answer twice. Per payment rather than per fencer:
    # a name that mis-attracts one payment has not thereby stopped being
    # somebody's name (design, Open Questions)
    rejected_fencer_ids: Mapped[list] = mapped_column(JSON, default=list)
    # when the matcher last considered this transaction — set on every pass
    # that examines it (new or re-evaluated flagged), so a row leaving the
    # queue between passes is explicable (design Decision 2)
    last_evaluated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    tournament: Mapped[Tournament] = relationship()
    matched_registration: Mapped[Registration | None] = relationship()
    proposed_fencer: Mapped[Fencer | None] = relationship()

    @property
    def searchable_text(self) -> str:
        """Every text-bearing field the VS scan may search, concatenated.
        Deliberately excludes payer_name and payer_account: both are
        structured identifiers (an account number is a long digit string),
        and scanning them for a bare numeric VS is a false-positive generator
        with no upside (design Decision 4)."""
        parts = [
            self.message,
            self.user_identification,
            self.comment,
            self.specification,
            self.specific_symbol,
        ]
        return " ".join(part for part in parts if part)


class PaymentEvent(Base):
    """Audit trail of payment lifecycle events (matches, mismatches, reminders,
    expiries, reinstatements, amendments). `kind` is a free string rather than
    an enum; besides the events already named above it also takes
    `reinstated_in_grace`, `reinstated_by_organizer`, `marked_for_refund`, and
    `registration_amended`."""

    __tablename__ = "payment_events"

    id: Mapped[int] = mapped_column(primary_key=True)
    tournament_id: Mapped[int] = mapped_column(ForeignKey("tournaments.id"))
    registration_id: Mapped[int | None] = mapped_column(ForeignKey("registrations.id"))
    transaction_id: Mapped[int | None] = mapped_column(ForeignKey("bank_transactions.id"))
    kind: Mapped[str] = mapped_column(String(30))
    detail: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class PaymentMethod(enum.StrEnum):
    """How money an organizer recorded by hand arrived. A short closed set with
    an `OTHER` beside a free note, because "how did it arrive" is the first
    question asked of a payment nobody can look up in a statement."""

    CASH = "cash"
    TRANSFER = "transfer"
    CARD = "card"
    OTHER = "other"


class ManualPayment(Base):
    """A payment the organizer says arrived, which Squire never saw: cash at
    the desk, a transfer to another account, a card terminal.

    **A sibling of `BankTransaction`, deliberately not a row inside it.** The
    transaction list is the statement ledger — what an organizer reads against
    their bank account and what intake deduplicates against — and a row no bank
    sent would falsify it for every reader of that table, for the convenience
    of this one writer. The provenance question is answered by asking a
    different table, not by filtering that one (design
    add-manual-payment-entry D2).

    Always against a registration: there is no unmatched queue for money a
    person entered, because they entered it against somebody.

    Removal is a soft delete, so a wrong entry and its reversal both survive.
    The amount reversed is this row's own `amount_cents` — never a figure
    derived from today's balance, which is the mistake the payment-link rules
    were built to avoid (`matching.py:751`). A correction is a removal and a
    new record; there is no edit."""

    __tablename__ = "manual_payments"

    id: Mapped[int] = mapped_column(primary_key=True)
    tournament_id: Mapped[int] = mapped_column(ForeignKey("tournaments.id"))
    registration_id: Mapped[int] = mapped_column(ForeignKey("registrations.id"))
    amount_cents: Mapped[int]
    # one of the tournament's currencies; credited to that currency's lane and
    # never converted, since the two lanes are never summed (see
    # Registration.credited_in)
    currency: Mapped[Currency] = mapped_column(str_enum(Currency))
    # the date the organizer says the money arrived, which is not the date they
    # typed it in. Provenance rather than a clock: reminders and expiry read
    # `expires_at` and never this
    received_on: Mapped[date]
    method: Mapped[PaymentMethod] = mapped_column(str_enum(PaymentMethod))
    note: Mapped[str | None] = mapped_column(Text)
    # who said so, kept as the label the audit trail uses rather than a
    # foreign key: the record must still read correctly when the account that
    # made it is gone
    recorded_by: Mapped[str] = mapped_column(String(200))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    removed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    tournament: Mapped[Tournament] = relationship()
    registration: Mapped[Registration] = relationship()


class CreditSource(enum.StrEnum):
    """What carried the money a credit records: a transaction Squire ingested
    from a statement, or a payment an organizer entered by hand."""

    BANK_TRANSACTION = "bank_transaction"
    MANUAL_PAYMENT = "manual_payment"


class CreditOrigin(enum.StrEnum):
    """What decided to credit it, which is not the same question as what
    carried it. One transaction credited by the matcher and the same
    transaction credited because an organizer linked it are one source with two
    different decisions behind them, and a reader asking why a registration was
    credited must not have to infer the answer from the state of the source."""

    AUTO_VS = "auto_vs"
    PAYMENT_LINK = "payment_link"
    REINSTATE = "reinstate"
    REFUND_HOLD = "refund_hold"
    RECORDED = "recorded"


class PaymentCredit(Base):
    """One amount credited to one registration, and where it came from.

    **The only place a credit is recorded.** What a registration has been
    credited in a currency lane is the sum of its live rows here; no counter
    holds it and nothing adjusts a figure. A balance that cannot be recomputed
    cannot be checked, and the two counters this replaces had six call sites
    moving them with `+=` and `-=` and nothing to check them against.

    A row is appended and then only ever reversed. It is never edited and never
    deleted: a correction is a reversal and a new row, exactly as
    `ManualPayment` already means it.

    **Reversal is `reversed_at`, not a compensating negative row.** A negative
    row would appear in every list of a registration's payments as a payment,
    and would make every reader responsible for a sign. The project makes this
    choice twice already, in `Rule.deleted_at` and `ManualPayment.removed_at`.

    `source_kind` and `source_id` address the row that carried the money; the
    partial unique index over them is the whole of the idempotence guarantee.
    Scoped per registration because one transaction legitimately credits
    several — that is what a payment link is — and each of those is one credit.

    The currency is the one the money arrived in. Which lane it counts toward
    follows by comparing it to the tournament's own, as `matching.match_currency`
    decides it; a lane is a fact about the tournament and not about a payment,
    so it is not stored here (design D6).
    """

    __tablename__ = "payment_credits"
    __table_args__ = (
        # the idempotence guarantee: a source row credits a registration at most
        # once while that credit is live. Partial, so that reversing a credit
        # leaves the pair free to be credited again as a new row (design D2)
        Index(
            "uq_payment_credits_live_source",
            "registration_id",
            "source_kind",
            "source_id",
            unique=True,
            sqlite_where=text("reversed_at IS NULL"),
            postgresql_where=text("reversed_at IS NULL"),
        ),
        Index("ix_payment_credits_registration_live", "registration_id", "reversed_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    tournament_id: Mapped[int] = mapped_column(ForeignKey("tournaments.id"))
    registration_id: Mapped[int] = mapped_column(ForeignKey("registrations.id"))
    amount_cents: Mapped[int]
    currency: Mapped[Currency] = mapped_column(str_enum(Currency))
    # the day the money arrived, as its own source states it: the transaction's
    # statement date, or the `received_on` an organizer typed. Never a clock
    # reading — this is what the derived paid date is built from
    value_date: Mapped[date]
    source_kind: Mapped[CreditSource] = mapped_column(str_enum(CreditSource))
    source_id: Mapped[int]
    origin: Mapped[CreditOrigin] = mapped_column(str_enum(CreditOrigin))
    # the payment_link rule that decided this credit, where one did. Withdrawing
    # the rule reverses exactly the live rows naming it, which is the guarantee
    # the rule payload's `credited` map used to carry on its own
    rule_id: Mapped[int | None] = mapped_column(ForeignKey("rules.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    reversed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # the label the audit trail uses rather than a foreign key, as
    # `ManualPayment.recorded_by` is: the record must still read correctly when
    # the account that made it is gone
    reversed_by: Mapped[str | None] = mapped_column(String(200))
    reversed_reason: Mapped[str | None] = mapped_column(String(200))

    tournament: Mapped[Tournament] = relationship()
    registration: Mapped[Registration] = relationship(back_populates="credits")


class PaymentWaiver(Base):
    """An organizer's statement that a registration is settled with no money
    passing — a free place, a comped entrant, or, where Squire collects
    nothing, their word that they took the money themselves.

    **Deliberately not a row in `PaymentCredit`.** It carries no amount, no
    currency and no arrival day, and crediting one would put money into every
    sum of what a tournament received that nobody ever paid. The two are read
    together in exactly one place, the settled derivation.

    Whether a registration is waived is the latest live row here, and is not
    stored on the registration. Granting, revoking and granting again therefore
    leaves three rows and every reason each was given, where the two fields this
    replaces kept only the last.
    """

    __tablename__ = "payment_waivers"
    __table_args__ = (
        Index("ix_payment_waivers_registration_live", "registration_id", "revoked_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    tournament_id: Mapped[int] = mapped_column(ForeignKey("tournaments.id"))
    registration_id: Mapped[int] = mapped_column(ForeignKey("registrations.id"))
    # required where the tournament's payments are Squire's and optional where
    # they are not — enforced at the endpoint, since it is a fact about the
    # tournament rather than about this row
    reason: Mapped[str | None] = mapped_column(String(200))
    granted_by: Mapped[str] = mapped_column(String(200))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    revoked_by: Mapped[str | None] = mapped_column(String(200))

    tournament: Mapped[Tournament] = relationship()
    registration: Mapped[Registration] = relationship(back_populates="waivers")


# --- the SQL halves of Registration's derived money ---------------------------
#
# Written here rather than beside the properties because they name the journal
# tables, which are declared below `Registration`. Each is a correlated scalar
# subquery, so a caller filtering or counting on a derived figure still issues
# one query (design D9).


def _tournament_value(cls: type[Registration], column: InstrumentedAttribute[Any]) -> ColumnElement:
    """One column of the registration's tournament, as a scalar subquery. The
    lane a credit counts toward and the tolerance a balance is judged by are
    both facts about the tournament, and neither is copied onto the rows."""
    # correlated explicitly: nested inside `_credited_sql` this subquery is two
    # levels down from the registration it speaks about, and without saying so
    # it would add `registrations` to its own FROM and cross-join
    return select(column).where(Tournament.id == cls.tournament_id).correlate(cls).scalar_subquery()


def _shows_eur_sql(cls: type[Registration]) -> ColumnElement[bool]:
    """`Tournament.shows_eur` as a condition — EUR accepted as a second
    currency, which an EUR-priced tournament never is."""
    return (
        select(Tournament.eur_payments_enabled)
        .where(Tournament.id == cls.tournament_id, Tournament.local_currency != Currency.EUR)
        .correlate(cls)
        .scalar_subquery()
    )


def _waiting_in_queue_sql(cls: type[Registration]) -> ColumnElement[bool]:
    """`Registration.waiting_in_queue` as SQL: some placement, and none of them
    above the line.

    Correlated to the registration alone. The queries that ask it — counting a
    discipline's seats or its queue — select from these very tables, and left
    to auto-correlation the subqueries would read the outer query's row instead
    of this registration's placements."""
    entries = (
        select(RegistrationDiscipline.id)
        .where(RegistrationDiscipline.registration_id == cls.id)
        .correlate_except(RegistrationDiscipline)
    )
    teams = select(Team.id).where(Team.registration_id == cls.id).correlate_except(Team)
    return and_(
        or_(exists(entries), exists(teams)),
        not_(exists(entries.where(RegistrationDiscipline.is_substitute.is_(False)))),
        not_(exists(teams.where(Team.waitlisted.is_(False)))),
    )


def _credited_sql(cls: type[Registration], currency: ColumnElement[Any]) -> ColumnElement[int]:
    """The sum of the registration's live credits in one currency."""
    return (
        select(func.coalesce(func.sum(PaymentCredit.amount_cents), 0))
        .where(
            PaymentCredit.registration_id == cls.id,
            PaymentCredit.reversed_at.is_(None),
            PaymentCredit.currency == currency,
        )
        .correlate(cls)
        .scalar_subquery()
    )


class Rule(Base):
    """A persisted manual operation, replayed in creation order on every rerun.

    Soft-deleted rules are excluded from replay — data-side, as if they never
    existed. Their history lives in the append-only rule journal.
    """

    __tablename__ = "rules"

    id: Mapped[int] = mapped_column(primary_key=True)
    tournament_id: Mapped[int] = mapped_column(ForeignKey("tournaments.id"))
    phase: Mapped[str] = mapped_column(String(20))
    kind: Mapped[str] = mapped_column(String(30))
    target: Mapped[str] = mapped_column(String(50))
    payload: Mapped[dict] = mapped_column(JSON)
    created_by: Mapped[int] = mapped_column(ForeignKey("fencers.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    deleted_by: Mapped[int | None] = mapped_column(ForeignKey("fencers.id"))

    author: Mapped[Fencer] = relationship(foreign_keys=[created_by])


class RuleJournalEntry(Base):
    """Append-only meta-journal of rule lifecycle events. Never replayed."""

    __tablename__ = "rule_journal"

    id: Mapped[int] = mapped_column(primary_key=True)
    tournament_id: Mapped[int] = mapped_column(ForeignKey("tournaments.id"))
    rule_id: Mapped[int] = mapped_column(ForeignKey("rules.id"))
    action: Mapped[str] = mapped_column(String(10))  # created | updated | deleted
    actor_id: Mapped[int] = mapped_column(ForeignKey("fencers.id"))
    content: Mapped[dict] = mapped_column(JSON)  # rule snapshot at event time
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class BoardSource(Base):
    """One source loaded into Board for one discipline: frozen rows, kept when
    a later source supersedes it (design add-board D2).

    `rows` are what the source said, never corrected: the organizer's
    corrections are Board rules replayed over them. A row is
    `{ref, place, name, club, nationality, hr_id, members}`, `place` None
    where the source gives no order (the office roster)."""

    __tablename__ = "board_sources"
    __table_args__ = (
        Index("ix_board_sources_tournament_id_discipline_id", "tournament_id", "discipline_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    tournament_id: Mapped[int] = mapped_column(ForeignKey("tournaments.id"))
    discipline_id: Mapped[int] = mapped_column(ForeignKey("disciplines.id"))
    # 'standing' (L3); 'bouts' arrives with the bouts change
    layer: Mapped[str] = mapped_column(String(20))
    kind: Mapped[str] = mapped_column(String(20))  # office | table | fencing_time
    label: Mapped[str] = mapped_column(String(200))
    rows: Mapped[list] = mapped_column(JSON)
    # the column roles the organizer confirmed in the preview; the event of a
    # Fencing Time file; {} for the roster
    roles: Mapped[dict] = mapped_column(JSON, default=dict)
    loaded_by: Mapped[int] = mapped_column(ForeignKey("fencers.id"))
    loaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    superseded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    loader: Mapped[Fencer] = relationship(foreign_keys=[loaded_by])


class BoardPublication(Base):
    """One publication of a discipline's standing, append-only: withdrawing
    stamps it rather than deleting it, so the table is its own history
    (design add-board D8)."""

    __tablename__ = "board_publication"
    __table_args__ = (
        Index("ix_board_publication_tournament_id_discipline_id", "tournament_id", "discipline_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    tournament_id: Mapped[int] = mapped_column(ForeignKey("tournaments.id"))
    discipline_id: Mapped[int] = mapped_column(ForeignKey("disciplines.id"))
    published_by: Mapped[int] = mapped_column(ForeignKey("fencers.id"))
    published_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    withdrawn_by: Mapped[int | None] = mapped_column(ForeignKey("fencers.id"))
    withdrawn_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    publisher: Mapped[Fencer] = relationship(foreign_keys=[published_by])
    withdrawer: Mapped[Fencer | None] = relationship(foreign_keys=[withdrawn_by])


class HRFighter(Base):
    """One fighter from the hemaratings.com index. Global per deployment;
    the whole table is replaced by a successful refresh."""

    __tablename__ = "hr_fighters"

    hr_id: Mapped[int] = mapped_column(primary_key=True, autoincrement=False)
    name: Mapped[str] = mapped_column(String(200))
    name_folded: Mapped[str] = mapped_column(String(200), index=True)
    nationality: Mapped[str | None] = mapped_column(String(100))
    club: Mapped[str | None] = mapped_column(String(200))


class HRIndexRefresh(Base):
    """Log of index refresh attempts, successful and rejected — the operator's
    diagnostics when the source format drifts."""

    __tablename__ = "hr_index_refreshes"

    id: Mapped[int] = mapped_column(primary_key=True)
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    status: Mapped[str] = mapped_column(String(10))  # ok | rejected | failed
    fighter_count: Mapped[int | None]
    detail: Mapped[dict] = mapped_column(JSON, default=dict)


class HRRatingSnapshot(Base):
    """A dated fetch of ratings for one tournament's fencers. Exports use the
    latest snapshot (Decision 8: dated schema, latest-only UI)."""

    __tablename__ = "hr_rating_snapshots"

    id: Mapped[int] = mapped_column(primary_key=True)
    tournament_id: Mapped[int] = mapped_column(ForeignKey("tournaments.id"))
    taken_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    fencer_count: Mapped[int]
    # the identifiers this snapshot fetched pages for, so a fighter asked and
    # unrated in a category is told from one never asked (design
    # team-export-layouts D8); None on a snapshot taken before it was recorded
    hr_ids: Mapped[list[int] | None] = mapped_column(JSON)
    # taxonomy code -> the category keyword it was read under, so a code the
    # snapshot never read, or read under another keyword, counts its fighters
    # as not asked (design check-qualification-criteria D2); None on a
    # snapshot taken before it was recorded
    codes: Mapped[dict[str, str] | None] = mapped_column(JSON)

    ratings: Mapped[list[HRSnapshotRating]] = relationship(back_populates="snapshot")


class HRSnapshotRating(Base):
    __tablename__ = "hr_snapshot_ratings"
    __table_args__ = (UniqueConstraint("snapshot_id", "hr_id", "discipline_code"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    snapshot_id: Mapped[int] = mapped_column(ForeignKey("hr_rating_snapshots.id"))
    hr_id: Mapped[int]
    # a taxonomy code (design discipline-identity D5), not a discipline's
    # identity — one rating per fencer per classification, shared by every
    # discipline that classification is
    discipline_code: Mapped[str] = mapped_column(String(15))
    rating: Mapped[float | None]
    rank: Mapped[int | None]

    snapshot: Mapped[HRRatingSnapshot] = relationship(back_populates="ratings")


class ImportBatch(Base):
    """One uploaded registration table. The newest batch is the active source
    for imported rows; older batches remain as provenance."""

    __tablename__ = "import_batches"

    id: Mapped[int] = mapped_column(primary_key=True)
    tournament_id: Mapped[int] = mapped_column(ForeignKey("tournaments.id"))
    filename: Mapped[str] = mapped_column(String(300))
    uploaded_by: Mapped[int] = mapped_column(ForeignKey("fencers.id"))
    uploaded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    row_count: Mapped[int]


class ImportedRow(Base):
    """A source row of an uploaded table, kept verbatim for provenance.

    `key` is a content fingerprint: unchanged rows keep it across re-uploads,
    so parse decisions and rules targeting "imp:<key>" survive.

    Unique per tournament, not per batch: a row belongs to the tournament, and
    an upload carrying content already imported is recognised at intake and
    takes in nothing (spec table-import, Intake takes in only rows new to the
    tournament). `batch_id` records which upload first brought it."""

    __tablename__ = "imported_rows"
    __table_args__ = (UniqueConstraint("tournament_id", "key"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    batch_id: Mapped[int] = mapped_column(ForeignKey("import_batches.id"))
    tournament_id: Mapped[int] = mapped_column(ForeignKey("tournaments.id"))
    row_number: Mapped[int]
    key: Mapped[str] = mapped_column(String(20))
    raw: Mapped[dict] = mapped_column(JSON)

    batch: Mapped[ImportBatch] = relationship()


class ImportDecision(Base):
    """A materialized LLM (or organizer) output: parse, match proposal, merge
    proposal, dedup classification. Reruns reuse decisions; only keys without
    one invoke the LLM (spec: decision persistence and incrementality)."""

    __tablename__ = "import_decisions"
    __table_args__ = (UniqueConstraint("tournament_id", "kind", "key"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    tournament_id: Mapped[int] = mapped_column(ForeignKey("tournaments.id"))
    kind: Mapped[str] = mapped_column(String(20))  # parse | hr_match | merge | dedup
    key: Mapped[str] = mapped_column(String(80))
    payload: Mapped[dict] = mapped_column(JSON)
    source: Mapped[str] = mapped_column(String(20), default="llm")  # llm | organizer
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class ManualRow(Base):
    """A fencer the organizer entered by hand, from the console.

    The third source population beside in-app registrations and imported rows
    (spec etl-console, Manual entry of a fencer): an organizer-authored source
    record, not a registration. It states who is competing; it enrols nobody,
    so there is no account, no VS and no payment instruction behind it.

    Disciplines are held as slugs and rentals as item names, the shape the
    imported population already stores its selections in, so `sheet.py` resolves
    both the same way. Its sheet row id is "man:<id>".
    """

    __tablename__ = "manual_rows"

    id: Mapped[int] = mapped_column(primary_key=True)
    tournament_id: Mapped[int] = mapped_column(ForeignKey("tournaments.id"))
    name: Mapped[str] = mapped_column(String(200))
    nationality: Mapped[str | None] = mapped_column(String(100))
    club: Mapped[str | None] = mapped_column(String(200))
    hr_id: Mapped[int | None]
    email: Mapped[str | None] = mapped_column(String(320))
    # the moment the organizer states the fencer registered, which is what the
    # fencer list sorts on — not the moment the row was typed
    registered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    disciplines: Mapped[list] = mapped_column(JSON, default=list)
    weapon_rentals: Mapped[list] = mapped_column(JSON, default=list)
    afterparty: Mapped[bool] = mapped_column(default=False)
    notes: Mapped[str | None] = mapped_column(Text)
    created_by: Mapped[int] = mapped_column(ForeignKey("fencers.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class SheetRowNumber(Base):
    """The fixed number a row carries in one tournament's fencer table.

    Keyed by the sheet row id ("reg:<id>" or "imp:<fingerprint>"), which is
    stable across reruns and re-uploads, so an unchanged imported row keeps its
    number with no special case. Allocated once, when the row enters the
    tournament, and never reissued: the number of a row deleted or merged away
    stays retired (spec etl-console, Fixed fencer number).
    """

    __tablename__ = "sheet_row_numbers"
    __table_args__ = (
        UniqueConstraint("tournament_id", "row_id"),
        UniqueConstraint("tournament_id", "number"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    tournament_id: Mapped[int] = mapped_column(ForeignKey("tournaments.id"))
    row_id: Mapped[str] = mapped_column(String(50))
    number: Mapped[int]


class RegistrationDiscipline(Base):
    """A registration's entry into one discipline; substitutes queue by their
    queue moment, `queued_since`."""

    __tablename__ = "registration_disciplines"
    __table_args__ = (UniqueConstraint("registration_id", "discipline_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    registration_id: Mapped[int] = mapped_column(ForeignKey("registrations.id"))
    discipline_id: Mapped[int] = mapped_column(ForeignKey("disciplines.id"))
    is_substitute: Mapped[bool] = mapped_column(default=False)
    # Where this placement's place in the queue counts from (spec seating-queue,
    # Queue view for the organizer). Set to the registration time when the
    # placement is made, seated or queued, and moved only by a demotion for
    # non-payment, which puts it at the end of the queue. A promotion leaves it
    # standing, so an organizer's return puts the placement back where it was
    # rather than at its registration time or at the end (design
    # demotion-hardening D1). The queue orders by
    # `(queued_since, registered_at, registration id)`.
    queued_since: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    # Seated by a promotion that has not been paid for yet. A lapsed promotion
    # window takes back exactly the placements carrying this, so a registration
    # that paid for one seat never loses it for not paying for a second one it
    # was offered (spec seating-queue, Organizer promotion from the queue).
    # Cleared on the whole registration once it reads settled (`ledger`).
    promoted_unpaid: Mapped[bool] = mapped_column(default=False)
    # One of the disciplines the fencer attends only together: the registration's
    # participation condition is its conditional entries, and they are wholly
    # seated or wholly queued at every moment (spec registration, Participation
    # condition; `placement.place`).
    conditional: Mapped[bool] = mapped_column(default=False)

    registration: Mapped[Registration] = relationship(back_populates="entries")
    discipline: Mapped[Discipline] = relationship()


class Team(Base):
    """One team, entered into one team discipline by one fencer through that
    fencer's own registration — billed on that registration's total, owed
    against its VS, carrying no VS, expiry, or payment window of its own
    (design team-disciplines D1). A registration may carry several teams, in
    the same discipline or different ones; nothing here deduplicates by name
    (design D9)."""

    __tablename__ = "teams"

    id: Mapped[int] = mapped_column(primary_key=True)
    tournament_id: Mapped[int] = mapped_column(ForeignKey("tournaments.id"))
    discipline_id: Mapped[int] = mapped_column(ForeignKey("disciplines.id"))
    registration_id: Mapped[int] = mapped_column(ForeignKey("registrations.id"))
    name: Mapped[str] = mapped_column(String(200))
    waitlisted: Mapped[bool] = mapped_column(default=False)
    # The team's counterparts of `RegistrationDiscipline.queued_since` and
    # `promoted_unpaid`. A team waitlists in entry order (spec team-disciplines),
    # so its moment starts as the moment it was entered rather than its
    # registration's time, and a demotion for non-payment moves it to the end
    # of the waitlist. The waitlist orders by `(waitlisted_since, id)`.
    waitlisted_since: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    promoted_unpaid: Mapped[bool] = mapped_column(default=False)
    # set once a composition reminder has been sent, so a later tick does not
    # resend it (design D7); unrelated to registration.reminded_at
    composition_reminded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    registration: Mapped[Registration] = relationship(back_populates="teams")
    discipline: Mapped[Discipline] = relationship()
    # every member ever on this roster, live and removed; owns the ORM cascade
    # and is not what a reader of a roster wants — see `members`
    all_members: Mapped[list[TeamMember]] = relationship(
        back_populates="team", order_by="TeamMember.ordinal", cascade="all, delete-orphan"
    )
    # `members` IS THE ROSTER AS IT STANDS: live members only, in storage
    # order. A removed member is marked, not erased (design
    # roster-identity-and-history D2), and every site that states or counts a
    # roster means this one, unfiltered-looking and already filtered. The
    # removed ones are `removed_members` and nowhere else.
    members: Mapped[list[TeamMember]] = relationship(
        order_by="TeamMember.ordinal",
        primaryjoin=lambda: and_(Team.id == TeamMember.team_id, TeamMember.removed_at.is_(None)),
        viewonly=True,
    )
    # the roster's history: removed members, most recently removed first
    removed_members: Mapped[list[TeamMember]] = relationship(
        order_by="TeamMember.removed_at.desc(), TeamMember.id.desc()",
        primaryjoin=lambda: and_(Team.id == TeamMember.team_id, TeamMember.removed_at.is_not(None)),
        viewonly=True,
    )


class TeamMember(Base):
    """A named roster entry — never a `Fencer`: identity here is local to this
    roster, and two rosters naming the same person produce two independent rows
    (design team-disciplines D4). Most roster members neither have nor will ever
    have a Squire account.

    The original reason also cited `Fencer.email` being non-nullable, which it
    no longer is; the locality of the identity is what was doing the work and is
    what remains. `hr_id` null is the expected case for an HR-unknown member,
    not a degraded one, and carries no uniqueness constraint.

    **The row survives every save of its roster.** A save is a diff, not a
    replace: this `id` is the member's identity, stable across renames,
    rebindings and reorderings, so a verdict or a rating may be hung on it
    (design roster-identity-and-history D1). Removal marks `removed_at` rather
    than deleting the row, which is why `Team.members` is filtered and
    `Team.removed_members` exists."""

    __tablename__ = "team_members"

    id: Mapped[int] = mapped_column(primary_key=True)
    team_id: Mapped[int] = mapped_column(ForeignKey("teams.id", ondelete="CASCADE"))
    ordinal: Mapped[int]
    name: Mapped[str] = mapped_column(String(200))
    hr_id: Mapped[int | None] = mapped_column(index=True)
    club: Mapped[str | None] = mapped_column(String(200))
    nationality: Mapped[str | None] = mapped_column(String(100))
    # NULL is the live predicate: the roster is the members whose removal
    # moment is unset. A removed member keeps its ordinal, which means nothing
    # once it is off the roster.
    removed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    removed_by_fencer_id: Mapped[int | None] = mapped_column(ForeignKey("fencers.id"))

    team: Mapped[Team] = relationship(back_populates="all_members")
    removed_by: Mapped[Fencer | None] = relationship(foreign_keys=[removed_by_fencer_id])


class RosterChangeKind(enum.StrEnum):
    """What happened to a member. `EDITED` carries a field with its value
    before and after; the other three carry none, since the member itself is
    what changed."""

    ADDED = "added"
    REMOVED = "removed"
    RESTORED = "restored"
    EDITED = "edited"


class RosterChange(Base):
    """One recorded change to one roster — the entering fencer's own edits and
    the organizer's in one log, so a disputed roster has a whole story rather
    than half of one (spec team-disciplines, Every roster change is recorded in
    one log).

    Modelled on `PaymentEvent` for its shape and on `FencerProfileAudit` for
    its field/before/after, with the actor neither of them records (design
    roster-identity-and-history D3). Append-only: nothing edits or deletes a
    row while the team exists.

    `by_organizer` is stored rather than derived from whether the actor holds
    the registration, because the organizer may also be the entering fencer on
    their own tournament, and "the organizer did this" is a fact about the act.
    `after_deadline` is stored rather than recomputed, because the composition
    deadline is a setting the organizer may move afterwards, and an entry whose
    meaning changed with it would be worse than no entry."""

    __tablename__ = "roster_changes"

    id: Mapped[int] = mapped_column(primary_key=True)
    team_id: Mapped[int] = mapped_column(ForeignKey("teams.id", ondelete="CASCADE"), index=True)
    member_id: Mapped[int] = mapped_column(ForeignKey("team_members.id", ondelete="CASCADE"))
    # the member's name when the change was recorded, so the log reads as a
    # story even where the row it points at was renamed afterwards
    member_name: Mapped[str] = mapped_column(String(200))
    kind: Mapped[RosterChangeKind] = mapped_column(str_enum(RosterChangeKind))
    field: Mapped[str | None] = mapped_column(String(50))
    before: Mapped[str | None] = mapped_column(Text)
    after: Mapped[str | None] = mapped_column(Text)
    actor_fencer_id: Mapped[int] = mapped_column(ForeignKey("fencers.id"))
    by_organizer: Mapped[bool] = mapped_column(default=False)
    after_deadline: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    actor: Mapped[Fencer] = relationship(foreign_keys=[actor_fencer_id])


class Operation(Base):
    """One run of a long console operation, recorded so that it can be watched.

    The console's report on running work comes from this row and from nothing
    else — not from the response of the request that started it, which returns
    long before the work does (spec console-operations, An operation is a
    record, not a request). That is what lets a reload, a second tab, and a
    second organizer all see the same thing.

    `done` is a count of finished units, never a position in a sequence, so it
    stays correct however units are ordered (design D6). `total` counts the work
    the run will actually do: rows whose decision is already stored are reused,
    not worked on, and are not counted.

    `outcome` holds what the endpoint used to return synchronously, so the
    panels render the same shape they always did.
    """

    __tablename__ = "operations"

    id: Mapped[int] = mapped_column(primary_key=True)
    tournament_id: Mapped[int] = mapped_column(ForeignKey("tournaments.id"))
    kind: Mapped[OperationKind] = mapped_column(str_enum(OperationKind))
    status: Mapped[OperationStatus] = mapped_column(
        str_enum(OperationStatus), default=OperationStatus.RUNNING
    )
    total: Mapped[int] = mapped_column(default=0)
    done: Mapped[int] = mapped_column(default=0)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    # NULL is the running predicate, indexed with the tournament: every poll
    # asks "what is unconcluded here", and the startup sweep asks it globally
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    started_by: Mapped[int] = mapped_column(ForeignKey("fencers.id"))
    outcome: Mapped[dict] = mapped_column(JSON, default=dict)

    __table_args__ = (Index("ix_operations_tournament_finished", "tournament_id", "finished_at"),)

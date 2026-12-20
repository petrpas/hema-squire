"""v1's tournament: as read, as patched, and the account's setup suggestions
(design add-public-api-v1 D3, D8).

The console's `TournamentOut` carries what its screens need, much of it no
contract should freeze (the logo's tint, the clock offset, legacy fees). v1
reads the settings an organizer sets and the states that follow from them,
and names two of them for a reader of the API rather than for a column:
`mode` (stored as `registrations_kept_by`) and `payment_feed_configured`.
"""

import datetime
import decimal

from pydantic import BaseModel, Field

from app import constraints
from app.api_v1.enums import Currency, MissingItem, Mode, PaymentMode
from app.api_v1.instant import Instant
from app.api_v1.models_setup import (
    EUR_NOTE,
    FORBID_UNKNOWN,
    MONEY_NOTE,
    Discipline,
    Discount,
    ExtraItem,
    Organizer,
)
from app.fieldtypes import (
    BankAccountHolderStr,
    BankAccountStr,
    ExternalRegistrationUrlStr,
    TolerantInt,
    TournamentAddressStr,
    TournamentCityStr,
    TournamentDescriptionStr,
    TournamentDisplayNameStr,
    TournamentQualificationCriteriaStr,
    TournamentRegistrationInstructionsStr,
    TournamentShortCodeStr,
    TournamentSubtitleStr,
)

LOCAL_DAY = "A day in the tournament's time zone (`timezone`)."


class Tournament(BaseModel):
    """A tournament's setup as it stands, and what follows from it."""

    slug: str = Field(description="Its address; unique and never changes.")
    display_name: str = Field(description="Its name as fencers read it.")
    subtitle: str | None = Field(description="A line under the name, or null.")
    short_code: str | None = Field(
        description="The monogram on its card; null shows one derived from the name."
    )
    date: datetime.date = Field(description="The (first) day it is held.")
    language: str = Field(description="The language Squire writes its mail in by default.")
    timezone: str = Field(description="IANA time zone every date of the tournament is read in.")
    is_event: bool = Field(
        description="True while it has no discipline: an event, registered for by its items."
    )
    published_at: Instant | None = Field(
        description="When it was published; null while it is a draft. A draft refuses data work."
    )
    cancelled_at: Instant | None = Field(description="When it was cancelled, or null.")
    mode: Mode = Field(description="Who keeps the list of entrants.")
    feature_schedule: bool = Field(description="Disciplines and items state a time and place.")
    feature_payments: bool = Field(description="Squire asks for and tracks money.")
    feature_teams: bool = Field(description="Team disciplines are offered.")
    feature_extras: bool = Field(description="Extra items are offered.")
    feature_qualification: bool = Field(description="Qualification conditions are in force.")
    payment_mode: PaymentMode = Field(description="How a seat is held until seating settles.")
    seating_deadline: datetime.date | None = Field(
        description=f"When seating settles; null means `registration_closes`. {LOCAL_DAY}"
    )
    seating_settled_at: Instant | None = Field(description="When seating was settled, or null.")
    deposit_amount: int | None = Field(description=f"Deposit mode's deposit. {MONEY_NOTE}")
    deposit_amount_eur: int | None = Field(description=f"Deposit mode's deposit. {EUR_NOTE}")
    queue_payment_seats: bool = Field(
        description="Whether a queued fencer who pays takes a free place by paying."
    )
    reservation_validity_days: int = Field(
        description="Days an unpaid registration's payment window stays open."
    )
    reminder_day: int = Field(description="Day of the window on which the payment reminder goes.")
    amount_tolerance_percent: int = Field(
        description="How far short of the total a payment may fall and still settle, in percent."
    )
    refundable_until: datetime.date | None = Field(
        description=f"Last day a cancellation is refunded, or null. {LOCAL_DAY}"
    )
    bank_account: str | None = Field(description="The account fencers pay into, as an IBAN.")
    bank_account_holder: str | None = Field(description="That account's holder.")
    payment_feed_configured: bool = Field(
        description="Whether a bank feed token is on file. It is set in the browser only."
    )
    city: str | None = Field(description="The city it is held in.")
    address: str | None = Field(description="The venue's address.")
    description: str | None = Field(description="What fencers read about it, as Markdown.")
    qualification_open: bool = Field(description="Whether entry depends on stated criteria.")
    qualification_criteria: str | None = Field(description="Those criteria, in words.")
    registration_instructions: str | None = Field(
        description="What fencers are told on registering, as Markdown."
    )
    external_registration_url: str | None = Field(
        description="Manual mode: where fencers register instead."
    )
    local_currency: Currency = Field(description="The currency every price is set in.")
    eur_payments_enabled: bool = Field(
        description="Whether EUR is accepted beside a local currency other than EUR."
    )
    eur_rate: decimal.Decimal | None = Field(
        description="Local units per euro, a convenience for filling EUR prices; or null."
    )
    organizers: list[Organizer] = Field(description="Who organizes it, in order.")
    registration_opens: datetime.date | None = Field(
        description=f"First day of registration, or null. {LOCAL_DAY}"
    )
    registration_opens_time: datetime.time | None = Field(
        description="The wall-clock time registration opens on that day, or null for midnight."
    )
    registration_opens_at: Instant | None = Field(
        description="The moment registration opens, resolved from the two fields above."
    )
    registration_closes: datetime.date | None = Field(
        description=f"Last day of registration, or null. {LOCAL_DAY}"
    )
    amendments_close: datetime.date | None = Field(
        description=f"Last day fencers may change a registration; null is the same window. "
        f"{LOCAL_DAY}"
    )
    team_composition_deadline: datetime.date | None = Field(
        description=f"When team rosters should be complete; checked, never enforced. {LOCAL_DAY}"
    )
    early_bird_until: datetime.date | None = Field(
        description=f"Last day early fees apply, or null. {LOCAL_DAY}"
    )
    discounts: list[Discount] = Field(description="Automatic discounts, in the order applied.")
    accepts_discount_codes: bool = Field(description="Whether a usable discount code exists.")
    extra_items: list[ExtraItem] = Field(description="Its extra items.")
    disciplines: list[Discipline] = Field(description="Its disciplines, in order.")
    exclusive_pairs: list[tuple[str, str]] = Field(
        description="Pairs of individual disciplines a fencer may not enter together."
    )
    vs_year: int = Field(description="The year its variable symbols are numbered in.")
    vs_series: int = Field(description="Its series within that year, 1 to 99.")
    vs_prefix: int = Field(
        description="YYNN, the digits every variable symbol it issues starts with."
    )
    setup_missing: list[MissingItem] | None = Field(
        description="What it still lacks before it can be published; empty when complete. "
        "Null in listings, which do not compute it."
    )


class TournamentPatch(BaseModel):
    """Changes to a tournament's setup. Every field is optional: one omitted keeps
    its value, and null clears a field that may be empty. Squire may normalise what
    it stores (an account number to its IBAN, a rate to two places); the answer
    states the stored value."""

    model_config = FORBID_UNKNOWN

    display_name: TournamentDisplayNameStr | None = Field(default=None, description="Name.")
    subtitle: TournamentSubtitleStr | None = Field(default=None, description="Line under the name.")
    short_code: TournamentShortCodeStr | None = Field(
        default=None, description="Card monogram; null returns to the derived one."
    )
    date: datetime.date | None = Field(default=None, description="The (first) day it is held.")
    language: str | None = Field(default=None, description="Default language of its mail.")
    timezone: str | None = Field(
        default=None,
        max_length=constraints.TOURNAMENT_TIMEZONE_MAX_LENGTH,
        description="IANA time zone, such as `Europe/Prague`.",
    )
    city: TournamentCityStr | None = Field(default=None, description="City.")
    address: TournamentAddressStr | None = Field(default=None, description="Venue address.")
    description: TournamentDescriptionStr | None = Field(
        default=None, description="What fencers read about it, as Markdown."
    )
    qualification_open: bool | None = Field(
        default=None, description="Whether entry depends on stated criteria."
    )
    qualification_criteria: TournamentQualificationCriteriaStr | None = Field(
        default=None, description="Those criteria, in words."
    )
    registration_instructions: TournamentRegistrationInstructionsStr | None = Field(
        default=None, description="What fencers are told on registering."
    )
    external_registration_url: ExternalRegistrationUrlStr | None = Field(
        default=None, description="Manual mode: where fencers register instead."
    )
    local_currency: Currency | None = Field(default=None, description="The price currency.")
    eur_payments_enabled: bool | None = Field(
        default=None, description="Accept EUR beside a local currency."
    )
    eur_rate: decimal.Decimal | None = Field(
        default=None, gt=0, description="Local units per euro; stored to two places."
    )
    organizers: list[Organizer] | None = Field(default=None, description="Organizers, in order.")
    registration_opens: datetime.date | None = Field(
        default=None, description="First day of registration; null clears it and its time."
    )
    registration_opens_time: datetime.time | None = Field(
        default=None, description="Opening time on that day; needs the date."
    )
    registration_closes: datetime.date | None = Field(
        default=None, description="Last day of registration."
    )
    amendments_close: datetime.date | None = Field(
        default=None, description="Last day for changes; not after registration closes."
    )
    team_composition_deadline: datetime.date | None = Field(
        default=None, description="Team rosters complete by; on or before the tournament date."
    )
    early_bird_until: datetime.date | None = Field(
        default=None, description="Last day early fees apply."
    )
    discounts: list[Discount] | None = Field(
        default=None, description="Automatic discounts; a list replaces them all."
    )
    payment_mode: PaymentMode | None = Field(
        default=None, description="How a seat is held until seating settles."
    )
    seating_deadline: datetime.date | None = Field(
        default=None, description="When seating settles; not after registration closes."
    )
    deposit_amount: TolerantInt | None = Field(
        default=None, ge=0, description=f"Deposit mode's deposit. {MONEY_NOTE}"
    )
    deposit_amount_eur: TolerantInt | None = Field(
        default=None, ge=0, description=f"Deposit mode's deposit. {EUR_NOTE}"
    )
    queue_payment_seats: bool | None = Field(
        default=None, description="Whether a queued fencer takes a free place by paying."
    )
    reservation_validity_days: int | None = Field(
        default=None,
        ge=constraints.RESERVATION_VALIDITY_DAYS_MIN,
        le=constraints.RESERVATION_VALIDITY_DAYS_MAX,
        description="Days an unpaid registration's payment window stays open.",
    )
    reminder_day: int | None = Field(
        default=None, gt=0, description="Day of the window the payment reminder goes on."
    )
    amount_tolerance_percent: int | None = Field(
        default=None,
        ge=0,
        le=constraints.PERCENT_MAX,
        description="How far short a payment may fall and still settle, in percent.",
    )
    refundable_until: datetime.date | None = Field(
        default=None, description="Last day a cancellation is refunded."
    )
    bank_account: BankAccountStr | None = Field(
        default=None, description="The account fencers pay into, as an IBAN or a Czech number."
    )
    bank_account_holder: BankAccountHolderStr | None = Field(
        default=None, description="That account's holder."
    )
    vs_series: int | None = Field(
        default=None,
        ge=constraints.VS_SERIES_MIN,
        le=constraints.VS_SERIES_MAX,
        description="Its variable-symbol series; only until the first registration.",
    )


class SetupSuggestions(BaseModel):
    """Values this account used on its own earlier tournaments, offered back for a
    new setup. Derived on request; nothing is stored."""

    cities: list[str] = Field(description="Cities, most recent first.")
    addresses: list[str] = Field(description="Venue addresses, most recent first.")
    bank_accounts: list[str] = Field(description="Bank accounts, most recent first.")
    bank_account_holders: list[str] = Field(description="Account holders, most recent first.")
    holder_by_account: dict[str, str] = Field(description="The holder last used with each account.")
    organizers: list[Organizer] = Field(description="Organizers, most recent first.")


def tournament_from_console(data: dict) -> Tournament:
    """The console's tournament answer, read into v1's names."""
    renamed = dict(data)
    renamed["mode"] = (
        Mode.AUTOMATIC if renamed.pop("registrations_kept_by") == "squire" else Mode.MANUAL
    )
    renamed["payment_feed_configured"] = renamed.pop("fio_token_configured")
    return Tournament.model_validate(renamed)


def mode_to_console(mode: Mode) -> str:
    return "squire" if mode is Mode.AUTOMATIC else "organizer"

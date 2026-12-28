import datetime
import decimal
from collections.abc import Callable
from typing import Annotated, Any, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    computed_field,
    field_serializer,
    field_validator,
    model_serializer,
    model_validator,
)

from app import accounts, constraints, setup
from app.constraints import DEFAULT_TIMEZONE
from app.errors import FieldValueError, reject_explicit_nulls
from app.fieldtypes import (
    ApiTokenNameStr,
    BankAccountHolderStr,
    BankAccountStr,
    ClubStr,
    DisciplineNameStr,
    DisciplineRulesetStr,
    DisciplineScheduleWhenStr,
    DisciplineScheduleWhereStr,
    DisciplineSlug,
    DisciplineWeaponStr,
    DiscountCodeNameStr,
    DiscountCodeStr,
    DiscountNameStr,
    DisplayNameStr,
    ExternalRegistrationUrlStr,
    ExtraItemNameStr,
    ExtraItemOptionLabelStr,
    ExtraItemRemarkStr,
    ExtraItemScheduleWhenStr,
    ExtraItemScheduleWhereStr,
    FioTokenStr,
    HrCategoryKeyStr,
    HrCategoryValueStr,
    ManualEntryClubStr,
    ManualEntryNameStr,
    ManualEntryNationalityStr,
    ManualEntryNotesStr,
    NationalityCode,
    OptionValueStr,
    OrganizerLinkStr,
    OrganizerNameStr,
    OutputSheetUrlStr,
    PleaMessageStr,
    QualificationTextStr,
    RosterMemberClubStr,
    RosterMemberNameStr,
    RosterMemberNationalityStr,
    RowId,
    TeamNameStr,
    TolerantDecimal,
    TolerantInt,
    TournamentAddressStr,
    TournamentCityStr,
    TournamentDescriptionStr,
    TournamentDisplayNameStr,
    TournamentQualificationCriteriaStr,
    TournamentRegistrationInstructionsStr,
    TournamentShortCodeStr,
    TournamentSubtitleStr,
    TypedDiscountCodeStr,
    UtcInstant,
)
from app.hr_index import country_code
from app.i18n import catalog
from app.models import (
    CreditOrigin,
    CreditSource,
    CriterionBound,
    CriterionKind,
    Currency,
    DisciplineKind,
    ExtraCategory,
    PaymentMethod,
    PaymentMode,
    RefundState,
    RegistrationsKeptBy,
    RequestState,
    Role,
    TokenArea,
    TokenLevel,
    Tournament,
)

# an option answer is a size, a shirt cut, a meal choice — never prose
OPTION_VALUE_MAX_LENGTH = constraints.OPTION_VALUE_MAX_LENGTH


class SignupIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=constraints.PASSWORD_MIN_LENGTH)
    display_name: DisplayNameStr | None = None
    hr_id: RowId | None = None
    # Both optional, and both the fencer's word even where a profile was
    # confirmed: set (null included) they are what the account holds; absent,
    # the confirmed profile's stand in (design add-signup-nationality-club D5)
    nationality: NationalityCode | None = None
    club: ClubStr | None = None
    language: str = "en"
    # the screen the signup was started from, where verification lands
    return_to: str | None = Field(default=None, max_length=500)

    @field_validator("language")
    @classmethod
    def _known_language(cls, value: str) -> str:
        if value not in catalog.available():
            raise ValueError("unsupported_language")
        return value

    @field_validator("return_to")
    @classmethod
    def _relative_path(cls, value: str | None) -> str | None:
        # a path of this application and nothing else: `//host` and `/\host`
        # are read by browsers as another origin, which would make the
        # verification link an open redirect
        if value is None:
            return None
        if not value.startswith("/") or value.startswith(("//", "/\\")):
            raise ValueError("return_to_not_relative")
        return value


class SignupPendingOut(BaseModel):
    """A signup that waits for its address to be verified; nothing exists yet
    that could be signed into."""

    email: str


class VerifyIn(BaseModel):
    key: str = Field(max_length=200)


class VerifiedOut(BaseModel):
    token: str
    return_to: str | None


class PasswordResetIn(BaseModel):
    email: EmailStr


class PasswordResetOut(BaseModel):
    """The account a reset link was mailed to, or that a live link names."""

    email: str


class PasswordResetKeyIn(BaseModel):
    key: str = Field(max_length=200)


class PasswordResetConfirmIn(BaseModel):
    key: str = Field(max_length=200)
    password: str = Field(min_length=constraints.PASSWORD_MIN_LENGTH)


class PasswordChangeIn(BaseModel):
    current_password: str
    new_password: str = Field(min_length=constraints.PASSWORD_MIN_LENGTH)


class EmailChangeIn(BaseModel):
    current_password: str
    new_email: EmailStr


class EmailChangeOut(BaseModel):
    """The address a change link was mailed to, or that a live link names."""

    email: str


class EmailChangeKeyIn(BaseModel):
    key: str = Field(max_length=200)


class ContactEmailIn(BaseModel):
    email: EmailStr


class ContactEmailOut(BaseModel):
    """A tournament's contact address (spec tournament-contact-email)."""

    # the address in force; null where none is set and the owner has none
    email: str | None
    # whether that is the owner's account address rather than one that was set
    is_default: bool
    # an address whose link is still live and not yet confirmed
    pending: str | None


class ContactEmailKeyIn(BaseModel):
    key: str = Field(max_length=200)


class ContactEmailLinkOut(BaseModel):
    """What a live confirmation link would set, and on which tournament."""

    email: str
    tournament: str


class ResendVerificationIn(BaseModel):
    email: EmailStr
    password: str


class GuestCheckIn(BaseModel):
    email: EmailStr


class AccountOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    display_name: str
    hr_id: int | None
    nationality: str | None
    club: str | None
    language: str
    role: Role

    @computed_field
    @property
    def country(self) -> str | None:
        """The country the nationality names, as its alpha-2 code, whatever
        spelling it is stored in; the picker shows this, so an HR spelling
        stored before the picker existed reads as its country (design
        add-signup-nationality-club D1)."""
        return country_code(self.nationality)

    # computed from settings.owner_email, not stored (deployment Owner)
    is_deployment_owner: bool = False
    # how many non-cancelled tournaments this account may open the console of,
    # owned or sat on the team of. Counted rather than listed: the account menu
    # only asks whether there are any, and it asks on every signed-in page.
    organized_count: int = 0
    # whether the account owns a tournament and has not accepted the current
    # organizer data terms; the console asks before it opens (spec `privacy`)
    organizer_terms_due: bool = False
    # the organizer data terms this account last accepted, and when; shown on
    # the Profile page's Privacy tab
    organizer_terms_version: str | None = None
    organizer_terms_accepted_at: UtcInstant | None = None
    # when a pending deletion takes effect; null without one (spec
    # `account-deletion`)
    deletion_effective_at: UtcInstant | None = None
    # whether the Profile page offers the API tab: the organizer role, a seat
    # on a console team, or a token still held (spec `profile-page`)
    api_tab: bool = False


class DeletionIn(BaseModel):
    password: str


class DeletionBlockerOut(BaseModel):
    kind: Literal["owner", "last_admin", "deployment_owner"]
    # the tournaments to hand over first, for an owner
    tournaments: list[str] = []


class DeletionCreditOut(BaseModel):
    amount_cents: int
    currency: str


class DeletionCancelledOut(BaseModel):
    tournament: str
    tournament_date: datetime.date
    variable_symbol: int | None
    # what was credited on it, per currency, in cents
    credited: list[DeletionCreditOut]


class DeletionImpactOut(BaseModel):
    """What deleting the account would do, stated before it is asked for
    (spec `account-deletion`, An account holder can request deletion)."""

    cancelled: list[DeletionCancelledOut]
    held_rosters: int
    blockers: list[DeletionBlockerOut]


class ExportAuditOut(BaseModel):
    field: str
    old_value: str | None
    new_value: str | None
    changed_at: UtcInstant


class ExportProfileOut(BaseModel):
    """The account's own record. No credential: the password hash and the
    session watermark are not personal data the account holder supplied, and
    handing out a hash would only help an attacker who intercepts the file."""

    display_name: str
    email: str | None
    hr_id: int | None
    nationality: str | None
    club: str | None
    language: str
    role: str
    created_at: UtcInstant
    organizer_terms_version: str | None
    organizer_terms_accepted_at: UtcInstant | None
    audit: list[ExportAuditOut]


class ExportEntryOut(BaseModel):
    discipline: str
    is_substitute: bool
    conditional: bool


class ExportExtraOut(BaseModel):
    item: str
    category: str
    qty: int
    option_value: str | None


class ExportTeamOut(BaseModel):
    """A team the account entered, by name only: its members are other people."""

    name: str
    discipline: str


class ExportCreditOut(BaseModel):
    """A payment credited to the registration. Who paid it and from which
    account is the payer's data, which may be another person's, so only the
    amount and its day are stated."""

    amount_cents: int
    currency: str
    value_date: datetime.date
    kind: str
    reversed_at: UtcInstant | None


class ExportRegistrationOut(BaseModel):
    tournament: str
    tournament_date: datetime.date
    registered_at: UtcInstant
    state: str
    variable_symbol: int | None
    total_amount: int
    total_eur: int | None
    contact_email: str | None
    accommodation: str | None
    notes: str | None
    cancelled_at: UtcInstant | None
    disciplines: list[ExportEntryOut]
    extras: list[ExportExtraOut]
    teams: list[ExportTeamOut]
    credits: list[ExportCreditOut]


class AccountExportOut(BaseModel):
    """Everything Squire holds about the account itself (spec `privacy`, An
    account holder can download their own data)."""

    exported_at: UtcInstant
    profile: ExportProfileOut
    registrations: list[ExportRegistrationOut]


class PleaIn(BaseModel):
    message: PleaMessageStr | None = None


class PleaOut(BaseModel):
    """The account's own latest plea; state is None when it has never pled."""

    state: RequestState | None
    message: str | None
    # instants Squire recorded, so they state the zone they were recorded in
    created_at: UtcInstant | None
    decided_at: UtcInstant | None


class AccountUpdate(BaseModel):
    """A partial account edit. Every field is optional; `None` means "leave it
    alone" and the router reads `exclude_unset` to tell that from an explicit
    null."""

    email: EmailStr | None = None
    display_name: DisplayNameStr | None = None
    nationality: NationalityCode | None = None
    club: ClubStr | None = None
    language: str | None = None

    # Fields this edit may omit but may not null. The router writes whatever
    # the request *set*, so an explicit null used to reach the column and the
    # request answered 500 rather than saying what was wrong — twice, for two
    # different reasons the contract fuzzer found separately (static-analysis
    # change, phase 4):
    #
    #   display_name, language  NOT NULL on the fencer; the write failed on an
    #                           integrity error.
    #   email                   nullable on the fencer, because a roster-only
    #                           record identifies a person and not an account
    #                           (models.Fencer). But this endpoint edits an
    #                           account, and an account with no address is one
    #                           nobody can log into again — including whoever
    #                           just cleared it. The 500 came later, from
    #                           `AccountOut` refusing to serialize it.
    #
    # `club` and `nationality` are deliberately absent: their columns are
    # nullable and clearing either is a real edit, which
    # `test_account_update_still_clears_a_nullable_field` holds to.
    _NOT_NULLABLE = ("display_name", "email", "language")

    @model_validator(mode="after")
    def _no_explicit_null(self) -> AccountUpdate:
        reject_explicit_nulls(self, self._NOT_NULLABLE)
        return self

    @field_validator("language")
    @classmethod
    def _known_language(cls, value: str | None) -> str | None:
        if value is not None and value not in catalog.available():
            raise ValueError("unsupported_language")
        return value


class HRBindIn(BaseModel):
    hr_id: RowId


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class TokenOut(BaseModel):
    token: str


# a personal access token's level in one area, as the creation form states it:
# `off` is no grant at all (spec api-tokens)
ApiTokenLevelIn = Literal["off", "read", "write"]


class ApiTokenIn(BaseModel):
    """A personal access token asked for on the Profile page (spec
    `api-tokens`). The validity is checked by the router, so that a request
    for more than a year is refused under its own code."""

    name: ApiTokenNameStr
    validity_days: int
    setup: ApiTokenLevelIn = "off"
    data: ApiTokenLevelIn = "off"
    password: str


class ApiTokenGrantOut(BaseModel):
    area: TokenArea
    level: TokenLevel
    # null: every tournament the account can open in the console
    tournament: str | None = None


class ApiTokenActivityOut(BaseModel):
    """One write made with a token: the route's template, never its values."""

    id: int
    tournament: str | None
    method: str
    path: str
    status: int
    at: UtcInstant


class ApiTokenOut(BaseModel):
    id: int
    name: str
    hint: str
    grants: list[ApiTokenGrantOut]
    created_at: UtcInstant
    expires_at: UtcInstant
    last_used_at: UtcInstant | None
    revoked_at: UtcInstant | None
    # why it no longer works; null while it does
    ended: Literal["revoked", "expired", "signed_out"] | None
    # the newest writes, at most `ACTIVITY_SHOWN`, and how many there are
    activity: list[ApiTokenActivityOut]
    activity_count: int


class ApiTokenCreatedOut(BaseModel):
    """The one response that carries the token itself."""

    token: str
    created: ApiTokenOut


class CriterionIn(BaseModel):
    """One qualification condition as the organizer states it (spec
    qualification-criteria). A HEMA Ratings condition gives a bound and a whole
    threshold, a free-text one its text. The bounds here are the static ones;
    which kinds the discipline accepts, the rating's lower ceiling, one
    condition per bound and a non-empty range are `qualification.validate`'s,
    since they depend on the discipline the list is saved on."""

    kind: CriterionKind
    bound: CriterionBound | None = None
    threshold: TolerantInt | None = Field(
        default=None,
        ge=constraints.QUALIFICATION_THRESHOLD_MIN,
        le=constraints.QUALIFICATION_RANK_MAX,
    )
    text: QualificationTextStr | None = None


class CriterionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    kind: CriterionKind
    bound: CriterionBound | None
    threshold: int | None
    text: str | None


class DisciplineIn(BaseModel):
    # optional on creation: the system generates one from the classification
    # when omitted (design discipline-identity D3); an organizer override is
    # checked for uniqueness by the router, which is where a conflict can be
    # named against the tournament's other disciplines. Normalized ahead of
    # its own pattern (design add-field-validation D6) — see fieldtypes.py.
    slug: DisciplineSlug = None
    name: DisciplineNameStr | None = None
    # display order among the tournament's disciplines; omitted means "leave
    # the current position alone" on update, "append at the end" on create
    # (the ORM column default), since most callers never touch ordering
    ordinal: int | None = None
    # the five taxonomy weapons are offered as suggestions, but any weapon is
    # accepted (design discipline-identity D4); gender and material stay
    # closed sets
    weapon: DisciplineWeaponStr
    gender: Literal["", "W", "M"] = ""
    material: Literal["", "Plastic"] = ""
    # individual is the default and behaves exactly as before team disciplines
    # existed; a team discipline's capacity counts teams and its fee is per
    # team (design team-disciplines D2)
    kind: DisciplineKind = DisciplineKind.INDIVIDUAL
    team_min: int | None = Field(default=None, ge=constraints.TEAM_BOUND_MIN)
    team_max: int | None = Field(default=None, ge=constraints.TEAM_BOUND_MIN)
    capacity: TolerantInt = Field(gt=0)
    # local-currency money: non-negative, ceiling resolved per request from
    # the tournament's local_currency (design D4/2.4a) — the router checks it,
    # since a static Field bound cannot know which currency this carries
    fee: TolerantInt | None = Field(default=None, ge=0)
    fee_early: TolerantInt | None = Field(default=None, ge=0)
    # EUR prices, filled only in local + EUR mode; authoritative, never
    # computed from fee/fee_early (design Decision 1) — always EUR, so the
    # ceiling is static
    fee_eur: TolerantInt | None = Field(default=None, ge=0, le=constraints.MONEY_MAX["EUR"])
    fee_early_eur: TolerantInt | None = Field(default=None, ge=0, le=constraints.MONEY_MAX["EUR"])
    # optional schedule + ruleset reference; informational, never affect pricing
    schedule_when: DisciplineScheduleWhenStr | None = None
    schedule_where: DisciplineScheduleWhereStr | None = None
    # inline markdown, not a URL: parsing it as one would refuse `[EN](...)`
    ruleset: DisciplineRulesetStr | None = None
    # the discipline's qualification conditions, in order. Omitted (None)
    # leaves the stored ones untouched, which is what every save that never
    # opened the qualification dialog sends; a list replaces them whole
    # (design add-qualification-criteria D4)
    qualification: list[CriterionIn] | None = None

    @model_validator(mode="after")
    def _team_bounds(self) -> DisciplineIn:
        if self.kind == DisciplineKind.TEAM:
            if self.team_min is None or self.team_max is None:
                raise ValueError("team discipline requires team_min and team_max")
            if self.team_max < self.team_min:
                raise ValueError("team_max must not be below team_min")
        elif self.team_min is not None or self.team_max is not None:
            raise ValueError("team_min/team_max are only valid for a team discipline")
        return self

    @model_validator(mode="after")
    def _capacity_ceiling(self) -> DisciplineIn:
        # a team discipline's capacity counts teams, an individual's counts
        # fencers — the ceiling is resolved from `kind`, not a static bound
        # (design add-field-validation)
        ceiling = constraints.DISCIPLINE_CAPACITY_MAX[str(self.kind)]
        if self.capacity > ceiling:
            raise FieldValueError("capacity", "out_of_range", {"min": 1, "max": ceiling})
        return self


class FencerDisciplineOut(BaseModel):
    """A discipline as every reader reads it, the fencer included. The console
    reads `DisciplineOut`, which adds what is the organizer's alone."""

    model_config = ConfigDict(from_attributes=True)

    slug: str
    name: str
    ordinal: int
    weapon: str
    gender: str
    material: str
    kind: DisciplineKind
    team_min: int | None
    team_max: int | None
    capacity: int
    fee: int | None
    fee_early: int | None
    fee_eur: int | None
    fee_early_eur: int | None
    schedule_when: str | None
    schedule_where: str | None
    ruleset: str | None
    # not an ORM attribute; filled explicitly by every construction site from
    # a per-tournament grouped query (design discipline-identity-modal D6) —
    # never inferred from availability.taken_seats, which excludes cancelled
    # and expired entries, substitutes, and teams entirely
    identity_frozen: bool = False
    # the qualification conditions in force (`qualification.in_force`), never
    # the stored ones: empty while the tournament's feature is off, so a
    # fencer's client never receives a condition it would have to decide not
    # to show. Not an ORM attribute; every construction site fills it
    qualification: list[CriterionOut] = []


class DisciplineOut(FencerDisciplineOut):
    """The console's discipline. The HEMA Ratings category its taxonomy code
    resolves to is named in the qualification dialog, and is part of the
    category map the public answer withholds."""

    hr_category: str | None = None


class ExtraItemIn(BaseModel):
    name: ExtraItemNameStr
    category: ExtraCategory
    # local-currency money: ceiling resolved per request (design 2.4a)
    price: TolerantInt = Field(ge=0)
    # EUR price, filled only in local + EUR mode; authoritative, never
    # computed from `price` (design Decision 1) — always EUR, static ceiling
    price_eur: TolerantInt | None = Field(default=None, ge=0, le=constraints.MONEY_MAX["EUR"])
    max_qty: TolerantInt = Field(default=1, ge=constraints.EXTRA_ITEM_MAX_QTY_MIN)
    # pieces across all registrations; none is unlimited
    capacity: TolerantInt | None = Field(
        default=None,
        ge=constraints.EXTRA_ITEM_CAPACITY_MIN,
        le=constraints.EXTRA_ITEM_CAPACITY_MAX,
    )
    # whether a seminar's or other side event's attendees are listed publicly;
    # without effect in any other category
    public_roster: bool = True
    # optional descriptive fields; informational, never affect pricing
    schedule_when: ExtraItemScheduleWhenStr | None = None
    schedule_where: ExtraItemScheduleWhereStr | None = None
    remark: ExtraItemRemarkStr | None = None
    # optional single option the fencer answers on selection; choices empty
    # means free text. Never affects pricing.
    option_label: ExtraItemOptionLabelStr | None = None
    option_choices: list[str] = []

    @model_validator(mode="after")
    def _option_shape(self) -> ExtraItemIn:
        label = (self.option_label or "").strip()
        self.option_label = label or None
        seen: list[str] = []
        for choice in self.option_choices:
            trimmed = choice.strip()
            if trimmed and trimmed not in seen:
                if len(trimmed) > OPTION_VALUE_MAX_LENGTH:
                    raise ValueError("too_long")
                seen.append(trimmed)
        self.option_choices = seen
        if self.option_choices and self.option_label is None:
            raise ValueError("option choices require an option label")
        return self

    @model_validator(mode="after")
    def _max_qty_ceiling(self) -> ExtraItemIn:
        # action categories (seminar/afterparty/other_action) are always
        # forced to 1 by the router regardless of what is submitted, so they
        # carry no ceiling of their own here (design add-field-validation)
        ceiling = constraints.EXTRA_ITEM_MAX_QTY_CEILING.get(str(self.category))
        if ceiling is not None and self.max_qty > ceiling:
            raise FieldValueError(
                "max_qty",
                "out_of_range",
                {"min": constraints.EXTRA_ITEM_MAX_QTY_MIN, "max": ceiling},
            )
        return self


class ExtraItemOut(ExtraItemIn):
    model_config = ConfigDict(from_attributes=True)

    id: int


# discount scopes may target the implicit discipline category or any extra category
ScopeCategory = Literal[
    "discipline", "seminar", "rental", "afterparty", "merch", "other_action", "other_item"
]


class DiscountCondition(BaseModel):
    kind: Literal["discipline_count", "early"]
    count: int | None = Field(default=None, ge=constraints.DISCOUNT_COUNT_MIN)
    until: datetime.date | None = None

    @model_validator(mode="after")
    def _kind_fields(self) -> DiscountCondition:
        if self.kind == "discipline_count" and self.count is None:
            raise ValueError("discipline_count condition requires count")
        if self.kind == "early" and self.until is None:
            raise ValueError("early condition requires until")
        return self

    # discounts land in a JSON column via model_dump(); dates must be ISO strings
    @field_serializer("until")
    def _until_iso(self, until: datetime.date | None) -> str | None:
        return until.isoformat() if until else None


class DiscountEffect(BaseModel):
    kind: Literal["fixed", "percent"]
    # a fixed amount is local-currency money, ceiling resolved per request
    # (design 2.4a); a percent effect is bounded to 0-100 below
    value: TolerantInt = Field(ge=0)
    # the EUR amount of a fixed discount — a price decision like any other
    # (design Decision 1), filled only in local + EUR mode. A percentage
    # effect is currency-neutral and carries no second value. Always EUR, so
    # the ceiling is static.
    value_eur: TolerantInt | None = Field(default=None, ge=0, le=constraints.MONEY_MAX["EUR"])

    @model_validator(mode="after")
    def _percent_bounds(self) -> DiscountEffect:
        if self.kind == "percent" and self.value > constraints.PERCENT_MAX:
            raise ValueError("out_of_range")
        if self.kind == "percent" and self.value_eur is not None:
            raise ValueError("percent discount cannot carry a EUR amount")
        return self


class DiscountIn(BaseModel):
    name: DiscountNameStr
    condition: DiscountCondition
    effect: DiscountEffect
    scope: list[ScopeCategory] = ["discipline"]


class DiscountCodeIn(BaseModel):
    name: DiscountCodeNameStr
    code: DiscountCodeStr
    # None is unlimited
    max_uses: int | None = Field(
        default=None,
        ge=constraints.DISCOUNT_CODE_MAX_USES_MIN,
        le=constraints.DISCOUNT_CODE_MAX_USES_MAX,
    )
    effect: DiscountEffect
    # the categories a percentage reaches; empty is the whole total, which is
    # what a fixed amount always reaches
    scope: list[ScopeCategory] = []

    @model_validator(mode="after")
    def _fixed_reaches_everything(self) -> DiscountCodeIn:
        if self.effect.kind == "fixed":
            self.scope = []
        return self


class DiscountCodeOut(DiscountCodeIn):
    id: int
    # as stored: a limit saved before the ceiling existed still reads back
    max_uses: int | None = None
    uses: int
    # some registration carries it, so what it means can no longer change
    locked: bool


class DiscountCodeUsesOut(BaseModel):
    id: int
    name: str
    max_uses: int | None
    uses: int


class DiscountCodeRedemptionOut(BaseModel):
    registration_id: int
    fencer: str
    name: str
    code: str
    deducted: int
    currency: Currency
    paid: bool


class DiscountCodeRedemptionsOut(BaseModel):
    codes: list[DiscountCodeUsesOut]
    rows: list[DiscountCodeRedemptionOut]


class OrganizerIn(BaseModel):
    name: OrganizerNameStr
    link: OrganizerLinkStr | None = None


class OrganizerOut(BaseModel):
    name: str
    link: str | None = None


def tolerant_organizers(value: Any) -> Any:
    """Normalize bare-string organizer entries left by a partially-migrated
    or restored-from-old-export deployment into name+link dicts."""
    if not isinstance(value, list):
        return value
    return [{"name": entry, "link": None} if isinstance(entry, str) else entry for entry in value]


class SetupSuggestionsOut(BaseModel):
    """Values the signed-in account has used on its own earlier tournaments,
    offered back on the Setup fields that recall them. Derived per request from
    those tournaments' current values — nothing here is stored, so a value
    corrected at its source stops being suggested."""

    cities: list[str] = []
    addresses: list[str] = []
    bank_accounts: list[str] = []
    bank_account_holders: list[str] = []
    # choosing a recalled account fills its holder into an empty holder field
    holder_by_account: dict[str, str] = {}
    # name and link travel together: choosing a remembered club fills both
    organizers: list[OrganizerOut] = []


class TournamentCreate(BaseModel):
    slug: str = Field(pattern=constraints.TOURNAMENT_SLUG_PATTERN)
    display_name: TournamentDisplayNameStr
    date: datetime.date
    # no language: a new tournament takes its creator's (spec `localization`)


class TournamentUpdate(BaseModel):
    # Derived from the table rather than listed, so a column that becomes NOT
    # NULL is covered without anyone remembering to add it here. Nineteen
    # fields today; the fuzzer reached one of them (`afterparty_fee`) and the
    # other eighteen had the same hole.
    _NOT_NULLABLE = frozenset(
        column.name for column in Tournament.__table__.columns if not column.nullable
    )

    @model_validator(mode="after")
    def _no_explicit_null(self) -> TournamentUpdate:
        reject_explicit_nulls(self, self._NOT_NULLABLE)
        return self

    display_name: TournamentDisplayNameStr | None = None
    subtitle: TournamentSubtitleStr | None = None
    # null clears it, and the card returns to the monogram derived from the
    # name; the form sends null for a value equal to that monogram, so a
    # rename keeps updating it
    short_code: TournamentShortCodeStr | None = None
    # null returns the cover to following the logo
    cover_tint: Literal["blue", "green", "yellow", "red", "photo"] | None = None
    date: datetime.date | None = None
    language: str | None = None
    city: TournamentCityStr | None = None
    address: TournamentAddressStr | None = None
    description: TournamentDescriptionStr | None = None
    qualification_open: bool | None = None
    qualification_criteria: TournamentQualificationCriteriaStr | None = None
    registration_instructions: TournamentRegistrationInstructionsStr | None = None
    external_registration_url: ExternalRegistrationUrlStr | None = None
    local_currency: Currency | None = None
    eur_payments_enabled: bool | None = None
    # local-currency units per 1 EUR; a Setup convenience for recalculate-
    # missing only (design Decision 3) — a non-positive rate is meaningless
    eur_rate: TolerantDecimal | None = Field(default=None, gt=0)
    organizers: list[OrganizerIn] | None = None
    registration_opens: datetime.date | None = None
    # the wall clock registration opens on `registration_opens`, in the
    # tournament's `timezone`. A child of the date: clearing the date clears
    # it, and one sent without a date is refused (router-checked), as is one
    # the zone skips on that day (design add-registration-open-time D4, D9)
    registration_opens_time: datetime.time | None = None
    # the tournament's own local zone as an IANA identifier; every date on the
    # timeline is read as a day in it. Validity is decided by the zone
    # database, not by the length (router-checked)
    timezone: str | None = Field(
        default=None, max_length=constraints.TOURNAMENT_TIMEZONE_MAX_LENGTH
    )
    registration_closes: datetime.date | None = None
    # unset means "same window as registration"; when both this and
    # registration_closes are set, this must not fall after it (router-checked)
    amendments_close: datetime.date | None = None
    # meaningful only when the tournament offers a team discipline; checks,
    # never enforces, and is deliberately independent of registration_closes
    # and amendments_close in both directions (design team-disciplines D7) —
    # validated only as a date on or before the tournament date (router-checked)
    team_composition_deadline: datetime.date | None = None
    discounts: list[DiscountIn] | None = None
    # how a seat is held until the seating deadline; unset leaves the stored
    # mode alone, and a tournament that never chose one is `immediate`
    payment_mode: PaymentMode | None = None
    # the date seating settles: a soft boundary inside registration_closes,
    # not the hard close. Unset it resolves to registration_closes
    # (setup.seating_deadline_for); must not fall after it (router-checked)
    seating_deadline: datetime.date | None = None
    # flat deposit owed at registration in deposit mode, local-currency money
    # with its independent EUR counterpart; required and positive in that mode,
    # ignored in the others (router-checked)
    deposit_amount: TolerantInt | None = Field(default=None, ge=0)
    deposit_amount_eur: TolerantInt | None = Field(default=None, ge=0)
    # whether substitutes who pay take free places by themselves; unset leaves
    # the stored value alone (spec tournament-admin)
    queue_payment_seats: bool | None = None
    reservation_validity_days: int | None = Field(
        default=None,
        ge=constraints.RESERVATION_VALIDITY_DAYS_MIN,
        le=constraints.RESERVATION_VALIDITY_DAYS_MAX,
    )
    reminder_day: int | None = Field(default=None, gt=0)
    amount_tolerance_percent: int | None = Field(default=None, ge=0, le=constraints.PERCENT_MAX)
    refundable_until: datetime.date | None = None
    bank_account: BankAccountStr | None = None
    bank_account_holder: BankAccountHolderStr | None = None
    output_sheet_url: OutputSheetUrlStr | None = None
    hr_category_map: dict[HrCategoryKeyStr, HrCategoryValueStr] | None = None
    early_bird_until: datetime.date | None = None
    # local-currency money: ceiling resolved per request (design 2.4a); no
    # EUR-suffixed counterpart exists for these two legacy fixed fees, which
    # is why a tournament using them cannot enable EUR (_apply_currency_invariants)
    weapon_rental_fee: TolerantInt | None = Field(default=None, ge=0)
    weapon_rental_fee_early: TolerantInt | None = Field(default=None, ge=0)
    afterparty_fee: TolerantInt | None = Field(default=None, ge=0)
    afterparty_fee_early: TolerantInt | None = Field(default=None, ge=0)
    # editable only until the tournament's first registration (design
    # Decision 2); rejected otherwise, and rejected on collision
    vs_series: int | None = Field(
        default=None, ge=constraints.VS_SERIES_MIN, le=constraints.VS_SERIES_MAX
    )

    # the language mail falls back to, held to the locales Squire can write
    # mail in, as the account language is
    @field_validator("language")
    @classmethod
    def _known_language(cls, value: str | None) -> str | None:
        if value is not None and value not in catalog.available():
            raise ValueError("unsupported_language")
        return value

    # a rate is a Setup convenience the organizer reads back, not a computed
    # figure; two decimal places is what an organizer actually types
    @field_validator("eur_rate")
    @classmethod
    def _quantize_rate(cls, value: decimal.Decimal | None) -> decimal.Decimal | None:
        if value is None:
            return None
        return value.quantize(decimal.Decimal("0.01"), rounding=decimal.ROUND_HALF_UP)

    # supplying a token here is refused rather than ignored. The field is
    # carried only so that it can be: pydantic drops an unknown key silently,
    # which would take a caller that still writes the old shape and leave their
    # token unstored with a 200 in hand (design fio-token-in-setup Decision 2).
    # A token is recorded through PUT /{slug}/fio-token, which verifies it
    fio_token: Any = None

    @field_validator("fio_token")
    @classmethod
    def _token_has_its_own_endpoint(cls, value: Any) -> Any:
        raise FieldValueError("fio_token", "recorded_on_its_own_endpoint", {})

    # The expiry grace is fixed at 48 hours and is not the organizer's to set
    # (spec tournament-admin). The column stays, and matching reads it, so the
    # period can be offered again without a migration; until then a write is
    # refused by name rather than ignored, so a caller learns it did not take
    expiry_grace_hours: Any = None

    @field_validator("expiry_grace_hours")
    @classmethod
    def _grace_is_fixed(cls, value: Any) -> Any:
        raise FieldValueError("expiry_grace_hours", "fixed_by_squire", {})

    # accepts either form and stores the canonical IBAN (design Decision 1);
    # runs after the field alias's length/shape bound, which only catches
    # something that is not plausibly an account at all
    @field_validator("bank_account")
    @classmethod
    def _normalize_bank_account(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return accounts.parse(value)


class FioTokenIn(BaseModel):
    """The bank feed token, on its own request. It is not a field of
    `TournamentUpdate` because there is exactly one way a token reaches the
    database and it is the one that verifies it against the bank (design
    fio-token-in-setup Decision 2)."""

    token: FioTokenStr


class FioTokenOut(BaseModel):
    """What the console is told after recording or removing a token — never the
    token. `verified` is false where the bank could not be reached to check:
    the token is stored either way, and the organizer is told which happened
    (spec tournament-admin)."""

    configured: bool
    verified: bool


class TournamentFeaturesIn(BaseModel):
    """The tournament's five stored flags, given together.

    Four of them are features in the sense `tournament-features` fixes: they
    govern which controls Setup offers. Three of those change nothing a fencer
    experiences. The fourth, qualification criteria, is the one named
    exception: it also decides whether the disciplines' conditions are in
    force, so turning it off withdraws them from fencers. The fifth, payments,
    is a behavioural setting fixed by `payments` and stands beside the
    tournament's mode rather than among the features. They travel in one
    request because they share storage and are chosen on one surface, not
    because they are one kind of thing.

    None is optional: a request that omits a flag is asking for it to be off
    rather than to be left alone."""

    feature_schedule: bool
    feature_payments: bool
    feature_teams: bool
    feature_extras: bool
    feature_qualification: bool


class RegistrationsKeptByIn(BaseModel):
    """The tournament's **mode** — automatic or manual — set on its own.

    Stored under a name that says which registrations it is about, because a
    column reading `manual` would not say manual what. Every surface an
    organizer reads calls it the tournament's mode; the two names are one
    setting, as `feature_payments` and *Platby* already are (spec
    tournament-mode).

    Its own request rather than a field among the flags: those decide what the
    console shows, this decides whether Squire owns the roster at all."""

    registrations_kept_by: RegistrationsKeptBy


class TournamentFeaturesOut(TournamentFeaturesIn):
    """What the settings surface opens on. Deliberately the request model read
    back, so the two can never describe different sets of flags."""

    model_config = ConfigDict(from_attributes=True)


# the three currency modes a tournament can be in (design Decision 2):
# "local" — a single local currency; "local_eur" — local plus EUR as an
# accepted second currency; "eur" — the local currency is EUR itself, so
# there is no second currency, regardless of eur_payments_enabled
# What a registration is presented as. The stored `RegistrationState` holds the
# lifecycle — reserved, expired, cancelled — and whether the money is in is
# derived beside it; this is the two put back together, and it is what every
# client has always read (design derive-balances-from-credits D5).
RegistrationWireState = Literal["reserved", "paid", "expired", "cancelled"]

CurrencyMode = Literal["local", "local_eur", "eur"]


def currency_mode(local_currency: Currency, eur_payments_enabled: bool) -> CurrencyMode:
    if local_currency == Currency.EUR:
        return "eur"
    if eur_payments_enabled:
        return "local_eur"
    return "local"


class PairHeldOut(BaseModel):
    """How many live registrations hold both disciplines of a pair, whether
    the pair is exclusive or not (design add-discipline-exclusivity D3)."""

    a: str
    b: str
    count: int


class DisciplineExclusionsIn(BaseModel):
    """The whole set of a tournament's exclusive pairs, as discipline slugs
    (design add-discipline-exclusivity D4). Replaces what is stored."""

    # every slug is checked against the tournament's disciplines, and a pair
    # repeated is one pair, so no more can be stored than the disciplines make
    pairs: list[tuple[str, str]]


class TournamentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    slug: str
    display_name: str
    subtitle: str | None
    short_code: str | None = None
    has_logo: bool
    logo_tint: Literal["blue", "green", "warm"] | None = None
    cover_tint: Literal["blue", "green", "yellow", "red", "photo"] | None = None
    has_cover_photo: bool
    date: datetime.date
    language: str
    # no discipline of either kind (spec discipline-less-events)
    is_event: bool
    owner_id: int | None
    cancelled_at: UtcInstant | None
    published_at: UtcInstant | None
    payment_mode: PaymentMode
    seating_deadline: datetime.date | None
    seating_settled_at: UtcInstant | None
    deposit_amount: int | None
    deposit_amount_eur: int | None
    queue_payment_seats: bool
    reservation_validity_days: int
    reminder_day: int
    amount_tolerance_percent: int
    refundable_until: datetime.date | None
    bank_account: str | None
    bank_account_holder: str | None
    # whether a Fio API token is on file — never the token itself. The console
    # offers the poll action on this, and says so when it is false
    fio_token_configured: bool
    # false where a token is on file but the deployment's key no longer opens
    # it: Setup states it has to be entered again (design encrypt-fio-token D3)
    fio_token_readable: bool
    expiry_grace_hours: int
    output_sheet_url: str | None
    hr_category_map: dict[str, str]
    early_bird_until: datetime.date | None
    weapon_rental_fee: int
    weapon_rental_fee_early: int | None
    afterparty_fee: int
    afterparty_fee_early: int | None
    city: str | None
    address: str | None
    description: str | None
    qualification_open: bool
    qualification_criteria: str | None
    registration_instructions: str | None
    # where registration is held when Squire does not hold it; presented
    # wherever a fencer would otherwise be offered a registration form
    external_registration_url: str | None
    local_currency: Currency
    eur_payments_enabled: bool
    eur_rate: decimal.Decimal | None
    organizers: list[OrganizerOut]
    registration_opens: datetime.date | None
    registration_opens_time: datetime.time | None
    timezone: str
    registration_closes: datetime.date | None
    amendments_close: datetime.date | None
    team_composition_deadline: datetime.date | None
    # the four features that govern which controls Setup offers, plus the
    # payments setting stored beside them. Read by the console to decide which
    # tabs, sections and phases it offers, and by the fencer-facing surfaces to
    # decide whether money is being asked for at all. No name is derived from
    # how many are enabled (spec tournament-features)
    feature_schedule: bool
    feature_payments: bool
    feature_teams: bool
    feature_extras: bool
    feature_qualification: bool
    # the tournament's mode, automatic or manual — the only thing in the
    # product so called (spec tournament-mode). Read by the console to decide
    # which sections it offers and by the fencer-facing surfaces to decide
    # whether a registration form exists at all
    registrations_kept_by: RegistrationsKeptBy
    discounts: list[DiscountIn]
    # whether a usable discount code exists, and nothing about any of them
    accepts_discount_codes: bool = False
    extra_items: list[ExtraItemOut] = []
    # filled by the detail endpoint from setup.setup_missing(); None elsewhere
    setup_missing: list[str] | None = None
    # how many registrations fencers made in the application themselves, live
    # and not issued from an imported row. Filled beside setup_missing; None
    # elsewhere. What the console states when the organizer takes the
    # tournament out of Squire's keeping — the people it would stop managing
    in_app_registrations: int | None = None
    # derived from local_currency + eur_payments_enabled; a convenience for
    # the frontend rather than a stored fact (design Decision 2)
    currency_mode: CurrencyMode = "local"
    disciplines: list[DisciplineOut]
    # the pairs of individual disciplines a fencer may not enter together, as
    # slugs in the disciplines' order, and how many live registrations hold
    # each pair of individual disciplines. Not ORM attributes; every
    # construction site fills them (design add-discipline-exclusivity D3)
    exclusive_pairs: list[tuple[str, str]] = []
    pairs_held: list[PairHeldOut] = []
    vs_year: int
    vs_series: int
    # YYNN every variable symbol this tournament issues starts with
    vs_prefix: int
    # False once the tournament has a first registration (design Decision 2);
    # filled explicitly by endpoints that know the answer, True elsewhere
    vs_series_editable: bool = True
    # the moment registration opens, resolved from the three fields above so
    # that no consumer has to know this zone's daylight-saving rules to display
    # it or to compare against it (design add-registration-open-time D6).
    # Derived, never stored and never accepted on a write
    registration_opens_at: datetime.datetime | None = None
    # this response's own instant. What lets a client measure its clock against
    # the system's, rather than counting down on a clock that may be wrong (D6)
    server_time: datetime.datetime = Field(
        default_factory=lambda: datetime.datetime.now(datetime.UTC)
    )

    @field_validator("organizers", mode="before")
    @classmethod
    def _normalize_organizers(cls, value: Any) -> Any:
        return tolerant_organizers(value)

    @model_validator(mode="after")
    def _derive_currency_mode(self) -> TournamentOut:
        self.currency_mode = currency_mode(self.local_currency, self.eur_payments_enabled)
        return self

    @model_validator(mode="after")
    def _resolve_opening_instant(self) -> TournamentOut:
        # folded here rather than by each endpoint, so every response carrying
        # the parts carries the resolved moment with them
        self.registration_opens_at = setup.opening_instant(
            self.registration_opens, self.registration_opens_time, self.timezone
        )
        return self


class FencerTournamentOut(BaseModel):
    """A tournament as a fencer reads it (spec `public-browsing`, The public
    detail carries no organizer's business).

    A separate model rather than an exclusion list over `TournamentOut`,
    because an exclusion list lives apart from the schema it filters: a field
    added to `TournamentOut` later would be public by default, and the failure
    would be silent. Here a field is fencer-facing only by being written down
    here, and the whole model is the list.

    What is deliberately absent: the bank account and whether a feed token is
    on file, the accounting sheet address, the variable-symbol series, the
    reservation and reminder parameters, the amount tolerance, the HR category
    map, the setup-completeness report, the owner's account id, and the legacy
    fixed fees. Those are the organizer's own
    configuration and reach the console through its own authenticated path.

    The feature flags *are* here: they decide what the fencer is shown at
    all — whether money is asked for, whether teams and extra services exist,
    whether a schedule is stated. A discipline's qualification conditions are
    already the ones in force, so the qualification flag needs no reading.
    The HR category a discipline's code resolves to is not: it is the
    category map's, and the disciplines here are `FencerDisciplineOut`."""

    model_config = ConfigDict(from_attributes=True)

    slug: str
    display_name: str
    subtitle: str | None
    # what the detail's cover plate reads where there is no logo, and the
    # tint its band wears — the same pair the list entry carries
    short_code: str | None = None
    has_logo: bool
    logo_tint: Literal["blue", "green", "warm"] | None = None
    cover_tint: Literal["blue", "green", "yellow", "red", "photo"] | None = None
    has_cover_photo: bool
    date: datetime.date
    # no discipline of either kind (spec discipline-less-events)
    is_event: bool
    city: str | None
    address: str | None
    description: str | None
    qualification_open: bool
    qualification_criteria: str | None
    registration_instructions: str | None
    organizers: list[OrganizerOut]
    disciplines: list[FencerDisciplineOut]
    # what the form greys a row by. Carried, never stated: the detail renders
    # nothing from it (spec discipline-exclusivity). Filled by the endpoint
    exclusive_pairs: list[tuple[str, str]] = []
    extra_items: list[ExtraItemOut] = []
    discounts: list[DiscountIn]
    # whether a usable discount code exists, and nothing about any of them
    accepts_discount_codes: bool = False
    # whether any discipline's standing is published: the detail offers its
    # Výsledky tab exactly then (spec fencer-home, board-publication)
    has_results: bool = False
    local_currency: Currency
    eur_payments_enabled: bool
    # derived from the pair above, as on TournamentOut
    currency_mode: CurrencyMode = "local"
    # the timeline a fencer reads: when registration opens and closes, until
    # when it can be amended, and by when a team must be composed
    registration_opens: datetime.date | None
    registration_opens_time: datetime.time | None
    registration_closes: datetime.date | None
    amendments_close: datetime.date | None
    team_composition_deadline: datetime.date | None
    timezone: str
    # resolved and derived exactly as on TournamentOut, so no client resolves
    # this tournament's daylight-saving rules itself
    registration_opens_at: datetime.datetime | None = None
    server_time: datetime.datetime = Field(
        default_factory=lambda: datetime.datetime.now(datetime.UTC)
    )
    # whether Squire holds the registration at all, and where it is held when
    # it does not — what the page offers in the registration form's place
    registrations_kept_by: RegistrationsKeptBy
    external_registration_url: str | None
    feature_schedule: bool
    feature_payments: bool
    feature_teams: bool
    feature_extras: bool
    feature_qualification: bool
    # whether the caller may manage this tournament, owner or console team;
    # absent, like the list's bond fields, when there is no caller (spec
    # public-browsing, The public detail carries the caller's manage bond)
    organized: bool | None = None

    @model_serializer(mode="wrap")
    def _omit_absent_bond(
        self, handler: Callable[[FencerTournamentOut], dict[str, Any]]
    ) -> dict[str, Any]:
        data = handler(self)
        if self.organized is None:
            data.pop("organized", None)
        return data

    @field_validator("organizers", mode="before")
    @classmethod
    def _normalize_organizers(cls, value: Any) -> Any:
        return tolerant_organizers(value)

    @model_validator(mode="after")
    def _derive_currency_mode(self) -> FencerTournamentOut:
        self.currency_mode = currency_mode(self.local_currency, self.eur_payments_enabled)
        return self

    @model_validator(mode="after")
    def _resolve_opening_instant(self) -> FencerTournamentOut:
        self.registration_opens_at = setup.opening_instant(
            self.registration_opens, self.registration_opens_time, self.timezone
        )
        return self


class TeamAdd(BaseModel):
    email: EmailStr


class TeamMemberOut(BaseModel):
    fencer_id: int
    # a fencer record the organizer enrolled holds no credentials and may hold
    # no address (spec `fencer-accounts`); nothing here is written to
    email: EmailStr | None
    display_name: str


class OwnerTransferIn(BaseModel):
    email: EmailStr


class AdminOwnerAssignIn(BaseModel):
    email: EmailStr


class AdminAccountOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    # the listing is of every fencer record, and a record enrolled by an
    # organizer holds no address — one is not a defect in the record, and this
    # view is the one place they are all visible
    email: EmailStr | None
    display_name: str
    role: Role
    hr_id: int | None
    created_at: UtcInstant
    is_deployment_owner: bool = False
    has_pending_plea: bool = False
    hr_shared: bool = False
    # a former account: no address, no login (spec `account-deletion`,
    # Deleted records are distinguished from accounts)
    deleted: bool = False


class AdminDeferredDeletionOut(BaseModel):
    """A deletion whose seven days are up but which something blocks; it waits
    among the Admin's tasks until the blocker is gone (design account-deletion
    D3)."""

    fencer_id: int
    display_name: str
    email: EmailStr | None
    requested_at: UtcInstant
    blockers: list[DeletionBlockerOut]


class AdminTournamentOwnerOut(BaseModel):
    id: int
    display_name: str
    email: EmailStr | None


class AdminCreditedOut(BaseModel):
    currency: Currency
    amount_cents: int


class AdminTournamentOut(BaseModel):
    """One row of the admin panel's tournaments tab (spec user-roles, Admin
    panel). `credited` is the live credit per currency, so the delete
    confirmation can state the money without asking again."""

    slug: str
    display_name: str
    date: datetime.date
    state: Literal["draft", "published", "cancelled"]
    owner: AdminTournamentOwnerOut | None
    registration_count: int
    credited: list[AdminCreditedOut]


class RoleUpdateIn(BaseModel):
    role: Role


class PleaQueueOut(BaseModel):
    id: int
    fencer_id: int
    email: EmailStr | None
    display_name: str
    message: str | None
    created_at: UtcInstant


class PleaDecisionOut(BaseModel):
    id: int
    state: RequestState


class TeamEntryIn(BaseModel):
    """One team named on a registration or an amendment. `id`, when it matches
    an existing team of this registration, keeps that team's roster and only
    updates its name/discipline; omitted or non-matching, the team (re)starts
    with an empty roster (design team-disciplines D1, task 4.3). Ignored
    entirely on an initial registration, which has no existing teams."""

    id: int | None = None
    slug: str
    # the single-line alias trims and collapses whitespace before min_length is
    # checked, so a whitespace-only name is already rejected as too_short
    name: TeamNameStr


class PreviewTeamIn(BaseModel):
    """A team entry for the price preview: identified by its discipline alone
    — a team's name and roster are not pricing inputs (spec: Price preview)."""

    slug: str


class RosterMemberIn(BaseModel):
    """One member of the roster a save states. `id` is the member's identity as
    the server issued it: present, this save is about that stored member;
    absent, it is a member the roster does not have yet (design
    roster-identity-and-history D1). Never the member's position, which the
    save rewrites and which identifies nobody."""

    id: RowId | None = None
    name: RosterMemberNameStr
    hr_id: RowId | None = None
    club: RosterMemberClubStr | None = None
    nationality: RosterMemberNationalityStr | None = None


class RosterMemberFieldsOut(BaseModel):
    """What a roster states about a person. Carries no identity, which is why
    the prefill — the entering fencer's own details, suggested and never
    stored — can wear this shape and a stored member cannot."""

    model_config = ConfigDict(from_attributes=True)

    name: str
    hr_id: int | None
    club: str | None
    nationality: str | None


class RosterMemberOut(RosterMemberFieldsOut):
    # the identity the next save sends back to say "this member, the one you
    # gave me", rather than the position it happens to occupy
    id: int


class RemovedRosterMemberOut(RosterMemberOut):
    """A member who is off the roster: retained as history, countable in
    nothing, restorable while the roster has room (spec team-disciplines, A
    removed roster member is retained)."""

    removed_at: UtcInstant
    removed_by: str | None = None


class RosterChangeOut(BaseModel):
    """One entry of the roster's log, as the organizer's view reads it."""

    id: int
    member_id: int
    member_name: str
    kind: str
    field: str | None = None
    before: str | None = None
    after: str | None = None
    actor: str
    by_organizer: bool
    after_deadline: bool
    created_at: UtcInstant


class OrganizerCancelIn(BaseModel):
    # a short word to the fencer, carried into the mail that tells them
    note: str | None = Field(default=None, max_length=500)


class RosterUpdateIn(BaseModel):
    members: list[RosterMemberIn] = []


class TeamEntryOut(BaseModel):
    id: int
    slug: str
    name: str
    waitlisted: bool
    # per-team fee, in each configured currency — never multiplied by roster
    # size (design team-disciplines D2)
    fee: int
    fee_eur: int | None = None
    team_min: int
    team_max: int
    members: list[RosterMemberOut] = []
    # the entering fencer's own name/HR binding, suggested as the first member
    # while the roster is still empty; a UI convenience only, never persisted
    # as a role (design team-disciplines D5) — None once any member exists
    prefill: RosterMemberFieldsOut | None = None


class ExtraSelectionIn(BaseModel):
    extra_item_id: RowId
    qty: TolerantInt = Field(default=1, ge=constraints.EXTRA_SELECTION_QTY_MIN)
    # answer to the item's option; presence is validated against the item at
    # registration time (the schema cannot see which item this points at)
    option_value: OptionValueStr | None = None


class RegisterIn(BaseModel):
    # a discount code as the fencer typed it; matched, never validated, since
    # a malformed code must read exactly as an unknown one does
    discount_code: TypedDiscountCodeStr | None = None
    # at least one discipline OR one team must be selected, or on an event one
    # item; enforced in the router, where all of them are visible together (a
    # team-only registration is valid — spec: "Registration consisting only of
    # a team")
    disciplines: list[str] = []
    weapon_rentals: list[str] = []
    afterparty: bool = False
    aftersparring: bool = False
    accommodation: str | None = None
    notes: str | None = None
    extras: list[ExtraSelectionIn] = []
    teams: list[TeamEntryIn] = []
    # the participation condition: individual disciplines of this submission
    # the fencer attends only together (spec registration, Participation
    # condition). The form sends every individual discipline selected, or none
    condition: list[str] = []

    @model_validator(mode="after")
    def _condition_within_selection(self) -> RegisterIn:
        _check_condition(self.condition, self.disciplines)
        return self


def _check_condition(condition: list[str], disciplines: list[str]) -> None:
    """A condition names at least two of the submission's own individual
    disciplines: over one it would mean nothing a plain entry does not."""
    if not condition:
        return
    if len(set(condition)) < 2:
        raise ValueError("condition_needs_two_disciplines")
    if not set(condition) <= set(disciplines):
        raise ValueError("condition_outside_selection")


class ManualEntryIn(BaseModel):
    """A fencer the organizer enters by hand (spec etl-console, Strict
    validation of a manual entry).

    Shape only: that a discipline is one the tournament offers, and a rental one
    it lends, is decided in the router, where the tournament is visible. Empty
    optional text arrives as absent rather than as an empty value — `""` is not
    a club anyone is a member of.
    """

    name: ManualEntryNameStr
    nationality: ManualEntryNationalityStr | None = None
    club: ManualEntryClubStr | None = None
    hr_id: TolerantInt | None = None
    email: EmailStr | None = None
    # absent means now, read in the tournament's own zone by the router
    registered_at: datetime.datetime | None = None
    disciplines: list[str] = []
    # the teams the entry names, as the registration form names them: a team
    # discipline and a name, the roster filled afterwards (design
    # add-hand-entered-teams D2); an `id` is ignored, as on a submission
    teams: list[TeamEntryIn] = []
    # the items in the registration form's shape, on an automatic tournament,
    # where the entry is a registration (design add-hand-entered-teams D2)
    extras: list[ExtraSelectionIn] = []
    # the items as a source row states them, on a manual tournament
    weapon_rentals: list[str] = []
    afterparty: bool = False
    notes: ManualEntryNotesStr | None = None
    # offered on an automatic tournament only, where a hand entry is placed
    condition: list[str] = []

    @model_validator(mode="after")
    def _condition_within_selection(self) -> ManualEntryIn:
        _check_condition(self.condition, self.disciplines)
        return self

    @field_validator("nationality", "club", "notes")
    @classmethod
    def _empty_is_absent(cls, value: str | None) -> str | None:
        return value or None


# `registered_at` below stays a plain datetime deliberately, unlike the
# `UtcInstant` fields elsewhere: this stamp came from the organizer's own table
# and has no zone to restore. The console shows it unshifted, which
# `frontend/src/consoleCells.test.tsx` holds to by name.
class ManualRowOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    nationality: str | None
    club: str | None
    hr_id: int | None
    email: str | None
    registered_at: datetime.datetime
    disciplines: list[str]
    weapon_rentals: list[str]
    afterparty: bool
    notes: str | None


class ManualEntryOut(BaseModel):
    """What a hand entry became: a source row on a manual tournament, a
    registration on an automatic one (spec etl-console, Manual entry of a
    fencer). Exactly one of the two is set."""

    row_id: int | None = None
    registration_id: int | None = None
    # the teams the entry created, in entry order, so the console can save
    # their members as its own roster edit (design add-hand-entered-teams D8)
    team_ids: list[int] = []


class RegistrationEntryOut(BaseModel):
    slug: str
    is_substitute: bool
    queue_position: int | None
    # one of the disciplines the fencer attends only together
    conditional: bool = False


class RegistrationExtraOut(BaseModel):
    extra_item_id: int
    name: str
    category: ExtraCategory
    qty: int
    option_label: str | None = None
    option_value: str | None = None


class DiscountBreakdownOut(BaseModel):
    name: str
    effect: DiscountEffect
    applied: bool
    # what the discount deducted, read from the computation that produced the
    # total alongside it — per currency for a fixed effect, local-only (design
    # Decision 3) for a currency-neutral percentage effect; both None when the
    # discount did not apply
    deducted: int | None = None
    deducted_eur: int | None = None


class RegistrationOut(BaseModel):
    # The language a guest chose in the guest form, so the manage screen opens
    # in it on any device (spec guest-registration, The manage screen). Stated
    # only to a request presenting the registration's manage key: an account
    # holder's page takes the account's own language, and nobody else is told
    # anything about the record behind a registration.
    language: str | None = None
    # the four states a reader knows, composed from the stored lifecycle and
    # the settled derivation. Not `RegistrationState`, which is the lifecycle
    # alone and no longer carries `paid` (`Registration.wire_state`)
    state: RegistrationWireState
    # Absent on a registration that was never given one: a tournament whose
    # organizer keeps the roster mints no symbols, because Squire never told
    # any payer a number to quote (`issuing.py`, `tournament-mode`). Declared
    # `int` until now, which made every response carrying such a registration a
    # 500 — the write had already committed, so the change appeared on the next
    # reload and looked like a refresh problem rather than an error.
    vs: int | None
    total_amount: int
    # what is still owed, or negative what is over, and the currency that
    # figure is stated in. One balance rather than one per currency lane: the
    # lanes are alternative prices for the same place, so the lane nobody paid
    # into is not a second debt (see Registration.balance_cents)
    outstanding_amount: decimal.Decimal
    outstanding_currency: Currency
    # the EUR price, absent (not zero) when the tournament does not price in
    # EUR — a stored figure, never derived from the local one
    total_eur: int | None = None
    expires_at: UtcInstant | None
    registered_at: UtcInstant
    paid_at: UtcInstant | None
    weapon_rentals: list[str]
    afterparty: bool
    aftersparring: bool
    accommodation: str | None
    notes: str | None
    refundable: bool | None
    refund_state: RefundState
    extras: list[RegistrationExtraOut] = []
    entries: list[RegistrationEntryOut]
    # where the participation condition is not met, the disciplines of it that
    # have no free place — what the fencer is waiting for (spec registration)
    condition_waits_for: list[str] = []
    teams: list[TeamEntryOut] = []
    # the same per-discount breakdown the price preview carries, for the
    # selection this registration holds: the lines above are list prices, so
    # without it a discounted total could not be shown to add up
    discounts: list[DiscountBreakdownOut] = []
    # what its code took off, apart from `discounts`: that list is the
    # tournament's public offer, and this is nobody else's business
    applied_code: DiscountBreakdownOut | None = None


class AvailabilityOut(BaseModel):
    slug: str
    kind: DisciplineKind = DisciplineKind.INDIVIDUAL
    capacity: int
    # seats held, which decide placement and `free`
    taken: int
    # who the public is shown above the line: `taken` less the registrations
    # the organizer took out of the table. The count beside the capacity
    # (spec public-entrants)
    entered: int
    free: int
    queue_length: int
    # roster bounds, present only for a team-kind row (design team-disciplines
    # 4.8); absent for an individual discipline
    team_min: int | None = None
    team_max: int | None = None


class ItemAvailabilityOut(BaseModel):
    """One capped item's places; an item without a capacity is not listed."""

    id: int
    capacity: int
    # what counts against the capacity, and so whether a place can be bought
    taken: int
    # who is entered as the public reads it: the figure a count states
    entered: int
    free: int


class PricePreviewIn(BaseModel):
    # a team-only preview is valid — spec: "Team previewed without a roster"
    disciplines: list[str] = []
    weapon_rentals: list[str] = []
    afterparty: bool = False
    extras: list[ExtraSelectionIn] = []
    teams: list[PreviewTeamIn] = []


class CodePreviewIn(PricePreviewIn):
    discount_code: TypedDiscountCodeStr


class HeldCodePreviewIn(PricePreviewIn):
    """The amendment form's preview: the code the registration holds prices by
    itself, and this names one being added."""

    discount_code: TypedDiscountCodeStr | None = None


class PricePreviewOut(BaseModel):
    total: int
    currency: Currency = Currency.CZK
    # the stored EUR total, independently summed from EUR prices — omitted
    # (not derived) when the tournament does not price in EUR
    eur_total: int | None = None
    # one entry per discount the tournament configures, in configured order,
    # empty for a tournament that configures none
    discounts: list[DiscountBreakdownOut] = []
    # the code's outcome, never one of `discounts`
    applied_code: DiscountBreakdownOut | None = None


class AmendmentPlacementOut(BaseModel):
    """Where an amendment would place the registration, stated before it is
    submitted (spec registration, Participation condition). A statement, not a
    reservation: the submission re-places on the server."""

    # individual disciplines that would wait in the queue, by slug
    queued: list[str] = []
    # the registration holds a place now and would hold none afterwards
    moves_to_queue: bool = False
    # the amendment would be refused, and why — money is not put in the queue
    # by a fencer's own edit
    refusal: str | None = None


class PaymentInstructionsOut(BaseModel):
    # what is still to pay of the stored total, or of the claim; a payment
    # already credited may leave it off a whole amount
    amount: int | float
    currency: Currency = Currency.CZK
    iban: str
    # the domestic form for a Czech account, so a Czech payer is not made to
    # read an IBAN; absent for any other country (design
    # accept-czech-account-format Decision 2)
    account_domestic: str | None = None
    vs: int
    message: str
    expires_at: UtcInstant | None
    # `spayd`/`eur_spayd` carry whichever payment string was drawn — EPC for
    # EUR, SPAYD otherwise (design eur-payment-qr-epc D5). A EUR code is None
    # where no account holder is recorded; the details still stand in text
    spayd: str | None
    qr_png_base64: str | None
    # the EUR pair is absent, not empty, when the tournament takes no EUR
    eur_amount: int | float | None = None
    eur_spayd: str | None = None
    eur_qr_png_base64: str | None = None
    # instructions for a waiting registration's claim: the payment takes the
    # places waited for only if all are free when it is credited (spec
    # payments, In-app payment instructions retrieval)
    claim: bool = False


class OpenDisciplineOut(BaseModel):
    # not rendered to fencers (design discipline-identity D6); carried only as
    # a stable list key
    slug: str
    name: str
    fee: int | None
    fee_eur: int | None = None
    taken: int
    # what the card's count states; see `AvailabilityOut.entered`
    entered: int
    capacity: int
    queue_length: int


# `elsewhere` is not a state of this tournament's window but a statement that
# it has none here: the organizer keeps the registrations (design
# add-registrations-kept-by D4). Kept distinct from `closed`, which means a
# window has passed and would be a false account of why a fencer cannot enter
RegistrationStatus = Literal["open", "opens_on", "closed", "elsewhere"]
MyRegistrationState = Literal["none", "reserved", "paid", "substitute", "cancelled"]


class FamiliarPersonOut(BaseModel):
    initials: str
    # first name and surname initial; the face's accessible name and title
    label: str


class FamiliarOut(BaseModel):
    basis: Literal["club", "country"]
    # the ISO alpha-2 the country basis matched on; null for the club basis
    country: str | None = None
    total: int
    # whether the people are ordered by rating — only where the tournament has
    # a rating snapshot; the note claims no ranking otherwise
    ranked: bool
    people: list[FamiliarPersonOut]


class ProgramMeterOut(BaseModel):
    # the item's id, carried only as a stable list key
    id: int
    name: str
    # the people the item's roster lists
    entered: int
    capacity: int


class OpenTournamentOut(BaseModel):
    slug: str
    display_name: str
    subtitle: str | None = None
    has_logo: bool = False
    # the logo's hue band, choosing the card's cover tint among the three
    # pastel tokens; null without a logo or for an achromatic one
    logo_tint: Literal["blue", "green", "warm"] | None = None
    cover_tint: Literal["blue", "green", "yellow", "red", "photo"] | None = None
    has_cover_photo: bool = False
    # the organizer's override for the plate's monogram; null derives it
    short_code: str | None = None
    date: datetime.date
    # no discipline of either kind (spec discipline-less-events)
    is_event: bool = False
    # the card names the town and nothing more; the address is read on the
    # tournament's own page (spec `fencer-home`)
    city: str | None
    description: str | None = None
    qualification_open: bool = True
    qualification_criteria: str | None = None
    local_currency: Currency = Currency.CZK
    organizers: list[OrganizerOut]
    registration_status: RegistrationStatus
    # where registration is held, set only while the status is `elsewhere` —
    # the destination the card offers in the Register action's place. None
    # there means the organizer has not recorded one yet, which a published
    # tournament cannot be in, since the address is mandatory to publish one
    external_registration_url: str | None = None
    # the opening *day*, kept as it was so a client written before the opening
    # moment existed still reads this list
    registration_opens_on: datetime.date | None = None
    # the opening *moment*: resolved, absolute, offset-bearing (design
    # add-registration-open-time D6). Set only while the status is opens_on
    registration_opens_at: datetime.datetime | None = None
    # the zone the opening hour is stated in, so a consumer can name it
    timezone: str = DEFAULT_TIMEZONE
    # the last day registration is open, as the detail states it; absent where
    # the tournament keeps no window here (`elsewhere`)
    registration_closes_on: datetime.date | None = None
    # public aggregates over the seated individual placements: distinct
    # fencers, and distinct clubs among them (spec public-browsing)
    entrant_count: int = 0
    club_count: int = 0
    # an event's capped program items, metered on its card where a
    # tournament's disciplines are; always empty on a tournament (spec
    # public-browsing)
    program_meters: list[ProgramMeterOut] = []
    # this response's own instant, for the same reason as on TournamentOut
    server_time: datetime.datetime = Field(
        default_factory=lambda: datetime.datetime.now(datetime.UTC)
    )
    disciplines: list[OpenDisciplineOut]
    # The two fields describing the caller's bond to the tournament. Both are
    # claims about an account, so both are `None` — and then *absent from the
    # answer*, see the serializer below — when there is no account behind the
    # request (spec `public-browsing`). `organized` is the caller's other bond:
    # owner or console team member, independent of my_registration_state, an
    # entry may carry both.
    my_registration_state: MyRegistrationState | None = None
    organized: bool | None = None
    # who the caller might know among the seated (spec public-browsing, A
    # signed-in caller is shown familiar entrants); absent like the bonds when
    # there is no caller, and absent where nobody matches
    familiar: FamiliarOut | None = None

    @model_serializer(mode="wrap")
    def _omit_absent_bond(
        self, handler: Callable[[OpenTournamentOut], dict[str, Any]]
    ) -> dict[str, Any]:
        """Drop the two bond fields when there is no account behind the
        request, rather than answering `none`/`false`.

        A registration state of `none` and an unmanageable tournament are
        claims; with no caller to make them about, sending them would leave an
        anonymous answer indistinguishable from a signed-in fencer with no
        bonds — which is exactly the distinction the client needs to decide
        between a Register action and a sign-in prompt (spec
        `public-browsing`). Only these two keys are dropped: every other
        optional field on this model is a property of the tournament, and its
        absence would be a different statement."""
        data = handler(self)
        if self.my_registration_state is None:
            data.pop("my_registration_state", None)
        if self.organized is None:
            data.pop("organized", None)
        if self.familiar is None:
            data.pop("familiar", None)
        return data

    @field_validator("organizers", mode="before")
    @classmethod
    def _normalize_organizers(cls, value: Any) -> Any:
        return tolerant_organizers(value)


class ManualPaymentIn(BaseModel):
    """A payment the organizer says arrived, which Squire never saw.

    The amount is in whole units of the currency named, as every money figure
    crossing this API is; the endpoint converts it once. `received_on` is the
    day the money arrived rather than the day it was typed in, and nothing
    reads it as a clock."""

    registration_id: RowId
    # positivity is checked at the endpoint rather than declared here: a
    # `Field(gt=0)` on a Decimal puts a Decimal into the validation error's
    # context, and the 422 body then fails to serialise
    amount: decimal.Decimal
    currency: Currency
    received_on: datetime.date
    method: PaymentMethod
    note: str | None = Field(default=None, max_length=500)


class ManualPaymentOut(BaseModel):
    """A recorded payment as the console reads it: the fencer by name, since
    the registration id is not a thing anyone recognises, and the organizer who
    said so, since a paid roster must always be able to answer who said it."""

    id: int
    registration_id: int
    fencer_name: str
    amount: decimal.Decimal
    currency: Currency
    received_on: datetime.date
    method: PaymentMethod
    note: str | None
    recorded_by: str
    created_at: UtcInstant
    # whether removing this payment would return the registration to reserved,
    # so the console can say what removal will do before it is confirmed rather
    # than after (spec payments-console)
    removal_unsettles: bool


class TransactionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    external_id: str
    source: str
    date: datetime.date
    amount_cents: int
    currency: str
    vs: int | None
    message: str | None
    payer_name: str | None
    payer_account: str | None
    user_identification: str | None
    comment: str | None
    specification: str | None
    specific_symbol: str | None
    status: str | None
    status_reason: str | None
    matched_registration_id: int | None
    # who the payment's own text named, read at parse time — never the payer
    named_person: str | None = None
    # who the resolver proposes while the status is `likely`. A proposal, not an
    # outcome: nothing is credited and nobody is mailed until a person confirms
    proposed_fencer_id: int | None = None
    proposed_fencer_name: str | None = None
    # when the matcher last considered this transaction (design Decision 2)
    last_evaluated_at: UtcInstant | None
    # only meaningful for a flagged transaction; whether reinstate is offered
    # (capacity re-checked at read time — see routers.payments._transaction_out)
    reinstate_available: bool = False
    # detected VS values that resolve to an issued registration; pre-fills
    # the manual link dialog for an unmatched transaction (design Decisions
    # 5 and 6) — filled by routers.payments._transaction_out
    candidate_vs: list[int] = []
    # Why the registration this transaction names was already settled, where a
    # person settled it. The organizer reading a flagged row is deciding
    # whether this is further money or the same money arriving twice, and that
    # decision needs the earlier act in front of it (spec payments-console,
    # "The flagged queue names a hand-settled cause"). Absent on every ordinary
    # conflict, which is the majority: a registration paid by an earlier
    # transaction makes no hand-settled claim
    settled_by_hand_reason: str | None = None
    settled_by_recorded_payment: ManualPaymentOut | None = None


class CreditReversalRow(BaseModel):
    registration_id: int
    fencer_name: str
    vs: int | None
    amount: decimal.Decimal
    currency: Currency
    # whether this registration stops reading as paid once the credit is gone
    unsettles: bool


class CreditReversalOut(BaseModel):
    """What reversing one credited transaction would do, or has just done.

    Stated before it is confirmed because the reversal may unsettle a
    registration a fencer has already been told is paid — the same courtesy
    removing a recorded payment already extends (spec payment-ledger, One
    credit entry may be reversed on its own)."""

    transaction_id: int
    # one entry per registration the transaction credited
    registrations: list[CreditReversalRow]


class CreditedPaymentOut(BaseModel):
    """One payment holding a live credit, whichever half of the journal carried
    it: a transaction from a statement or a payment a person recorded.

    One table rather than three. A transaction the matcher resolved, a pairing
    an organizer drew and a cash payment somebody entered are the same fact —
    money credited to a fencer — and the console used to answer it in three
    places that could not be read together, with the pairing view and the
    credited view listing overlapping rows under different keys.

    Addressed by `(source_kind, source_id)`, which is how the journal itself
    names what carried the money.
    """

    source_kind: CreditSource
    source_id: int
    # the day the money arrived as its own source states it: the statement's
    # date, or the `received_on` an organizer typed. Never a clock reading
    value_date: datetime.date
    # what the payment itself was, which is not always what it credited: a
    # transfer covering three entries credits each of them a share
    amount: decimal.Decimal
    currency: Currency
    # the bank's counterparty, where a statement carried the money
    payer_name: str | None = None
    # the organizer who said so, where a person did
    recorded_by: str | None = None
    method: PaymentMethod | None = None
    note: str | None = None
    # the payer's own words. Kept here as well as on the uncredited table: the
    # message is how an organizer finds this payment again in their own bank
    message: str | None = None
    # why the money was credited — a symbol the matcher read, a pairing
    # somebody made, a payment a person recorded. Taken from the newest live
    # credit: every path that exists writes a payment's credits in one pass, so
    # they agree, and the newest is the right answer if that ever stops holding
    origin: CreditOrigin
    # who it credited and how much each of them got, with whether that
    # registration stops reading as paid once the credit is gone. Carried with
    # the row so the table states what it holds without a request per line;
    # reversing is still confirmed against a fresh preflight
    credits: list[CreditReversalRow]


class PairedRegistrationOut(BaseModel):
    """A registration a pairing names, for a payment that credited nothing."""

    registration_id: int
    fencer_name: str
    vs: int | None


class UncreditedPaymentOut(TransactionOut):
    """A payment that arrived and lies on nobody.

    Membership is the credit journal's answer and not the transaction's status:
    `apply_payment_links` marks a transaction resolved even where it credited
    nothing — a registration cancelled or amended between the pairing and the
    pass — and such a payment used to read as done while its money sat on the
    account. Asked of the journal it is uncredited money, which is what it is,
    and it leaves this table by itself once a credit exists.

    `disposition` is what status is genuinely good for: not which table the row
    belongs to, but what is to be done with it.
    """

    disposition: Literal["proposal", "refused", "paired_uncredited", "none"]
    # what the proposed fencer still owes, so the organizer confirms against a
    # balance rather than against a name alone (spec name-assisted-matching)
    proposed_outstanding: decimal.Decimal | None = None
    # `paired_uncredited` only: who the pairing names. The organizer is looking
    # at money assigned to somebody it could not reach, so the somebody is the
    # first thing the row has to say
    paired_registrations: list[PairedRegistrationOut] = []


class ExpiredHoldingOut(BaseModel):
    """A reservation that lapsed while holding money already credited to it.

    Not a transaction: the payment matched and was credited, so this money sits
    in neither the unmatched nor the flagged queue, and without this view the
    console has no sight of it at all."""

    registration_id: int
    fencer_name: str
    # a registration Squire collects for carries a symbol; None where one was
    # never allocated, which the console shows as an absent value
    vs: int | None
    credited_amount: decimal.Decimal
    credited_eur_amount: decimal.Decimal | None
    expired_at: UtcInstant


class LinkIn(BaseModel):
    """Which registrations a payment covers, addressed either way.

    By variable symbol where the payer quoted one, and by registration id where
    there is none to quote — a registration on a tournament whose organizer
    keeps the roster carries no symbol at all, and an organizer resolving a
    mistyped one knows the person rather than the number (spec
    name-assisted-matching). At least one of the two must name something.
    """

    transaction_id: RowId
    vs: list[int] = []
    registration_ids: list[RowId] = []

    @model_validator(mode="after")
    def _names_something(self):
        if not self.vs and not self.registration_ids:
            raise ValueError("no_registrations")
        return self


class IssueSkipOut(BaseModel):
    row_id: str
    name: str | None = None
    reason: str


class IngestAndMatchOut(BaseModel):
    new: int
    duplicate: int
    # outgoing transfers the intake dropped, being nobody's entry fee. Reported
    # rather than swallowed: an organizer looking at a fifteen-row statement and
    # a report of twelve is owed the third number, and it is the one number that
    # explains the gap without their having to open the file (spec
    # payments-intake, Only money arriving is ingested as a payment)
    dropped: int = 0
    matched: int
    flagged: int
    unmatched: int
    # credited but short of the amount due; left reserved (design Decision 1)
    partial: int = 0
    # belonged to a sibling tournament on the same bank account; recorded, not
    # queued here (design Decision 5) — distinct from matched/flagged/unmatched
    set_aside: int
    # what the issuing pass that runs ahead of the match did. Carried in the
    # intake's own outcome because there is no confirmation dialog to report it:
    # a skipped row is a fencer whose payment cannot reconcile until it is fixed,
    # so the conclusion names each one (spec payments-intake, design Decision 10)
    issued: int = 0
    already_issued: int = 0
    skipped: list[IssueSkipOut] = []


class RuleIn(BaseModel):
    phase: str = Field(max_length=constraints.RULE_PHASE_MAX_LENGTH)
    kind: str = Field(max_length=constraints.RULE_KIND_MAX_LENGTH)
    target: str = Field(max_length=constraints.RULE_TARGET_MAX_LENGTH)
    payload: dict


class RulePayloadIn(BaseModel):
    payload: dict


class AmendmentOut(BaseModel):
    """What an organizer's discipline correction did beyond the cell.

    The disciplines are in front of the organizer; the price and the letter are
    not, and both are consequences of the edit they have just made (spec
    `discipline-amendment`). Absent on every other kind of rule."""

    previous_total: decimal.Decimal | None
    total: decimal.Decimal | None
    notified: bool


class TeamCancelledOut(BaseModel):
    """What cancelling one team did to the registration it was entered on
    (spec team-disciplines, Cancelling one team).

    The same three facts an organizer's discipline correction reports, for the
    same reason: the team leaving the list is in front of the organizer, and
    the price and the letter are not."""

    previous_total: decimal.Decimal
    total: decimal.Decimal
    notified: bool


class RuleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    phase: str
    kind: str
    target: str
    payload: dict
    created_by: int
    created_at: UtcInstant
    amendment: AmendmentOut | None = None


class NetChangeOut(BaseModel):
    """One entry of the manual-edits log: a cell's difference from the source
    data, carrying every rule behind it so the console can undo it whole."""

    phase: str
    target: str
    field: str
    before: Any
    after: Any
    rule_ids: list[int]
    actor: str
    at: datetime.datetime


class SheetOut(BaseModel):
    rows: list[dict]
    edits: list[NetChangeOut]


class SeminarListOut(BaseModel):
    """One seminar as print lists it apart from the others of its tab: told by
    the id each row's selection carries, since two may share a name."""

    model_config = ConfigDict(from_attributes=True)

    item_id: int
    name: str
    free: bool


class ExportTabOut(BaseModel):
    """One table of the Export phase's band (spec export-tables). `key` names
    what the table is of — a discipline's slug, an extra-item category — and is
    empty for the fencer table, which is of the whole tournament."""

    kind: str
    key: str
    label: str
    capacity: int | None = None
    # what a discipline tab's capacity line means here: a queue boundary, or a
    # bare capacity mark on a tournament whose mode queues nobody
    line: str | None = None
    # a discipline tab whose population is teams: its rows are of two kinds,
    # its capacity and its counts are in teams, and it offers no seeding tick
    teams: bool = False
    # nothing the table lists costs anything: it has no paid column and the
    # active-only switch does not reach it
    free: bool = False
    # the seminars tab's lists in print, empty on every other tab
    lists: list[SeminarListOut] = []


class ExportBandTabOut(ExportTabOut):
    """A tab as the band lists it: with how many it holds. `queued` is the
    discipline's substitute entries and is 0 on every other tab; neither
    follows the tab's active-only switch."""

    # None on the summary tab, which lists an offer rather than a population
    count: int | None
    queued: int


class ExportTableOut(ExportTabOut):
    rows: list[dict]
    # a discipline tab's ratings statement (spec export-tables, A discipline
    # tab states whose ratings are not fetched): when the latest snapshot was
    # taken, null where none was, and how many of the tab's bound fighters it
    # holds no fetch for. Zero and null on every other tab.
    ratings_fetched_at: datetime.datetime | None = None
    ratings_missing: int = 0
    # a discipline tab whose HEMA Ratings conditions are in force (spec
    # qualification-check, The rail card states the conditions and who misses
    # them): the discipline's conditions in force, in order — which a row's
    # `qualification.failed` names by position — how many of its rows, as
    # listed and unfiltered, fail and are not accepted, and how many are
    # accepted. Empty and zero on every other tab.
    qualification: list[CriterionOut] = []
    qualification_failing: int = 0
    qualification_accepted: int = 0


class ExportSummaryLineOut(BaseModel):
    """One line of the Export summary (spec export-summary). Structured rather
    than labelled: the console composes `LSM (fronta)` or `Triko – XL` in the
    language the reader asked for."""

    kind: str
    category: str
    name: str
    option: str | None
    missing: bool
    item_id: int | None
    paid: int
    unpaid: int


class ExportSummaryOut(BaseModel):
    lines: list[ExportSummaryLineOut]


class ExportRevenueLineOut(BaseModel):
    """One line of a Revenue block (spec export-revenue), in whole units of
    the tournament's local currency. Structured rather than labelled: the
    console composes `Sleva <name>` and `<block> celkem` in the reader's
    language. `price` is negative on a discount, and a percentage where
    `percent` says so; None on a total."""

    kind: str
    name: str
    price: int | float | None
    percent: bool
    paid_count: int
    count: int
    paid: int
    to_pay: int


class ExportRevenueBlockOut(BaseModel):
    """One table: the entry fees under the empty key, or one category."""

    key: str
    lines: list[ExportRevenueLineOut]


class ExportReconciliationLineOut(BaseModel):
    """One line of the reconciliation, in cents of its lane's currency
    (`local` or `eur`); `lane` is None on a line stating a count alone."""

    kind: str
    lane: str | None
    amount_cents: int | None
    count: int | None


class ExportRevenueOut(BaseModel):
    """The Revenue tab. `local_currency` is carried because the export band
    holds no tournament detail of its own to name the unit from."""

    local_currency: Currency
    blocks: list[ExportRevenueBlockOut]
    total: ExportRevenueLineOut
    reconciliation: list[ExportReconciliationLineOut]


# One cell each, formatted as the tab shows it (design roster-print D1): No.,
# Fencer, Nat., Club, HRID, Rank, Paid for an individual discipline, with Team
# after No. for a team one. The width a discipline's kind expects is the
# route's to check (design team-export-layouts D1).
# An item category's row has six: No., Name, Nat., Club, Items, Paid. A cell is
# long enough for several items joined with their options.
RosterRowIn = Annotated[
    list[Annotated[str, Field(max_length=2000)]], Field(min_length=6, max_length=8)
]


class FencingTimeEventOut(BaseModel):
    """A discipline a Fencing Time file can hold."""

    slug: str
    name: str
    weapon: Literal["Epee", "Foil", "Saber"]


class FencingTimeExportIn(BaseModel):
    active: bool = False
    # by discipline slug
    weapons: dict[str, Literal["Epee", "Foil", "Saber"]] = Field(default_factory=dict)


class ExportRosterIn(BaseModel):
    """A list to typeset: a discipline's, an item category's, or one seminar's.
    Its rows are the ones the tab displays, in its order and under its switch.
    The server neither reorders nor filters them, so the printout cannot drift
    from the tab (design roster-print D1)."""

    # exactly one of the two names the table; `item` is the seminar's id,
    # stated with the seminar category and no other (design print-item-lists D3)
    discipline: str | None = None
    category: ExtraCategory | None = None
    item: int | None = None
    rows: list[RosterRowIn] = Field(max_length=1000)
    # how many rows stand above the capacity line, as the tab's line counts
    # them; None where the tab draws none
    line_after: int | None = Field(default=None, ge=0)
    english: bool = False
    # a team discipline's flat rows: the 0-based index of each team's first
    # row, above which the roster draws a rule between teams
    team_starts: list[Annotated[int, Field(ge=0)]] = Field(default_factory=list, max_length=1000)

    @model_validator(mode="after")
    def _names_one_table(self) -> ExportRosterIn:
        if (self.discipline is None) == (self.category is None):
            raise ValueError("roster_one_table")
        return self


class ExportPrintTableIn(BaseModel):
    """One table of the PDF of every table, its rows as `ExportRosterIn`'s."""

    kind: Literal["fencers", "discipline", "category"]
    key: str = ""
    item: int | None = None
    rows: list[RosterRowIn] = Field(max_length=1000)
    line_after: int | None = Field(default=None, ge=0)
    team_starts: list[Annotated[int, Field(ge=0)]] = Field(default_factory=list, max_length=1000)


class ExportPrintIn(BaseModel):
    """The tables to typeset as one PDF. The summary and the revenue carry no
    state of the reader's, so the server composes them and the body only asks
    for them (design print-item-lists D4)."""

    tables: list[ExportPrintTableIn] = Field(min_length=1, max_length=100)
    summary: bool = False
    finances: bool = False
    english: bool = False


class ExportSheetConfigOut(BaseModel):
    """Everything the Export rail needs before a first export can be run:
    whether the server holds Google credentials at all, the address those
    credentials act as — which the organizer must share their spreadsheet with
    for writing — and the destination the tournament currently names.

    `service_account` is None exactly when `configured` is False. The
    destination travels here rather than being read from the tournament detail
    because the rail is mounted inside the export band, which carries no
    tournament detail of its own; one read answers the whole card."""

    configured: bool
    service_account: str | None
    output_sheet_url: str | None


class ConsoleTeamOut(BaseModel):
    """One team as the organizer's teams view presents it (spec: "Organizer's
    teams view"). The roster may be edited from here and every edit is logged,
    and one team may be cancelled; admission is not offered — that is the Queue
    phase's, which a waitlisted team's row says."""

    id: int
    name: str
    entering_fencer: str
    # where mail about the entering registration goes (`emails.recipient`), so
    # the organizer writes to the address Squire writes to; None for a row
    # imported without one
    entering_email: str | None = None
    # whether cancelling the team writes to its entrant — not on a manual
    # tournament, not on a seat entered by hand, not without an address — so the
    # confirmation states a letter exactly where one goes (design
    # add-hand-entered-teams D6)
    entrant_written_to: bool
    # the extra items the entering registration bought, each as "name (option)
    # xN": items belong to the registration, not to one of its teams
    items: list[str] = []
    # the other teams the same registration entered, which share those items:
    # until an item can be bought for one team, a registration holding two
    # cannot say whose the items are (owner decision 2026-11-11)
    items_shared_with: list[str] = []
    # the payment standing of the registration this team was entered on: a team
    # is paid for once, on that registration, and carries no money of its own
    paid: bool
    waitlisted: bool
    # position in the team waitlist, in entry order; None for a placed team
    waitlist_position: int | None = None
    members: list[RosterMemberOut] = []
    # off the roster and counted in nothing, retained so that a member removed
    # by mistake at the venue can be put back rather than re-typed
    removed_members: list[RemovedRosterMemberOut] = []
    # the roster's whole story — the entering fencer's edits and the
    # organizer's alike — most recent first
    log: list[RosterChangeOut] = []
    # distinguishes a team whose roster is short after the deadline has
    # passed (deadline set, in the past, and members below team_min);
    # unrelated to waitlisted, and never true with no deadline configured
    below_minimum: bool


class LapsedTeamOut(BaseModel):
    """A team whose entering registration expired or was cancelled, as the
    Teams and Queue phases list it below their live teams: read-only, holding
    no place, stating why it is gone, when, and what money the registration
    still holds (spec team-disciplines, Organizer's teams view)."""

    id: int
    name: str
    entering_fencer: str
    entering_email: str | None = None
    members: list[RosterMemberOut] = []
    reason: Literal["expired", "cancelled"]
    lapsed_at: UtcInstant | None
    # money credited to the registration and not returned by Squire: the
    # local lane first, the EUR one where only it was paid into
    held_amount: str | None = None
    held_currency: Currency | None = None


class ConsoleTeamDisciplineOut(BaseModel):
    slug: str
    name: str
    team_min: int
    team_max: int
    teams: list[ConsoleTeamOut] = []
    # below the live teams, beneath a line of their own; counted in nothing
    lapsed: list[LapsedTeamOut] = []


class QueueDisciplineOut(BaseModel):
    """One individual discipline's places: what the Queue phase's rail states
    beside the roster, and what its promote arrow is offered by. The rows
    themselves are the discipline's export table, so the two views cannot draw
    the line in different places (design queue-rosters D1)."""

    slug: str
    name: str = ""
    capacity: int
    taken: int
    free: int
    # how many wait below the line: substitutes, or waitlisted teams
    queued: int = 0


class QueueTeamOut(BaseModel):
    """One team as the Queue phase's team roster lists it: who entered it, how
    many it holds against the bounds, where it stands, and the money of the
    entering fencer's registration in the shape a fencer row states it, so the
    two rosters state money alike (design team-queue D1)."""

    team_id: int
    registration_id: int
    name: str
    entering_fencer: str
    members: int
    team_min: int
    team_max: int
    waitlisted: bool
    waitlist_position: int | None = None
    # the moment its waitlist place counts from, and whether it is the moment
    # of a demotion for non-payment rather than the team's entry
    waitlisted_since: UtcInstant
    demoted: bool = False
    paid: bool
    settled_by_hand: bool
    outstanding_amount: str
    outstanding_currency: Currency
    expires_at: UtcInstant | None


class QueueOut(BaseModel):
    """The seating picture for the whole tournament: whether the line has been
    drawn yet, what drawing it now would move, and each discipline's places."""

    # the resolved deadline, falling back to registration close and then the
    # tournament date (setup.seating_deadline_for) — never the raw column
    seating_deadline: datetime.date
    seating_settled_at: UtcInstant | None
    # how many registrations settling now would move below the line, and how
    # many of their teams would be waitlisted with them; what the console
    # states before asking to confirm an irreversible settlement
    pending_demotions: int
    pending_team_waitlistings: int
    disciplines: list[QueueDisciplineOut] = []
    # each team discipline's slots, counted in teams
    team_disciplines: list[QueueDisciplineOut] = []


class SettleSeatingOut(BaseModel):
    demoted: int
    seating_settled_at: UtcInstant


class EntrantRowOut(BaseModel):
    """One fencer on a public roster: only what the roster states (spec
    public-entrants, A roster carries only what it states). No address, no
    VS, no amount, and no registration or row id."""

    model_config = ConfigDict(from_attributes=True)

    # the row's place among the seated, or its position in the queue
    number: int
    name: str
    nationality: str | None
    # the nationality read as an ISO 3166 alpha-2 code, drawn as a flag; null
    # where no country can be read and the nationality stands as text
    country: str | None
    club: str | None
    hr_id: int | None
    # "yes"/"no" where Squire collects the money; "yes" or nothing where it
    # does not; nothing on a queued row, whose placement is not priced
    paid: Literal["yes", "no"] | None
    faded: bool
    # entered only together with the registration's other conditional
    # disciplines — the reason it can wait while places are free
    conditional: bool


class EntrantTeamMemberOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    name: str
    nationality: str | None
    country: str | None
    club: str | None


class EntrantTeamOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    number: int
    name: str
    paid: Literal["yes", "no"] | None
    faded: bool
    members: list[EntrantTeamMemberOut]


class RosterOut(BaseModel):
    """One public roster: a discipline's, or a side event's. A team discipline
    holds teams, the other two hold fencers."""

    model_config = ConfigDict(from_attributes=True)

    # a discipline's slug, or a side event's item id
    slug: str
    name: str
    kind: Literal["individual", "team", "event"]
    # whether a capacity line is drawn; `queued` is empty wherever it is not
    line: bool
    seated: list[EntrantRowOut] | list[EntrantTeamOut]
    queued: list[EntrantRowOut] | list[EntrantTeamOut]
    # a side event's capacity, stated on its line; null wherever no side
    # event's line is drawn (spec public-entrants)
    capacity: int | None = None


class EntrantsOut(BaseModel):
    """Every discipline's roster, with what the list can say about its
    currency.

    `as_of` is the moment the roster last reached Squire, where Squire does
    not maintain it. A fact about when, never a judgement about currency: the
    system cannot say whether a list is up to date, and saying so would be
    wrong the moment the organizer imports again (spec external-registration).
    """

    as_of: UtcInstant | None
    rosters: list[RosterOut]


class RankedFencerOut(BaseModel):
    """One fencer on the roster, as ranked against a payment's own text. The
    dialog lists all of them ordered — ranking the whole roster costs nothing
    once the scores exist and never ranks worse than alphabetical — with the
    strongest marked where there is one (design Decision 6)."""

    fencer_id: int
    name: str
    registration_id: int
    vs: int | None
    outstanding_amount: decimal.Decimal
    score: float
    # whether this one is strong enough and far enough ahead to have been
    # proposed on its own; at most one in a list is
    proposed: bool
    # the organizer has already refused this fencer for this payment
    rejected: bool
    # what the dialog's lookup also reaches: on a team tournament the money
    # comes from a club or under a team's name, not from the holder (spec
    # name-assisted-matching, The link dialog offers the ranked roster)
    club: str | None = None
    team_names: list[str] = []


class OrderLineOut(BaseModel):
    """One line of what a registration is made of, in the tournament's local
    currency (spec payments-console, Every order unfolds into its priced
    lines). `queued` marks a placement waiting in a queue, counted in nothing."""

    kind: str
    label: str | None
    discipline_slug: str | None
    qty: int
    unit_price: int
    amount: int
    queued: bool


class OrderLinesOut(BaseModel):
    registration_id: int
    currency: Currency
    lines: list[OrderLineOut]


class TransactionRosterOut(BaseModel):
    """The ranked roster for one payment, and the query it was ranked against —
    stated so an organizer reading a surprising order can see what was asked."""

    transaction_id: int
    query: str
    fencers: list[RankedFencerOut]


class GuestIdentityIn(BaseModel):
    """Who a guest is: the account form's fields without a password (spec
    guest-registration). A confirmed HEMA Ratings profile supplies the name, as
    it does at signup."""

    email: EmailStr
    display_name: DisplayNameStr | None = None
    hr_id: RowId | None = None
    # as on SignupIn: set is the guest's word, absent lets a confirmed profile's stand
    nationality: NationalityCode | None = None
    club: ClubStr | None = None
    language: str = "en"

    @field_validator("language")
    @classmethod
    def _known_language(cls, value: str) -> str:
        if value not in catalog.available():
            raise ValueError("unsupported_language")
        return value


class GuestRegisterIn(RegisterIn):
    guest: GuestIdentityIn


class GuestRegistrationOut(BaseModel):
    registration: RegistrationOut
    # the key the browser is taken to at once, so the guest holds the link even
    # where the address they gave was mistyped
    manage_key: str


# what is known of a message: accepted by the mail server is as far as it goes
MailState = Literal["waiting", "sent", "failed"]


class MailTeamOut(BaseModel):
    name: str
    discipline: str


class MailRowOut(BaseModel):
    """One registration in the Mail phase's list, or a row of a manual
    tournament's (spec mail-console)."""

    id: str
    registration_id: int | None
    name: str | None
    # false where the holder entered teams alone, whose name then leads
    fights: bool
    teams: list[MailTeamOut]
    disciplines: list[str]
    email: str | None
    live: bool


class MailMessageOut(BaseModel):
    id: int
    # null once an import clear has removed the registration
    registration_id: int | None
    recipient: str
    subject: str
    created_at: UtcInstant
    sent_at: UtcInstant | None
    failed_at: UtcInstant | None
    state: MailState
    last_error: str | None


class MailMessageTextOut(MailMessageOut):
    text: str
    attachments: list[str]


class MailOut(BaseModel):
    rows: list[MailRowOut]
    # newest first, without their texts
    messages: list[MailMessageOut]

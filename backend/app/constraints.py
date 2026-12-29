"""Single authoritative source for every editable field's declared bounds.

Every `Field(...)` bound in `app/schemas.py` is read from a constant defined
here, so a bound exists in exactly one place on the backend.
`frontend/src/constraints.ts` is a hand-maintained, flat, literal-only mirror
of the same figures; `backend/tests/test_constraints_mirror.py` builds the
app's OpenAPI schema and checks the mirror against what the backend actually
publishes, so drift between the two fails the suite rather than reaching a
user.

Bounds here are *transcribed*, not invented, wherever one already existed
before this module — see design `add-field-validation` D1 and D4.
"""

# ---- string length tiers (design D4) ----
SHORT = 200
TEXT_MIN = 300
TEXT_MAX = 500
MARKDOWN = 5000

# ---- money (design D4): a non-negative whole unit, ceiling per currency ----
MONEY_MAX = {
    "CZK": 10_000,
    "EUR": 1_000,
}
PERCENT_MAX = 100

# ---- patterns ----
TOURNAMENT_SLUG_PATTERN = r"^[a-z0-9][a-z0-9-]{1,98}$"
# design D6: the alphabet a normalized discipline slug can ever contain: a
# kind-prefixed slug reaches 18 characters at "Team-Plastic-LSW-2", so 30 (the
# column width) rather than a shorter figure. Applied only after normalization
# runs (app/fieldtypes.py) — see 8a.1.
DISCIPLINE_SLUG_PATTERN = r"^[A-Za-z0-9-]{1,30}$"
DISCIPLINE_SLUG_MAX_LENGTH = 30
# a loose shape only: an IBAN, or the Czech domestic form
# [prefix-]number/bankcode — checksum validation (accounts.parse) is what
# actually decides validity (design accept-czech-account-format D5). Both
# alternatives tolerate a single space around the separators people type them
# with, since accounts.parse strips every space before checksum validation:
# an IBAN is conventionally displayed grouped in 4s ("CZ65 0800 0000 1920
# 0014 5399") and a domestic account is written around its slash and dash
# ("2403029704 / 2010", "19 - 2000145399/0800"). SingleLineStr has already
# collapsed runs of whitespace to one space by the time this pattern runs,
# but does not remove it.
BANK_ACCOUNT_PATTERN = (
    r"^([A-Z]{2}[0-9]{2}(?: ?[A-Za-z0-9]){10,30}|[0-9]{1,6}(?: ?- ?)?[0-9]{2,10} ?/ ?[0-9]{4})$"
)

# ---- SignupIn / AccountUpdate ----
PASSWORD_MIN_LENGTH = 8
DISPLAY_NAME_MIN_LENGTH = 1
DISPLAY_NAME_MAX_LENGTH = SHORT
CLUB_MAX_LENGTH = SHORT
NATIONALITY_MAX_LENGTH = 100

# ---- ApiTokenIn ----
API_TOKEN_NAME_MIN_LENGTH = 1
API_TOKEN_NAME_MAX_LENGTH = 100
# the validities a token is made with, in days; above a year is refused
# outright (spec api-tokens)
API_TOKEN_VALIDITY_DAYS = (30, 90, 365)

# ---- PleaIn ----
PLEA_MESSAGE_MAX_LENGTH = 1000

# ---- DisciplineIn (weapon/slug lengths transcribed from
# discipline-identity-modal; the slug pattern is this change's own D6) ----
DISCIPLINE_WEAPON_MIN_LENGTH = 1
DISCIPLINE_WEAPON_MAX_LENGTH = 30
DISCIPLINE_NAME_MAX_LENGTH = 100  # matches the String(100) column
DISCIPLINE_SCHEDULE_WHEN_MAX_LENGTH = SHORT
DISCIPLINE_SCHEDULE_WHERE_MAX_LENGTH = 300
# one inline-markdown field holding the ruleset's name and, when the organizer
# writes them, links to its text in one or more languages — hence the room a
# bare name would not need
DISCIPLINE_RULESET_MAX_LENGTH = 500
TEAM_BOUND_MIN = 1

# ---- CriterionIn (design add-qualification-criteria D3) ----
# A HEMA Ratings threshold is a whole number within what the site publishes:
# weighted ratings run to the low two thousands, ranks to the tens of
# thousands. The ceilings leave room above both rather than tracking them.
QUALIFICATION_RATING_MAX = 5000
QUALIFICATION_RANK_MAX = 100_000
QUALIFICATION_THRESHOLD_MIN = 1
# a condition Squire cannot measure, in the organizer's words — one clause of
# a sentence, not a paragraph; matches the String(200) column
QUALIFICATION_TEXT_MIN_LENGTH = 1
QUALIFICATION_TEXT_MAX_LENGTH = SHORT
# conditions per discipline: a sentence a fencer can still read
QUALIFICATION_MAX_CONDITIONS = 8
# capacity's ceiling depends on kind (an owner decision, not a tier): a team
# discipline's capacity counts teams, an individual's counts fencers, so the
# two have no reason to share one figure. Enforced by a model_validator
# (schemas.py), not a static Field bound, since it depends on another field.
DISCIPLINE_CAPACITY_MAX = {
    "individual": 200,
    "team": 64,
}

# ---- ExtraItemIn ----
EXTRA_ITEM_NAME_MIN_LENGTH = 1
EXTRA_ITEM_NAME_MAX_LENGTH = SHORT
EXTRA_ITEM_MAX_QTY_MIN = 1
EXTRA_ITEM_CAPACITY_MIN = 1
EXTRA_ITEM_CAPACITY_MAX = 10_000
EXTRA_ITEM_SCHEDULE_WHEN_MAX_LENGTH = SHORT
EXTRA_ITEM_SCHEDULE_WHERE_MAX_LENGTH = 300
EXTRA_ITEM_REMARK_MAX_LENGTH = 500
EXTRA_ITEM_OPTION_LABEL_MAX_LENGTH = 50
# max_qty's ceiling depends on category (an owner decision): a rental is
# physical and scarce, merch and other items are not. Action categories
# (seminar/afterparty/other_action) are always forced to 1 by the router and
# carry no ceiling of their own. Enforced by a model_validator, not a static
# Field bound, since it depends on another field.
EXTRA_ITEM_MAX_QTY_CEILING = {
    "rental": 10,
    "merch": 100,
    "other_item": 100,
}
# an option answer is a size, a shirt cut, a meal choice — never prose
OPTION_VALUE_MAX_LENGTH = 100

# ---- DiscountCondition / DiscountEffect / DiscountIn ----
DISCOUNT_COUNT_MIN = 1
DISCOUNT_NAME_MIN_LENGTH = 1
DISCOUNT_NAME_MAX_LENGTH = SHORT

# ---- DiscountCodeIn ----
DISCOUNT_CODE_MIN_LENGTH = 2
DISCOUNT_CODE_MAX_LENGTH = 32
DISCOUNT_CODE_PATTERN = r"^[a-z0-9]+(-[a-z0-9]+)*$"
DISCOUNT_CODE_MAX_USES_MIN = 1
DISCOUNT_CODE_MAX_USES_MAX = 10_000
DISCOUNT_CODE_TYPED_MAX_LENGTH = 100
DISCOUNT_CODE_NAME_MIN_LENGTH = 1
DISCOUNT_CODE_NAME_MAX_LENGTH = SHORT

# ---- OrganizerIn ----
ORGANIZER_NAME_MIN_LENGTH = 1
ORGANIZER_NAME_MAX_LENGTH = SHORT
ORGANIZER_LINK_MAX_LENGTH = 500
# where a tournament's registration is held when Squire does not hold it. The
# same room a titular organizer's link gets: it is one address, and an address
# that does not fit in 500 characters is not one a fencer will be following
EXTERNAL_REGISTRATION_URL_MAX_LENGTH = 500

# ---- TournamentCreate / TournamentUpdate ----
TOURNAMENT_DISPLAY_NAME_MIN_LENGTH = 1
TOURNAMENT_DISPLAY_NAME_MAX_LENGTH = SHORT
TOURNAMENT_SUBTITLE_MAX_LENGTH = 400
# what a logo-less card's plate reads instead of the derived monogram (spec
# tournament-admin, Tournament short code)
TOURNAMENT_SHORT_CODE_MIN_LENGTH = 1
TOURNAMENT_SHORT_CODE_MAX_LENGTH = 3
TOURNAMENT_CITY_MAX_LENGTH = 120
TOURNAMENT_ADDRESS_MAX_LENGTH = 300
TOURNAMENT_DESCRIPTION_MAX_LENGTH = MARKDOWN
TOURNAMENT_QUALIFICATION_CRITERIA_MAX_LENGTH = MARKDOWN
TOURNAMENT_REGISTRATION_INSTRUCTIONS_MAX_LENGTH = MARKDOWN
TOURNAMENT_BANK_ACCOUNT_MAX_LENGTH = 50  # matches the String(50) column
# the EPC QR code's beneficiary-name limit; matches the String(70) column
TOURNAMENT_BANK_ACCOUNT_HOLDER_MAX_LENGTH = 70
# the tournament's own local zone, as an IANA identifier. The ceiling matches
# the String(64) column; validity is decided by the zone database, not by the
# length (setup.resolve_timezone). The default is the launch market's zone,
# given to every new tournament and backfilled onto every tournament created
# before the field existed (design add-registration-open-time D1)
TOURNAMENT_TIMEZONE_MAX_LENGTH = 64
DEFAULT_TIMEZONE = "Europe/Prague"
TOURNAMENT_FIO_TOKEN_MAX_LENGTH = SHORT
TOURNAMENT_OUTPUT_SHEET_URL_MAX_LENGTH = 500
HR_CATEGORY_MAP_KEY_MAX_LENGTH = SHORT
HR_CATEGORY_MAP_VALUE_MAX_LENGTH = SHORT
VS_SERIES_MIN = 1
VS_SERIES_MAX = 99
# the payment window: the interval between money being requested and money
# being due. Its floor is a bank transfer's settlement time, its ceiling is
# how long a tournament can afford to hold a seat on trust. Enforced on write
# only (design add-payment-modes Decision 9) — the shipped default was 10 and
# live tournaments carry it, so stored values are left alone and validated on
# the next edit rather than clamped to satisfy a UI range.
RESERVATION_VALIDITY_DAYS_MIN = 2
RESERVATION_VALIDITY_DAYS_MAX = 7

# ---- RuleIn ----
RULE_PHASE_MAX_LENGTH = 20
RULE_KIND_MAX_LENGTH = 30
RULE_TARGET_MAX_LENGTH = 50

# ---- TeamEntryIn / RosterMemberIn ----
TEAM_NAME_MIN_LENGTH = 1
TEAM_NAME_MAX_LENGTH = SHORT
ROSTER_MEMBER_NAME_MIN_LENGTH = 1
ROSTER_MEMBER_NAME_MAX_LENGTH = SHORT
ROSTER_MEMBER_CLUB_MAX_LENGTH = SHORT
ROSTER_MEMBER_NATIONALITY_MAX_LENGTH = 100

# ---- ManualEntryIn ----
# a hand-entered fencer states the same things about themselves an imported
# row does, so the bounds are the columns' own (models.ManualRow)
MANUAL_ENTRY_NAME_MIN_LENGTH = 1
MANUAL_ENTRY_NAME_MAX_LENGTH = SHORT
MANUAL_ENTRY_CLUB_MAX_LENGTH = SHORT
MANUAL_ENTRY_NATIONALITY_MAX_LENGTH = 100
MANUAL_ENTRY_NOTES_MAX_LENGTH = 2000

# ---- ExtraSelectionIn ----
EXTRA_SELECTION_QTY_MIN = 1

# ---- LinkIn ----
LINK_VS_MIN_ITEMS = 1

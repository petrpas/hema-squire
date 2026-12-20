"""The closed sets v1 reads and writes, each value with its meaning.

Declared here rather than imported from `app.models`, for the reason v1's
models are (design add-public-api-v1 D3): a console enum gaining or renaming a
value must not change the contract without anyone deciding it. Where the
console's word is a screen's or a column's, v1 uses the reader's (`Mode`).
"""

from app.api_v1.described import DescribedEnum


class Mode(DescribedEnum):
    """Who keeps the tournament's list of entrants: the tournament's mode."""

    AUTOMATIC = (
        "automatic",
        "Fencers register in Squire, which runs the registration window, the queue, "
        "the payment clocks and the mail.",
    )
    MANUAL = (
        "manual",
        "The organizer keeps the list elsewhere and brings it in by import; Squire "
        "cleans, matches, prices and exports it and runs nothing against it.",
    )


class PaymentMode(DescribedEnum):
    """How a registration holds its seat until the seating deadline."""

    IMMEDIATE = (
        "immediate",
        "The full amount is owed at registration; an unpaid reservation expires when "
        "its payment window closes.",
    )
    DEPOSIT = (
        "deposit",
        "A flat deposit holds the seat and the balance is owed by the seating deadline. "
        "Needs a bank feed that arrives by itself.",
    )
    RESERVATION = (
        "reservation",
        "Nothing is owed until the seating deadline, by which the full amount is due.",
    )


class Currency(DescribedEnum):
    """A currency Squire prices in."""

    CZK = "CZK", "Czech koruna."
    EUR = "EUR", "Euro."


class DisciplineKind(DescribedEnum):
    """Whether a discipline is entered by one fencer or by a team."""

    INDIVIDUAL = "individual", "Entered by one fencer; capacity counts fencers."
    TEAM = "team", "Entered by a team; capacity counts teams and the fee is per team."


class Gender(DescribedEnum):
    """Who a discipline is open to, as part of its classification."""

    OPEN = "", "Open to everyone."
    WOMEN = "W", "Women's discipline."
    MEN = "M", "Men's discipline."


class Material(DescribedEnum):
    """The simulator a discipline is fenced with, as part of its classification."""

    STEEL = "", "Steel or the weapon's usual simulator."
    PLASTIC = "Plastic", "Synthetic (plastic) simulators."


class CriterionKind(DescribedEnum):
    """What a discipline's qualification condition measures."""

    HR_RATING = (
        "hr_rating",
        "The fencer's HEMA Ratings weighted rating in the category the discipline maps to; "
        "higher is better.",
    )
    HR_RANK = (
        "hr_rank",
        "The fencer's HEMA Ratings rank in that category; lower is better.",
    )
    TEXT = "text", "A condition in words that Squire states and never checks."


class CriterionBound(DescribedEnum):
    """Which side of a threshold a HEMA Ratings condition admits. Half-open, so two
    tiers cut at one number leave nobody in both and nobody in neither."""

    REACHES = "reaches", "Rating at least the threshold, or rank at most the threshold."
    SHORT_OF = "short_of", "Rating below the threshold, or rank above it."


class ItemCategory(DescribedEnum):
    """What kind of thing an extra item is. Action categories happen at a time and
    place and are taken once; item categories are goods with a quantity limit."""

    SEMINAR = "seminar", "A seminar or workshop (action)."
    RENTAL = "rental", "Equipment lent for the tournament (item)."
    AFTERPARTY = "afterparty", "The afterparty (action)."
    MERCH = "merch", "Merchandise such as a shirt (item)."
    OTHER_ACTION = "other_action", "Any other programme point (action)."
    OTHER_ITEM = "other_item", "Any other goods (item)."


class ScopeCategory(DescribedEnum):
    """A part of a registration's price a discount can reach."""

    DISCIPLINE = "discipline", "The disciplines' entry fees."
    SEMINAR = "seminar", "Seminar items."
    RENTAL = "rental", "Rental items."
    AFTERPARTY = "afterparty", "The afterparty."
    MERCH = "merch", "Merchandise."
    OTHER_ACTION = "other_action", "Other programme points."
    OTHER_ITEM = "other_item", "Other goods."


class EffectKind(DescribedEnum):
    """How a discount takes money off."""

    FIXED = "fixed", "A fixed amount off the whole total, in the local currency."
    PERCENT = "percent", "A percentage off the parts of the price the scope names."


class ConditionKind(DescribedEnum):
    """When an automatic discount applies."""

    DISCIPLINE_COUNT = (
        "discipline_count",
        "When the registration enters at least `count` disciplines.",
    )
    EARLY = "early", "When the registration is made on or before `until`."


class MissingItem(DescribedEnum):
    """Something a tournament still lacks before it can be published."""

    CITY = "city", "The city it is held in."
    ORGANIZERS = "organizers", "At least one organizer to name."
    DISCIPLINE_PRICES = (
        "discipline_prices",
        "An entry fee on every discipline, in every currency shown.",
    )
    EXTRA_ITEM_PRICES = "extra_item_prices", "A EUR price on every extra item."
    DISCOUNT_PRICES = "discount_prices", "A EUR amount on every fixed discount and discount code."
    LEGACY_FIXED_FEES = (
        "legacy_fixed_fees_block_eur",
        "Old fixed rental or afterparty fees, which have no EUR price, while EUR is accepted.",
    )
    TEAM_BOUNDS = "team_bounds", "A valid smallest and largest team size on every team discipline."
    BANK_ACCOUNT = "bank_account", "The account fencers pay into."
    BANK_ACCOUNT_HOLDER = (
        "bank_account_holder",
        "The name of that account's holder, where EUR is accepted.",
    )
    EXTERNAL_REGISTRATION = (
        "external_registration_url",
        "In manual mode, the address where fencers register instead.",
    )
    PAYMENT_FEED = (
        "payment_feed",
        "In deposit mode, a bank feed that arrives by itself; it is set in the browser.",
    )
    DEPOSIT_AMOUNT = "deposit_amount", "In deposit mode, the deposit, in every currency shown."


class OperationKind(DescribedEnum):
    """A kind of background work run for a tournament."""

    PARSE = "parse", "Reading an uploaded table into rows with a language model."
    MATCH = "match", "Matching rows to HEMA Ratings profiles."
    DEDUP = "dedup", "Finding rows that are the same person."
    STATEMENT = "statement", "Reading a bank statement no exact reader recognises."


class OperationStatus(DescribedEnum):
    """Where a background operation stands."""

    RUNNING = "running", "Still working; `done` counts progress towards `total`."
    DONE = "done", "Finished; `outcome` says what it did."
    FAILED = "failed", "Stopped on an error; `outcome` carries it."
    INTERRUPTED = (
        "interrupted",
        "Stopped because the server restarted; starting it again finishes the work.",
    )


class RosterFormat(DescribedEnum):
    """A file format a roster is typeset to."""

    PDF = "pdf", "An A4 PDF document."
    PNG = "png", "A PNG image."


class CreditSource(DescribedEnum):
    """What carried money that was credited."""

    BANK_TRANSACTION = "bank_transaction", "A transaction from a bank statement or feed."
    MANUAL_PAYMENT = "manual_payment", "A payment an organizer recorded by hand."


class CreditOrigin(DescribedEnum):
    """Why money was credited to a registration."""

    AUTO_VS = "auto_vs", "The matcher read the registration's variable symbol."
    PAYMENT_LINK = "payment_link", "An organizer paired the payment with the registration."
    REINSTATE = "reinstate", "An organizer reinstated a flagged payment."
    REFUND_HOLD = (
        "refund_hold",
        "An organizer marked a refused payment for refund; it stays on the registration "
        "until returned.",
    )
    RECORDED = "recorded", "An organizer recorded the payment by hand."


class PaymentMethod(DescribedEnum):
    """How a recorded payment was made."""

    CASH = "cash", "In cash."
    TRANSFER = "transfer", "By bank transfer."
    CARD = "card", "By card."
    OTHER = "other", "Any other way."


class Disposition(DescribedEnum):
    """What is to be done with a payment that credited nobody."""

    PROPOSAL = "proposal", "Squire proposes a fencer by name; a person confirms or rejects."
    REFUSED = "refused", "Squire refused it, for example as more money for a settled registration."
    PAIRED_UNCREDITED = (
        "paired_uncredited",
        "An organizer paired it, but the registrations it names could take nothing.",
    )
    NONE = "none", "Nothing names a registration for it yet."

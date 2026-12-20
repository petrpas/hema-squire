"""v1's reads of a tournament's payments and discount code redemptions (design
add-public-api-v1 D3). Payments are fencer data; v1 reads them and writes
none of them."""

import datetime
import decimal

from pydantic import BaseModel, Field

from app.api_v1.enums import CreditOrigin, CreditSource, Currency, Disposition, PaymentMethod

TRANSACTION_STATUS = (
    "Where Squire's matching left it: `unmatched`, `matched`, `partial` (credited, short of "
    "the total), `likely` (a fencer proposed by name), `flagged` (refused, such as further "
    "money for a settled registration), `resolved` or `set_aside` (belongs to a sibling "
    "tournament on the same account)."
)


class Transaction(BaseModel):
    """A payment that arrived on the tournament's account, from a statement or feed."""

    id: int = Field(description="The transaction's identifier in Squire.")
    external_id: str = Field(description="The bank's identifier for it.")
    source: str = Field(description="Where it came from: the feed or a statement's format.")
    date: datetime.date = Field(description="The day the money arrived.")
    amount_cents: int = Field(description="The amount, in cents of `currency`.")
    currency: str = Field(description="Its currency code.")
    vs: int | None = Field(description="The variable symbol the payer quoted, or null.")
    message: str | None = Field(description="The payer's message, or null.")
    payer_name: str | None = Field(description="The payer's name, or null.")
    payer_account: str | None = Field(description="The payer's account, or null.")
    comment: str | None = Field(description="The bank's comment, or null.")
    status: str | None = Field(description=TRANSACTION_STATUS)
    status_reason: str | None = Field(description="Why it has its status, or null.")
    matched_registration_id: int | None = Field(description="The registration it matched.")
    named_person: str | None = Field(description="Who its own text named, or null.")
    proposed_fencer_id: int | None = Field(description="`likely`: the fencer proposed.")
    proposed_fencer_name: str | None = Field(description="`likely`: their name.")
    candidate_vs: list[int] = Field(
        description="`unmatched`: symbols found in its text that name a registration."
    )


class PairedRegistration(BaseModel):
    """A registration a pairing names."""

    registration_id: int = Field(description="The registration.")
    fencer_name: str = Field(description="Its fencer.")
    vs: int | None = Field(description="Its variable symbol, or null.")


class UncreditedPayment(Transaction):
    """A payment that arrived and is credited to nobody."""

    disposition: Disposition = Field(description="What is to be done with it.")
    proposed_outstanding: decimal.Decimal | None = Field(
        description="`proposal`: what the proposed fencer still owes."
    )
    paired_registrations: list[PairedRegistration] = Field(
        description="`paired_uncredited`: who the pairing names."
    )


class CreditShare(BaseModel):
    """What one payment credited to one registration."""

    registration_id: int = Field(description="The registration.")
    fencer_name: str = Field(description="Its fencer.")
    vs: int | None = Field(description="Its variable symbol, or null.")
    amount: decimal.Decimal = Field(description="The amount credited.")
    currency: Currency = Field(description="Its currency.")
    unsettles: bool = Field(description="Whether it would stop reading as paid without it.")


class CreditedPayment(BaseModel):
    """A payment holding a live credit: a bank transaction or one recorded by hand."""

    source_kind: CreditSource = Field(description="What carried the money.")
    source_id: int = Field(description="That transaction's or recorded payment's identifier.")
    value_date: datetime.date = Field(description="The day the money arrived.")
    amount: decimal.Decimal = Field(description="The payment's whole amount.")
    currency: Currency = Field(description="Its currency.")
    payer_name: str | None = Field(description="The bank's payer, or null.")
    recorded_by: str | None = Field(description="Who recorded it by hand, or null.")
    method: PaymentMethod | None = Field(description="How a recorded payment was made, or null.")
    note: str | None = Field(description="A recorded payment's note, or null.")
    message: str | None = Field(description="The payer's message, or null.")
    origin: CreditOrigin = Field(description="Why it was credited.")
    credits: list[CreditShare] = Field(description="Who it credited, and how much each.")


class OrderLine(BaseModel):
    """One priced line of a registration, in whole units of the local currency."""

    kind: str = Field(
        description="`discipline`, `team`, `item`, `discount` (automatic) or `code` (a "
        "discount code); a legacy flat fee is named by its own kind."
    )
    label: str | None = Field(description="The team's, item's or discount's name, or null.")
    discipline_slug: str | None = Field(description="A discipline or team line's discipline.")
    qty: int = Field(description="How many.")
    unit_price: int = Field(description="Price of one; negative on a discount.")
    amount: int = Field(description="The line's amount.")
    queued: bool = Field(description="A placement waiting in a queue, counted in nothing.")


class OrderLines(BaseModel):
    """What one registration is made of."""

    registration_id: int = Field(description="The registration.")
    currency: Currency = Field(description="The currency of its lines.")
    lines: list[OrderLine] = Field(description="Its lines.")


class CodeUses(BaseModel):
    """How far one discount code has been used."""

    id: int = Field(description="The code's identifier.")
    name: str = Field(description="Its name.")
    max_uses: int | None = Field(description="Its limit, or null for none.")
    uses: int = Field(description="Live registrations carrying it.")


class Redemption(BaseModel):
    """A registration carrying a discount code."""

    registration_id: int = Field(description="The registration.")
    fencer: str = Field(description="Its fencer's name.")
    name: str = Field(description="The code's name.")
    code: str = Field(description="The code's text.")
    deducted: int = Field(description="What it took off, in whole units of `currency`.")
    currency: Currency = Field(description="The currency.")
    paid: bool = Field(description="Whether the registration reads as paid.")


class Redemptions(BaseModel):
    """Every discount code's uses."""

    codes: list[CodeUses] = Field(description="Each code and its uses.")
    rows: list[Redemption] = Field(description="Each registration carrying one.")

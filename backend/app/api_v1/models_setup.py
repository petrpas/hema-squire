"""v1's models of tournament setup (design add-public-api-v1 D3).

Declared here rather than imported from `app.schemas`, so that a console rename
is never a silent v1 break. Every field carries its meaning; the description
check in `tests/api_v1` refuses one that does not.

Inputs carry the field types and static bounds the console declares, so the
contract states them, and no more: rules across fields (a team discipline's
bounds, an option list without its label, money ceilings by currency) stay
the console's, and their refusals reach a client wrapped (D4). Outputs are
read from the console's answer and carry no validation of their own.
"""

import datetime

from pydantic import BaseModel, ConfigDict, Field

from app import constraints
from app.api_v1.enums import (
    ConditionKind,
    CriterionBound,
    CriterionKind,
    DisciplineKind,
    EffectKind,
    Gender,
    ItemCategory,
    Material,
    Mode,
    ScopeCategory,
)
from app.fieldtypes import (
    DisciplineNameStr,
    DisciplineRulesetStr,
    DisciplineScheduleWhenStr,
    DisciplineScheduleWhereStr,
    DisciplineWeaponStr,
    DiscountCodeNameStr,
    DiscountCodeStr,
    DiscountNameStr,
    ExtraItemNameStr,
    ExtraItemOptionLabelStr,
    ExtraItemRemarkStr,
    ExtraItemScheduleWhenStr,
    ExtraItemScheduleWhereStr,
    OrganizerLinkStr,
    OrganizerNameStr,
    QualificationTextStr,
    TolerantInt,
    TournamentDisplayNameStr,
)

# a request body refuses a field it does not know, so a misspelt field is an
# error rather than a change silently not made
FORBID_UNKNOWN = ConfigDict(extra="forbid")

MONEY_NOTE = "Whole units of the tournament's local currency (`local_currency`)."
EUR_NOTE = "Whole euros; used only when the tournament accepts EUR beside a local currency."


class Organizer(BaseModel):
    """A club or person named as organizing the tournament."""

    name: OrganizerNameStr = Field(description="The organizer's name as fencers read it.")
    link: OrganizerLinkStr | None = Field(
        default=None, description="A web address for the organizer, or null."
    )


class Condition(BaseModel):
    """When an automatic discount applies."""

    kind: ConditionKind = Field(description="Which condition this is.")
    count: int | None = Field(
        default=None,
        ge=constraints.DISCOUNT_COUNT_MIN,
        description="For `discipline_count`: how many disciplines a registration enters at least.",
    )
    until: datetime.date | None = Field(
        default=None, description="For `early`: the last day, in the tournament's time zone."
    )


class Effect(BaseModel):
    """How much a discount or discount code takes off."""

    kind: EffectKind = Field(description="Fixed amount or percentage.")
    value: TolerantInt = Field(
        ge=0,
        description="For `fixed`, the amount in whole units of the local currency; for "
        "`percent`, the percentage, 0 to 100.",
    )
    value_eur: TolerantInt | None = Field(
        default=None,
        ge=0,
        le=constraints.MONEY_MAX["EUR"],
        description="For `fixed` only: the amount in whole euros, where EUR is accepted beside a "
        "local currency. Null for a percentage.",
    )


class Discount(BaseModel):
    """An automatic discount: applied by itself to every registration that meets its
    condition, without a code."""

    name: DiscountNameStr = Field(description="What fencers see the discount called.")
    condition: Condition = Field(description="When it applies.")
    effect: Effect = Field(description="How much it takes off.")
    scope: list[ScopeCategory] = Field(
        default_factory=lambda: [ScopeCategory.DISCIPLINE],
        description="The parts of the price a percentage reaches.",
    )


class Criterion(BaseModel):
    """One qualification condition of a discipline. A HEMA Ratings condition gives a
    bound and a whole-number threshold; a text condition gives its text."""

    kind: CriterionKind = Field(description="What the condition measures.")
    bound: CriterionBound | None = Field(
        default=None, description="For a HEMA Ratings condition: which side of the threshold."
    )
    threshold: TolerantInt | None = Field(
        default=None,
        ge=constraints.QUALIFICATION_THRESHOLD_MIN,
        le=constraints.QUALIFICATION_RANK_MAX,
        description="For a HEMA Ratings condition: the rating or rank it is measured against.",
    )
    text: QualificationTextStr | None = Field(
        default=None, description="For a text condition: the condition in words."
    )


class DisciplineFields(BaseModel):
    """What an organizer sets on a discipline. A discipline is classified by weapon,
    gender and material, which give it its default name and slug."""

    name: DisciplineNameStr | None = Field(
        default=None,
        description="Display name. Omitted on creation, it is derived from the classification; "
        "required for a weapon outside the taxonomy.",
    )
    weapon: DisciplineWeaponStr = Field(
        description="The weapon: a taxonomy weapon code such as `LS` (longsword) or `SA` "
        "(sabre), which gives the discipline its default name; any other weapon is accepted "
        "with a `name`."
    )
    gender: Gender = Field(default=Gender.OPEN, description="Who the discipline is open to.")
    material: Material = Field(default=Material.STEEL, description="The simulators fenced with.")
    kind: DisciplineKind = Field(
        default=DisciplineKind.INDIVIDUAL,
        description="Individual or team. Frozen once a registration references the discipline.",
    )
    team_min: int | None = Field(
        default=None,
        ge=constraints.TEAM_BOUND_MIN,
        description="Team discipline only: the smallest team, in fencers. Required for a team.",
    )
    team_max: int | None = Field(
        default=None,
        ge=constraints.TEAM_BOUND_MIN,
        description="Team discipline only: the largest team, in fencers. Required for a team.",
    )
    capacity: TolerantInt = Field(
        gt=0, description="Places: fencers for an individual discipline, teams for a team one."
    )
    fee: TolerantInt | None = Field(
        default=None, ge=0, description=f"Entry fee. {MONEY_NOTE} Per team for a team discipline."
    )
    fee_early: TolerantInt | None = Field(
        default=None,
        ge=0,
        description=f"Entry fee until `early_bird_until`. {MONEY_NOTE} Null for none.",
    )
    fee_eur: TolerantInt | None = Field(
        default=None, ge=0, le=constraints.MONEY_MAX["EUR"], description=f"Entry fee. {EUR_NOTE}"
    )
    fee_early_eur: TolerantInt | None = Field(
        default=None,
        ge=0,
        le=constraints.MONEY_MAX["EUR"],
        description=f"Early entry fee. {EUR_NOTE}",
    )
    schedule_when: DisciplineScheduleWhenStr | None = Field(
        default=None, description="When it is fenced, in words. Informational."
    )
    schedule_where: DisciplineScheduleWhereStr | None = Field(
        default=None, description="Where it is fenced, in words. Informational."
    )
    ruleset: DisciplineRulesetStr | None = Field(
        default=None, description="The rules it is fenced under, as inline Markdown."
    )


class DisciplineIn(DisciplineFields):
    """A discipline to add."""

    model_config = FORBID_UNKNOWN

    slug: str | None = Field(
        default=None,
        max_length=constraints.DISCIPLINE_SLUG_MAX_LENGTH,
        description="Short identifier, unique in the tournament. Omitted, it is generated from "
        "the classification. Frozen once a registration references the discipline.",
    )
    ordinal: int | None = Field(
        default=None, description="Position among the disciplines; omitted appends at the end."
    )
    qualification: list[Criterion] | None = Field(
        default=None,
        description="Qualification conditions, in order. Omitted or null keeps the stored ones; "
        "a list replaces them. In force only while the qualification feature is on.",
    )


class DisciplinePatch(BaseModel):
    """Changes to a discipline. Every field is optional; one omitted keeps its value."""

    model_config = FORBID_UNKNOWN

    slug: str | None = Field(
        default=None,
        max_length=constraints.DISCIPLINE_SLUG_MAX_LENGTH,
        description="A new slug. Frozen once a registration references the discipline.",
    )
    name: DisciplineNameStr | None = Field(default=None, description="Display name.")
    ordinal: int | None = Field(default=None, description="Position among the disciplines.")
    weapon: DisciplineWeaponStr | None = Field(
        default=None, description="The weapon code or name. Frozen once referenced."
    )
    gender: Gender | None = Field(
        default=None, description="Who it is open to. Frozen once referenced."
    )
    material: Material | None = Field(
        default=None, description="The simulators. Frozen once referenced."
    )
    kind: DisciplineKind | None = Field(
        default=None, description="Individual or team. Frozen once referenced."
    )
    team_min: int | None = Field(
        default=None, ge=constraints.TEAM_BOUND_MIN, description="Smallest team, in fencers."
    )
    team_max: int | None = Field(
        default=None, ge=constraints.TEAM_BOUND_MIN, description="Largest team, in fencers."
    )
    capacity: TolerantInt | None = Field(default=None, gt=0, description="Places.")
    fee: TolerantInt | None = Field(default=None, ge=0, description=f"Entry fee. {MONEY_NOTE}")
    fee_early: TolerantInt | None = Field(
        default=None, ge=0, description=f"Early entry fee. {MONEY_NOTE}"
    )
    fee_eur: TolerantInt | None = Field(
        default=None, ge=0, le=constraints.MONEY_MAX["EUR"], description=f"Entry fee. {EUR_NOTE}"
    )
    fee_early_eur: TolerantInt | None = Field(
        default=None,
        ge=0,
        le=constraints.MONEY_MAX["EUR"],
        description=f"Early entry fee. {EUR_NOTE}",
    )
    schedule_when: DisciplineScheduleWhenStr | None = Field(
        default=None, description="When it is fenced, in words."
    )
    schedule_where: DisciplineScheduleWhereStr | None = Field(
        default=None, description="Where it is fenced, in words."
    )
    ruleset: DisciplineRulesetStr | None = Field(
        default=None, description="The rules, as inline Markdown."
    )
    qualification: list[Criterion] | None = Field(
        default=None, description="Qualification conditions; a list replaces the stored ones."
    )


class CriterionOut(BaseModel):
    """A qualification condition in force."""

    kind: CriterionKind = Field(description="What the condition measures.")
    bound: CriterionBound | None = Field(description="Which side of the threshold, or null.")
    threshold: int | None = Field(description="The rating or rank measured against, or null.")
    text: str | None = Field(description="The condition in words, or null.")


class Discipline(BaseModel):
    """A discipline as it stands."""

    slug: str = Field(description="Short identifier, unique in the tournament.")
    name: str = Field(description="Display name.")
    ordinal: int = Field(description="Position among the disciplines.")
    weapon: str = Field(description="The weapon: a taxonomy weapon code, or a weapon's name.")
    gender: Gender = Field(description="Who it is open to.")
    material: Material = Field(description="The simulators.")
    kind: DisciplineKind = Field(description="Individual or team.")
    team_min: int | None = Field(description="Smallest team, in fencers; null for individual.")
    team_max: int | None = Field(description="Largest team, in fencers; null for individual.")
    capacity: int = Field(description="Places: fencers, or teams for a team discipline.")
    fee: int | None = Field(description=f"Entry fee. {MONEY_NOTE} Null while unpriced.")
    fee_early: int | None = Field(description=f"Early entry fee. {MONEY_NOTE} Null for none.")
    fee_eur: int | None = Field(description=f"Entry fee. {EUR_NOTE}")
    fee_early_eur: int | None = Field(description=f"Early entry fee. {EUR_NOTE}")
    schedule_when: str | None = Field(description="When it is fenced, in words.")
    schedule_where: str | None = Field(description="Where it is fenced, in words.")
    ruleset: str | None = Field(description="The rules, as inline Markdown.")
    identity_frozen: bool = Field(
        description="True once a registration references it: slug, classification and kind "
        "can no longer change."
    )
    qualification: list[CriterionOut] = Field(
        description="The qualification conditions in force; empty while the feature is off."
    )
    hr_category: str | None = Field(
        description="The HEMA Ratings category its classification maps to, or null."
    )


class ExtraItemIn(BaseModel):
    """Something besides a discipline a registration can take: a seminar, a rental,
    the afterparty, merchandise."""

    model_config = FORBID_UNKNOWN

    name: ExtraItemNameStr = Field(description="What fencers see the item called.")
    category: ItemCategory = Field(description="What kind of thing it is.")
    price: TolerantInt = Field(ge=0, description=f"Price of one. {MONEY_NOTE}")
    price_eur: TolerantInt | None = Field(
        default=None, ge=0, le=constraints.MONEY_MAX["EUR"], description=f"Price. {EUR_NOTE}"
    )
    max_qty: TolerantInt = Field(
        default=1,
        ge=constraints.EXTRA_ITEM_MAX_QTY_MIN,
        description="How many one registration may take. Always 1 for an action category.",
    )
    capacity: TolerantInt | None = Field(
        default=None,
        ge=constraints.EXTRA_ITEM_CAPACITY_MIN,
        le=constraints.EXTRA_ITEM_CAPACITY_MAX,
        description="Pieces across all registrations; null is unlimited.",
    )
    public_roster: bool = Field(
        default=True,
        description="Whether the public entrants name who takes it. Has an effect for `seminar` "
        "and `other_action` only: no other category is ever listed.",
    )
    schedule_when: ExtraItemScheduleWhenStr | None = Field(
        default=None, description="When it happens, in words; action categories only."
    )
    schedule_where: ExtraItemScheduleWhereStr | None = Field(
        default=None, description="Where it happens, in words; action categories only."
    )
    remark: ExtraItemRemarkStr | None = Field(default=None, description="A note for fencers.")
    option_label: ExtraItemOptionLabelStr | None = Field(
        default=None, description="A question the fencer answers on taking it, such as `Size`."
    )
    option_choices: list[str] = Field(
        default_factory=list,
        description="The answers offered to `option_label`; empty means free text.",
    )


class ExtraItemPatch(BaseModel):
    """Changes to an extra item. Every field is optional; one omitted keeps its value."""

    model_config = FORBID_UNKNOWN

    name: ExtraItemNameStr | None = Field(default=None, description="Name.")
    category: ItemCategory | None = Field(default=None, description="Kind of thing.")
    price: TolerantInt | None = Field(default=None, ge=0, description=f"Price. {MONEY_NOTE}")
    price_eur: TolerantInt | None = Field(
        default=None, ge=0, le=constraints.MONEY_MAX["EUR"], description=f"Price. {EUR_NOTE}"
    )
    max_qty: TolerantInt | None = Field(
        default=None, ge=constraints.EXTRA_ITEM_MAX_QTY_MIN, description="Most per registration."
    )
    capacity: TolerantInt | None = Field(
        default=None,
        ge=constraints.EXTRA_ITEM_CAPACITY_MIN,
        le=constraints.EXTRA_ITEM_CAPACITY_MAX,
        description="Pieces across all registrations.",
    )
    public_roster: bool | None = Field(
        default=None,
        description="Whether the public entrants name who takes it. Has an effect for `seminar` "
        "and `other_action` only: no other category is ever listed.",
    )
    schedule_when: ExtraItemScheduleWhenStr | None = Field(default=None, description="When.")
    schedule_where: ExtraItemScheduleWhereStr | None = Field(default=None, description="Where.")
    remark: ExtraItemRemarkStr | None = Field(default=None, description="A note for fencers.")
    option_label: ExtraItemOptionLabelStr | None = Field(default=None, description="Question.")
    option_choices: list[str] | None = Field(default=None, description="Offered answers.")


class ExtraItem(BaseModel):
    """An extra item as it stands."""

    id: int = Field(description="The item's identifier.")
    name: str = Field(description="Name.")
    category: ItemCategory = Field(description="Kind of thing.")
    price: int = Field(description=f"Price of one. {MONEY_NOTE}")
    price_eur: int | None = Field(description=f"Price. {EUR_NOTE}")
    max_qty: int = Field(description="How many one registration may take.")
    capacity: int | None = Field(description="Pieces across all registrations; null unlimited.")
    public_roster: bool = Field(
        description="Whether the public entrants name who takes it. Has an effect for `seminar` "
        "and `other_action` only: no other category is ever listed."
    )
    schedule_when: str | None = Field(description="When it happens, in words.")
    schedule_where: str | None = Field(description="Where it happens, in words.")
    remark: str | None = Field(description="A note for fencers.")
    option_label: str | None = Field(description="The question asked on taking it, or null.")
    option_choices: list[str] = Field(description="The answers offered; empty means free text.")


class DiscountCodeIn(BaseModel):
    """A discount code: taken off a registration whose fencer types it."""

    model_config = FORBID_UNKNOWN

    name: DiscountCodeNameStr = Field(description="The organizer's name for the code.")
    code: DiscountCodeStr = Field(
        description="What the fencer types: lowercase letters and digits, joined by hyphens."
    )
    max_uses: int | None = Field(
        default=None,
        ge=constraints.DISCOUNT_CODE_MAX_USES_MIN,
        le=constraints.DISCOUNT_CODE_MAX_USES_MAX,
        description="How many registrations may carry it; null is unlimited.",
    )
    effect: Effect = Field(description="How much it takes off.")
    scope: list[ScopeCategory] = Field(
        default_factory=list,
        description="The parts a percentage reaches; empty is the whole total. A fixed amount "
        "always reaches the whole total.",
    )


class DiscountCode(DiscountCodeIn):
    """A discount code as it stands."""

    model_config = ConfigDict(extra="ignore")

    id: int = Field(description="The code's identifier.")
    # as stored: a limit saved before the ceiling existed still reads back
    max_uses: int | None = Field(
        default=None, description="How many registrations may carry it; null is unlimited."
    )
    uses: int = Field(description="How many live registrations carry it.")
    locked: bool = Field(
        description="True once a registration carries it: its text and effect are then fixed."
    )


class Features(BaseModel):
    """The tournament's switches. Four decide what Setup offers; payments decides
    whether Squire asks for and collects money at all."""

    feature_schedule: bool = Field(description="Disciplines and items state a time and place.")
    feature_payments: bool = Field(
        description="Squire asks fencers for money and tracks payments. Off, nothing is owed."
    )
    feature_teams: bool = Field(description="Team disciplines are offered.")
    feature_extras: bool = Field(description="Extra items are offered.")
    feature_qualification: bool = Field(
        description="Disciplines' qualification conditions are in force and shown to fencers."
    )


class FeaturesPatch(BaseModel):
    """Switches to change; one omitted keeps its value."""

    model_config = FORBID_UNKNOWN

    feature_schedule: bool | None = Field(default=None, description="Times and places.")
    feature_payments: bool | None = Field(default=None, description="Squire collects money.")
    feature_teams: bool | None = Field(default=None, description="Team disciplines.")
    feature_extras: bool | None = Field(default=None, description="Extra items.")
    feature_qualification: bool | None = Field(
        default=None, description="Qualification conditions."
    )


class ModeIn(BaseModel):
    """The tournament's mode, set on its own."""

    model_config = FORBID_UNKNOWN

    mode: Mode = Field(description="Automatic or manual. Fixed once the tournament is published.")


class ExclusionsIn(BaseModel):
    """Every pair of individual disciplines a fencer may not enter together. Replaces
    the stored set."""

    model_config = FORBID_UNKNOWN

    pairs: list[tuple[str, str]] = Field(
        description="Pairs of individual discipline slugs. A pair repeated is one pair."
    )


class TournamentCreate(BaseModel):
    """A new draft tournament. Everything else is set afterwards."""

    model_config = FORBID_UNKNOWN

    slug: str = Field(
        pattern=constraints.TOURNAMENT_SLUG_PATTERN,
        description="Its address: lowercase letters, digits and hyphens. Unique; never changes.",
    )
    display_name: TournamentDisplayNameStr = Field(description="Its name as fencers read it.")
    date: datetime.date = Field(description="The (first) day it is held.")

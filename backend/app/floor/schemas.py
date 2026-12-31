"""Response models for the floor's endpoints, mirroring `app.floor.roster`."""

from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StringConstraints

from app.floor.engine.structure import MAX_ADVANCING


class FloorDisciplineOut(BaseModel):
    id: int
    slug: str
    name: str
    kind: Literal["individual", "team"]
    weapon: str = ""
    team_min: int | None = None
    team_max: int | None = None


class FloorPersonOut(BaseModel):
    key: str
    name: str
    club: str | None
    nationality: str | None
    hr_id: int | None


class FloorIndividualEntryOut(BaseModel):
    person: str
    discipline: str
    rating: float | None
    rank: int | None
    paid: bool


class FloorTeamEntryOut(BaseModel):
    key: str
    discipline: str
    name: str
    members: list[str]
    paid: bool
    # each member's (rating, rank), parallel to `members`
    ratings: list[tuple[float | None, int | None]] = []


class FloorRosterOut(BaseModel):
    date: date
    timezone: str
    disciplines: list[FloorDisciplineOut]
    persons: list[FloorPersonOut]
    individuals: list[FloorIndividualEntryOut]
    teams: list[FloorTeamEntryOut]


# A stored row's id in a path: bounded, so an out-of-range number answers 422
# rather than overflowing SQLite's integer (as `app.fieldtypes.RowId`, which the
# floor boundary keeps out of reach).
RowId = Annotated[int, Field(ge=1, le=2**63 - 1)]


# ------------------------------------------------------------ floor Setup
# (spec floor-setup). Times are wall-clock "HH:MM" in the tournament's zone.


def _clock(value: str) -> str:
    hours, _, mins = value.partition(":")
    if not (hours.isdigit() and mins.isdigit() and int(hours) < 24 and int(mins) < 60):
        raise ValueError("invalid_time")
    return value


# "HH:MM", checked by the validator rather than a pattern: the contract
# fuzzer filters a pattern-bound field too often to fill a list of days
Clock = Annotated[str, StringConstraints(min_length=5, max_length=5), AfterValidator(_clock)]
Minutes = Annotated[int, Field(ge=1, le=600)]
Points = Annotated[int, Field(ge=1, le=99)]
Referees = Annotated[int, Field(ge=1, le=9)]


class ScopeIO(BaseModel):
    """What the floor plans (spec floor-setup, Scope decides what is planned)."""

    model_config = ConfigDict(extra="forbid")

    plan_schedule: bool = True
    multi_day: bool = False
    plan_officials: bool = False
    # some officials also fence: "Šermuje jako" is asked and read
    fencing_referees: bool = False


SkeletonItem = Literal["pools", "elim", "finals"]
# a segment's length in minutes: a day at most
SegmentMinutes = Annotated[int, Field(ge=1, le=1440)]
SegmentName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]


class LanePisteIO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    piste_id: int
    reserve: bool = False


class LaneItemIO(BaseModel):
    model_config = ConfigDict(extra="forbid")

    discipline_id: int
    item: SkeletonItem


class LaneIO(BaseModel):
    """A lane of a segment; an undivided segment has one, unnamed (spec
    floor-day-skeleton, A segment may split into parallel lanes)."""

    model_config = ConfigDict(extra="forbid")

    name: Annotated[str, StringConstraints(strip_whitespace=True, max_length=80)] | None = None
    pistes: list[LanePisteIO] = []
    items: list[LaneItemIO] = []


class SegmentIO(BaseModel):
    """One segment of a day's skeleton (spec floor-day-skeleton). A length is
    either fixed or a range; a window is both ends or neither."""

    model_config = ConfigDict(extra="forbid")

    # absent for a segment added in this save
    id: int | None = None
    name: SegmentName
    fixed: SegmentMinutes | None = None
    min: SegmentMinutes | None = None
    max: SegmentMinutes | None = None
    window_start: Clock | None = None
    window_end: Clock | None = None
    lanes: list[LaneIO] = []


class DayIO(BaseModel):
    """A day's frame, as floor Setup holds it (spec floor-setup, Days are the
    tournament's working windows). Its skeleton is the Plan tab's."""

    model_config = ConfigDict(extra="forbid")

    date: date
    start: Clock
    # the day's hard ceiling
    end: Clock


class DaysOut(BaseModel):
    # False where nothing is stored and `days` is the offered default
    stored: bool
    days: list[DayIO]


class SkeletonDayIO(BaseModel):
    """One day's skeleton as the Plan tab saves it (spec floor-plan, The
    skeleton is edited on the Plan tab)."""

    model_config = ConfigDict(extra="forbid")

    date: date
    segments: list[SegmentIO] = []


class SkeletonDayOut(BaseModel):
    date: date
    start: str
    end: str
    # False where the day has none stored and `segments` is the offered default
    stored: bool
    segments: list[SegmentIO]


class SkeletonOut(BaseModel):
    # False where no day has a stored segment
    stored: bool
    days: list[SkeletonDayOut]
    # the hand-set k pins, by discipline id: part of Kostra's draft (design
    # move-pins-to-skeleton D1)
    k: dict[int, int] = {}


class SkeletonIn(BaseModel):
    """Kostra's draft as it is saved: every day's skeleton and the hand-set
    k pins, stored together or not at all (design move-pins-to-skeleton D1).
    `k` lists every such pin; a discipline left out has none."""

    model_config = ConfigDict(extra="forbid")

    days: list[SkeletonDayIO]
    k: dict[int, int] = {}


class AskIn(BaseModel):
    """Asking for variants, optionally with the skeleton to save first
    (design add-plan-workbench D2)."""

    model_config = ConfigDict(extra="forbid")

    skeleton: SkeletonIn | None = None


class ServesIO(BaseModel):
    """A piste or an official serves a discipline, as regular or as reserve."""

    model_config = ConfigDict(extra="forbid")

    discipline_id: int
    reserve: bool = False
    # may hold the discipline's main place ("hlavní")
    main: bool = True
    # the discipline's finals referee: main, never with reserve
    finals: bool = False


class PisteIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # absent for a piste added in this save
    id: int | None = None
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
    # a finals piste, whatever the discipline
    finals: bool = False


class PisteOut(PisteIn):
    pass


class FormatIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    discipline_id: int
    pool_min: Annotated[int, Field(ge=3, le=10)]
    pool_max: Annotated[int, Field(ge=3, le=10)]
    # None is "all"
    advance: Annotated[int, Field(ge=2, le=MAX_ADVANCING)] | None
    third_place: bool = True
    referees_pool: Referees = 1
    referees_elim: Referees = 1
    slot_pool_bout: Minutes
    slot_elim_bout: Minutes
    pause_between_pools: Minutes = 10
    slot_team_match: Minutes | None = None
    points_pool: Points | None = None
    points_elim: Points | None = None
    points_final: Points | None = None
    points_team_bout: Points | None = None
    points_team_final: Points | None = None
    # the discipline whose pool results this one takes over
    takes_pools_from: int | None = None


class FormatOut(FormatIn):
    stored: bool
    # what Setup names missing for this discipline: "format", "take_over"
    missing: list[str]


class OfficialIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: int | None = None
    # with a person link the person's name is used, whatever is sent
    name: Annotated[str, StringConstraints(strip_whitespace=True, max_length=200)] = ""
    person_key: Annotated[str, StringConstraints(max_length=80)] | None = None
    serves: list[ServesIO] = []
    days: list[date] = []


class OfficialOut(OfficialIn):
    # the link names a person no longer on the floor roster
    link_lost: bool


class ParamsIO(BaseModel):
    """Setup's parameters (spec floor-setup, Parameters have a default and one
    editor). Unknown keys are refused; an absent key reads as its default."""

    model_config = ConfigDict(extra="forbid")

    # "Rezerva úseku": the slack planned into each segment with items, percent
    slack_percent: Annotated[int, Field(ge=0, le=100)] = 10
    min_rest_minutes: Annotated[int, Field(ge=0, le=240)] = 10
    # "Střídat rozhodčí ve skupinách": each pool staffed anew, the referee free
    # the longest first; read only with "Plánovat rozhodčí" on
    rotate_referees: bool = False


class PreferencesIO(BaseModel):
    """The plan's preferences, edited on the `plan` tab (spec floor-plan, The
    plan's preferences are edited on the Plan tab)."""

    model_config = ConfigDict(extra="forbid")

    pool_size: Literal["larger", "smaller"] = "larger"
    club_weight: Annotated[int, Field(ge=0, le=100)] = 10
    nationality_weight: Annotated[int, Field(ge=0, le=100)] = 3


class FloorSetupDisciplineOut(BaseModel):
    id: int
    slug: str
    name: str
    kind: Literal["individual", "team"]
    weapon: str = ""
    team_min: int | None = None


class FloorPersonRefOut(BaseModel):
    key: str
    name: str


class FloorSetupOut(BaseModel):
    disciplines: list[FloorSetupDisciplineOut]
    # who an official may be linked to
    persons: list[FloorPersonRefOut]
    scope: ScopeIO
    days: DaysOut
    pistes: list[PisteOut]
    formats: list[FormatOut]
    officials: list[OfficialOut]
    params: ParamsIO
    preferences: PreferencesIO


class FloorSummaryOut(BaseModel):
    """What the console's rail needs: which tabs wait, whether a plan is
    published, and whether a schedule is planned at all (design
    add-floor-console D6, rework-floor-setup D1)."""

    plan_published: bool
    badges: dict[str, bool]
    # every waiting condition, named: Setup's "days", "format:<discipline id>",
    # "take_over:<discipline id>", and the skeleton's (badging `plan`)
    # "item:<discipline id>:<item>", "order:<discipline id>:<item>",
    # "pistes:<segment id>"
    setup_missing: list[str]
    plan_schedule: bool = True


# ------------------------------------------------------------ the plan
# (spec floor-plan). Dates are "YYYY-MM-DD", times "HH:MM" in the tournament's zone.


class PlanChoiceOut(BaseModel):
    discipline_id: int
    # 0 for a discipline that takes over: it has no pools
    k: int
    sizes: list[int]


class PlanActivityOut(BaseModel):
    id: str
    discipline_id: int
    kind: Literal["pool", "bout"]
    ordinal: int
    round: int
    piste_id: int
    day: date
    start: str
    end: str
    final: bool
    size: int
    # the skeleton segment and lane index it is placed in (design
    # add-plan-workbench D7); None in versions stored before it
    segment_id: int | None = None
    lane: int | None = None


class SegmentPlanOut(BaseModel):
    """A segment as a variant plans it (spec floor-plan, The organizer chooses
    a variant on the Plan tab)."""

    segment_id: int | None
    name: str
    lanes: list[str]
    has_items: bool
    day: date
    start: str
    end: str
    content_end: str
    shortfall: int
    surplus: int
    idle_before: int
    # what bounds its end: fixed | max | window | day_end | min
    bound: str | None


class DayRefereesOut(BaseModel):
    day: date
    # regular and reserve referees of the day; the plan keeps within them
    available: int
    # main referees among them; no more pistes run than these
    main: int


class ReserveCallOut(BaseModel):
    official_id: int
    name: str
    discipline_id: int
    day: date
    start: str
    end: str


class SeatedOut(BaseModel):
    segment_id: int
    official_id: int
    name: str
    minutes: int
    reserve: bool = False


class FenceWaveOut(BaseModel):
    official_id: int
    name: str
    discipline_id: int
    wave: int


class FenceShortOut(BaseModel):
    official_id: int
    name: str
    discipline_id: int


class FinalsOffOut(BaseModel):
    discipline_id: int
    segment_id: int
    segment: str


class FinalsRestOut(BaseModel):
    official_id: int
    name: str
    discipline_id: int
    # minutes seated before the discipline's final, and the pause before it
    minutes: int
    pause: int | None


class HandoverOut(BaseModel):
    piste_id: int
    activity_id: str
    slot: int
    official_id: int
    relief_id: int


class ReserveUseOut(BaseModel):
    piste_id: int
    segment_id: int


class TogetherOut(BaseModel):
    """A team discipline whose teammates its pools cannot keep apart."""

    discipline_id: int
    pools: int
    # the members of the largest lineup, and the most of one team in a pool
    largest: int
    most: int


class PlanMetricsOut(BaseModel):
    last_end: dict[str, str]
    exclusion_load: int
    collisions: int
    shortage: int
    average_pool: float
    reserve_used: list[int] = []
    segments: list[SegmentPlanOut] = []
    # twice the shortfalls plus the surpluses, minutes
    deviation: int = 0
    reserve_segments: list[ReserveUseOut] = []
    # empty where officials are not planned
    referees: list[DayRefereesOut] = []
    # the seats by name (spec floor-planner, What the variant carries)
    reserve_places: int = 0
    reserve_calls: list[ReserveCallOut] = []
    seated: list[SeatedOut] = []
    max_load: int = 0
    fence_waves: list[FenceWaveOut] = []
    fence_shortage: list[FenceShortOut] = []
    handovers: list[HandoverOut] = []
    finals_off: list[FinalsOffOut] = []
    finals_rest: list[FinalsRestOut] = []
    spread: list[TogetherOut] = []


class ExclusionOut(BaseModel):
    a: int
    b: int
    parallel_waves: list[int]
    shared: int
    free_places: int


class CollisionOut(BaseModel):
    a: int
    round_a: int
    b: int
    round_b: int


class VariantOut(BaseModel):
    key: str
    choices: list[PlanChoiceOut]
    metrics: PlanMetricsOut
    exclusions: list[ExclusionOut]
    collisions: list[CollisionOut]
    activities: list[PlanActivityOut]


class InfeasibleOut(BaseModel):
    reason: Literal["structure", "pin", "rule", "overrun"]
    # a discipline id, a rule's name; a pin is stated by what it fixes, an
    # overrun by its segment ({"date", "segment"})
    subject: str | dict[str, object]
    minutes: int
    detail: str
    # the segment's fixed length in minutes, where that is what it overran
    fixed: int | None = None
    # the place no referee could fill, where a variant would exist with officials
    # not counted: {"discipline_id", "date", "at", "main"}
    short: dict[str, object] | None = None


class VariantsOut(BaseModel):
    variants: list[VariantOut]
    infeasible: InfeasibleOut | None
    # disciplines whose k the enumeration cap fixed
    capped: list[int]
    # disciplines left out because nobody is entered yet
    empty: list[int]


class ChooseIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    key: Annotated[str, StringConstraints(min_length=1, max_length=2000)]


class StoredPlanOut(BaseModel):
    version: int
    status: Literal["working", "published", "history"]
    created_at: datetime
    choices: list[PlanChoiceOut]
    metrics: PlanMetricsOut
    exclusions: list[ExclusionOut]
    collisions: list[CollisionOut]
    activities: list[PlanActivityOut]


class PinIn(BaseModel):
    """A decision to fix. `value` by kind: k {"k"}, place {"piste", "day",
    "start"}. The order of a day's work is the skeleton's, not a pin (spec
    floor-plan, Decisions are pinned and unpinned)."""

    model_config = ConfigDict(extra="forbid")

    kind: Literal["k", "place"]
    target: Annotated[str, StringConstraints(min_length=1, max_length=80)]
    value: dict[str, object]


class PinOut(BaseModel):
    id: int
    # "n" and "pools" are the gates' own: a closed discipline's N, and an
    # announced draw's pool count
    kind: Literal["day", "k", "place", "n", "pools"]
    target: str
    value: dict[str, object]
    # the gate that added it; removed only by reopening that gate
    gate: str | None


class ChangeOut(BaseModel):
    activity: str
    kind: Literal["moved", "added", "removed"]
    # (piste id, date, "HH:MM")
    before: tuple[int, str, str] | None
    after: tuple[int, str, str] | None


class ThresholdOut(BaseModel):
    discipline_id: int
    below: int | None
    above: int | None


class DayEffectOut(BaseModel):
    day: date
    one_fewer: int | None
    one_more: int | None
    two_more: int | None
    limit: Literal["pistes", "main", "officials", "none"]


class SensitivityOut(BaseModel):
    thresholds: list[ThresholdOut]
    days: list[DayEffectOut]
    # segments whose slack falls short of "Rezerva úseku"
    critical: list[SegmentPlanOut] = []


class FloorPlanStateOut(BaseModel):
    working: StoredPlanOut | None
    published: StoredPlanOut | None
    history: list[int]
    diff: list[ChangeOut]
    pins: list[PinOut]
    # what stands in the way of publishing the working version
    obstacles: list[str]
    sensitivity: SensitivityOut | None
    # Setup's waiting conditions where the planner cannot run yet
    setup_missing: list[str]
    # what the day skeleton leaves incomplete, named on the Plan tab (spec
    # floor-day-skeleton): "item:…", "order:…", "pistes:<segment id>"
    skeleton_missing: list[str] = []
    # discipline id → the pool counts "Počet skupin" offers; none for a
    # discipline nobody has entered or that fences no pools
    pool_counts: dict[int, list[int]] = {}


# ------------------------------------------------------------ check-in and today
# (specs floor-checkin, floor-today)


class DeskEntryOut(BaseModel):
    entry_key: str
    discipline_id: int
    # the team's name where this is a team's entry
    team: str | None
    paid: bool
    withdrawn: bool
    # false for a team's member outside its lineup for the day
    fielded: bool
    # who fences as things stand: arrived, fielded and not withdrawn while
    # check-in is open, in the snapshot once it is closed
    enters: bool


class DeskPersonOut(BaseModel):
    key: str
    name: str
    club: str | None
    nationality: str | None
    # a floor-only person, named on Data
    local: bool
    arrived: bool
    entries: list[DeskEntryOut]


class DeskDisciplineOut(BaseModel):
    id: int
    slug: str
    name: str
    kind: Literal["individual", "team"]
    team_min: int | None
    team_max: int | None
    closed: bool
    closed_at: datetime | None
    entered: int
    present: int
    # the same two in fencers: a team discipline's `entered` counts teams
    persons_entered: int
    persons_arrived: int
    n: int | None


class DeskTeamOut(BaseModel):
    key: str
    discipline_id: int
    name: str
    members: list[str]
    lineup: list[str]
    paid: bool
    present: bool
    short_by: int
    withdrawn: bool


class DeskOut(BaseModel):
    persons: list[DeskPersonOut]
    disciplines: list[DeskDisciplineOut]
    teams: list[DeskTeamOut]


class PersonKeyIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    person_key: Annotated[str, StringConstraints(min_length=1, max_length=80)]


class EntryKeyIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    entry_key: Annotated[str, StringConstraints(min_length=1, max_length=120)]


class CloseImpactOut(BaseModel):
    n: int
    n_pool: int
    feasible: bool
    k: int | None = None
    sizes: list[int] = []
    published_k: int | None = None
    # the format's range, where no k fits the new N
    range: list[int] | None = None
    day: str | None = None
    # minutes; negative is earlier; None without a published plan to compare
    end_change: int | None = None


class ReopenPreviewOut(BaseModel):
    invalidated: list[str]
    refusals: list[str]


class TodayRowOut(BaseModel):
    discipline_id: int
    slug: str
    name: str
    steps: dict[str, str]
    # the discipline whose pools this one takes over; its Skupiny cell names it
    takes_pools_from: int | None = None


class WaitingOut(BaseModel):
    tab: str
    discipline: str | None
    code: str
    # the pools it is about, by number, where it is about some of them
    pools: list[int] = []


class TodayOut(BaseModel):
    rows: list[TodayRowOut]
    waiting: list[WaitingOut]

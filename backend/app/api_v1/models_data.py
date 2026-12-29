"""v1's models of fencer data: the fencer list, the export tables, the import
pipeline and its operations, the edit rules (design add-public-api-v1 D3).

The fencer list's rows are the one open shape here. A row is the console's
replayed table row, whose columns follow the tournament's features, so it is
published as an object with its principal keys named rather than as a closed
model; a new column is an added output field, which the contract allows.
"""

from typing import Annotated, Any

from pydantic import BaseModel, Field

from app.api_v1.described import DescribedEnum
from app.api_v1.enums import ItemCategory, OperationKind, OperationStatus
from app.api_v1.instant import Instant
from app.api_v1.models_setup import FORBID_UNKNOWN, CriterionOut

ROW_DESCRIPTION = (
    "One fencer-list row as Squire's table holds it after every rule is replayed. "
    "Principal keys: `id` (the row's key, which rules target), `number` (its fixed fencer "
    "number), `name`, `club`, `nationality`, `email`, `hr_id` (bound HEMA Ratings ID) and "
    "`match_verdict`, `disciplines` (slugs entered), `teams`, `extras`, `ratings` and `ranks` "
    "(by discipline), `registration_id`, `vs`, `paid`, `state`. Keys starting with `_` are the "
    "row's standing in the table: `_deleted`, `_merged_into`, `_removed_in`. Further columns "
    "may appear as features add them."
)


class Edit(BaseModel):
    """One cell's difference from the source data, with every rule behind it."""

    phase: str = Field(description="The console phase the newest rule was made on.")
    target: str = Field(description="The row's key.")
    field: str = Field(description="The column changed.")
    before: Any = Field(description="The value the source data gives.")
    after: Any = Field(description="The value the rules give.")
    rule_ids: list[int] = Field(description="The rules behind the change, oldest first.")
    actor: str = Field(description="Who made the newest of them.")
    at: Instant = Field(description="When the newest of them was made.")


class Fencers(BaseModel):
    """The tournament's fencer list as it stands, and how it differs from its source.
    Rows deleted or merged are included, marked, so they can be restored."""

    rows: list[dict[str, Any]] = Field(description=ROW_DESCRIPTION)
    edits: list[Edit] = Field(description="Every cell that differs from the source data.")


class TabKind(DescribedEnum):
    """What an export table is of."""

    FENCERS = "fencers", "Every fencer of the tournament."
    DISCIPLINE = "discipline", "One discipline's entrants; `key` is its slug."
    CATEGORY = "category", "One extra-item category's takers; `key` is the category."
    SUMMARY = "summary", "How many of each discipline and item, paid and unpaid."
    REVENUE = "revenue", "What each discipline, item and discount brings in."


class LineKind(DescribedEnum):
    """What a discipline table's capacity line means."""

    QUEUE = "queue", "Above it are the seated, below it the queue."
    CAPACITY = "capacity", "A capacity mark only; a manual tournament queues nobody."


class SeminarList(BaseModel):
    """One seminar, which prints as a list of its own."""

    item_id: int = Field(description="The seminar's identifier, as a row's selection states it.")
    name: str = Field(description="Its name.")
    free: bool = Field(description="Whether it costs nothing.")


class ExportTab(BaseModel):
    """One table the tournament exports, with how many it lists."""

    kind: TabKind = Field(description="What the table is of.")
    key: str = Field(description="Which one: a discipline slug or a category; empty otherwise.")
    label: str = Field(description="The table's name as the console shows it.")
    capacity: int | None = Field(description="A discipline table's capacity, or null.")
    line: LineKind | None = Field(description="What its capacity line means, or null.")
    teams: bool = Field(description="True for a team discipline: rows are teams and fighters.")
    free: bool = Field(description="Whether nothing the table lists costs anything.")
    lists: list[SeminarList] = Field(description="The seminars table: its seminars, in order.")
    count: int | None = Field(description="How many it lists; null on the summary table.")
    queued: int = Field(description="A discipline's queued entries; 0 on every other table.")


class ExportTable(BaseModel):
    """One export table with its rows, in the table's order."""

    kind: TabKind = Field(description="What the table is of.")
    key: str = Field(description="A discipline slug or a category; empty otherwise.")
    label: str = Field(description="The table's name.")
    capacity: int | None = Field(description="A discipline's capacity, or null.")
    line: LineKind | None = Field(description="What its capacity line means, or null.")
    teams: bool = Field(description="True for a team discipline.")
    free: bool = Field(description="Whether nothing the table lists costs anything.")
    lists: list[SeminarList] = Field(description="The seminars table: its seminars, in order.")
    rows: list[dict[str, Any]] = Field(
        description="Its rows, as the fencer list's rows (see `list_fencers`). A team "
        "discipline's rows alternate a team (`_team`) and its fighters. A discipline row may "
        "carry `qualification`: `state` (`meets`, `fails`, `waiting`), `failed` (positions in "
        "`qualification` it fails) and `accepted`."
    )
    ratings_fetched_at: Instant | None = Field(
        description="Discipline tables: when ratings were last fetched, or null."
    )
    ratings_missing: int = Field(description="Discipline tables: bound fighters with no fetch.")
    qualification: list[CriterionOut] = Field(
        description="Discipline tables: the HEMA Ratings conditions in force, in order."
    )
    qualification_failing: int = Field(description="Rows failing them and not accepted.")
    qualification_accepted: int = Field(description="Rows failing them but accepted by hand.")


class SummaryLine(BaseModel):
    """One line of the export summary."""

    kind: str = Field(
        description="`discipline` (entries), `queue` (a discipline's queued entries) or `item`."
    )
    category: str = Field(description="An item's category; empty on a discipline's lines.")
    name: str = Field(description="The discipline's or item's name.")
    option: str | None = Field(description="The option answer this line counts, or null.")
    missing: bool = Field(description="True on the line counting takers who gave no answer.")
    item_id: int | None = Field(description="The item counted, or null for a discipline.")
    paid: int = Field(description="How many are paid for.")
    unpaid: int = Field(description="How many are not.")


class ExportSummary(BaseModel):
    """How many of each discipline and item the tournament has, paid and unpaid."""

    lines: list[SummaryLine] = Field(description="The lines, disciplines first.")


class RevenueLine(BaseModel):
    """One line of revenue, in whole units of the local currency."""

    kind: str = Field(
        description="`fee`, `item`, `discount`, `total` (a table's) or `grand_total`."
    )
    name: str = Field(description="The discipline's, item's or discount's name; empty on totals.")
    price: int | float | None = Field(
        description="Unit price; on a discount its effect, negative, a percentage where "
        "`percent`; null on a total."
    )
    percent: bool = Field(description="True where `price` is a percentage.")
    paid_count: int = Field(description="How many are paid for.")
    count: int = Field(description="How many there are.")
    paid: int = Field(description="Money in; negative on a discount.")
    to_pay: int = Field(description="Money still owed; negative on a discount.")


class RevenueBlock(BaseModel):
    """One revenue table: entry fees under the empty key, or one item category."""

    key: str = Field(description="Empty for entry fees, else the category.")
    lines: list[RevenueLine] = Field(description="Its lines; the last is its total.")


class ReconciliationLine(BaseModel):
    """One line reconciling the paid figure with the payment journal."""

    kind: str = Field(
        description="What it states: `paid_by_items`, `credited_settled`, `difference`, "
        "`waived`, `waived_credited`, `deposits`, `queue`, `cancelled`, `deleted`, "
        "`unissued` or `journal`."
    )
    lane: str | None = Field(
        description="`local` or `eur`: the currency its cents are in; null on a count alone."
    )
    amount_cents: int | None = Field(description="The amount in cents, or null.")
    count: int | None = Field(description="How many registrations or rows, or null.")


class ExportRevenue(BaseModel):
    """What the tournament brings in, priced over the fencer list, and reconciled."""

    local_currency: str = Field(description="The currency of every whole-unit figure.")
    blocks: list[RevenueBlock] = Field(description="Entry fees, then each category.")
    total: RevenueLine = Field(description="The grand total.")
    reconciliation: list[ReconciliationLine] = Field(description="The reconciliation lines.")


RosterCell = Annotated[str, Field(max_length=2000, description="One cell, as displayed.")]


class RosterIn(BaseModel):
    """A list to typeset: a discipline's, an item category's, or one seminar's. The
    rows are the ones the client displays, in its order; Squire neither reorders nor
    filters them. State either `discipline` or `category`."""

    model_config = FORBID_UNKNOWN

    discipline: str | None = Field(
        default=None, description="The discipline's slug, which names the title."
    )
    category: ItemCategory | None = Field(
        default=None, description="The item category, where the list is not a discipline's."
    )
    item: int | None = Field(
        default=None,
        description="With the seminar category only, and required there: which seminar, by "
        "`item_id` of the export table's `lists`.",
    )
    rows: list[Annotated[list[RosterCell], Field(min_length=6, max_length=8)]] = Field(
        max_length=1000,
        description="One list per row: No., Fencer, Nat., Club, HRID, Rank, Paid; a team "
        "discipline has Team after No. (8 cells). A category: No., Name, Nat., Club, Items, "
        "Paid; for a seminar, Items is the answer to its option and any quantity above one. "
        "Always send Paid: Squire leaves it out where the table is free. Read them from the "
        "export table.",
    )
    line_after: int | None = Field(
        default=None, ge=0, description="How many rows stand above the capacity line, or null."
    )
    english: bool = Field(
        default=False, description="Headers in English rather than the account's language."
    )
    team_starts: list[Annotated[int, Field(ge=0)]] = Field(
        default_factory=list,
        max_length=1000,
        description="Team discipline: the index of each team's first row.",
    )


class ImportProblem(BaseModel):
    """What reading one imported row ran into."""

    row: int | None = Field(description="The row's fixed fencer number.")
    problems: list[Any] = Field(description="What was found, as the parser stated it.")


class ImportAccepted(BaseModel):
    """An uploaded table, taken in. The rows land at once; reading them runs as an
    operation when there is anything to read."""

    operation_id: int | None = Field(
        description="The parse operation to poll, or null where nothing needed parsing."
    )
    batch_id: int = Field(description="The upload's identifier.")
    rows: int = Field(description="Rows this upload brought that the tournament lacked.")
    skipped: int = Field(description="Rows of the file the tournament already held.")
    parsed: int | None = Field(default=None, description="Without an operation: rows parsed.")
    reused: int | None = Field(default=None, description="Without an operation: rows reused.")
    unparsed: int | None = Field(
        default=None, description="Without an operation: rows still unread."
    )
    problems: list[ImportProblem] | None = Field(
        default=None, description="Without an operation: rows whose reading found problems."
    )
    detail: str | None = Field(
        default=None,
        description="`llm_not_configured` where rows remain unread because the server has no "
        "language model; otherwise null.",
    )


class ImportBatch(BaseModel):
    """The latest upload."""

    id: int = Field(description="The upload's identifier.")
    filename: str = Field(description="The file's name.")
    uploaded_at: Instant = Field(description="When it was uploaded.")
    rows: int = Field(description="Rows it brought.")


class ImportTotals(BaseModel):
    """Everything the tournament ever imported."""

    rows: int = Field(description="Imported rows.")
    files: int = Field(description="Uploaded files.")


class ImportStatus(BaseModel):
    """Where the tournament's import stands."""

    batch: ImportBatch | None = Field(description="The latest upload, or null for none.")
    total: ImportTotals = Field(description="Everything imported so far.")


class OperationStarted(BaseModel):
    """Work started in the background."""

    operation_id: int = Field(description="The operation to poll.")


class GroupKind(DescribedEnum):
    """Why rows were proposed as one person."""

    SAME_ID = "same_id", "They are bound to the same HEMA Ratings ID."
    SURELY = "surely", "The model is sure; merged by itself, and reversible."
    LIKELY = "likely", "The model thinks so; waits for the organizer's verdict."


class Verdict(DescribedEnum):
    """Where a deduplication group stands."""

    PENDING = "pending", "Awaiting a verdict."
    MERGED = "merged", "Merged into the first member."
    SEPARATE = "separate", "Kept as different people."


class Merge(BaseModel):
    """What a merge would make of the group, or made."""

    fields: dict[str, Any] = Field(description="The merged row's values, by column.")
    note: str = Field(description="Why, in words.")


class DedupGroup(BaseModel):
    """Rows that may be one person, with the verdict on them."""

    key: str = Field(description="The group's key, which a decision names.")
    kind: GroupKind = Field(description="Why they were proposed.")
    verdict: Verdict = Field(description="Where the group stands.")
    decided_by: str | None = Field(
        description="Who decided: `organizer`, or `llm` for the model; null while pending."
    )
    members: list[dict[str, Any]] = Field(
        description="The rows, oldest first: `id`, `number`, `name`, `club`, `nationality`, "
        "`email`, `hr_id`, `disciplines`, `registered_at` and the bound profile's `hr_name`, "
        "`hr_club`, `hr_nationality`."
    )
    recommendation: Merge = Field(description="What merging would make of them.")
    conclusion: Merge | None = Field(description="What the standing merge made; null unmerged.")


class DedupDecisionIn(BaseModel):
    """The organizer's verdict on one group. Any verdict may be given again."""

    model_config = FORBID_UNKNOWN

    key: str = Field(description="The group's key.")
    accept: bool = Field(description="True merges the group; false keeps its rows apart.")
    fields: dict[str, Any] | None = Field(
        default=None, description="Merging: the merged row's values; null takes the recommendation."
    )
    note: str | None = Field(
        default=None, description="Merging: why; null keeps the recommendation's."
    )


class DecisionStatus(DescribedEnum):
    """What a verdict did."""

    MERGED = "merged", "The group is merged."
    REJECTED = "rejected", "The group is kept apart."


class DedupDecision(BaseModel):
    """What a verdict did."""

    status: DecisionStatus = Field(description="Merged or kept apart.")


class SkipReason(DescribedEnum):
    """Why a row cannot be issued a registration."""

    NO_NAME = "no_name", "The row has no name."
    NO_DISCIPLINE = "no_discipline", "The row names no discipline."


class Skip(BaseModel):
    """A row issuing leaves out."""

    row_id: str = Field(description="The row's key.")
    name: str | None = Field(description="Its name, or null.")
    reason: SkipReason = Field(description="Why.")


class IssuePreview(BaseModel):
    """What issuing would do, and whether it may run."""

    pending_rows: int = Field(description="Rows that would be issued a registration.")
    pending_dedup: int = Field(description="Deduplication groups awaiting a verdict; must be 0.")
    skipped: list[Skip] = Field(description="Rows that would be left out.")


class IssueReport(BaseModel):
    """What issuing did."""

    issued: int = Field(description="Registrations issued.")
    already: int = Field(description="Rows that already held one.")
    skipped: list[Skip] = Field(description="Rows left out.")


class Operation(BaseModel):
    """Background work run for the tournament."""

    id: int = Field(description="The operation's identifier.")
    kind: OperationKind = Field(description="What it does.")
    status: OperationStatus = Field(description="Where it stands.")
    total: int = Field(description="Units of work it has.")
    done: int = Field(description="Units done.")
    started_at: Instant = Field(description="When it started.")
    finished_at: Instant | None = Field(description="When it ended, or null.")
    outcome: dict[str, Any] | None = Field(
        description="What it did once finished, as its kind reports it; null while running. "
        "A failed one carries its error."
    )


class Operations(BaseModel):
    """The running operation, and the latest finished one of each kind."""

    running: Operation | None = Field(description="The operation running, or null.")
    concluded: list[Operation] = Field(description="The latest finished one of each kind.")


class RuleKind(DescribedEnum):
    """What a rule does to the fencer list."""

    FIELD_EDIT = "field_edit", "Sets one cell: payload `field` and `value`."
    ROW_DELETE = "row_delete", "Takes a row out of the list; refused on a live registration."
    ROW_RESTORE = "row_restore", "Returns a deleted row."
    ROW_SUBSTITUTE = (
        "row_substitute",
        "Hands the row's seat to another person: payload `name`, `email`, `hr_id`. Both are "
        "mailed on an automatic tournament.",
    )
    MATCH_RESOLUTION = (
        "match_resolution",
        "Settles the row's HEMA Ratings match: payload `field` and `value`.",
    )
    REGISTRATION_AMENDMENT = (
        "registration_amendment",
        "Changes what the row's registration holds and bills (`disciplines`, "
        "`weapon_rentals`): payload `field` and `value`. The fencer may be mailed.",
    )
    RATING_OVERRIDE = (
        "rating_override",
        "Corrects the row's rating in a discipline: payload `discipline` and `rating`.",
    )
    QUALIFICATION_ACCEPT = (
        "qualification_accept",
        "Accepts the row in a discipline whose conditions it fails: payload `discipline`.",
    )
    DEDUP_DECISION = (
        "dedup_decision",
        "Merges rows into the target: payload `absorb`, `fields`, `note`. Usually made by "
        "deciding a deduplication group.",
    )


class RuleIn(BaseModel):
    """A rule to add. Paired payments are not rules v1 makes: payment writes stay in
    the browser."""

    model_config = FORBID_UNKNOWN

    phase: str = Field(
        max_length=32,
        description="The console phase the rule belongs to, such as `fencers` or `import`.",
    )
    kind: RuleKind = Field(description="What the rule does.")
    target: str = Field(max_length=200, description="The row's key (`id` in the fencer list).")
    payload: dict[str, Any] = Field(description="What it sets, as its kind names.")


class RulePatch(BaseModel):
    """A rule's new payload."""

    model_config = FORBID_UNKNOWN

    payload: dict[str, Any] = Field(description="What it sets, as its kind names.")


class Amendment(BaseModel):
    """What an amendment did beyond the cell."""

    previous_total: str | None = Field(description="The registration's total before, as decimal.")
    total: str | None = Field(description="Its total after, as decimal.")
    notified: bool = Field(description="Whether the fencer was mailed.")


class Rule(BaseModel):
    """A live rule."""

    id: int = Field(description="The rule's identifier.")
    phase: str = Field(description="The console phase it belongs to.")
    kind: str = Field(description="What it does; see `RuleKind`, plus `payment_link`.")
    target: str = Field(description="The row's key.")
    payload: dict[str, Any] = Field(description="What it sets.")
    created_by: int = Field(description="The account that made it.")
    created_at: Instant = Field(description="When.")
    amendment: Amendment | None = Field(
        default=None, description="For an amendment just made: what it did; otherwise null."
    )


class JournalEntry(BaseModel):
    """One event in a rule's life."""

    rule_id: int = Field(description="The rule.")
    action: str = Field(description="What happened: `created`, `updated` or `deleted`.")
    actor_id: int = Field(description="The account that did it.")
    content: dict[str, Any] = Field(description="The rule as it then stood.")
    at: Instant = Field(description="When.")

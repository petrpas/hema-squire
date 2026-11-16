import { type ReactNode, useCallback, useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useNavigate } from "react-router-dom";
import AccountMenu from "./AccountMenu";
import AmendmentNotice from "./AmendmentNotice";
import AwaitsPublication from "./AwaitsPublication";
import {
  type Account,
  type Amendment,
  ApiError,
  api,
  type DisciplineKind,
  type LatePayment,
  type NetChange,
  type Sheet,
  type SheetRow,
  type TournamentDetail,
  type TournamentFlags,
} from "./api";
import BalanceCell from "./BalanceCell";
import CancelRegistrationDialog from "./CancelRegistrationDialog";
import DedupPanel from "./dedup/DedupPanel";
import DedupView from "./dedup/DedupView";
import ExportTables from "./export/ExportTables";
import { fencerNumberText } from "./FencerNumber";
import ImportPanel from "./ImportPanel";
import EventWording, { wordingI18n } from "./i18n/EventWording";
import { IDENTITY_COLUMNS, identityValue, usesHRIdentity } from "./identity";
import LateStamp from "./LateStamp";
import ManualEditsRail from "./ManualEditsRail";
import MatchDialog from "./MatchDialog";
import MatchPanel from "./MatchPanel";
import Modal from "./Modal";
import MailPhase from "./mail/MailPhase";
import ManualEntryPanel from "./manual/ManualEntryPanel";
import { dayIn, registeredMoment } from "./momentText";
import { formatMoney, formatMoneyWithEur } from "./money";
import NoteMarker from "./NoteMarker";
import { parseInteger } from "./numeric";
import OperationsIndicator from "./OperationsIndicator";
import PaidStamp from "./PaidStamp";
import ProblemsCell from "./ProblemsCell";
import CreditedTable from "./payments/CreditedTable";
import DiscountCodesTable, { usesLine } from "./payments/DiscountCodesTable";
import IntakePanel from "./payments/IntakePanel";
import IssueOnArrival from "./payments/IssueOnArrival";
import PaymentTabs, { type PaymentTab, PaymentTabsProvider } from "./payments/PaymentTabs";
import RecordPaymentDialog from "./payments/RecordPaymentDialog";
import UncreditedTable from "./payments/UncreditedTable";
import { useDiscountRedemptions } from "./payments/useDiscountRedemptions";
import { useOrderLines } from "./payments/useOrderLines";
import { usePaymentTables } from "./payments/usePaymentTables";
import QueuePhase from "./queue/QueuePhase";
import RentalsCell from "./RentalsCell";
import { useAuth } from "./RequireAuth";
import ResendManageLinkDialog from "./ResendManageLinkDialog";
import * as routes from "./routes";
import SetupPanel from "./SetupPanel";
import SheetArea from "./SheetArea";
import SubstituteDialog from "./substitute/SubstituteDialog";
import TeamsPanel from "./TeamsPanel";
import TolerancePanel from "./TolerancePanel";
import useOperations from "./useOperations";
import { checkNumeric, checkString, type FieldError } from "./validation";
import WaivedBalance from "./WaivedBalance";

// Setup is step 0, ahead of the fencer-list phases (spec: etl-console).
// Teams stands immediately after Fencers because the two are read together:
// Fencers lists who will fight, Teams lists the entries those fighters fight
// under, and a reader moving between them is answering one question (spec
// etl-console, Phase-tabbed fencer table). Mail follows Payments, whose
// population it lists. Queue, the seating view, stands
// before Export: it changes who holds a seat, and Export is what leaves the
// tournament once nothing further changes it (design queue-rosters).
export const PHASES = [
  "setup",
  "import",
  "fencers",
  "teams",
  "matching",
  "dedup",
  "payments",
  "mail",
  "queue",
  "export",
] as const;
export type Phase = (typeof PHASES)[number];

/** The phase the console opens on when the URL names none, and where a URL
 *  naming a phase the mode does not offer lands. The fencer list, not Import:
 *  an organizer who never imports anything would otherwise land on a
 *  permanently empty tab. */
export const DEFAULT_PHASE: Phase = "fencers";

/** Which phases the tournament's settings offer, in the fixed order above — a
 *  setting removes phases, it never reorders them (spec: etl-console). The rest
 *  are always offered, since they are what every tournament is made of.
 *
 *  Payments is offered whoever handles the payments. It is the place a reader
 *  looks for who has paid, and that answer must not move to another phase
 *  depending on a setting the reader may not know about; what varies is the
 *  phase's contents, not its presence (spec add-manual-paid-marking D4). */
export function offeredPhases(mode: ConsoleMode): Phase[] {
  return PHASES.filter((phase) => {
    if (phase === "teams") return mode.feature_teams;
    // an event has no seat to queue for and no discipline a row could name
    // (spec discipline-less-events)
    if (mode.is_event && (phase === "import" || phase === "queue")) return false;
    // a table arrives by file only where the organizer keeps the list; an
    // automatic tournament's entrants register or are entered by hand (design
    // manual-entry-registers D5)
    if (phase === "import") return mode.registrations_kept_by === "organizer";
    // a manual tournament never places anyone in a queue, so the phase would
    // hold a capacity mark with nothing to act on (design queue-rosters D5)
    if (phase === "queue") return mode.registrations_kept_by !== "organizer";
    return true;
  });
}

/** What decides which phases are offered: the features, and who keeps the
 *  tournament's list of entrants. */
export type ConsoleMode = TournamentFlags &
  Pick<TournamentDetail, "registrations_kept_by" | "is_event">;

/** Whether the Payments phase is boned out: on a tournament whose payments
 *  Squire does not handle it holds the settled mark and nothing else — no
 *  queues, no intake, no tolerance, no transactions, none of which has a
 *  meaning when no money passes through Squire. */
export function paymentsBonedOut(mode: TournamentFlags): boolean {
  return !mode.feature_payments;
}

// A phase tab is a view of the whole fencer list plus that operation's
// parameters (design Decision 1). Shared base columns, phase-owned columns.
// Setup, Teams, Mail and Queue replace the fencer table entirely, so they own no
// columns.
const BASE_COLUMNS = ["name", "nationality", "club"];

// The same identity group with the team a row entered beside the club it
// registered under (spec etl-console, The teams a row entered). A second
// declared set rather than a condition spliced into BASE_COLUMNS, on the same
// grounds as BONED_PAYMENTS_COLUMNS below: a column is a property of its
// phase, and none has to be read as sometimes present.
const TEAM_BASE_COLUMNS = ["name", "nationality", "club", "team"];

/** Which identity group a phase draws. The teams a row entered are stated on
 *  the fencer list alone, and only where the tournament has a team discipline
 *  to enter one into: on a tournament with none the column could never say
 *  anything, and the table is not widened for it.
 *
 *  Keyed on a discipline existing rather than on a team having been entered: an
 *  empty column on a tournament that has the discipline is information — nobody
 *  has entered a team yet — while a column arriving with the first team would
 *  make the table's shape a function of its contents. */
/** Whether a team on the fencer list is named with the discipline it was
 *  entered into. Only a tournament with more than one team discipline needs it:
 *  there a bare name does not say which team this is, while on a tournament
 *  with one discipline every team is in it and the slug repeats on every row
 *  without telling the reader anything (owner decision). */
export function teamsNeedTheirDiscipline(
  disciplines: readonly { kind: DisciplineKind }[],
): boolean {
  return disciplines.filter((discipline) => discipline.kind === "team").length > 1;
}

export function baseColumns(
  phase: Phase,
  mode: Pick<TournamentFlags, "feature_teams">,
  disciplines: readonly { kind: DisciplineKind }[],
): string[] {
  const statesTeams =
    phase === "fencers" &&
    mode.feature_teams &&
    disciplines.some((discipline) => discipline.kind === "team");
  return statesTeams ? TEAM_BASE_COLUMNS : BASE_COLUMNS;
}

// Columns whose cell is a marker rather than a value: as wide as the marker,
// and empty on most rows.
export const MARKER_COLUMNS = new Set(["notes", "problems"]);

// Columns that state a number: right-aligned, so they read by magnitude down
// the column. A date is not among them — it is read, not compared by size.
export const NUMERIC_COLUMNS = new Set(["hr_id", "vs", "total_amount", "outstanding"]);

export const PHASE_COLUMNS: Record<Phase, string[]> = {
  setup: [],
  import: ["disciplines", "problems", "notes"],
  // problems sits beside notes here as it does on Import: a row now states
  // problems that outlive parsing — a borrowed item nothing prices — and this
  // is the phase where that item is read and corrected
  fencers: ["disciplines", "weapon_rentals", "afterparty", "registered_at", "notes", "problems"],
  matching: ["hr_id", "hr_name", "hr_nationality", "hr_club", "match"],
  // Deduplication shows candidate groups, not the fencer list (design D1)
  dedup: [],
  // Contents first: what an order holds is read before what it costs (spec
  // payments-console, The registration table states what each order holds)
  payments: ["contents", "vs", "total_amount", "outstanding", "expires_at", "paid_at", "state"],
  // Export shows a band of tables derived from the tournament rather than one
  // table of its own, and so declares no columns (spec export-tables)
  export: [],
  teams: [],
  mail: [],
  queue: [],
};

/** The boned-out Payments phase's own columns. A second entry rather than a
 *  condition inside `PHASE_COLUMNS.payments`, so a column stays a property of a
 *  phase and none has to be read as sometimes present (spec etl-console).
 *
 *  The mark has a column of its own only here, where it is the phase's whole
 *  content. Where Squire collects, the table is already wide and a column that
 *  is empty on almost every row would not earn its width: the waiver is
 *  offered on the state cell it changes, and recording a payment sits at the
 *  end of the row with the other row actions. What is owed is kept beside the
 *  mark deliberately: a hand-settled row reads as paid, and its balance says
 *  waived rather than showing a debt nobody has. */
export const BONED_PAYMENTS_COLUMNS = ["contents", "total_amount", "outstanding", "settled"];

// Manual edits on these columns become field_edit rules. Notes are not among
// them: a note is the fencer's words or the parser's, and a problem is the
// parser's report — neither is the organizer's to rewrite (spec etl-console,
// Note and problem markers).
const EDITABLE_COLUMNS = new Set(["name", "nationality", "club", "hr_id"]);

/** Columns the fencer list owns, and no other phase.
 *
 *  The priced ones: the disciplines a row entered and the items it borrows.
 *  Offered on the fencer list and nowhere else: the phases after it read the
 *  roster rather than settle it, and Import has no registration to amend.
 *
 *  Whether a registration stands behind the row decides what the edit *does* —
 *  a correction to the row, or an amendment of the registration — and not
 *  whether the cell opens (spec `etl-console`, The disciplines cell is not
 *  closed by the row having a registration). It used to decide both, from a
 *  time when issuing was a button the organizer pressed when they were ready;
 *  issuing is a step of payment intake now, so every imported row has a
 *  registration within seconds of arriving and the cell opened for nothing. */
const FENCER_LIST_COLUMNS = new Set(["disciplines", "weapon_rentals"]);

/** Item names out of the text a rentals cell is edited as. Commas alone, and
 *  the case and spacing the organizer typed: an item is named, not slugged, and
 *  "Sword & Buckler" is one item however many spaces it holds. A name matching
 *  nothing the tournament lends is kept — it is billed nothing and stated as
 *  such on the row (owner decision, 2026-09-06). */
export function parseRentals(raw: string): string[] {
  const seen = new Set<string>();
  return raw
    .split(",")
    .map((part) => part.trim())
    .filter((part) => part !== "" && !seen.has(part) && seen.add(part) !== undefined);
}

/** Slugs out of the text a discipline cell is edited as. Separators are loose
 *  on purpose — a comma is what the cell shows, and a space is what someone
 *  types instead — and the case is the slug's own, since a slug is an identity
 *  rather than a word. */
export function parseDisciplines(raw: string): string[] {
  const seen = new Set<string>();
  return raw
    .split(/[,;]|\s+/)
    .map((part) => part.trim())
    .filter((part) => part !== "" && !seen.has(part) && seen.add(part) !== undefined);
}

/** Whether a cell opens for editing here. Identity is the organizer's to
 *  correct where it is claimed — on Import, on the fencer list, or by rebinding
 *  the id on Matching — and not on the phases that read it off the profile
 *  (spec `etl-console`, HR identity in the phases after matching). An italic
 *  cell is read-only there too: making only those editable would put the
 *  affordance on exactly the rows that are hardest to identify, and the rule it
 *  created would stop being displayed the moment the row was matched. */
export function editableHere(column: string, phase: Phase, row?: SheetRow): boolean {
  if (FENCER_LIST_COLUMNS.has(column)) {
    // a member row bought nothing: it holds no registration, so there are no
    // disciplines and no borrowed items to correct on it. Its identity cells
    // stay open — a misspelled fighter is the organizer's to put right.
    if (row !== undefined && isMemberRow(row)) return false;
    return phase === "fencers";
  }
  // Matching decides one thing: which profile the row is. Its table shows the
  // claim beside the evidence so that decision can be made, and correcting the
  // claim there would edit the very text the reader is comparing against —
  // moving the answer while the question is being asked. The claim is the
  // organizer's to fix on Import and on the fencer list; here only the binding
  // itself is, through `hr_id` and the verdict beside it.
  if (phase === "matching") return column === "hr_id";
  if (IDENTITY_COLUMNS.includes(column)) return !usesHRIdentity(phase);
  return EDITABLE_COLUMNS.has(column);
}

/** Whether Matching still owes this row a verdict. A machine's proposal is not
 *  a verdict, and neither is the absence of one (spec `etl-console`, The ledger
 *  idiom). */
export function awaitsVerdict(row: SheetRow): boolean {
  return (
    row.match_verdict === undefined ||
    !["confirmed", "none_found"].includes(row.match_verdict as string)
  );
}

/** What a phase states about itself beside its title: the count of its own
 *  work still waiting, and the key that says what that work is.
 *
 *  One reading per phase, and always the same kind of reading — what is left to
 *  decide, not how much there is. The document footer already states the size
 *  of the list, so a header counting rows would say one thing twice.
 *
 *  Null where the phase has not been given a line yet. Export is the one such
 *  phase that draws a table: what it would count is a question about the export
 *  itself, and it is not answered here.
 */
export function phaseSummary(
  phase: Phase,
  rows: SheetRow[],
): { key: string; count: number } | null {
  const live = rows.filter((row) => !row._deleted);
  const flagged = () => ({
    key: "console.summary.problems",
    count: live.filter((row) => typeof row.problems === "string" && row.problems.trim() !== "")
      .length,
  });
  switch (phase) {
    // The same reading on both, because it is the same question: which rows did
    // the parser not read cleanly. The flag now survives issuing (`sheet.py`,
    // `_add_source_rows`), so the fencer list states it for as long as it is
    // true rather than only in the minutes before an intake runs.
    case "import":
    case "fencers":
      return flagged();
    case "matching":
      return { key: "console.summary.unverdicted", count: live.filter(awaitsVerdict).length };
    case "payments":
      // settled by hand is settled: the money reached the organizer, and the
      // row owes nothing whatever its counters say
      return {
        key: "console.summary.unpaid",
        count: live.filter((row) => carriesPaymentState(row) && !row.paid && !row.settled_by_hand)
          .length,
      };
    default:
      return null;
  }
}

/** The rule an edited cell becomes. An id typed into the table is a verdict,
 *  carrying the same weight and the same consequences as one picked out of
 *  search — an emptied cell says the fencer has no profile (spec
 *  `etl-console`, A typed id is a verdict).
 *
 *  Disciplines become one of two kinds, decided by whether a registration
 *  stands behind the row. A field edit writes the projected row, which is the
 *  right thing for a row that is still a row and carried into the registration
 *  when it is issued. Where a registration already exists, the edit amends it:
 *  its entries are replaced and its total recomputed, so the table and the
 *  money move together (spec `discipline-amendment`).
 *
 *  Every other cell is the organizer's correction of what the fencer told us. */
export function ruleKindFor(
  field: string,
  row?: SheetRow,
): "match_resolution" | "field_edit" | "registration_amendment" {
  if (field === "hr_id") return "match_resolution";
  if (AMENDABLE_FIELDS.has(field) && (row?.registration_id ?? null) !== null) {
    return "registration_amendment";
  }
  return "field_edit";
}

/** The fields of a registration an organizer's edit amends rather than writes
 *  to the row: each of them is priced, so the table and the money move
 *  together or the edit is refused. */
const AMENDABLE_FIELDS = new Set(["disciplines", "weapon_rentals"]);

/** The number the leftmost column shows: the fencer's fixed number, on every
 *  view including Import (spec etl-console, Fixed fencer number). Never the
 *  row's position in the list, and never a line in a file — a line number
 *  describes one upload, and what Import shows is what the tournament imported
 *  across all of them. */
export function rowNumber(row: SheetRow): string {
  return fencerNumberText(row.number);
}

/** Whether a phase still lists a row a removal has taken out of the table.
 *
 *  A deletion is a decision taken at one step: the steps that follow stand
 *  after it and do not list the row, while the steps before it have not handled
 *  anything yet and still do, struck through and restorable. A merge is not a
 *  step's decision but a statement that two rows are one fencer, as true on the
 *  fencer list as on Export, so an absorbed row is listed nowhere but Import
 *  (spec etl-console, Reversible row deletion).
 *
 *  A removing phase that cannot be placed in the order hides the row from
 *  nothing: a row no phase lists is a row no phase can restore. */
function listsRemovedRow(row: SheetRow, phase: Phase): boolean {
  if (row._merged_into !== undefined) return false;
  const removedIn = PHASES.indexOf(row._removed_in as Phase);
  return removedIn === -1 || removedIn >= PHASES.indexOf(phase);
}

/** The rows a phase lists. Import shows one file, whole: every row it brought,
 *  absorbed and deleted ones included, since the view is a record of what the
 *  file contained and how it was understood. Every other phase shows the fencer
 *  list as the removals before it left it (spec etl-console, Import view of one
 *  batch / Reversible row deletion). */
export function rowsForPhase(rows: SheetRow[], phase: Phase): SheetRow[] {
  if (phase !== "import") {
    // Payments reads orders, not the start field. A registration whose whole
    // content is team entries holds no fighter, but its agenda is money and a
    // seat, so it is listed there; a roster member holds no contract, so it is
    // not (spec etl-console, A member row states no money).
    const listed =
      phase === "payments" ? rows.filter((row) => !isMemberRow(row)) : rows.filter(fights);
    return listed.filter((row) => !row._deleted || listsRemovedRow(row, phase));
  }
  // in arrival order, not that of the fencer list: the fencer list is ordered
  // by registration moment, which scatters an upload's rows and sends the ones
  // stating no moment to the end, where a reader checking an import against
  // its source cannot follow them. Arrival order is what the fixed number
  // counts, so the number sorts them
  return rows
    .filter((row) => row.id.startsWith("imp:"))
    .sort((a, b) => (a.number ?? Infinity) - (b.number ?? Infinity));
}

/** What the actions column offers on a row. A listed removed row offers to
 *  come back, which is why it is listed at all — except an absorbed one, whose
 *  removal is not its own to reverse: a merge is undone by withdrawing the
 *  merge, and restoring the row alone would leave it un-deleted and still
 *  merged (spec etl-console, Reversible row deletion).
 *
 *  Nothing is offered on Payments. Taking a fencer off the list is a decision
 *  about the roster, made where the roster is worked; the payments table states
 *  who has paid, and a delete sitting at the end of a row about money reads as
 *  an action on the money. */
/** The phases where a row may be taken out of the table, or put back.
 *
 *  Import and the fencer list, and nowhere else. Those two are where the
 *  roster is settled; every phase after them reads it. A delete at the end of
 *  a row about money reads as an action on the money, and one at the end of a
 *  row about an HR profile reads as unbinding the profile — neither is what it
 *  does, and both are reachable one tab to the left where the row is plainly a
 *  row. */
const ROW_REMOVING_PHASES = new Set<string>(["import", "fencers"]);

/** Whether the phase offers anything at the end of a row at all — asked of the
 *  phase and not of the rows it happens to list, so the table keeps its width
 *  as rows are deleted and restored. */
export function phaseRemovesRows(phase: Phase): boolean {
  return ROW_REMOVING_PHASES.has(phase);
}

/** Whether this row may be handed on where it is being read.
 *
 *  The fencer list alone, and not Import: the Import view is the record of what
 *  a file contained, and rewriting a person on it would make it say the file
 *  held somebody it did not. A deleted row offers to come back rather than to
 *  change hands, and an absorbed one is not a seat of its own (spec
 *  `etl-console`, Substitution is offered on the fencer list). */
export function canSubstitute(row: SheetRow, phase: Phase): boolean {
  if (isMemberRow(row)) return false;
  return phase === "fencers" && !row._deleted && row._merged_into === undefined;
}

/** Whether this row is one of the tournament's fighters.
 *
 *  Everything is, except a registration that bought nothing but team entries:
 *  entering a team is not fighting, and the roster's prefill marks no role
 *  (spec team-disciplines). Absent on a row projected before the field existed,
 *  which is read as a fighter — the fencer list is what it has always been
 *  unless something says otherwise. */
export function fights(row: SheetRow): boolean {
  return row.fights !== false;
}

/** Whether this row is a member of a team's roster: a fighter who holds no
 *  registration of their own.
 *
 *  Read off the row id, as the Import view reads `imp:`. What such a row offers
 *  follows from what it is rather than from which tab it is being read on: it
 *  has no registration to correct, cancel or hand over, and it bought nothing
 *  (spec etl-console, The fencer list is the tournament's start field). */
export function isMemberRow(row: SheetRow): boolean {
  return row.id.startsWith("mem:");
}

/** Whether this row can carry a payment state at all. A member row cannot: it
 *  holds no registration, so a count that included it would read as a
 *  permanent shortfall no payment could ever close (design D6). */
export function carriesPaymentState(row: SheetRow): boolean {
  return !isMemberRow(row);
}

/** Whether a row stands for a registration that still holds a place: one
 *  whose row is cancelled rather than deleted (spec etl-console, Reversible
 *  row deletion). An expired one holds nothing and is tidied like any row. */
export function holdsLiveRegistration(row: SheetRow): boolean {
  return (
    typeof row.registration_id === "number" && (row.state === "reserved" || row.state === "paid")
  );
}

export function rowAction(row: SheetRow, phase: Phase): "delete" | "restore" | "cancel" | null {
  if (!phaseRemovesRows(phase)) return null;
  // A member row offers nothing: there is no registration behind it to cancel,
  // and it is not a row somebody typed by mistake — it is a person on a
  // roster, and the way to take them off it is the roster editor, which has
  // one home (design D5).
  if (isMemberRow(row)) return null;
  if (row._merged_into !== undefined) return null;
  if (row._deleted) return "restore";
  // a person holding a seat is cancelled, never tidied away: a deletion only
  // hid the row and left the seat held and the clocks running
  return holdsLiveRegistration(row) ? "cancel" : "delete";
}

/** The manual-edits log belonging to a phase. Import's holds corrections to how
 *  a file was read; the fencer list's and those after it hold the organizer's
 *  decisions about fencers (spec etl-console, Two manual-edits logs with two
 *  meanings). */
export function editsForPhase(edits: NetChange[], phase: Phase): NetChange[] {
  return edits.filter((edit) => edit.phase === phase);
}

/** The number of the row a merge folded this one into, where one did. An
 *  absorbed row stays listed in the Import view — the view records what a file
 *  contained — so it says where it went rather than merely appearing struck
 *  out (spec etl-console, Import view of one batch). */
export function absorbedInto(row: SheetRow, rows: SheetRow[]): number | null {
  if (row._merged_into === undefined) return null;
  return rows.find((candidate) => candidate.id === row._merged_into)?.number ?? null;
}

export function StateBadge({
  id,
  state,
  row,
  onLate,
}: {
  id: string;
  state: string;
  row?: SheetRow;
  /** Opens the money table a late stamp's payment sits in; given on the
   *  Payments phase only, where those tables are. */
  onLate?: (late: LatePayment) => void;
}) {
  const { t } = useTranslation();
  // A member row has no registration state to print: it is a fighter, and the
  // column states what a contract is doing (design D6). "member" names the
  // population in the projection and is not a word in anybody's language.
  if (state === "member") return <>—</>;
  if (state === "paid") return <PaidStamp id={id} label={t("registration.state.paid")} />;
  // an expiry with money against it — credit it still holds, or a payment
  // that arrived after it — is not an ordinary one: the organizer owes the
  // fencer an answer about that money, and the stamp leads to it (spec
  // payments-console, An expired registration holding money is marked late)
  if (state === "expired" && row?.late_payment) {
    return <LateStamp row={row} late={row.late_payment} onOpen={onLate} />;
  }
  // the stored value is an enum, not a word anybody reads: every other state
  // was printing its English identifier into a Czech table
  return (
    <span className="state-text">{t(`registration.state.${state}`, { defaultValue: state })}</span>
  );
}

/** The mark a substituted row carries: the fencer whose seat it is, read on
 *  demand from the row rather than printed into the name column, which belongs
 *  to the person competing (spec `etl-console`, A substituted row states that
 *  it was substituted). */
function SubstitutedMarker({ previous }: { previous: string }) {
  const { t } = useTranslation();
  return <NoteMarker kind="substituted" text={t("marker.substitutedFor", { name: previous })} />;
}

/** `timezone` is the tournament's own zone, the frame every moment in the
 *  table is read in; it is null until the tournament detail has arrived
 *  beside the sheet, and the moment falls back to the reader's zone until it
 *  does (design show-register-times D5). */
export function CellDisplay({
  row,
  column,
  timezone,
  currency = null,
  hrIdentity = false,
  namesTeamDiscipline = false,
}: {
  row: SheetRow;
  column: string;
  timezone: string | null;
  /** What money on this row is denominated in, and whether a EUR figure sits
   *  beside it. The two fields the decision needs, not the whole tournament: a
   *  cell is a function of what it draws, as `timezone` and `hrIdentity`
   *  already are. Null until the detail has arrived, when an amount reads
   *  unitless rather than wrong. */
  currency?: Pick<TournamentDetail, "local_currency" | "eur_payments_enabled"> | null;
  /** Whether this phase identifies a row by its HR profile (spec `etl-console`,
   *  HR identity in the phases after matching). A flag rather than the phase
   *  itself: the cell is a function of what it draws, not of where the console
   *  is. */
  hrIdentity?: boolean;
  /** Whether a team is named with the discipline it was entered into. Only a
   *  tournament with more than one team discipline needs it; see the team case
   *  below. */
  namesTeamDiscipline?: boolean;
}) {
  if (IDENTITY_COLUMNS.includes(column)) {
    const { text, declared } = identityValue(row, column, hrIdentity);
    // the italic is the whole of the marking: no dash, no badge, no second
    // column (spec `etl-console`, HR identity in the phases after matching)
    const body = declared ? <span className="identity-declared">{text}</span> : text;
    // whose seat this is, where it changed hands. Beside the name and nowhere
    // else: a reader meeting an unfamiliar name on a paid row is owed the
    // explanation where they meet it, and the row is otherwise fully live
    if (column === "name" && row._substituted_for) {
      return (
        <>
          {body} <SubstitutedMarker previous={row._substituted_for} />
        </>
      );
    }
    return body;
  }
  switch (column) {
    case "total_amount":
    case "outstanding": {
      // a registration settled by hand owes nothing, so the figure the balance
      // would show is not what it owes. What the waiver forgave is read from
      // the sheet's own value rather than recomputed here: a reader who took
      // the full total for a fault would be misreading the one true thing
      // about the row (spec etl-console, Outstanding balance in the Payments
      // phase table)
      if (column === "outstanding" && row.settled_by_hand) {
        return (
          <WaivedBalance
            reason={row.settled_by_hand_reason ?? null}
            amount={row.waived_amount ?? null}
            currency={
              currency === null ? null : (row.outstanding_currency ?? currency.local_currency)
            }
          />
        );
      }
      // an imported row has no registration behind it and so owes nothing —
      // a dash, not a zero it never agreed to
      //
      // The balance is three facts in one column and only one of them is a
      // debt: a shortfall, an overpayment, and nothing outstanding at all.
      // Read before the price below, so the two do not share a figure of two
      // different types (a price is a whole number, a balance a decimal string)
      if (column === "outstanding") {
        if (row.outstanding_amount === undefined) return <>—</>;
        return (
          <BalanceCell
            amount={row.outstanding_amount}
            currency={
              currency === null ? null : (row.outstanding_currency ?? currency.local_currency)
            }
          />
        );
      }
      const value = row.total_amount;
      if (value === null) return <>—</>;
      if (currency === null) return <>{value}</>;
      // The price reads in both currencies, because both are what the place
      // costs — unlike the balance above, which has only the lane the money
      // came in (`Registration.balance_cents`). Printing both lanes beside a
      // balance made a pair that read as a conversion: a fencer who had paid
      // 1 100 Kč in full was shown "0 Kč (45 €)".
      return <>{formatMoneyWithEur(value, null, currency)}</>;
    }
    case "state":
      return <StateBadge id={row.id} state={row.state} row={row} />;
    case "disciplines":
      // A member entered nothing, so its own disciplines are empty, and an
      // empty cell read as missing data. It fights in its team's discipline,
      // and says so here, faded as a fact borrowed from the team cell. Drawn
      // only: the row's `disciplines` stay empty, since export tabs, counts and
      // ratings read them as what a row entered (owner decision 2026-11-11).
      if (isMemberRow(row)) {
        return <span className="muted">{row.teams.map((team) => team.discipline).join(", ")}</span>;
      }
      return (
        <>
          {row.disciplines.join(", ")}
          {row.substitute_for.length > 0 && (
            <span className="muted"> (+{row.substitute_for.join(", ")})</span>
          )}
        </>
      );
    case "notes": {
      // nothing at all on a row that carries none: not a dash, not an empty
      // marker (spec etl-console, Note and problem markers)
      const value = row.notes;
      if (typeof value !== "string" || value.trim() === "") return null;
      return <NoteMarker kind="note" text={value} />;
    }
    case "problems":
      // the parser's report, and anything else wrong with the row — a borrowed
      // item nothing prices is stated here as well as in its own cell
      return <ProblemsCell text={row.problems} unpriced={row.unpriced_rentals ?? []} />;
    case "weapon_rentals":
      // a name the tournament lends nothing by is billed nothing, and says so
      // here rather than leaving the total quietly short
      return <RentalsCell rentals={row.weapon_rentals} unpriced={row.unpriced_rentals ?? []} />;
    case "afterparty":
      return <>{row.afterparty ? "✓" : "—"}</>;
    case "registered_at":
      return <>{registeredMoment(row.registered_at, timezone)}</>;
    case "team":
      // The teams this row entered, one per line, so a cell holding two is read
      // rather than parsed (spec etl-console, The teams a row entered). The
      // discipline is named only where the tournament has more than one team
      // discipline: there two bare names would not say which is which, while on
      // a tournament with one every team is in it and the slug is noise on
      // every row. Read-only — a team's name is corrected in the entrant's own
      // roster editor, and `editableHere` never opens this column.
      return row.teams.length === 0 ? (
        <>—</>
      ) : (
        row.teams.map((team, index) => (
          // biome-ignore lint/suspicious/noArrayIndexKey: two teams of one row may share a name and a discipline (design team-disciplines D9), so position is the only identity the payload gives
          <div key={index}>
            {namesTeamDiscipline ? `${team.name} (${team.discipline})` : team.name}
          </div>
        ))
      );
    case "expires_at":
    case "paid_at":
      // both read where the tournament is, like the registration moment above:
      // `paid_at` holds a statement day stored as that zone's midnight, and an
      // expiry late in the local evening slips a day for a reader further east
      return <>{dayIn(row[column] as string | null, timezone)}</>;
    default: {
      const value = row[column];
      return <>{value === null || value === undefined || value === "" ? "—" : String(value)}</>;
    }
  }
}

export default function Console({
  tournament,
  phase,
}: {
  tournament: TournamentDetail;
  phase: Phase;
}) {
  const [detail, setDetail] = useState<TournamentDetail | null>(null);
  const isEvent = (detail ?? tournament).is_event;
  const { t } = useTranslation(undefined, { i18n: wordingI18n(isEvent) });
  const navigate = useNavigate();
  const { onLogout } = useAuth();
  const [sheet, setSheet] = useState<Sheet | null>(null);
  const [error, setError] = useState(false);
  const [matchRow, setMatchRow] = useState<SheetRow | null>(null);
  // the last discipline correction's effect on the money, stated once and then
  // gone; null on every other edit, which the table alone accounts for
  const [amendment, setAmendment] = useState<Amendment | null>(null);
  const [refusal, setRefusal] = useState<string | null>(null);
  const [account, setAccount] = useState<Account | null>(null);
  const [setupDirty, setSetupDirty] = useState(false);
  const [pendingPhase, setPendingPhase] = useState<Phase | null>(null);

  useEffect(() => {
    api.account().then(setAccount, () => setAccount(null));
  }, []);

  // The payments queues each own their data, so the sheet reloading tells them
  // nothing. This counter is the console's one "the money moved" signal: every
  // caller of `refresh` already means exactly that — a landing statement
  // import, the Fio poll, the lifecycle run, a link made or undone — and the
  // queues reload from it rather than each learning about all four
  // (spec etl-console, The fencer list follows a concluded operation).
  const [queueReload, setQueueReload] = useState(0);

  const refresh = useCallback(() => {
    api.sheet(tournament.slug).then(
      (data) => {
        setSheet(data);
        setError(false);
      },
      () => setError(true),
    );
    api.consoleTournament(tournament.slug).then(setDetail, () => {});
    setQueueReload((n) => n + 1);
  }, [tournament.slug]);

  useEffect(refresh, [refresh]);

  // One question about running work, asked once for the whole console: the
  // panels and the indicator read the same answer, and a landing operation
  // reloads the fencer list without the organizer refreshing (design D7).
  const operations = useOperations(tournament.slug, refresh);

  async function addRule(kind: string, target: string, payload: Record<string, unknown>) {
    setAmendment(null);
    setRefusal(null);
    try {
      const created = await api.createRule(tournament.slug, { phase, kind, target, payload });
      // an amendment moved money and may have written to the fencer; every
      // other kind changed only what the table says, which the table shows
      setAmendment(created.amendment ?? null);
    } catch (error) {
      // a refused edit says so rather than leaving the cell to look saved: the
      // table refreshes to what the tournament actually holds either way
      const detail = error instanceof ApiError ? error.detail : null;
      // a string reason, or the `{ code }` the coded refusals answer with —
      // the publication gate among them, which a tab left open from before
      // publication can still reach (design D5)
      const code =
        typeof detail === "string"
          ? detail
          : typeof (detail as { code?: unknown } | null)?.code === "string"
            ? (detail as { code: string }).code
            : "failed";
      setRefusal(code);
    }
    refresh();
  }

  /** The disciplines an individual row may enter, by slug. Team disciplines are
   *  not among them: a team is composed rather than entered on a row. */
  const offeredSlugs = (detail?.disciplines ?? [])
    .filter((discipline) => discipline.kind === "individual")
    .map((discipline) => discipline.slug);

  function cellCheck(field: string, raw: string): FieldError | null {
    switch (field) {
      case "disciplines": {
        const slugs = parseDisciplines(raw);
        // emptying it would leave a row that cannot be issued at all, which is
        // the state this edit exists to get out of
        if (slugs.length === 0) return { field, code: "required", params: {} };
        const unknown = slugs.filter((slug) => !offeredSlugs.includes(slug));
        if (unknown.length > 0) {
          return { field, code: "bad_enum", params: { value: unknown.join(", ") } };
        }
        return null;
      }
      case "hr_id":
        return checkNumeric(field, "RosterMemberIn.hr_id", raw);
      case "name":
        return checkString(field, "RosterMemberIn.name", raw, { required: true });
      case "club":
        return checkString(field, "RosterMemberIn.club", raw);
      case "nationality":
        return checkString(field, "RosterMemberIn.nationality", raw);
      default:
        return null;
    }
  }

  function saveEdit(row: SheetRow, field: string, raw: string) {
    if (field === "disciplines" || field === "weapon_rentals") {
      // a list, not the text it was typed as: the row's own shape, which
      // pricing, seating and issuing all read
      const value = field === "disciplines" ? parseDisciplines(raw) : parseRentals(raw);
      void addRule(ruleKindFor(field, row), row.id, { field, value });
      return;
    }
    const value =
      field === "hr_id"
        ? raw === ""
          ? null
          : (() => {
              const result = parseInteger(raw);
              return result.ok ? result.value : null;
            })()
        : raw === ""
          ? null
          : raw;
    void addRule(ruleKindFor(field, row), row.id, { field, value });
  }

  /** Undoing a log entry removes every rule behind it, so the cell returns to
   *  its source value in one action (spec `edit-rules`, Audit of applied
   *  changes). */
  async function undoEdit(ruleIds: number[]) {
    for (const ruleId of ruleIds) {
      await api.deleteRule(tournament.slug, ruleId);
    }
    refresh();
  }

  function resolveMatch(row: SheetRow, hrId: number | null) {
    setMatchRow(null);
    void addRule("match_resolution", row.id, { field: "hr_id", value: hrId });
  }

  /** Accepting the machine's proposal, which is the same verdict as picking
   *  the profile out of search — the organizer has simply not had to go
   *  looking for what the row already shows them. */
  function ratifyMatch(row: SheetRow) {
    void addRule("match_resolution", row.id, { field: "hr_id", value: row.hr_id });
  }

  // Leaving Setup dirty is confirmed (spec: setup-navigation); switching
  // between Setup's own tabs never goes through this, since it isn't a phase change.
  function requestPhase(next: Phase) {
    if (phase === "setup" && setupDirty && next !== "setup") {
      setPendingPhase(next);
    } else {
      navigate(routes.consolePath(tournament.slug, next));
    }
  }

  const rows = sheet?.rows ?? [];
  const visibleRows = rowsForPhase(rows, phase);
  // The rows Matching still owes a verdict, which its own summary line counts
  // too — one predicate, so the panel and the header cannot disagree
  const pendingVerdicts = rows.filter((row) => !row._deleted && awaitsVerdict(row)).length;
  const activeRows = rows.filter((row) => !row._deleted);
  // The document footer counts contracts, which is what its words say: a
  // member row carries no payment state, and counting it would read as a
  // permanent shortfall no payment could ever close (design D6). How long the
  // list is, the table itself states.
  const contractRows = activeRows.filter(carriesPaymentState);
  const paidCount = contractRows.filter((row) => row.paid).length;
  // from the refreshed detail where there is one, so applying a mode in Setup
  // adds and removes phases at once rather than on the next load
  const phases = offeredPhases(detail ?? tournament);
  // Decided once, here, from the publication record, rather than each panel
  // asking for itself: a phase where five panels each explain the same wait
  // states it four times too often (design D3). Setup is exempt —
  // configuration is what a draft is for.
  const published = Boolean((detail ?? tournament).published_at);
  const boned = phase === "payments" && paymentsBonedOut(detail ?? tournament);
  const [settling, setSettling] = useState(false);
  // What leaves the Export phase in English: the copied table and the sheet
  // write, which sit in two different columns of this screen and are one
  // decision (design export-tables D5). The table on screen never follows it.
  const [english, setEnglish] = useState(false);
  const [recording, setRecording] = useState<SheetRow | null>(null);
  const [substituting, setSubstituting] = useState<SheetRow | null>(null);
  const [resending, setResending] = useState<SheetRow | null>(null);
  const [cancelling, setCancelling] = useState<SheetRow | null>(null);
  const collects = (detail ?? tournament).feature_payments;

  // Which of the phase's three tabs is open, and which of the two money tables
  // was last read — so choosing the payments in the first band returns the
  // reader where they left off rather than always to the credited half.
  const [openTab, setOpenTabState] = useState<PaymentTab>("fencers");
  // remembered rather than derived: derived from `openTab` it would be lost the
  // moment the reader went back to the fencers, which is exactly when it is
  // needed
  const [lastMoneyTab, setLastMoneyTab] = useState<"credited" | "uncredited">("credited");
  // the payment a late stamp led to, marked on its table until the reader
  // opens another one. A selection and not a URL: nobody shares a link to the
  // row they arrived at (design mark-late-payments D6)
  const [arrivedAt, setArrivedAt] = useState<string | null>(null);
  const setOpenTab = useCallback((tab: PaymentTab) => {
    setOpenTabState(tab);
    setArrivedAt(null);
    if (tab === "credited" || tab === "uncredited") setLastMoneyTab(tab);
  }, []);
  const openLatePayment = useCallback((late: LatePayment) => {
    setOpenTabState(late.table);
    setLastMoneyTab(late.table);
    setArrivedAt(late.key);
  }, []);
  // both loads live here rather than in the tables, which is what lets the line
  // beside the bands be computed in one place (design D3, D4)
  const tables = usePaymentTables(tournament.slug, queueReload, phase === "payments" && !boned);
  // what each order holds, read on the registration table whether or not
  // Squire collects: it is a fact about the order either way
  const orders = useOrderLines(tournament.slug, queueReload, phase === "payments");
  // not held back where the phase is boned out: the codes are not money, and
  // a tournament Squire collects nothing for gives them all the same
  const redemptions = useDiscountRedemptions(tournament.slug, queueReload, phase === "payments");
  const hasCodes = (redemptions.data?.codes.length ?? 0) > 0;

  /** The one line beside the tab bands: what the open table has to say that its
   *  own count cannot.
   *
   *  Absent where there is nothing to say. A line stating a zero is noise about
   *  a thing that did not happen, and the tab already carries the count.
   *
   *  The fencer tab says nothing here: `console.footerStats` already states the
   *  roster's totals, and saying it twice is the redundancy this phase is
   *  shedding. */
  const tableNote = (() => {
    if (openTab === "codes") {
      return (redemptions.data?.codes ?? []).map(usesLine).join(" · ") || null;
    }
    if (openTab === "uncredited") {
      const proposals = (tables.uncredited.rows ?? []).filter(
        (payment) => payment.disposition === "proposal",
      ).length;
      // "z toho" and not a bare number: a subset has to read as a subset, or it
      // reads as a second count that could disagree with the tab's
      return proposals > 0 ? t("payments.tabs.noteProposals", { count: proposals }) : null;
    }
    if (openTab === "credited") {
      const rows = tables.credited.rows ?? [];
      if (rows.length === 0) return null;
      // summed per currency, never across: a lane is what a tournament prices
      // in, and adding CZK to EUR would state a figure nothing is owed in
      const totals = new Map<string, number>();
      for (const payment of rows) {
        totals.set(payment.currency, (totals.get(payment.currency) ?? 0) + Number(payment.amount));
      }
      const stated = [...totals]
        .map(([currency, total]) => formatMoney(total, currency as "CZK" | "EUR"))
        .join(" · ");
      return t("payments.tabs.noteCredited", { total: stated });
    }
    return null;
  })();

  /** Whichever money table is open, or its own one-line answer where it holds
   *  nothing or could not be read. Both shapes are the card's, so one table
   *  failing leaves the other and the fencer table as they were. */
  const paymentTable = (() => {
    if (openTab === "codes") {
      if (redemptions.failed) return <p className="login-error">{t("payments.queue.failed")}</p>;
      if (redemptions.data === null) return <p className="rail-hint">{t("common.loading")}</p>;
      if (redemptions.data.rows.length === 0) {
        return <p className="rail-hint">{t("payments.codes.empty")}</p>;
      }
      return <DiscountCodesTable rows={redemptions.data.rows} />;
    }
    const load = openTab === "credited" ? tables.credited : tables.uncredited;
    if (load.failed) return <p className="login-error">{t("payments.queue.failed")}</p>;
    if (load.rows === null) return <p className="rail-hint">{t("common.loading")}</p>;
    if (load.rows.length === 0) return <p className="rail-hint">{t("payments.queue.empty")}</p>;
    return openTab === "credited" ? (
      <CreditedTable
        slug={tournament.slug}
        payments={tables.credited.rows ?? []}
        onChanged={refresh}
        arrivedAt={arrivedAt}
      />
    ) : (
      <UncreditedTable
        slug={tournament.slug}
        payments={tables.uncredited.rows ?? []}
        onChanged={refresh}
        arrivedAt={arrivedAt}
      />
    );
  })();

  /** Settled with nothing passing through Squire. A write to the registration,
   *  not a rule: every other manual edit in this console persists as a rule
   *  replayed over the projection, which would reach the table and the export
   *  and neither the public participant list nor the registration's own state.
   *  Deliberate, and confined to this action and the recorded payment beside it
   *  (spec etl-console).
   *
   *  Where Squire handles the payments the mark is the waiver and a reason is
   *  required, so the cell asks for one and hands it here. Where it does not,
   *  the reason is optional and none is asked for. */
  async function toggleSettled(row: SheetRow, reason?: string | null) {
    const id = row.registration_id;
    if (typeof id !== "number") return;
    setSettling(true);
    try {
      await api.markSettled(tournament.slug, id, !row.paid, reason);
      refresh();
    } finally {
      setSettling(false);
    }
    // a refusal is left to throw: the caller is a dialog, and it keeps itself
    // open and states the reason. Swallowing it here left a row that did not
    // change and nothing at all saying why
  }
  const columns = [
    ...baseColumns(phase, detail ?? tournament, detail?.disciplines ?? []),
    ...(boned ? BONED_PAYMENTS_COLUMNS : PHASE_COLUMNS[phase]),
  ];
  const phaseEdits = editsForPhase(sheet?.edits ?? [], phase);

  /* The parameter rail: the phase's own operation panel and its
     manual-edits log. A function rather than written into the workspace,
     because two branches draw it — the phases that show the fencer table, and
     Export, which shows a band of tables instead and hands in the cards acting
     on its open tab, whose state lives beside that band (design export-layouts
     D5). */
  const renderRail = (panel?: ReactNode) => (
    <aside className="rail">
      <div className="rail-title">
        {t("rail.operations")} · {t(`phase.${phase}`)}
      </div>

      {/* a phase carries only its own operation's parameters; tournament
          configuration is Setup's, and a phase with none shows no panel
          (spec etl-console: "Operation parameters") */}
      {phase === "import" && (
        <ImportPanel slug={tournament.slug} operations={operations} onImported={refresh} />
      )}
      {/* the fencer list is entered and corrected here; making it billable
          is not an action of this phase and is not offered as one — payment
          intake issues registrations for it (design Decision 10) */}
      {phase === "fencers" && !isEvent && (
        <ManualEntryPanel detail={detail} slug={tournament.slug} onEntered={refresh} />
      )}
      {phase === "matching" && (
        <MatchPanel
          slug={tournament.slug}
          operations={operations}
          pending={pendingVerdicts}
          onChanged={refresh}
        />
      )}
      {phase === "dedup" && (
        <DedupPanel slug={tournament.slug} operations={operations} onChanged={refresh} />
      )}
      {/* the four payment queues are the phase's main column, above the
          fencer table; the rail keeps what it keeps for every phase — the
          operation's parameters and the edits log (design
          add-payments-console-ui D1) */}
      {phase === "payments" && !boned && (
        <>
          <IntakePanel
            slug={tournament.slug}
            detail={detail}
            operations={operations}
            reload={queueReload}
            onChanged={refresh}
          />
          <TolerancePanel detail={detail} slug={tournament.slug} onSaved={refresh} />
        </>
      )}
      {panel}

      {/* no sheet edit is ever filed against Teams, whose rosters keep their
          own log beside them, nor against Mail, where nothing is edited, so a
          log there would say "no edits" for good (design
          add-hand-entered-teams D5) */}
      {phase !== "teams" && phase !== "mail" && (
        <ManualEditsRail
          entries={phaseEdits}
          rows={rows}
          timezone={detail?.timezone ?? null}
          disciplines={detail?.disciplines}
          onUndo={(ruleIds) => void undoEdit(ruleIds)}
        />
      )}
    </aside>
  );

  return (
    <EventWording isEvent={isEvent}>
      <div className="app">
        <header className="topbar">
          {/* The application's name leads to the application's front page, from
            the console as from anywhere else. It used to lead to the picker,
            which made the one fixed landmark on the page mean something
            different here than it did a screen away. */}
          <Link className="logo-button" to={routes.home()} title={t("app.title")}>
            <span className="logo">{t("app.title")}</span>
          </Link>
          {/* Před turnajem is here; Turnaj leads to the tournament day's console
              and Po turnaji to Board, each where there is one: a tournament with
              disciplines (specs floor-console, board-console) */}
          <nav className="stage-control stage-control-band">
            <button type="button" className="active" aria-current="page">
              {t(tournament.is_event ? "stage.pre_event" : "stage.pre")}
            </button>
            {tournament.is_event ? (
              <button type="button" disabled>
                {t("stage.in_event")}
              </button>
            ) : (
              <Link to={routes.floorPath(tournament.slug)}>{t("stage.in")}</Link>
            )}
            {tournament.is_event ? (
              <button type="button" disabled>
                {t("stage.post_event")}
              </button>
            ) : (
              <Link to={routes.boardPath(tournament.slug)}>{t("stage.post")}</Link>
            )}
          </nav>
          <div className="tournament-info">
            <div className="tournament-name">{tournament.display_name}</div>
            <div className="tournament-date">
              {new Date(tournament.date).toLocaleDateString("cs")}
            </div>
          </div>
          <AccountMenu account={account} onLogout={onLogout} />
        </header>
        <nav className="stepper">
          {phases.map((p, index) => (
            <div key={p} className="step-slot">
              {index > 0 && <div className="step-connector" />}
              <button
                type="button"
                className={`step ${p === phase ? "active" : ""}`}
                onClick={() => requestPhase(p)}
              >
                <span className="step-number">{index + 1}</span>
                <span className="step-label">{t(`phase.${p}`)}</span>
              </button>
            </div>
          ))}
        </nav>

        <div className="workspace">
          {phase === "setup" ? (
            <SetupPanel
              detail={detail}
              slug={tournament.slug}
              onSaved={refresh}
              hasRegistrations={activeRows.length > 0}
              onDeleted={() => navigate(routes.picker())}
              onDirtyChange={setSetupDirty}
            />
          ) : !published ? (
            /* every phase but Setup states its wait in place of its body — its
             table, its panels, its parameter rail and its controls (spec
             etl-console, The console states what it is waiting for on a
             draft). The strip above is drawn unchanged, so the phase is still
             reachable, still in its place, and still at its own address */
            <AwaitsPublication />
          ) : phase === "teams" ? (
            /* the teams table, and beside it on an automatic tournament the
             rail entering a team by hand (spec team-disciplines, A team
             entered by hand) */
            <TeamsPanel
              slug={tournament.slug}
              automatic={(detail ?? tournament).registrations_kept_by === "squire"}
              timezone={detail?.timezone ?? null}
              detail={detail}
              renderRail={renderRail}
              onEntered={refresh}
            />
          ) : phase === "mail" ? (
            /* who is written to, what they were sent, and their addresses to
             copy (spec mail-console) */
            <MailPhase
              slug={tournament.slug}
              timezone={detail?.timezone ?? null}
              disciplines={(detail ?? tournament).disciplines}
              revision={queueReload}
              renderRail={renderRail}
            />
          ) : phase === "queue" ? (
            /* a band of discipline rosters with the two arrows that change who
             holds a seat; the settle action is in the rail beside them (spec
             seating-queue) */
            <QueuePhase
              slug={tournament.slug}
              timezone={detail?.timezone ?? null}
              teams={(detail ?? tournament).feature_teams}
              revision={queueReload}
              onChanged={refresh}
              renderRail={renderRail}
            />
          ) : phase === "export" ? (
            /* the Export phase is a band of tables — the fencer list, one per
             individual discipline, one per extra-item category the tournament
             offers — and the fencer list is one tab of it rather than the
             phase's own table (spec export-tables). The rail is the phase's as
             it is every other phase's, drawn by the band beside it */
            <ExportTables
              slug={tournament.slug}
              edits={phaseEdits}
              english={english}
              onEnglishChange={setEnglish}
              onChanged={refresh}
              revision={sheet?.edits.length ?? 0}
              renderRail={renderRail}
            />
          ) : (
            <>
              {phase === "dedup" ? (
                /* the phase's work is a handful of rows out of fifty, and the fencer
             table states it where it is hardest to see (spec etl-console,
             Deduplication candidate review) */
                <DedupView
                  slug={tournament.slug}
                  operations={operations}
                  onChanged={refresh}
                  timezone={detail?.timezone ?? null}
                />
              ) : (
                /* the tabs' state lives above the table, because the fencer list
             is one of them and gives way to whichever money table is read.
             Keyed by phase: the tabs belong to Payments, and a selection
             carried into a phase that draws none would leave the table hidden
             behind a tab that is not there */
                <PaymentTabsProvider
                  key={phase}
                  open={boned && openTab !== "codes" ? "fencers" : openTab}
                >
                  <SheetArea
                    phase={phase}
                    queues={
                      boned ? (
                        /* the phase's whole content is the mark, so what the mark
                   means goes above the table where the tables would be: a row
                   reading paid while still showing its total is the honest
                   reading of both, and a reader who takes it for a fault is
                   misreading the one true thing about it */
                        <>
                          <p className="rail-hint">{t("console.settled.meaning")}</p>
                          {hasCodes && (
                            <PaymentTabs
                              open={openTab}
                              onOpen={setOpenTab}
                              onOpenPayments={() => {}}
                              creditedCount={null}
                              uncreditedCount={null}
                              note={tableNote}
                              money={false}
                              codes
                            />
                          )}
                          {openTab === "codes" && (
                            <section
                              className="rail-card queue-card"
                              role="tabpanel"
                              id="payment-tabpanel-codes"
                              aria-labelledby="payment-tab-codes"
                            >
                              {paymentTable}
                            </section>
                          )}
                          {/* no intake exists here to issue the roster, so arriving
                      does it (design Decision 10) */}
                          <IssueOnArrival slug={tournament.slug} onIssued={refresh} />
                        </>
                      ) : phase === "payments" ? (
                        /* two tables where there were seven queues: what arrived
                   and was credited, and what arrived and lies on nobody. Every
                   one of the seven was one of those two questions with a filter
                   on it, and the same fact showed on up to three of them at
                   once (spec payments-console) */
                        <>
                          <PaymentTabs
                            open={openTab}
                            onOpen={setOpenTab}
                            onOpenPayments={() => {
                              /* the reader asked for the money, not for a
                               particular table of it: whichever they last read
                               is where they left off */
                              if (openTab !== "credited" && openTab !== "uncredited") {
                                setOpenTab(lastMoneyTab);
                              }
                            }}
                            creditedCount={tables.credited.rows?.length ?? null}
                            uncreditedCount={tables.uncredited.rows?.length ?? null}
                            creditedFailed={tables.credited.failed}
                            uncreditedFailed={tables.uncredited.failed}
                            note={tableNote}
                            codes={hasCodes}
                          />
                          {openTab !== "fencers" && (
                            <section
                              className="rail-card queue-card"
                              role="tabpanel"
                              id={`payment-tabpanel-${openTab}`}
                              aria-labelledby={`payment-tab-${openTab}`}
                            >
                              {paymentTable}
                            </section>
                          )}
                        </>
                      ) : null
                    }
                    rows={rows}
                    visibleRows={visibleRows}
                    columns={columns}
                    namesTeamDiscipline={teamsNeedTheirDiscipline(detail?.disciplines ?? [])}
                    activeRows={contractRows}
                    paidCount={paidCount}
                    revision={sheet?.edits.length ?? 0}
                    timezone={detail?.timezone ?? null}
                    currency={detail ?? null}
                    error={error}
                    refresh={refresh}
                    onEdit={saveEdit}
                    onValidate={cellCheck}
                    onDelete={(row) => void addRule("row_delete", row.id, {})}
                    /* the roster is settled on the fencer list, and a seat is
               handed on where it is given up */
                    onSubstitute={phase === "fencers" ? setSubstituting : undefined}
                    /* only where Squire keeps the registrations: a manual
               tournament has no guests, and no column to widen for them */
                    onResendLink={
                      phase === "fencers" && detail?.registrations_kept_by === "squire"
                        ? setResending
                        : undefined
                    }
                    onRestore={(row) => void addRule("row_restore", row.id, {})}
                    onCancel={setCancelling}
                    /* the mark is offered on every tournament: as the boned-out
               phase's own column, and as the waiver on the state cell where
               Squire collects */
                    onToggleSettled={phase === "payments" ? toggleSettled : undefined}
                    collects={collects}
                    onRecordPayment={phase === "payments" && collects ? setRecording : undefined}
                    settling={settling}
                    onLate={phase === "payments" && collects ? openLatePayment : undefined}
                    onRatify={ratifyMatch}
                    onSearch={setMatchRow}
                    orders={phase === "payments" ? orders : undefined}
                  />
                </PaymentTabsProvider>
              )}
              {cancelling && typeof cancelling.registration_id === "number" && (
                <CancelRegistrationDialog
                  name={cancelling.name}
                  paid={cancelling.paid}
                  automatic={(detail ?? tournament).registrations_kept_by === "squire"}
                  onConfirm={async (note) => {
                    // narrowed above; read again here because the closure
                    // outlives the render that narrowed it
                    const id = cancelling.registration_id;
                    if (typeof id !== "number") return;
                    await api.cancelRegistrationAsOrganizer(tournament.slug, id, note);
                    setCancelling(null);
                    refresh();
                  }}
                  onClose={() => setCancelling(null)}
                />
              )}
              {resending && typeof resending.registration_id === "number" && (
                <ResendManageLinkDialog
                  name={resending.name}
                  onConfirm={async () => {
                    // narrowed above; read again because the closure outlives
                    // the render that narrowed it
                    const id = resending.registration_id;
                    if (typeof id !== "number") return;
                    await api.resendManageLink(tournament.slug, id);
                  }}
                  onClose={() => setResending(null)}
                />
              )}
              {substituting && detail && (
                <SubstituteDialog
                  slug={tournament.slug}
                  row={substituting}
                  automatic={detail.registrations_kept_by === "squire"}
                  /* the table, the log and every queue read the seat again: the
               row is about somebody else from now on */
                  onSubstituted={refresh}
                  onClose={() => setSubstituting(null)}
                />
              )}
              {recording && detail && (
                <RecordPaymentDialog
                  slug={tournament.slug}
                  row={recording}
                  currency={detail.local_currency}
                  eurOffered={detail.eur_payments_enabled}
                  /* `refresh` is already the console's "the money moved" signal
               and bumps every queue with it */
                  onRecorded={refresh}
                  onClose={() => setRecording(null)}
                />
              )}

              {renderRail()}
            </>
          )}
        </div>

        {/* the tournament's running work, wherever the organizer stands */}
        <OperationsIndicator running={operations.running} />

        {/* what a discipline correction did to the money, which the cell cannot
          show (spec discipline-amendment) */}
        <AmendmentNotice
          amendment={amendment}
          refusal={refusal}
          currency={detail?.local_currency ?? null}
        />

        {matchRow && (
          <MatchDialog
            row={matchRow}
            onResolve={(hrId) => resolveMatch(matchRow, hrId)}
            onClose={() => setMatchRow(null)}
          />
        )}

        {pendingPhase !== null && (
          <Modal onClose={() => setPendingPhase(null)}>
            <div className="modal">
              <h2>{t("console.leaveSetup.title")}</h2>
              <p>{t("console.leaveSetup.body")}</p>
              <div className="modal-actions">
                <button type="button" className="secondary" onClick={() => setPendingPhase(null)}>
                  {t("common.cancel")}
                </button>
                <button
                  type="button"
                  className="btn-primary"
                  onClick={() => {
                    navigate(routes.consolePath(tournament.slug, pendingPhase));
                    setPendingPhase(null);
                  }}
                >
                  {t("console.leaveSetup.confirm")}
                </button>
              </div>
            </div>
          </Modal>
        )}
      </div>
    </EventWording>
  );
}

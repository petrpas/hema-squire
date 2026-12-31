import { request } from "../api";

/** The floor's server answers (backend `app/floor/schemas.py`). Kept beside
 *  the floor rather than in `api.ts`, so the tournament-day console is one
 *  directory. */

/** A discipline's three items, which segments list (spec floor-day-skeleton). */
export type SkeletonItem = "pools" | "elim" | "finals";

export interface LanePiste {
  piste_id: number;
  reserve: boolean;
}

export interface LaneItem {
  discipline_id: number;
  item: SkeletonItem;
}

/** A lane of a segment; an undivided segment has one, unnamed. */
export interface FloorLane {
  name: string | null;
  pistes: LanePiste[];
  items: LaneItem[];
}

/** One segment of a day's skeleton. A length is fixed or a min–max range,
 *  in minutes; a window is both ends or neither. Without items it is a
 *  ceremony or a break. */
export interface FloorSegment {
  id?: number | null;
  name: string;
  fixed: number | null;
  min: number | null;
  max: number | null;
  window_start: string | null;
  window_end: string | null;
  lanes: FloorLane[];
}

/** A day's frame, as floor Setup holds it; its skeleton is the Plan tab's. */
export interface FloorDay {
  date: string;
  start: string;
  /** the day's hard ceiling */
  end: string;
}

/** One day's skeleton as the Plan tab edits it (spec floor-plan, The
 *  skeleton is edited on the Plan tab). */
export interface SkeletonDay extends FloorDay {
  /** false where `segments` is the offered default */
  stored: boolean;
  segments: FloorSegment[];
}

/** A discipline's pinned pool count by its id; a discipline left out is
 *  the planner's to decide (design move-pins-to-skeleton D1). */
export type PinnedK = Record<string, number>;

export interface Skeleton {
  /** false where no day has a stored segment */
  stored: boolean;
  days: SkeletonDay[];
  k: PinnedK;
}

/** Kostra's draft as it is saved: the skeleton and the pinned pool counts,
 *  stored together or refused together. */
export interface SkeletonIn {
  days: SkeletonDayIn[];
  k: PinnedK;
}

/** One day's skeleton as it is saved. */
export interface SkeletonDayIn {
  date: string;
  segments: FloorSegment[];
}

/** What the floor plans (spec floor-setup, Scope decides what is planned). */
export interface FloorScope {
  plan_schedule: boolean;
  multi_day: boolean;
  plan_officials: boolean;
  /** "Šermující rozhodčí": some officials fence, and "Šermuje jako" is read */
  fencing_referees: boolean;
}

/** A piste or an official serves a discipline, as regular or as reserve. */
export interface Serves {
  discipline_id: number;
  reserve: boolean;
  /** may hold the discipline's main place: "hlavní" */
  main: boolean;
  /** the discipline's finals referee: main, never with reserve */
  finals: boolean;
}

/** Where a piste is used: a segment of a day, a lane of it if split. */
export interface FloorPiste {
  id: number | null;
  name: string;
  /** a finals piste, whatever the discipline */
  finals?: boolean;
}

export interface FloorFormat {
  discipline_id: number;
  pool_min: number;
  pool_max: number;
  /** null is "all" */
  advance: number | null;
  third_place: boolean;
  referees_pool: number;
  referees_elim: number;
  slot_pool_bout: number;
  slot_elim_bout: number;
  pause_between_pools: number;
  slot_team_match: number | null;
  points_pool: number | null;
  points_elim: number | null;
  /** the final's own, where it differs */
  points_final?: number | null;
  points_team_bout: number | null;
  /** the discipline whose pool results this one takes over */
  takes_pools_from: number | null;
}

export type FloorFormatOut = FloorFormat & { stored: boolean; missing: string[] };

export interface FloorOfficial {
  id: number | null;
  name: string;
  /** "Šermuje jako": with a link, the person's name is the official's */
  person_key: string | null;
  serves: Serves[];
  days: string[];
}

export type FloorOfficialOut = FloorOfficial & { link_lost: boolean };

export interface FloorParams {
  /** "Rezerva úseku": slack planned into each segment with items, percent */
  slack_percent: number;
  min_rest_minutes: number;
  /** "Střídat rozhodčí ve skupinách": each pool staffed anew, read only with
   *  "Plánovat rozhodčí" on */
  rotate_referees: boolean;
}

/** The plan's preferences, edited on the `plan` tab (spec floor-plan). */
export interface FloorPreferences {
  pool_size: "larger" | "smaller";
  club_weight: number;
  nationality_weight: number;
}

export interface FloorDiscipline {
  id: number;
  slug: string;
  name: string;
  kind: "individual" | "team";
  weapon?: string;
  team_min?: number | null;
  team_max?: number | null;
}

export interface FloorSetup {
  disciplines: FloorDiscipline[];
  persons: { key: string; name: string }[];
  scope: FloorScope;
  days: { stored: boolean; days: FloorDay[] };
  pistes: FloorPiste[];
  formats: FloorFormatOut[];
  officials: FloorOfficialOut[];
  params: FloorParams;
  preferences: FloorPreferences;
}

export interface FloorSummary {
  plan_published: boolean;
  badges: Record<string, boolean>;
  setup_missing: string[];
  /** false where floor Setup plans no schedule: no schedule panel then */
  plan_schedule?: boolean;
}

export interface FloorPerson {
  key: string;
  name: string;
  club: string | null;
  nationality: string | null;
  hr_id: number | null;
}

export interface FloorRoster {
  date: string;
  timezone: string;
  disciplines: (FloorDiscipline & { id: number })[];
  persons: FloorPerson[];
  individuals: {
    person: string;
    discipline: string;
    rating: number | null;
    rank: number | null;
    paid: boolean;
  }[];
  teams: {
    key: string;
    discipline: string;
    name: string;
    members: string[];
    paid: boolean;
    /** each member's [rating, rank], parallel to `members` */
    ratings: [number | null, number | null][];
  }[];
}

export type SetupSection =
  | "scope"
  | "days"
  | "pistes"
  | "formats"
  | "officials"
  | "params"
  | "preferences";

function base(slug: string): string {
  return `/api/tournaments/${slug}/floor`;
}

export const floorApi = {
  summary: (slug: string) => request<FloorSummary>(`${base(slug)}/summary`),
  setup: (slug: string) => request<FloorSetup>(`${base(slug)}/setup`),
  roster: (slug: string) => request<FloorRoster>(`${base(slug)}/roster`),
  save: (slug: string, section: SetupSection, body: unknown) =>
    request<void>(`${base(slug)}/setup/${section}`, {
      method: "PUT",
      body: JSON.stringify(body),
    }),
};

// ------------------------------------------------------------ the plan

export interface PlanChoice {
  discipline_id: number;
  /** 0 for a discipline that takes over: it has no pools */
  k: number;
  sizes: number[];
}

export interface PlanActivity {
  id: string;
  discipline_id: number;
  kind: "pool" | "bout";
  ordinal: number;
  round: number;
  piste_id: number;
  day: string;
  start: string;
  end: string;
  final: boolean;
  size: number;
  /** the skeleton segment and lane index it is placed in; absent in
   *  versions stored before them (design add-plan-workbench D7) */
  segment_id?: number | null;
  lane?: number | null;
}

/** Teammates who cannot be kept apart: the pools, the members of the largest
 *  team, and the most of one team who share a pool (spec floor-draw, A team is
 *  spread evenly over the pools). */
export interface Spread {
  pools: number;
  largest: number;
  most: number;
}

export interface PlanMetrics {
  last_end: Record<string, string>;
  exclusion_load: number;
  collisions: number;
  shortage: number;
  average_pool: number;
  reserve_used?: number[];
  /** each segment as planned, in order; none in a plan made before them */
  segments?: SegmentPlan[];
  /** twice the shortfalls plus the surpluses, minutes */
  deviation?: number;
  reserve_segments?: { piste_id: number; segment_id: number }[];
  /** the referees each day offers, which the plan was staffed from; none
   *  where officials are not planned */
  referees?: { day: string; available: number; main: number }[];
  /** the seats by name (spec floor-planner, What the variant carries) */
  reserve_places?: number;
  reserve_calls?: ReserveCall[];
  seated?: {
    segment_id: number;
    official_id: number;
    name: string;
    minutes: number;
    reserve?: boolean;
  }[];
  /** the highest share of a segment's span one official is seated, percent */
  max_load?: number;
  fence_waves?: { official_id: number; name: string; discipline_id: number; wave: number }[];
  fence_shortage?: { official_id: number; name: string; discipline_id: number }[];
  /** disciplines whose finals a lane places off a finals piste */
  finals_off?: { discipline_id: number; segment_id: number; segment: string }[];
  /** each finals referee's minutes before their discipline's final, and the pause */
  finals_rest?: {
    official_id: number;
    name: string;
    discipline_id: number;
    minutes: number;
    pause: number | null;
  }[];
  /** team disciplines given fewer pools than their largest lineup has members */
  spread?: (Spread & { discipline_id: number })[];
}

/** A reserve referee the variant calls for one block. */
export interface ReserveCall {
  official_id: number;
  name: string;
  discipline_id: number;
  day: string;
  start: string;
  end: string;
}

/** A segment as a variant plans it: its span, where its content ends, and its
 *  slack against "Rezerva úseku" (spec floor-planner). */
export interface SegmentPlan {
  segment_id: number | null;
  name: string;
  /** lane names of a split segment, in order */
  lanes: string[];
  has_items: boolean;
  day: string;
  start: string;
  end: string;
  content_end: string;
  shortfall: number;
  surplus: number;
  idle_before: number;
  bound: "fixed" | "max" | "window" | "day_end" | "min" | null;
}

/** Pools of `a` running beside `b`'s, which persons entered in both cannot
 *  fence: the waves of `a` that run in parallel (spec floor-planner). */
export interface Exclusion {
  a: number;
  b: number;
  parallel_waves: number[];
  shared: number;
  free_places: number;
}

export interface Variant {
  key: string;
  choices: PlanChoice[];
  metrics: PlanMetrics;
  exclusions?: Exclusion[];
  activities: PlanActivity[];
}

export interface Infeasible {
  reason: "structure" | "pin" | "rule" | "overrun";
  subject:
    | string
    | { kind: string; target: string; day?: string; k?: number }
    | { date: string | null; segment: string };
  minutes: number;
  detail: string;
  /** the segment's fixed length in minutes, where that is what it overran */
  fixed?: number | null;
  /** the place no referee could fill, where a variant would exist without
   *  counting them */
  short?: { discipline_id: number; date: string | null; at: string; main: boolean } | null;
}

export interface Variants {
  variants: Variant[];
  infeasible: Infeasible | null;
  capped: number[];
  empty: number[];
}

export interface StoredPlan {
  version: number;
  status: "working" | "published" | "history";
  created_at: string;
  choices: PlanChoice[];
  metrics: PlanMetrics;
  activities: PlanActivity[];
}

export interface Pin {
  id: number;
  /** "n" and "pools" are the gates' own: a closed discipline's N, and an
   *  announced draw's pool count */
  kind: "k" | "place" | "n" | "pools";
  target: string;
  value: Record<string, unknown>;
  gate: string | null;
}

export interface Change {
  activity: string;
  kind: "moved" | "added" | "removed";
  before: [number, string, string] | null;
  after: [number, string, string] | null;
}

export interface Sensitivity {
  thresholds: { discipline_id: number; below: number | null; above: number | null }[];
  days: {
    day: string;
    one_fewer: number | null;
    one_more: number | null;
    two_more: number | null;
    limit: "pistes" | "main" | "officials" | "none";
  }[];
  /** segments whose slack falls short of "Rezerva úseku" */
  critical?: SegmentPlan[];
}

export interface PlanState {
  working: StoredPlan | null;
  published: StoredPlan | null;
  history: number[];
  diff: Change[];
  pins: Pin[];
  obstacles: string[];
  sensitivity: Sensitivity | null;
  setup_missing: string[];
  /** what the day skeleton leaves incomplete, named beside its rows */
  skeleton_missing?: string[];
  /** discipline id → the pool counts the planner considers; absent for a
   *  discipline nobody has entered */
  pool_counts?: Record<string, number[]>;
}

export const planApi = {
  state: (slug: string) => request<PlanState>(`${base(slug)}/plan`),
  skeleton: (slug: string) => request<Skeleton>(`${base(slug)}/plan/skeleton`),
  saveSkeleton: (slug: string, draft: SkeletonIn) =>
    request<void>(`${base(slug)}/plan/skeleton`, { method: "PUT", body: JSON.stringify(draft) }),
  /** With a skeleton, it is saved first; a refused save plans nothing. */
  variants: (slug: string, skeleton?: SkeletonIn) =>
    request<Variants>(`${base(slug)}/plan/variants`, {
      method: "POST",
      ...(skeleton === undefined ? {} : { body: JSON.stringify({ skeleton }) }),
    }),
  choose: (slug: string, key: string) =>
    request<void>(`${base(slug)}/plan/choose`, { method: "POST", body: JSON.stringify({ key }) }),
  publish: (slug: string) => request<void>(`${base(slug)}/plan/publish`, { method: "POST" }),
  replan: (slug: string) => request<Variants>(`${base(slug)}/plan/replan`, { method: "POST" }),
  pin: (slug: string, pin: Omit<Pin, "id" | "gate" | "kind"> & { kind: "k" }) =>
    request<Pin>(`${base(slug)}/plan/pins`, { method: "POST", body: JSON.stringify(pin) }),
  unpin: (slug: string, id: number) =>
    request<void>(`${base(slug)}/plan/pins/${id}`, { method: "DELETE" }),
};

// ------------------------------------------------------------ check-in and today

export interface DeskEntry {
  entry_key: string;
  discipline_id: number;
  team: string | null;
  paid: boolean;
  withdrawn: boolean;
  /** False for a team's member outside its lineup for the day. */
  fielded: boolean;
  /** Who fences as things stand: arrived, fielded and not withdrawn while
   *  check-in is open, in the snapshot once it is closed. */
  enters: boolean;
}

export interface DeskPerson {
  key: string;
  name: string;
  club: string | null;
  nationality: string | null;
  local: boolean;
  arrived: boolean;
  entries: DeskEntry[];
}

export interface DeskDiscipline {
  id: number;
  slug: string;
  name: string;
  kind: "individual" | "team";
  team_min: number | null;
  team_max: number | null;
  closed: boolean;
  closed_at: string | null;
  entered: number;
  present: number;
  /** The same two in fencers: a team discipline's `entered` counts teams. */
  persons_entered: number;
  persons_arrived: number;
  n: number | null;
}

export interface DeskTeam {
  key: string;
  discipline_id: number;
  name: string;
  members: string[];
  lineup: string[];
  paid: boolean;
  present: boolean;
  short_by: number;
  withdrawn: boolean;
}

export interface Desk {
  persons: DeskPerson[];
  disciplines: DeskDiscipline[];
  teams: DeskTeam[];
}

export interface CloseImpact {
  n: number;
  n_pool: number;
  feasible: boolean;
  k: number | null;
  sizes: number[];
  published_k: number | null;
  range: number[] | null;
  day: string | null;
  end_change: number | null;
}

export interface Today {
  rows: {
    discipline_id: number;
    slug: string;
    name: string;
    steps: Record<string, string>;
    /** the discipline whose pools this one takes over */
    takes_pools_from?: number | null;
  }[];
  /** `pools`: the numbers of those it is about, where it is about some. */
  waiting: { tab: string; discipline: string | null; code: string; pools?: number[] }[];
}

const enc = encodeURIComponent;

export const checkinApi = {
  desk: (slug: string) => request<Desk>(`${base(slug)}/checkin`),
  arrive: (slug: string, key: string) =>
    request<void>(`${base(slug)}/checkin/arrivals`, {
      method: "POST",
      body: JSON.stringify({ person_key: key }),
    }),
  leave: (slug: string, key: string) =>
    request<void>(`${base(slug)}/checkin/arrivals/${enc(key)}`, { method: "DELETE" }),
  withdraw: (slug: string, entry: string) =>
    request<void>(`${base(slug)}/checkin/withdrawals`, {
      method: "POST",
      body: JSON.stringify({ entry_key: entry }),
    }),
  undoWithdrawal: (slug: string, entry: string) =>
    request<void>(`${base(slug)}/checkin/withdrawals/${enc(entry)}`, { method: "DELETE" }),
  impact: (slug: string, discipline: number) =>
    request<CloseImpact>(`${base(slug)}/checkin/${discipline}/close`),
  close: (slug: string, discipline: number) =>
    request<void>(`${base(slug)}/checkin/${discipline}/close`, { method: "POST" }),
  reopenPreview: (slug: string, discipline: number) =>
    request<{ invalidated: string[]; refusals: string[] }>(
      `${base(slug)}/checkin/${discipline}/reopen`,
    ),
  reopen: (slug: string, discipline: number) =>
    request<void>(`${base(slug)}/checkin/${discipline}/reopen`, { method: "POST" }),
  today: (slug: string) => request<Today>(`${base(slug)}/today`),
};

// ------------------------------------------------------------ pools and pistes

export type Outcome = "win" | "loss" | "draw" | "no";

export interface PoolBout {
  id: number;
  ordinal: number;
  a: string;
  b: string;
  score_a: number | null;
  score_b: number | null;
  outcome_a: Outcome | null;
  outcome_b: Outcome | null;
  note: string | null;
  recorded_by: string | null;
  version: number;
}

export interface DrawMember {
  key: string;
  seed: number;
  club: string | null;
  nationality: string | null;
  /** The team's name, in a team discipline. */
  team: string | null;
}

/** A bout as read from a photo of its sheet, and what makes it doubtful. */
export interface ReadBout {
  /** The bout's ordinal in its pool. */
  number: number;
  score_a: number | null;
  score_b: number | null;
  note: string | null;
  doubts: {
    code: "missing" | "unsure" | "names" | "table" | "target";
    /** What the sheet's table of scores says, for `table`. */
    score_a: number | null;
    score_b: number | null;
  }[];
}

/** What a photo of a pool's sheet gave, until an organizer confirms or
 *  discards it (spec floor-sheet-photo). */
export interface SheetReading {
  /** New with each photo; a save or a discard names the one it is about. */
  token: string;
  state: "reading" | "ready" | "failed";
  sent_at: string;
  bouts: ReadBout[];
}

export interface DrawPool {
  number: number;
  wave: number;
  piste_id: number | null;
  planned_start: string | null;
  members: DrawMember[];
  /** What heads each member's column on the paper sheet, in their order. */
  initials: string[];
  bouts: PoolBout[];
  reading?: SheetReading | null;
}

export interface DrawScore {
  snake: number;
  club: number;
  nationality: number;
  wave: number;
  total: number;
}

export interface StatsRow {
  key: string;
  v: number;
  m: number;
  vm: number;
  ts: number;
  tr: number;
  ind: number;
}

/** A team as the bracket would seed it: the average of the places given. */
export interface RankedTeam {
  key: string;
  figure: number;
  /** The best places, as many as a team has to have members at least. */
  places: number[];
  /** Everyone the team fields, by key. */
  members: string[];
}

/** A discipline that takes the pools over: how many of its own entrants
 *  advance, the most that can, and how many there are. */
export interface TakenBy {
  discipline_id: number;
  name: string;
  advance: number;
  most: number;
  total: number;
}

export interface PoolsView {
  state: "waiting" | "running" | "complete" | "closed";
  checkin_closed: boolean;
  names: Record<string, string>;
  draw: {
    /** null where teammates are kept apart, or no team fences */
    spread: Spread | null;
    score: DrawScore;
    /** The score of the pools as they were drawn. */
    drawn_score: DrawScore;
    /** Whether swaps left the pools other than they were drawn. */
    altered: boolean;
    announced_at: string | null;
    closed_at: string | null;
    pools: DrawPool[];
  } | null;
  standings?: {
    pools: { number: number; stats: StatsRow[] }[];
    ranking: StatsRow[];
    warnings: {
      pool: number | null;
      code: string;
      subject: string;
      expected: number;
      found: number;
    }[];
  };
  /** Who is marked "Nepokračuje": persons' keys, and teams'. */
  stopped?: string[];
  /** How many advance of those who continue; teams in a team discipline. */
  advance?: number;
  /** The most that can. */
  most?: number;
  /** Who else is seeded from these pools, in the order of the print. */
  taken_by?: TakenBy[];
  /** A team discipline's teams, in the order that seeds the bracket. */
  teams?: RankedTeam[];
  /** Who the ranking does not list yet, by key: bouts of theirs are waited
   *  for, or of too many of the team's members. */
  waiting?: { fencers: string[]; teams: string[] };
}

export interface ResultIn {
  score_a: number;
  score_b: number;
  outcome_a: Outcome;
  outcome_b: Outcome;
  note?: string | null;
  version: number;
}

const pools = (slug: string, discipline: number) => `${base(slug)}/pools/${discipline}`;

export const poolsApi = {
  view: (slug: string, discipline: number) => request<PoolsView>(pools(slug, discipline)),
  draw: (slug: string, discipline: number) =>
    request<void>(`${pools(slug, discipline)}/draw`, { method: "POST" }),
  swap: (slug: string, discipline: number, a: string, b: string) =>
    request<void>(`${pools(slug, discipline)}/swap`, {
      method: "POST",
      body: JSON.stringify({ a, b }),
    }),
  swapPools: (slug: string, discipline: number, a: number, b: number) =>
    request<void>(`${pools(slug, discipline)}/swap-pools`, {
      method: "POST",
      body: JSON.stringify({ a, b }),
    }),
  reset: (slug: string, discipline: number) =>
    request<void>(`${pools(slug, discipline)}/reset`, { method: "POST" }),
  announce: (slug: string, discipline: number) =>
    request<void>(`${pools(slug, discipline)}/announce`, { method: "POST" }),
  reopenPreview: (slug: string, discipline: number) =>
    request<{ invalidated: string[]; refusals: string[] }>(`${pools(slug, discipline)}/reopen`),
  reopen: (slug: string, discipline: number) =>
    request<void>(`${pools(slug, discipline)}/reopen`, { method: "POST" }),
  record: (slug: string, bout: number, result: ResultIn) =>
    request<void>(`${base(slug)}/pools/bouts/${bout}`, {
      method: "PUT",
      body: JSON.stringify(result),
    }),
  /** A whole sheet at once; naming a photo's reading confirms it. */
  transcribe: (
    slug: string,
    discipline: number,
    bouts: (ResultIn & { id: number })[],
    reading?: string,
  ) =>
    request<void>(`${pools(slug, discipline)}/sheet`, {
      method: "PUT",
      body: JSON.stringify({ bouts, reading }),
    }),
  discardReading: (slug: string, discipline: number, token: string) =>
    request<void>(`${pools(slug, discipline)}/readings/${encodeURIComponent(token)}`, {
      method: "DELETE",
    }),
  stop: (slug: string, discipline: number, key: string) =>
    request<void>(`${pools(slug, discipline)}/stopped/${encodeURIComponent(key)}`, {
      method: "PUT",
    }),
  resume: (slug: string, discipline: number, key: string) =>
    request<void>(`${pools(slug, discipline)}/stopped/${encodeURIComponent(key)}`, {
      method: "DELETE",
    }),
  /** How many advance, in the format of the discipline named. */
  setAdvance: (slug: string, discipline: number, advance: number) =>
    request<void>(`${pools(slug, discipline)}/advance`, {
      method: "PUT",
      body: JSON.stringify({ advance }),
    }),
  close: (slug: string, discipline: number) =>
    request<void>(`${pools(slug, discipline)}/close`, { method: "POST" }),
  reopenPools: (slug: string, discipline: number) =>
    request<void>(`${pools(slug, discipline)}/reopen-pools`, { method: "POST" }),
  sheetsUrl: (slug: string, discipline: number) => `${pools(slug, discipline)}/sheets`,
  sheetUrl: (slug: string, discipline: number, number: number) =>
    `${pools(slug, discipline)}/sheets/${number}`,
  rankingUrl: (slug: string, discipline: number) => `${pools(slug, discipline)}/ranking.pdf`,
};

// ------------------------------------------------------------ the bracket

/** An elimination bout once both its fencers are known. */
export interface BracketBout {
  id: number;
  version: number;
  score_a: number | null;
  score_b: number | null;
  /** null until the bout is recorded; the score is optional */
  outcome_a: Outcome | null;
  outcome_b: Outcome | null;
  note: string | null;
}

/** Who stands on a side, or the bout whose winner or loser it waits for. */
export interface BracketSide {
  key: string | null;
  seed: number | null;
  waits: { round: number; number: number; loser: boolean } | null;
}

export interface BracketMatch {
  /** 0 is the first round */
  round: number;
  /** the place in the round, those with a bye counted too */
  position: number;
  /** the number among the bouts fenced in the round */
  number: number;
  third: boolean;
  a: BracketSide;
  b: BracketSide;
  piste_id: number | null;
  starts_at: string | null;
  bout: BracketBout | null;
}

export interface BracketShape {
  size: number;
  advancing: number;
  third_place: boolean;
  /** every bout of the bracket, whatever its state */
  matches: BracketMatch[];
}

export interface BracketView {
  state: "waiting" | "seeded" | "running" | "closed";
  pools_closed: boolean;
  /** the discipline whose pools this one takes over: it waits on them */
  source?: number | null;
  names: Record<string, string>;
  /** `unplaced`: whom the source's ranking does not place, seeded below the
   *  rest */
  proposal: (BracketShape & { unplaced?: string[] }) | null;
  bracket: (BracketShape & { closed_at: string | null }) | null;
}

/** The outcomes say who won. The scores are both given or neither. */
export interface EliminationResult {
  score_a: number | null;
  score_b: number | null;
  outcome_a: Outcome;
  outcome_b: Outcome;
  note: string | null;
  version: number;
}

const brackets = (slug: string, discipline: number) => `${base(slug)}/bracket/${discipline}`;

export const bracketApi = {
  view: (slug: string, discipline: number) => request<BracketView>(brackets(slug, discipline)),
  confirm: (slug: string, discipline: number) =>
    request<void>(`${brackets(slug, discipline)}/confirm`, { method: "POST" }),
  reopen: (slug: string, discipline: number) =>
    request<void>(`${brackets(slug, discipline)}/reopen`, { method: "POST" }),
  /** Both answer the bracket as it then stands. */
  record: (slug: string, discipline: number, bout: number, result: EliminationResult) =>
    request<BracketView>(`${brackets(slug, discipline)}/bouts/${bout}`, {
      method: "PUT",
      body: JSON.stringify(result),
    }),
  deleteResult: (slug: string, discipline: number, bout: number, version: number) =>
    request<BracketView>(`${brackets(slug, discipline)}/bouts/${bout}/result?version=${version}`, {
      method: "DELETE",
    }),
  sheetUrl: (slug: string, discipline: number) => `${brackets(slug, discipline)}/sheet`,
};

// ------------------------------------------------------------ officials on blocks

export interface Seat {
  id: number;
  role: string;
  /** slot 0 is the block's main place */
  slot: number;
  official_id: number | null;
  name: string | null;
  pinned: boolean;
  main_place?: boolean;
  /** the official serves the block's discipline as reserve */
  reserve?: boolean;
  /** the official is a main referee */
  main?: boolean;
}

export interface AssignmentBlock {
  key: string;
  discipline_id: number;
  piste_id: number;
  day: string;
  start: string;
  end: string;
  activities: string[];
  stage?: "pool" | "elim";
  /** planned seats no longer held by their planned official, with the rule
   *  that took them, or "changed" where the organizer did */
  lost?: { slot: number; official_id: number; name: string; rule: string }[];
  seats: Seat[];
}

export interface Assignments {
  published: boolean;
  blocks: AssignmentBlock[];
  unmatched: { id: number; block: string; role: string; name: string | null }[];
  conflicts: { block: string; official_id: number; club: string }[];
}

export const officialsApi = {
  view: (slug: string) => request<Assignments>(`${base(slug)}/officials`),
  run: (slug: string) => request<void>(`${base(slug)}/officials/run`, { method: "POST" }),
  seat: (slug: string, seat: number, official: number | null, pinned: boolean) =>
    request<void>(`${base(slug)}/officials/seats/${seat}`, {
      method: "PUT",
      body: JSON.stringify({ official_id: official, pinned }),
    }),
  printUrl: (slug: string, kind: "official" | "piste", id: number) =>
    `${base(slug)}/officials/print/${kind}/${id}`,
};

// ------------------------------------------------------------ results and the public floor

export interface StandingRow {
  place: number;
  key?: string;
  name: string;
  club: string | null;
  nationality: string | null;
}

export interface DisciplineResults {
  discipline_id: number;
  slug: string;
  name: string;
  standing: StandingRow[] | null;
}

export const resultsApi = {
  list: (slug: string) => request<DisciplineResults[]>(`${base(slug)}/results`),
  exportUrl: (slug: string, discipline: number, fmt: "csv" | "pdf") =>
    `${base(slug)}/results/${discipline}/${fmt}`,
};

export interface ProgramItem {
  kind: "pool" | "bout";
  round: number;
  ordinal: number;
  final: boolean;
  day: string;
  start: string;
  end: string;
  piste: string;
}

/** The published program: each day's segments with their planned starts,
 *  and by discipline its pools' and rounds' times (spec floor-public). */
export interface PublicProgramData {
  segments: { day: string; start: string; name: string }[];
  disciplines: { discipline: string; slug: string; items: ProgramItem[] }[];
}

export const publicFloorApi = {
  summary: (slug: string) => request<{ program: boolean }>(`${base(slug)}/public`),
  program: (slug: string) => request<PublicProgramData>(`${base(slug)}/public/program`),
  itinerary: (slug: string) =>
    request<
      {
        discipline: string;
        kind: "pool" | "bout";
        number: number;
        piste: string;
        day: string;
        start: string;
      }[]
    >(`${base(slug)}/public/itinerary`),
};

/** One person's cells on the Data sheet (spec floor-data). */
export interface SheetPerson {
  person: string;
  entry_key: string;
  name: string;
  club: string | null;
  nationality: string | null;
  hr_id: number | null;
  rating: number | null;
  rank: number | null;
  /** a floor-only person */
  local: boolean;
  /** the cells corrected by hand */
  edited: string[];
}

export interface SheetRow extends SheetPerson {
  paid: boolean | null;
  withdrawn: boolean;
  added: boolean;
}

export interface SheetTeam {
  key: string;
  name: string;
  paid: boolean | null;
  withdrawn: boolean;
  added: boolean;
  /** an office team's name corrected on the sheet */
  renamed: boolean;
  members: SheetPerson[];
}

export interface DataSheet {
  discipline: FloorDiscipline & { id: number };
  /** set once the discipline's check-in closed: the rows are the snapshot */
  closed_at: string | null;
  fetched_at: string | null;
  missing: number;
  count: number;
  rows: SheetRow[];
  teams: SheetTeam[];
  persons: { key: string; name: string; club: string | null }[];
}

export interface NewSheetPerson {
  name: string;
  club?: string | null;
  nationality?: string | null;
  hr_id?: number | null;
}

export type SheetMember = { person_key: string } | { person: NewSheetPerson };

export const sheetApi = {
  view: (slug: string, discipline: number) =>
    request<DataSheet>(`${base(slug)}/sheet/${discipline}`),
  cell: (slug: string, subject: string, field: string, value: string | number | null) =>
    request<void>(`${base(slug)}/sheet/cells`, {
      method: "PUT",
      body: JSON.stringify({ subject, field, value }),
    }),
  addEntry: (slug: string, discipline: number, member: SheetMember) =>
    request<{ key: string }>(`${base(slug)}/sheet/${discipline}/entries`, {
      method: "POST",
      body: JSON.stringify(member),
    }),
  removeEntry: (slug: string, discipline: number, person: string) =>
    request<void>(`${base(slug)}/sheet/${discipline}/entries/${enc(person)}`, {
      method: "DELETE",
    }),
  addTeam: (slug: string, discipline: number, name: string, members: SheetMember[]) =>
    request<{ key: string }>(`${base(slug)}/sheet/${discipline}/teams`, {
      method: "POST",
      body: JSON.stringify({ name, members }),
    }),
  editTeam: (
    slug: string,
    discipline: number,
    team: string,
    name: string,
    members: SheetMember[],
  ) =>
    request<void>(`${base(slug)}/sheet/${discipline}/teams/${enc(team)}`, {
      method: "PUT",
      body: JSON.stringify({ name, members }),
    }),
  removeTeam: (slug: string, discipline: number, team: string) =>
    request<void>(`${base(slug)}/sheet/${discipline}/teams/${enc(team)}`, { method: "DELETE" }),
  refresh: (slug: string, discipline: number) =>
    request<{ ratings: number; fencers: number }>(`${base(slug)}/sheet/${discipline}/ratings`, {
      method: "POST",
    }),
};

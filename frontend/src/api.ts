const TOKEN_KEY = "hema_squire_token";

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function setToken(token: string | null) {
  if (token === null) localStorage.removeItem(TOKEN_KEY);
  else localStorage.setItem(TOKEN_KEY, token);
}

export class ApiError extends Error {
  constructor(
    public status: number,
    public detail: unknown,
  ) {
    super(`API ${status}`);
  }
}

/** The details the server gives a credential it will not accept, as opposed
 *  to a 401 about something else — a wrong password at sign-in. */
const REJECTED_CREDENTIAL = new Set(["invalid_token", "unknown_account"]);

/** Whether a failure is the server refusing the held credential. A caller
 *  that treats a failure as "nothing to show" skips this one: the credential
 *  is discarded as the error is raised, and the reads re-run anonymously
 *  once the session notices. */
export function isRejectedCredential(err: unknown): boolean {
  return (
    err instanceof ApiError &&
    err.status === 401 &&
    typeof err.detail === "string" &&
    REJECTED_CREDENTIAL.has(err.detail)
  );
}

let credentialRejected: () => void = () => {};

/** What to do once a held credential has been refused and discarded — the
 *  session module's notification, registered from there because it imports
 *  this one and not the other way round. */
export function onCredentialRejected(handler: () => void): void {
  credentialRejected = handler;
}

/** The error a failed response is raised as. A refused credential is dropped
 *  here, once for every call: a stored token outlives its two weeks, and the
 *  public reads refuse it rather than answer as anonymous (spec
 *  `public-browsing`), so a screen that kept it would show every list empty
 *  until the visitor signed out by hand. Only the token the request carried
 *  is dropped — one written by a sign-in meanwhile is not the one refused. */
async function refusal(response: Response, sent: string | null): Promise<ApiError> {
  let detail: unknown = null;
  try {
    detail = (await response.json()).detail;
  } catch {
    /* non-JSON error body */
  }
  const error = new ApiError(response.status, detail);
  if (sent !== null && isRejectedCredential(error) && getToken() === sent) {
    setToken(null);
    credentialRejected();
  }
  return error;
}

/** A multipart upload. Its own function rather than an option on `request`,
 *  which sets a JSON content type the browser must choose itself for a
 *  FormData body — the boundary is the browser's to write. */
export async function upload<T>(
  path: string,
  file: File,
  fields: Record<string, string> = {},
): Promise<T> {
  const body = new FormData();
  body.append("file", file);
  for (const [name, value] of Object.entries(fields)) body.append(name, value);
  const token = getToken();
  const response = await fetch(path, {
    method: "POST",
    headers: token ? { Authorization: `Bearer ${token}` } : {},
    body,
  });
  if (!response.ok) throw await refusal(response, token);
  return response.json();
}

export type FencingTimeWeapon = "Epee" | "Foil" | "Saber";

/** A discipline a Fencing Time file can hold, with the weapon offered for it. */
export interface FencingTimeEvent {
  slug: string;
  name: string;
  weapon: FencingTimeWeapon;
}

/** A POST answered by a file rather than JSON: the body goes as JSON, the
 *  answer comes back as a Blob for the caller to offer as a download. */
export async function requestBlob(path: string, body: unknown): Promise<Blob> {
  const token = getToken();
  const response = await fetch(path, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    body: JSON.stringify(body),
  });
  if (!response.ok) throw await refusal(response, token);
  return response.blob();
}

/** An image sent as a form upload — the logo or the cover photo — answered
 *  by the tournament as it now stands. */
async function uploadImage(path: string, file: File): Promise<TournamentDetail> {
  const body = new FormData();
  body.append("file", file);
  const token = getToken();
  const response = await fetch(path, {
    method: "POST",
    headers: token ? { Authorization: `Bearer ${token}` } : {},
    body,
  });
  if (!response.ok) throw await refusal(response, token);
  return response.json();
}

export async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getToken();
  const response = await fetch(path, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...options.headers,
    },
  });
  if (!response.ok) throw await refusal(response, token);
  if (response.status === 204) return undefined as T;
  return response.json();
}

/** A guest registration's manage key, where the request manages one; absent
 *  or null, the `my-registration` calls answer for the signed-in account. */
export type ManageKey = string | null;

/** The header a manage key travels in. Never a query parameter: a key in a
 *  request line would land in every access log (spec routing). */
function managing(key: ManageKey | undefined): Record<string, string> {
  return key ? { "X-Manage-Key": key } : {};
}

/** Who a guest is: the account form's fields without a password (spec
 *  `guest-registration`). Held by the page until the checklist is submitted. */
export interface GuestIdentity {
  email: string;
  display_name: string;
  hr_id?: number;
  /** an alpha-2 code; null states none, even against a confirmed profile */
  nationality: string | null;
  club: string | null;
  language: string;
}

/** The four features that make up a tournament's mode. Easy mode is the
 *  absence of all four, advanced mode at least one — there is no separately
 *  stored mode value, so the name a tournament is given and the sections its
 *  console offers can never disagree (design tournament-modes D2). */
/** What the server says after a feed token is recorded or removed — never the
 *  token. `verified: false` means the bank could not be reached to check it,
 *  not that it was refused; a refusal is an error, not this. */
export interface FioTokenState {
  configured: boolean;
  verified: boolean;
}

/** Where replies to a tournament's messages go (spec
 *  `tournament-contact-email`). `email` is the address in force, `pending` one
 *  that its mailbox has not confirmed yet. */
export interface ContactEmail {
  email: string | null;
  /** The owner's account address rather than one that was set. */
  is_default: boolean;
  pending: string | null;
}

/** What a contact address link would set, and on which tournament. */
export interface ContactEmailLink {
  email: string;
  tournament: string;
}

/** One team a registration entered, as the Mail phase names it. */
export interface MailTeam {
  name: string;
  discipline: string;
}

/** A registration in the Mail phase's list, or a manual tournament's row (spec
 *  `mail-console`). */
export interface MailRow {
  id: string;
  registration_id: number | null;
  name: string | null;
  /** False where the holder entered teams alone, whose name then leads. */
  fights: boolean;
  teams: MailTeam[];
  /** Seated and queued alike. */
  disciplines: string[];
  email: string | null;
  live: boolean;
}

/** A message sent about a registration. `sent` says that the mail server
 *  accepted it, which is all Squire knows. */
export interface MailMessage {
  id: number;
  /** Null once the registration was removed with its import. */
  registration_id: number | null;
  recipient: string;
  subject: string;
  created_at: string;
  sent_at: string | null;
  failed_at: string | null;
  state: "waiting" | "sent" | "failed";
  last_error: string | null;
}

export interface MailMessageText extends MailMessage {
  text: string;
  /** Names alone. */
  attachments: string[];
}

export interface Mail {
  rows: MailRow[];
  /** Newest first. */
  messages: MailMessage[];
}

export interface TournamentFlags {
  /** Disciplines specify where and when they occur. */
  feature_schedule: boolean;
  /** Squire handles payment processing: the only feature that changes what
   *  the system does rather than which controls Setup offers (D5). */
  feature_payments: boolean;
  feature_teams: boolean;
  feature_extras: boolean;
  /** Whether the disciplines' qualification conditions are in force. The one
   *  feature that changes what a fencer reads: off, the conditions are kept
   *  and shown to nobody (spec tournament-features). */
  feature_qualification: boolean;
}

/** Who keeps a tournament's list of entrants.
 *
 *  A different axis from the four features above, and deliberately not a fifth
 *  one: those decide which advanced surfaces the console offers, and rest on
 *  the rule that turning one off hides settings without changing what a fencer
 *  experiences. This closes the registration form outright and takes the
 *  tournament out of the scheduler (design add-registrations-kept-by D1). */
export type RegistrationsKeptBy = "squire" | "organizer";

export const KEPT_BY_VALUES = [
  "squire",
  "organizer",
] as const satisfies readonly RegistrationsKeptBy[];

/** The four features, in the order the settings surface lists them. Payments
 *  is deliberately absent: it suspends machinery rather than hiding controls,
 *  and stands beside the tournament's mode (spec tournament-features,
 *  payments). Anything iterating "the features" iterates these four; a caller
 *  that also wants payments reads `feature_payments` by name, so that no list
 *  quietly puts them back in one category. */
export const TOURNAMENT_FEATURES = [
  "feature_schedule",
  "feature_teams",
  "feature_extras",
  "feature_qualification",
] as const satisfies readonly (keyof TournamentFlags)[];

/** The four pastel tints a tournament's cover may wear (spec fencer-home);
 *  red only where the organizer chose it. */
export type CoverTint = "blue" | "green" | "yellow" | "red";

/** What the organizer may choose the cover to stand on: a tint, or the
 *  tournament's cover photo while one is stored (spec tournament-admin, The
 *  organizer chooses the cover ground). */
export type CoverGround = CoverTint | "photo";

export interface Tournament extends TournamentFlags {
  slug: string;
  /** No discipline of either kind (spec `discipline-less-events`). */
  is_event: boolean;
  display_name: string;
  subtitle: string | null;
  /** The organizer's override for the plate's monogram; null derives it. */
  short_code: string | null;
  has_logo: boolean;
  /** The logo's hue band, choosing the cover tint; null without a logo or
   *  for an achromatic one. */
  logo_tint: "blue" | "green" | "warm" | null;
  /** The cover ground the organizer chose, winning over the logo's band; null
   *  follows the logo. */
  cover_tint: CoverGround | null;
  has_cover_photo: boolean;
  date: string;
  language: string;
  owner_id: number | null;
  cancelled_at: string | null;
  /** Null means draft: invisible to fencers, closed to registration. Set
   *  once, for good, by the publish action — never cleared. */
  published_at: string | null;
}

/** Public URL of a tournament logo (unauthenticated, so it works in <img>). */
export function logoUrl(slug: string): string {
  return `/api/tournaments/${slug}/logo`;
}

/** Public URL of a tournament's cover photo, readable as its logo is. */
export function coverPhotoUrl(slug: string): string {
  return `/api/tournaments/${slug}/cover-photo`;
}

/** A tournament's local currency; amounts are whole units of it. */
export type Currency = "CZK" | "EUR";

/** The three currency modes a tournament can be in (design Decision 2). */
export type CurrencyMode = "local" | "local_eur" | "eur";

export type Role = "fencer" | "organizer" | "admin";

/** A personal access token's reach in one area (spec `api-tokens`). An area
 *  the token may not touch has no grant; `write` includes `read`. */
export type TokenArea = "setup" | "data";
export type TokenLevel = "read" | "write";
/** A level as the creation form states it: `off` is no grant. */
export type TokenLevelChoice = "off" | TokenLevel;

export interface ApiTokenGrant {
  area: TokenArea;
  level: TokenLevel;
  /** null: every tournament the account can open in the console */
  tournament: string | null;
}

/** One write made with a token: the route's template, never its values. */
export interface ApiTokenActivity {
  id: number;
  tournament: string | null;
  method: string;
  path: string;
  status: number;
  at: string;
}

export interface ApiToken {
  id: number;
  name: string;
  /** the token's last four characters; the token itself is never sent again */
  hint: string;
  grants: ApiTokenGrant[];
  created_at: string;
  expires_at: string;
  last_used_at: string | null;
  revoked_at: string | null;
  /** why it no longer works; null while it does */
  ended: "revoked" | "expired" | "signed_out" | null;
  /** the newest writes, and how many there are in all */
  activity: ApiTokenActivity[];
  activity_count: number;
}

export interface NewApiToken {
  name: string;
  validity_days: number;
  setup: TokenLevelChoice;
  data: TokenLevelChoice;
  password: string;
}

export interface Account {
  id: number;
  email: string;
  display_name: string;
  hr_id: number | null;
  nationality: string | null;
  /** the country `nationality` names, as its alpha-2 code, whatever spelling
   *  it is stored in; null where none can be read */
  country: string | null;
  club: string | null;
  language: string;
  role: Role;
  is_deployment_owner: boolean;
  /** How many tournaments this account may open the console of. The account
   *  menu asks only whether there are any, and asks it on every signed-in
   *  page, so the answer rides on the account rather than on a listing. */
  organized_count: number;
  /** Whether the account owns a tournament and has not accepted the current
   *  organizer data terms; the console asks first (spec `privacy`). */
  organizer_terms_due: boolean;
  /** The organizer data terms last accepted, and when; null before any. */
  organizer_terms_version: string | null;
  organizer_terms_accepted_at: string | null;
  /** When a requested deletion takes effect; null without one (spec
   *  `account-deletion`). */
  deletion_effective_at: string | null;
  /** Whether the Profile page offers the API tab: the organizer role, a seat
   *  on a console team, or a token still held (spec `profile-page`). */
  api_tab: boolean;
}

export type DeletionBlockerKind = "owner" | "last_admin" | "deployment_owner";

export interface DeletionBlocker {
  kind: DeletionBlockerKind;
  /** the tournaments to hand over first, for an owner */
  tournaments: string[];
}

/** What deleting the account would do, stated before it is asked for. */
export interface DeletionImpact {
  cancelled: {
    tournament: string;
    tournament_date: string;
    variable_symbol: number | null;
    credited: { amount_cents: number; currency: string }[];
  }[];
  held_rosters: number;
  blockers: DeletionBlocker[];
}

/** A deletion past its seven days that a blocker holds back. */
export interface AdminDeferredDeletion {
  fencer_id: number;
  display_name: string;
  email: string | null;
  requested_at: string;
  blockers: DeletionBlocker[];
}

export type PleaState = "pending" | "granted" | "denied" | "cancelled" | null;

export interface Plea {
  state: PleaState;
  message: string | null;
  created_at: string | null;
  decided_at: string | null;
}

export interface TeamMember {
  fencer_id: number;
  email: string;
  display_name: string;
}

export interface AdminAccount {
  id: number;
  /** null for a record an organizer enrolled without an address */
  email: string | null;
  display_name: string;
  role: Role;
  hr_id: number | null;
  created_at: string;
  is_deployment_owner: boolean;
  has_pending_plea: boolean;
  hr_shared: boolean;
  /** a former account: no address, no login (spec `account-deletion`) */
  deleted: boolean;
}

export type AdminTournamentState = "draft" | "published" | "cancelled";

/** One row of the admin panel's tournaments tab; `credited` is the live credit
 *  per currency, in cents, which the delete confirmation states. */
export interface AdminTournament {
  slug: string;
  display_name: string;
  date: string;
  state: AdminTournamentState;
  owner: { id: number; display_name: string; email: string | null } | null;
  registration_count: number;
  credited: { currency: Currency; amount_cents: number }[];
}

export interface PleaQueueItem {
  id: number;
  fencer_id: number;
  email: string;
  display_name: string;
  message: string | null;
  created_at: string;
}

/** Individual is the default and behaves exactly as before team disciplines
 *  existed; for a team discipline, capacity counts teams and fee is per team
 *  (design team-disciplines D2). */
export type DisciplineKind = "individual" | "team";

/** What a qualification condition measures (spec qualification-criteria). */
export type CriterionKind = "hr_rating" | "hr_rank" | "text";

/** A HEMA Ratings condition's bound, half-open and named by what it means for
 *  either metric: `reaches` is a rating of at least X or a rank in the top X,
 *  `short_of` a rating below X or a rank outside the top X. */
export type CriterionBound = "reaches" | "short_of";

/** One qualification condition of a discipline. A HEMA Ratings condition
 *  carries a bound and a whole threshold and no text; free text the reverse. */
export interface Criterion {
  kind: CriterionKind;
  bound: CriterionBound | null;
  threshold: number | null;
  text: string | null;
}

/** Gender stays a closed set: Open, Women, Men (design discipline-identity D4). */
export type DisciplineGender = "" | "W" | "M";
/** Material stays a closed set: Steel, Plastic (design discipline-identity D4). */
export type DisciplineMaterial = "" | "Plastic";

export interface Discipline {
  /** Identity: unique within the tournament, generated or overridden, frozen
   *  once referenced (design discipline-identity). Never shown to fencers. */
  slug: string;
  name: string;
  /** Display order among the tournament's disciplines; organizer-set via the
   *  Setup table's up arrow. */
  ordinal: number;
  /** The five taxonomy weapons are offered as suggestions; any weapon is
   *  accepted (design discipline-identity D4). */
  weapon: string;
  gender: DisciplineGender;
  material: DisciplineMaterial;
  kind: DisciplineKind;
  /** Roster bounds; present only when kind is "team". */
  team_min: number | null;
  team_max: number | null;
  capacity: number;
  fee: number | null;
  fee_early: number | null;
  /** EUR prices, authoritative and independent of fee/fee_early — filled
   *  only in local + EUR mode, never computed from the local price. */
  fee_eur: number | null;
  fee_early_eur: number | null;
  schedule_when: string | null;
  schedule_where: string | null;
  ruleset: string | null;
  /** Whether slug, classification, and kind are frozen — derived from
   *  whether any entry or team references the discipline, not from occupied
   *  seats (design discipline-identity-modal D6). The name is never covered. */
  identity_frozen: boolean;
  /** The qualification conditions in force, in order: empty while the
   *  tournament's feature is off, so a reader never decides what not to show
   *  (design add-qualification-criteria D4). */
  qualification: Criterion[];
  /** The HEMA Ratings category the discipline's code resolves to, which the
   *  qualification dialog names. Console only: the public detail withholds the
   *  category map and does not carry it. */
  hr_category?: string | null;
}

/** Editable discipline payload (Setup add/patch). */
export interface DisciplineInput {
  /** Omitted on creation to let the server generate one from the
   *  classification (design discipline-identity D3). */
  slug?: string | null;
  name?: string | null;
  ordinal?: number | null;
  weapon: string;
  gender: DisciplineGender;
  material: DisciplineMaterial;
  kind: DisciplineKind;
  team_min?: number | null;
  team_max?: number | null;
  capacity: number;
  fee: number | null;
  fee_eur?: number | null;
  schedule_when?: string | null;
  schedule_where?: string | null;
  ruleset?: string | null;
  /** Omitted leaves the stored conditions untouched; a list replaces them
   *  whole, in its order. Sent only when the qualification dialog changed it. */
  qualification?: Criterion[];
}

export type ExtraCategory =
  | "seminar"
  | "rental"
  | "afterparty"
  | "merch"
  | "other_action"
  | "other_item";

/** Editable extra-item payload (Setup add/patch). */
export interface ExtraItemInput {
  name: string;
  category: ExtraCategory;
  price: number;
  /** EUR price, authoritative and independent of `price` — filled only in
   *  local + EUR mode. */
  price_eur?: number | null;
  max_qty: number;
  /** Pieces across all registrations; null is unlimited. */
  capacity?: number | null;
  /** Whether the public entrants name who takes it; without effect outside
   *  seminars and other program. */
  public_roster?: boolean;
  schedule_when?: string | null;
  schedule_where?: string | null;
  remark?: string | null;
  /** Label of the single option the fencer answers on selection ("size"). */
  option_label?: string | null;
  /** Allowed answers; empty means the option is free text. */
  option_choices?: string[];
}

export interface ExtraItem {
  id: number;
  name: string;
  category: ExtraCategory;
  price: number;
  price_eur: number | null;
  max_qty: number;
  /** Pieces across all registrations; null is unlimited. */
  capacity: number | null;
  /** Whether the public entrants name who takes it; without effect outside
   *  seminars and other program (`hasPublicRoster`). */
  public_roster: boolean;
  schedule_when: string | null;
  schedule_where: string | null;
  remark: string | null;
  option_label: string | null;
  option_choices: string[];
}

export type DiscountCategory = "discipline" | ExtraCategory;

export interface DiscountCondition {
  kind: "discipline_count" | "early";
  count?: number | null;
  until?: string | null;
}

export interface DiscountEffect {
  kind: "fixed" | "percent";
  value: number;
  /** The EUR amount of a fixed discount — a price decision like any other,
   *  filled only in local + EUR mode. Percent effects carry no second value. */
  value_eur?: number | null;
}

export interface Discount {
  name: string;
  condition: DiscountCondition;
  effect: DiscountEffect;
  scope: DiscountCategory[];
}

export interface Organizer {
  name: string;
  link: string | null;
}

/** Values the signed-in account has used on its own earlier tournaments, offered
 *  back on the three Setup fields that recall them. Derived per request from
 *  those tournaments — nothing is stored, so a value corrected at its source
 *  stops being offered. Empty lists mean an organizer with no history yet, which
 *  renders no affordance at all. */
export interface SetupSuggestions {
  cities: string[];
  addresses: string[];
  bank_accounts: string[];
  bank_account_holders: string[];
  /** Each recalled account's holder, filled into an empty holder field when
   *  that account is chosen. */
  holder_by_account: Record<string, string>;
  // name and link travel together: choosing a remembered club fills both
  organizers: Organizer[];
}

/** How a seat is held until the seating deadline. `immediate` is what every
 *  tournament created before the mode existed does. */
export type PaymentMode = "immediate" | "deposit" | "reservation";

/** Two individual disciplines, by slug (spec discipline-exclusivity). */
export type ExclusivePair = [string, string];

/** How many live registrations hold both disciplines of a pair. */
export interface PairHeld {
  a: string;
  b: string;
  count: number;
}

export interface TournamentDetail extends Tournament {
  payment_mode: PaymentMode;
  /** Substitutes who pay take free places by themselves (spec
   *  `tournament-admin`); off by default. */
  queue_payment_seats: boolean;
  /** Whether a Fio API token is on file, so the bank can be polled at all.
   *  Never the token itself — the console needs only this. */
  fio_token_configured: boolean;
  /** False where a token is on file but this deployment's key no longer opens
   *  it; it has to be entered again (spec tournament-admin). */
  fio_token_readable: boolean;
  /** The date seating settles — a soft boundary inside registration_closes,
   *  not the hard close. Unset it resolves to the registration close, which
   *  itself resolves to the tournament date. */
  seating_deadline: string | null;
  /** Set once seating has settled, by the deadline or by the organizer;
   *  settlement never runs twice. */
  seating_settled_at: string | null;
  /** Flat deposit owed at registration in deposit mode, with its independent
   *  EUR counterpart — never derived from it (design D4). */
  deposit_amount: number | null;
  deposit_amount_eur: number | null;
  reservation_validity_days: number;
  reminder_day: number;
  amount_tolerance_percent: number;
  refundable_until: string | null;
  bank_account: string | null;
  /** The account's holder as the bank knows it; a EUR payment code names it. */
  bank_account_holder: string | null;
  expiry_grace_hours: number;
  output_sheet_url: string | null;
  early_bird_until: string | null;
  weapon_rental_fee: number;
  weapon_rental_fee_early: number | null;
  afterparty_fee: number;
  afterparty_fee_early: number | null;
  city: string | null;
  address: string | null;
  description: string | null;
  qualification_open: boolean;
  qualification_criteria: string | null;
  registration_instructions: string | null;
  local_currency: Currency;
  eur_payments_enabled: boolean;
  /** Local-currency units per 1 EUR; a Setup convenience for recalculate-
   *  missing only, never required and never read outside Setup. */
  eur_rate: string | null;
  organizers: Organizer[];
  registration_opens: string | null;
  /** The wall clock registration opens on `registration_opens`, read in
   *  `timezone`. Null means the start of that local day. */
  registration_opens_time: string | null;
  /** The tournament's own zone as an IANA identifier; every date and time on
   *  its timeline is read in it. */
  timezone: string;
  /** The opening moment resolved to an absolute instant — null when no
   *  opening date is set. Derived by the server so no client resolves this
   *  tournament's daylight-saving rules itself (design D6). */
  registration_opens_at: string | null;
  /** This response's own instant, for measuring the device clock against the
   *  server's rather than counting down on a clock that may be wrong. */
  server_time: string;
  registration_closes: string | null;
  /** Unset means "same window as registration" (Decision 4). */
  amendments_close: string | null;
  /** Checks, never enforces; meaningful only with a team discipline (design
   *  team-disciplines D7). Independent of registration/amendment windows. */
  team_composition_deadline: string | null;
  discounts: Discount[];
  /** Whether a usable discount code exists; nothing about any of them. */
  accepts_discount_codes: boolean;
  extra_items: ExtraItem[];
  setup_missing: string[] | null;
  /** Who keeps the list of entrants. `organizer` means registration is held
   *  outside Squire and reaches it by import; no in-app registration opens and
   *  no lifecycle runs (design add-registrations-kept-by). */
  registrations_kept_by: RegistrationsKeptBy;
  /** Where registration is held when Squire does not hold it. Mandatory to
   *  publish a tournament the organizer keeps; optional otherwise. Squire
   *  never fetches it (design add-external-registration D1). */
  external_registration_url: string | null;
  /** Live registrations fencers made in the application themselves, excluding
   *  ones issued from an imported row. What the confirmation states when the
   *  organizer takes the tournament out of Squire's keeping — the people it
   *  would stop managing. Filled by the detail endpoint; null elsewhere. */
  in_app_registrations: number | null;
  /** Derived from local_currency + eur_payments_enabled (design Decision 2). */
  currency_mode: CurrencyMode;
  disciplines: Discipline[];
  /** Pairs of individual disciplines a fencer may not enter together, as
   *  slugs in the disciplines' order (spec discipline-exclusivity). The
   *  public detail carries them for the form and states none of them. */
  exclusive_pairs: ExclusivePair[];
  /** For every pair of individual disciplines live registrations hold both
   *  of, exclusive or not, how many do. Console only. */
  pairs_held: PairHeld[];
  vs_year: number;
  vs_series: number;
  /** YYNN every variable symbol this tournament issues starts with. */
  vs_prefix: number;
  /** False once the tournament has a first registration (design Decision 2). */
  vs_series_editable: boolean;
}

/** A tournament as a fencer reads it — the answer of the fencer-facing detail
 *  endpoint, which carries no organizer configuration at all (spec
 *  `public-browsing`).
 *
 *  Written as a `Pick` of `TournamentDetail` rather than as its own interface
 *  so the two cannot describe the same field differently, and so a key that
 *  stops existing on the console's type stops compiling here. The server's
 *  `FencerTournamentOut` is the authority on which keys arrive; this list
 *  mirrors it.
 *
 *  Every fencer-facing component takes this type rather than
 *  `TournamentDetail`, which means the console can still hand it its own
 *  fuller object — a superset satisfies it — while the fencer's page cannot
 *  reach for a field that no longer arrives. */
export type FencerTournament = FencerTournamentFace & {
  /** Whether the caller may manage this tournament; absent without an
   *  account behind the request (spec public-browsing). */
  organized?: boolean;
  /** Whether any discipline's results are published: the detail offers its
   *  Výsledky tab exactly then (spec fencer-home, board-publication). */
  has_results?: boolean;
};

type FencerTournamentFace = Pick<
  TournamentDetail,
  | "slug"
  | "is_event"
  | "display_name"
  | "subtitle"
  | "short_code"
  | "has_logo"
  | "logo_tint"
  | "cover_tint"
  | "has_cover_photo"
  | "date"
  | "city"
  | "address"
  | "description"
  | "qualification_open"
  | "qualification_criteria"
  | "registration_instructions"
  | "organizers"
  | "disciplines"
  | "exclusive_pairs"
  | "extra_items"
  | "discounts"
  | "accepts_discount_codes"
  | "local_currency"
  | "eur_payments_enabled"
  | "currency_mode"
  | "registration_opens"
  | "registration_opens_time"
  | "registration_closes"
  | "amendments_close"
  | "team_composition_deadline"
  | "timezone"
  | "registration_opens_at"
  | "server_time"
  | "registrations_kept_by"
  | "external_registration_url"
  | "feature_schedule"
  | "feature_payments"
  | "feature_teams"
  | "feature_extras"
  | "feature_qualification"
>;

/** One team a fencer-list row entered: its name and the slug of the discipline
 *  it was entered into, which is what tells two teams on one row apart. */
export interface EnteredTeam {
  name: string;
  discipline: string;
}

/** The payment an expired registration's late stamp leads to. `key` is the
 *  transaction id on the uncredited table and `<source_kind>-<source_id>` on
 *  the credited one — each table's own row key. `day` is the day a flagged
 *  payment arrived; null for held credit, whose day is the row's expiry. */
export interface LatePayment {
  table: "uncredited" | "credited";
  key: string;
  amount: string;
  currency: Currency;
  day: string | null;
  count: number;
}

export interface SheetRow {
  id: string;
  /** The fixed number this row carries in the tournament, allocated once and
   *  never reissued; null where none has been (spec `etl-console`, Fixed
   *  fencer number). Never derived from the row's position in the list. */
  number: number | null;
  name: string;
  nationality: string | null;
  club: string | null;
  hr_id: number | null;
  disciplines: string[];
  substitute_for: string[];
  /** Each queued placement's queue moment by discipline slug, which orders the
   *  rows below a discipline tab's line (spec `seating-queue`). */
  queued_since: Record<string, string>;
  /** The participation condition's disciplines, by slug; empty for none. */
  conditional: string[];
  /** The teams this row's registration entered, each with the discipline it
   *  was entered into, in entry order. Never the rosters this fencer is named
   *  on: a member is a name local to someone else's team and not an identity
   *  (design team-disciplines D4). */
  teams: EnteredTeam[];
  /** A payment sent from the queue is held for the organizer. */
  payment_held?: boolean;
  /** Whether this row is one of the tournament's fighters. False on a
   *  registration whose whole content is team entries: entering a team is not
   *  fighting, so it is not on the start field, and its agenda — money, a seat,
   *  the teams themselves — is read on Payments, the Queue and Teams (spec
   *  `etl-console`, The fencer list is the tournament's start field). */
  fights?: boolean;
  /** Present only on a team discipline's export tab, and only on the rows that
   *  are teams rather than fighters: a team's own facts, which no fencer row
   *  has (spec `export-tables`, Each tab states its own columns and order). */
  _team?: ExportTeamRow;
  state: string;
  /** The registration standing in this row's place, where one has been issued
   *  for it; null while the row is still a row. Disciplines are the row's to
   *  correct only while it is one — once issued, the entries are the
   *  registration's and a cell edit would show a change the billing never
   *  made. */
  registration_id: number | null;
  /** A guest's registration, managed through a mailed link the organizer can
   *  send again. Absent on a row with no registration. */
  guest?: boolean;
  vs: number | null;
  paid: boolean;
  /** Settled with nothing passing through Squire, and why. The outstanding
   *  column reads this and states the balance as waived rather than owed: a
   *  reader who took the full total there for a fault would be misreading the
   *  one true thing about the row. */
  settled_by_hand?: boolean;
  settled_by_hand_reason?: string | null;
  /** What the waiver forgave, as a decimal string in `outstanding_currency` —
   *  null where it forgave the whole price, and on every row no waiver
   *  touched. A waiver owes nothing, so `outstanding_amount` is zero on such a
   *  row and cannot say how much was written off; the outstanding column names
   *  the sum wherever a payment already stood against the price. */
  waived_amount?: string | null;
  registered_at: string | null;
  total_amount: number | null;
  /** What is still owed, or negative what is over, as a decimal string — the
   *  same quantity and the same shape as `RegistrationDetail.outstanding_amount`.
   *  Absent on a row with no registration behind it, such as an imported one. */
  outstanding_amount?: string;
  /** The currency that balance is stated in — the lane the money arrived in,
   *  the local one where none has. There is no second figure: the two lanes
   *  are alternative prices, so the one nobody paid into is not a debt. */
  outstanding_currency?: Currency;
  problems: string | null;
  match_verdict?: "confirmed" | "found" | "proposed" | "none_found" | "unknown";
  /** The evidence register: what HEMA Ratings holds for this row's hr_id.
   *  Empty where there is no id, or the fighters index does not know it — an
   *  absence is stated, not omitted (spec `etl-console`, The ledger idiom). */
  hr_name: string | null;
  hr_nationality: string | null;
  hr_club: string | null;
  merge_note?: string | null;
  /** The fencer this seat was taken from, where a substitution took it. A
   *  statement about the row, not a removal: the row is fully live and the
   *  table says whose seat it was (spec `etl-console`, A substituted row states
   *  that it was substituted). */
  _substituted_for?: string | null;
  _merged_into?: string;
  /** True once a deletion or a merge has taken the row out of the table. */
  _deleted?: boolean;
  /** The phase whose rule removed the row, absent while no rule has. Derived
   *  on every replay and stored nowhere, so it is never a column of the row
   *  (spec `edit-rules`, A removed row states where it was removed). */
  _removed_in?: string;
  /** Provenance of an imported row: the file it came from and its line there. */
  _source?: { file: string; row: number };
  expires_at: string | null;
  /** What a lapsed reservation still holds credited, as a decimal string, and
   *  the currency it is in. Null unless the registration expired with money
   *  against it (spec `payments`, Expiry holding money is recorded
   *  distinctly); absent on a row with no registration behind it. */
  held_amount?: string | null;
  held_currency?: Currency | null;
  /** Where the money standing against an expired registration lies, so the
   *  row can be marked late and lead to it (spec `payments-console`, An
   *  expired registration holding money is marked late). Null on every row
   *  that is not expired with money against it. */
  late_payment?: LatePayment | null;
  paid_at: string | null;
  weapon_rentals: string[];
  /** Of those, the ones this tournament lends nothing by that name and so
   *  bills nothing for. Empty on a tournament priced by a flat rental fee,
   *  where a rental is billed whatever it is called. */
  unpriced_rentals?: string[];
  afterparty: boolean;
  aftersparring: boolean;
  notes: string | null;
  /** The address this seat is written to: its own contact address where a
   *  substitution left it one, the account holder's otherwise
   *  (`emails.recipient`). Null on a row that carries none. */
  email: string | null;
  /** The discipline slugs whose fetched page states a rating and no rank: HEMA
   *  Ratings withholds the rank of a fencer inactive for 24 months, and the
   *  rank cell says so on screen (spec `export-tables`, An inactive fencer's
   *  rank reads as inactive). */
  inactive?: string[];
  /** Present only on the rows of a discipline tab whose HEMA Ratings
   *  conditions are in force: the row judged against them, as of now (spec
   *  `qualification-check`). */
  qualification?: RowQualification;
  [key: string]: unknown;
}

/** One row judged against its discipline's HEMA Ratings conditions. `failed`
 *  names the conditions failed by their positions in the tab's
 *  `qualification` list. `accepted` is true only on a failing row the
 *  organizer accepted. */
export interface RowQualification {
  state: "meets" | "fails" | "waiting";
  failed: number[];
  accepted: boolean;
}

export type Amendment = {
  /** What the registration was priced at before the correction, and after it.
   *  The pair, not the difference: an organizer reads a correction by seeing
   *  where it came from. */
  previous_total: string | null;
  total: string | null;
  /** Whether the fencer was written to. Only a correction that leaves them
   *  owing more is (spec `discipline-amendment`). */
  notified: boolean;
};

/** One entry of the manual-edits log: a cell's difference from the source
 *  data, carrying every rule behind it so it can be undone whole. */
export interface NetChange {
  phase: string;
  target: string;
  field: string;
  before: unknown;
  after: unknown;
  rule_ids: number[];
  actor: string;
  at: string;
}

export interface Sheet {
  rows: SheetRow[];
  edits: NetChange[];
}

/** A team as its discipline's export tab lists it, above its fighters. A team
 *  carries no nationality, club, identifier, rating or rank — and nothing
 *  computes one from its fighters': what a tournament makes of four fighters'
 *  ratings when it seeds is the tournament's decision. */
export interface ExportTeamRow {
  entering_fencer: string;
  members: number;
  team_min: number;
  team_max: number;
  /** Where this team stands in the discipline's waitlist; null for a seated
   *  one, which is also what puts the tab's line where it falls. */
  waitlist_position: number | null;
}

/** One seminar as print lists it apart from the others of its tab (spec
 *  `roster-print`): told by the id a row's selection carries, since two may
 *  share a name. */
export interface SeminarList {
  item_id: number;
  name: string;
  free: boolean;
}

/** One table of the Export phase's band, derived from the tournament: the
 *  fencer list, one per discipline — individual and team alike — one per
 *  extra-item category it offers something in. `key` names what the table is of
 *  and is empty for the fencer table, which is of the whole tournament. */
export interface ExportTab {
  kind: "fencers" | "discipline" | "category" | "summary" | "revenue";
  key: string;
  label: string;
  capacity: number | null;
  /** What a discipline tab's line means here: a queue boundary, or a bare
   *  capacity mark on a tournament whose mode queues nobody. */
  line: "queue" | "capacity" | null;
  /** A discipline tab whose population is teams rather than fencers: its rows
   *  are of two kinds, its capacity and its counts are in teams, and it offers
   *  no seeding tick (spec `export-tables`). */
  teams: boolean;
  /** Nothing the table lists costs anything: it has no paid column, and the
   *  active-only switch does not reach it (spec `export-tables`, A table of
   *  free things has no paid column). */
  free: boolean;
  /** The seminars tab's lists in print; empty on every other tab. */
  lists: SeminarList[];
}

/** A tab as the band lists it, with how many it holds: `queued` counts a
 *  discipline's substitute entries and is 0 on every other tab. Neither
 *  follows the tab's active-only switch (spec export-tables). */
export interface ExportBandTab extends ExportTab {
  /** Null on the summary and revenue tabs, which list an offer rather than a
   *  population. */
  count: number | null;
  queued: number;
}

/** One line of a Revenue block (spec export-revenue), in whole units of the
 *  tournament's local currency. Structured rather than labelled: `Sleva
 *  <name>` and `<block> celkem` are composed in the reader's language.
 *  `price` is negative on a discount, a percentage where `percent` says so,
 *  and null on a total; `paid` and `to_pay` are negative on a discount. */
export interface ExportRevenueLine {
  kind: "item" | "fee" | "discount" | "total" | "grand_total";
  name: string;
  price: number | null;
  percent: boolean;
  paid_count: number;
  count: number;
  paid: number;
  to_pay: number;
}

/** One revenue table: the entry fees under the empty key, or a category. Its
 *  last line is its total. */
export interface ExportRevenueBlock {
  key: string;
  lines: ExportRevenueLine[];
}

/** One line of the reconciliation, in cents of its lane's currency. `lane`
 *  is null on a line stating a count alone. */
export interface ExportReconciliationLine {
  kind:
    | "paid_by_items"
    | "credited_settled"
    | "difference"
    | "waived"
    | "waived_credited"
    | "deposits"
    | "queue"
    | "cancelled"
    | "deleted"
    | "unissued"
    | "journal";
  lane: "local" | "eur" | null;
  amount_cents: number | null;
  count: number | null;
}

export interface ExportRevenue {
  local_currency: Currency;
  blocks: ExportRevenueBlock[];
  total: ExportRevenueLine;
  reconciliation: ExportReconciliationLine[];
}

/** One line of the Export summary (spec export-summary): a discipline's seated
 *  or queued fencers, or the pieces of one item — of one answer to its option
 *  where it asks one, or of the selections that gave none (`missing`).
 *  Structured rather than labelled, so the label is composed in the language
 *  the reader asked for. */
export interface ExportSummaryLine {
  kind: "discipline" | "queue" | "item";
  category: string;
  name: string;
  option: string | null;
  missing: boolean;
  /** Null on a discipline's lines. Two items may share a name. */
  item_id: number | null;
  paid: number;
  unpaid: number;
}

export type RosterFormat = "pdf" | "png";

/** A list to typeset (spec roster-print): the rows the tab displays, already
 *  formatted — seven cells No., Fencer, Nat., Club, HRID, Rank and Paid for an
 *  individual discipline, eight with Team after No. for a team one, six for an
 *  item category. `line_after` is how many rows stand above the capacity line, null
 *  where the tab draws none; `team_starts` the rows a team begins at. */
export interface PrintedRows {
  rows: string[][];
  line_after: number | null;
  team_starts?: number[];
}

/** One list alone: a discipline's, an item category's, or one seminar's,
 *  which `item` names. */
export interface RosterPrint extends PrintedRows {
  discipline?: string;
  category?: string;
  item?: number;
  english: boolean;
}

/** One list among those of a PDF of several. */
export interface PrintTable extends PrintedRows {
  kind: "fencers" | "discipline" | "category";
  key: string;
  item?: number;
}

/** Several lists as one PDF. The server composes the summary and the revenue
 *  itself: neither follows a switch of the reader's. */
export interface TablesPrint {
  tables: PrintTable[];
  summary: boolean;
  finances: boolean;
  english: boolean;
}

export interface ExportTable extends ExportTab {
  rows: SheetRow[];
  /** On a discipline tab: when the latest ratings snapshot was taken, null
   *  where none was, and how many of the tab's bound fighters it holds no
   *  fetch for (spec export-tables, A discipline tab states whose ratings are
   *  not fetched). */
  ratings_fetched_at: string | null;
  ratings_missing: number;
  /** On a discipline tab: its qualification conditions in force, in order,
   *  how many rows fail them and are not accepted, and how many are accepted —
   *  counted over the rows as listed, unfiltered (spec `qualification-check`,
   *  The rail card states the conditions and who misses them). */
  qualification: Criterion[];
  qualification_failing: number;
  qualification_accepted: number;
}

/** What the Export rail needs before a first export can be run: whether this
 *  deployment holds Google credentials at all, the address they act as — which
 *  the organizer has to share their spreadsheet with for writing — and where
 *  this tournament currently writes. `service_account` is null exactly when
 *  `configured` is false. */
export interface ExportSheetConfig {
  configured: boolean;
  service_account: string | null;
  output_sheet_url: string | null;
}

/** `elsewhere` says the organizer keeps the registrations, so this tournament
 *  has no window here at all — distinct from `closed`, which means a window has
 *  passed (design add-registrations-kept-by D4). */
export type RegistrationStatus = "open" | "opens_on" | "closed" | "elsewhere";
export type MyRegistrationState = "none" | "reserved" | "paid" | "substitute" | "cancelled";

/** One capped program item of an event, as its card meters it. */
export interface ProgramMeter {
  /** The item's id, carried only as a stable list key. */
  id: number;
  name: string;
  /** The people the item's roster lists. */
  entered: number;
  capacity: number;
}

export interface OpenDiscipline {
  /** Not rendered to fencers (design discipline-identity D6); carried only
   *  as a stable list key. */
  slug: string;
  name: string;
  fee: number | null;
  fee_eur: number | null;
  taken: number;
  /** What the count states: `taken` less the registrations the organizer
   *  took out of the table (spec public-entrants). */
  entered: number;
  capacity: number;
  queue_length: number;
}

/** Who a signed-in caller might know among a tournament's seated (spec
 *  public-browsing): clubmates, or failing any, compatriots. */
export interface Familiar {
  basis: "club" | "country";
  /** The ISO alpha-2 matched on; null for the club basis. */
  country: string | null;
  total: number;
  /** Whether the people are ordered by rating; the note claims no ranking
   *  otherwise. */
  ranked: boolean;
  people: { initials: string; label: string }[];
}

export interface OpenTournament {
  slug: string;
  display_name: string;
  subtitle: string | null;
  has_logo: boolean;
  /** The logo's hue band, choosing the card's cover tint among the three
   *  pastel tokens; null without a logo or for an achromatic one. */
  logo_tint: "blue" | "green" | "warm" | null;
  /** The cover ground the organizer chose; null follows the logo. */
  cover_tint: CoverGround | null;
  has_cover_photo: boolean;
  /** What the plate reads where there is no logo, when the organizer set it;
   *  null derives the monogram from the name. */
  short_code: string | null;
  date: string;
  /** The town, and only the town: the card has room for the name and nothing
   *  more, and the address is read on the tournament's own page. */
  city: string | null;
  description: string | null;
  qualification_open: boolean;
  qualification_criteria: string | null;
  local_currency: Currency;
  organizers: Organizer[];
  registration_status: RegistrationStatus;
  /** The opening *day*, as it always was. */
  registration_opens_on: string | null;
  /** The opening *moment*: absolute and offset-bearing, set only while the
   *  status is `opens_on` (design D6). */
  registration_opens_at: string | null;
  /** The zone the opening hour is stated in. */
  timezone: string;
  /** The last day registration is open, resolved as the detail resolves it;
   *  null where the tournament keeps no window here (`elsewhere`). */
  registration_closes_on: string | null;
  /** Distinct seated fencers across the individual disciplines, and distinct
   *  clubs among them (spec public-browsing). */
  entrant_count: number;
  club_count: number;
  /** An event's capped side events, the afterparty included, metered on its card
   *  where a tournament's disciplines are; always empty on a tournament (spec
   *  public-browsing). */
  program_meters: ProgramMeter[];
  /** This response's own instant (see TournamentDetail.server_time). */
  server_time: string;
  disciplines: OpenDiscipline[];
  /** The caller's own standing on this tournament — **absent** when there is
   *  no account behind the request, rather than sent as `none` (spec
   *  `public-browsing`). Absence is the fact that there is nobody to have a
   *  standing, which is what separates an anonymous reader from a signed-in
   *  fencer who happens to hold no registration. */
  my_registration_state?: MyRegistrationState;
  /** Whether the caller may manage this tournament: owner or console team
   *  member. Independent of my_registration_state — an entry may carry both —
   *  and absent for the same reason as it, with no account to ask about. */
  organized?: boolean;
  /** Absent without an account behind the request, and where nobody
   *  matches. */
  familiar?: Familiar;
}

/** One fencer on a public roster, stating only what the roster states
 *  (spec public-entrants). `number` is the row's place among the seated, or
 *  its position in the queue; `paid` is null where nothing is claimed. */
export interface EntrantRow {
  number: number;
  name: string;
  nationality: string | null;
  /** the nationality as an ISO 3166 alpha-2 code, drawn as a flag; null
   *  where no country is read from it */
  country: string | null;
  club: string | null;
  hr_id: number | null;
  paid: "yes" | "no" | null;
  faded: boolean;
  conditional: boolean;
}

export interface EntrantTeamMember {
  name: string;
  nationality: string | null;
  country: string | null;
  club: string | null;
}

export interface EntrantTeam {
  number: number;
  name: string;
  paid: "yes" | "no" | null;
  faded: boolean;
  members: EntrantTeamMember[];
}

interface RosterBase {
  /** A discipline's slug, or a side event's item id. */
  slug: string;
  name: string;
  /** Whether the capacity line is drawn; `queued` is empty wherever it is not. */
  line: boolean;
}

export type Roster =
  | (RosterBase & { kind: "individual"; seated: EntrantRow[]; queued: EntrantRow[] })
  /** A seminar or another side event: fencers and never a queue; a capped
   *  one draws its line, labelled with `capacity`, null where none is drawn. */
  | (RosterBase & {
      kind: "event";
      seated: EntrantRow[];
      queued: EntrantRow[];
      capacity: number | null;
    })
  | (RosterBase & { kind: "team"; seated: EntrantTeam[]; queued: EntrantTeam[] });

export interface Entrants {
  /** When the roster last reached Squire, where Squire does not keep it. */
  as_of: string | null;
  rosters: Roster[];
}

/** One capped item's places; an item without a capacity is not listed. */
export interface ItemAvailability {
  id: number;
  capacity: number;
  /** What counts against the capacity, and so whether a place can be bought. */
  taken: number;
  /** Who is entered as the public reads it: the figure a count states. */
  entered: number;
  free: number;
}

export interface Availability {
  slug: string;
  kind: DisciplineKind;
  capacity: number;
  /** Seats held, which decide placement and `free`. */
  taken: number;
  /** Who the public is shown above the line: what a count states. */
  entered: number;
  free: number;
  queue_length: number;
  /** Roster bounds; present only when kind is "team". */
  team_min: number | null;
  team_max: number | null;
}

export type RegistrationRowState = "reserved" | "paid" | "expired" | "cancelled";
export type RefundState = "not_applicable" | "pending" | "refunded";

export interface RegistrationEntry {
  slug: string;
  is_substitute: boolean;
  queue_position: number | null;
  /** One of the disciplines the fencer attends only together (spec
   *  `registration`, Participation condition). */
  conditional: boolean;
}

export interface RegistrationExtraSelection {
  extra_item_id: number;
  name: string;
  category: ExtraCategory;
  qty: number;
  option_label: string | null;
  option_value: string | null;
}

/** What a roster states about a person, with no identity of its own — the
 *  shape of the prefill, which is suggested and never stored. */
export interface RosterMemberFields {
  name: string;
  hr_id: number | null;
  club: string | null;
  nationality: string | null;
}

/** A stored member. `id` is the identity the server issued and the next save
 *  sends back to say "this member": stable across renames, rebindings and
 *  reorderings, and never the member's position. */
export interface RosterMember extends RosterMemberFields {
  id: number;
}

/** A member off the roster: counted in nothing, kept so that one removed by
 *  mistake at the venue can be put back rather than re-typed. */
export interface RemovedRosterMember extends RosterMember {
  removed_at: string;
  removed_by: string | null;
}

/** One entry of a roster's log — the entering fencer's edits and the
 *  organizer's in one story. */
export interface RosterChange {
  id: number;
  member_id: number;
  member_name: string;
  kind: "added" | "removed" | "restored" | "edited";
  field: string | null;
  before: string | null;
  after: string | null;
  actor: string;
  by_organizer: boolean;
  after_deadline: boolean;
  created_at: string;
}

export interface TeamEntry {
  id: number;
  slug: string;
  name: string;
  waitlisted: boolean;
  /** Per-team fee, in each configured currency — never multiplied by roster
   *  size (design team-disciplines D2). */
  fee: number;
  fee_eur: number | null;
  team_min: number;
  team_max: number;
  members: RosterMember[];
  /** The entering fencer's own name/HR binding, suggested as the first
   *  member while the roster is still empty; never persisted as a role. */
  prefill: RosterMemberFields | null;
}

export interface RegistrationDetail {
  /** The language the guest chose, stated only to a read through a manage
   *  key; the manage screen opens in it. Absent otherwise. */
  language?: string | null;
  state: RegistrationRowState;
  /** Absent where the registration was never given one: a tournament whose
   *  organizer keeps the roster mints no symbols. */
  vs: number | null;
  total_amount: number;
  /** What is still owed, or negative what is over; a decimal string. */
  outstanding_amount: string;
  /** The currency that balance is stated in. */
  outstanding_currency: Currency;
  /** The stored EUR price, absent (not derived) when the tournament does not
   *  price in EUR. */
  total_eur: number | null;
  expires_at: string | null;
  registered_at: string;
  /** Where the participation condition is not met, its disciplines that have
   *  no free place — what the fencer is waiting for. */
  condition_waits_for: string[];
  paid_at: string | null;
  weapon_rentals: string[];
  afterparty: boolean;
  aftersparring: boolean;
  accommodation: string | null;
  notes: string | null;
  refundable: boolean | null;
  refund_state: RefundState;
  extras: RegistrationExtraSelection[];
  entries: RegistrationEntry[];
  teams: TeamEntry[];
  /** The breakdown behind `total_amount`, one entry per configured discount in
   *  configured order — the lines of a registration state list prices, so the
   *  applied ones are what makes the total add up. Empty for a tournament that
   *  configures none. */
  discounts: DiscountBreakdown[];
  applied_code?: DiscountBreakdown | null;
}

export interface ExtraSelectionPayload {
  extra_item_id: number;
  qty: number;
  option_value?: string | null;
}

export interface TeamEntryPayload {
  /** Matching an existing team's id keeps its roster on amendment; omitted
   *  (or non-matching) starts the team with an empty roster. */
  id?: number | null;
  slug: string;
  name: string;
}

export interface RegisterPayload {
  disciplines: string[];
  /** A code the server has accepted for this form. */
  discount_code?: string;
  /** The participation condition, by slug: every individual discipline
   *  selected where the fencer ticked it, none otherwise. */
  condition?: string[];
  weapon_rentals?: string[];
  afterparty?: boolean;
  aftersparring?: boolean;
  accommodation?: string | null;
  notes?: string | null;
  extras?: ExtraSelectionPayload[];
  teams?: TeamEntryPayload[];
}

/** Where an amendment would place the registration, before it is sent: a
 *  statement, not a reservation (design participation-condition D5). */
export interface AmendmentPlacement {
  queued: string[];
  moves_to_queue: boolean;
  refusal: string | null;
}

export interface PricePreviewPayload {
  disciplines: string[];
  weapon_rentals?: string[];
  afterparty?: boolean;
  extras?: ExtraSelectionPayload[];
  teams?: { slug: string }[];
}

export interface RosterMemberInput {
  /** The member this save is about, as the server named it. Absent for a
   *  member the roster does not have yet. */
  id?: number | null;
  name: string;
  hr_id?: number | null;
  club?: string | null;
  nationality?: string | null;
}

export interface ConsoleTeam {
  id: number;
  name: string;
  entering_fencer: string;
  /** Where mail about the entering registration goes; null for a row imported
   *  without an address. */
  entering_email: string | null;
  /** Whether cancelling the team writes to its entrant: not on a manual
   *  tournament, a seat entered by hand, or one without an address. */
  entrant_written_to: boolean;
  /** What the entering registration bought, as "name (option) xN". Items
   *  belong to the registration, not to one of its teams. */
  items: string[];
  /** The registration's other teams, which share those items. */
  items_shared_with: string[];
  /** The payment standing of the registration this team was entered on: a team
   *  is paid for once, on that registration, and carries no money of its own. */
  paid: boolean;
  waitlisted: boolean;
  waitlist_position: number | null;
  members: RosterMember[];
  removed_members: RemovedRosterMember[];
  log: RosterChange[];
  below_minimum: boolean;
}

/** What cancelling one team did to the registration it was entered on: the
 *  totals before and after, as decimal strings the money cells read, and
 *  whether the entering fencer was written to. */
export interface TeamCancelled {
  previous_total: string;
  total: string;
  notified: boolean;
}

/** A team gone with its registration, which expired or was cancelled: listed
 *  below the live teams in the Teams and Queue phases, read-only and holding
 *  no place (spec team-disciplines, Organizer's teams view). */
export interface LapsedTeam {
  id: number;
  name: string;
  entering_fencer: string;
  entering_email: string | null;
  members: RosterMember[];
  reason: "expired" | "cancelled";
  /** When it lapsed; null only for an old expiry that left no trace of when. */
  lapsed_at: string | null;
  /** Money the registration still holds, which Squire does not return. */
  held_amount: string | null;
  held_currency: Currency | null;
}

export interface ConsoleTeamDiscipline {
  slug: string;
  name: string;
  team_min: number;
  team_max: number;
  teams: ConsoleTeam[];
  /** Below the live teams, beneath a line of their own; counted in nothing. */
  lapsed: LapsedTeam[];
}

/** One individual discipline's places, as the Queue phase states them beside
 *  its roster. The rows are the discipline's export table (design queue-rosters
 *  D1). */
export interface QueueDiscipline {
  slug: string;
  name: string;
  capacity: number;
  taken: number;
  free: number;
  /** How many wait below the line: substitutes, or waitlisted teams. */
  queued: number;
}

/** One team as the Queue phase's team roster lists it, with the money of its
 *  entering fencer's registration in the shape a fencer row states it
 *  (design team-queue D1). */
export interface QueueTeam {
  team_id: number;
  registration_id: number;
  name: string;
  entering_fencer: string;
  members: number;
  team_min: number;
  team_max: number;
  waitlisted: boolean;
  waitlist_position: number | null;
  waitlisted_since: string;
  demoted: boolean;
  paid: boolean;
  settled_by_hand: boolean;
  outstanding_amount: string;
  outstanding_currency: Currency;
  expires_at: string | null;
}

export interface Queue {
  /** The resolved deadline, never the raw column. */
  seating_deadline: string;
  seating_settled_at: string | null;
  /** How many registrations settling now would move below the line, and how
   *  many of their teams would be waitlisted with them. */
  pending_demotions: number;
  pending_team_waitlistings: number;
  disciplines: QueueDiscipline[];
  /** Each team discipline's slots, counted in teams. */
  team_disciplines: QueueDiscipline[];
}

export interface DiscountBreakdown {
  name: string;
  effect: DiscountEffect;
  applied: boolean;
  /** What the discount deducted, read from the same computation as the
   *  total beside it — per currency for a fixed effect, local-only (design
   *  Decision 3) for a currency-neutral percentage effect; both null when
   *  the discount did not apply. */
  deducted: number | null;
  deducted_eur: number | null;
}

export interface DiscountCodePayload {
  name: string;
  code: string;
  max_uses: number | null;
  effect: DiscountEffect;
  /** The categories a percentage reaches; empty is the whole total. */
  scope: string[];
}

export interface DiscountCode extends DiscountCodePayload {
  id: number;
  uses: number;
  locked: boolean;
}

export interface DiscountCodeUses {
  id: number;
  name: string;
  max_uses: number | null;
  uses: number;
}

export interface DiscountCodeRedemption {
  registration_id: number;
  fencer: string;
  name: string;
  code: string;
  deducted: number;
  currency: Currency;
  paid: boolean;
}

export interface DiscountCodeRedemptions {
  codes: DiscountCodeUses[];
  rows: DiscountCodeRedemption[];
}

export interface PricePreview {
  total: number;
  currency: Currency;
  /** The stored EUR total, independently summed; null unless the tournament
   *  takes EUR alongside its local currency. */
  eur_total: number | null;
  /** One entry per discount the tournament configures, in configured order;
   *  empty for a tournament that configures none. */
  discounts: DiscountBreakdown[];
  /** What a code took off, never one of `discounts`. */
  applied_code: DiscountBreakdown | null;
}

/** `likely` is a **proposal**, not an outcome: the resolver read a fencer's
 *  name in the payer's own words and is asking a person. No money has moved and
 *  nobody has been mailed while a transaction sits in it. */
export type TransactionStatus =
  | "unmatched"
  | "flagged"
  | "matched"
  | "partial"
  | "likely"
  | "resolved";

export interface RankedFencer {
  fencer_id: number;
  name: string;
  registration_id: number;
  /** Null on a tournament whose registrations carry no variable symbol. */
  vs: number | null;
  outstanding_amount: string;
  score: number;
  /** Strong enough and far enough ahead to have been proposed; at most one. */
  proposed: boolean;
  /** The organizer has already refused this fencer for this payment. */
  rejected: boolean;
  /** What the lookup reaches besides the name: on a team tournament the money
   *  comes from a club or under a team's name (spec name-assisted-matching). */
  club?: string | null;
  team_names?: string[];
}

/** One line of what a registration is made of, in the tournament's local
 *  currency (spec payments-console, Every order unfolds into its priced
 *  lines). `label` is the team's, the item's or the discount's own name; a
 *  discipline line is named by its slug, a legacy flat fee by its kind. */
export interface OrderLine {
  kind: "team" | "discipline" | "item" | "discount" | "code" | "rental" | "afterparty";
  label: string | null;
  discipline_slug: string | null;
  qty: number;
  unit_price: number;
  amount: number;
  /** a placement waiting in a queue, counted in nothing */
  queued: boolean;
}

export interface OrderLines {
  registration_id: number;
  currency: Currency;
  lines: OrderLine[];
}

export interface TransactionRoster {
  transaction_id: number;
  /** What the roster was ranked against, stated so a surprising order is
   *  explicable. */
  query: string;
  fencers: RankedFencer[];
}

export interface Transaction {
  id: number;
  external_id: string;
  source: string;
  date: string;
  amount_cents: number;
  currency: string;
  vs: number | null;
  message: string | null;
  payer_name: string | null;
  payer_account: string | null;
  status: TransactionStatus | null;
  status_reason: string | null;
  matched_registration_id: number | null;
  /** Only meaningful for a flagged transaction: whether the reinstate action
   *  is currently offered (the backend has re-checked capacity). */
  reinstate_available: boolean;
  /** Only meaningful for an unmatched transaction: VS values detected in its
   *  text that resolve to a registration. The link dialog offers these as
   *  one-click choices; empty when the backend recognised nothing. */
  candidate_vs: number[];
  /** Who the payment's own text named, read at parse time — never the payer. */
  named_person: string | null;
  /** Who the resolver proposes while the status is `likely`. A proposal, not
   *  an outcome: nothing is credited until a person confirms. */
  proposed_fencer_id: number | null;
  proposed_fencer_name: string | null;
  /** When the matcher last considered this transaction; null before it has. */
  last_evaluated_at: string | null;
  /** Why the registration this transaction names was already settled, where a
   *  person settled it. Null on every ordinary conflict — a registration paid
   *  by an earlier transaction makes no hand-settled claim. */
  settled_by_hand_reason: string | null;
  /** The payment an organizer recorded that settled this transaction's
   *  registration, where one did. The organizer resolving a flagged row is
   *  deciding whether this is further money or the same money arriving twice,
   *  and needs the earlier act in front of them. */
  settled_by_recorded_payment: ManualPayment | null;
}

/** One registration a credited transaction paid for, and what reversing that
 *  credit would leave it reading. */
export interface CreditReversalRow {
  registration_id: number;
  fencer_name: string;
  vs: number | null;
  /** A decimal string, as every money figure the API states is. */
  amount: string;
  currency: Currency;
  /** Whether this registration stops reading as paid once the credit is gone. */
  unsettles: boolean;
}

/** What reversing one credited transaction would do, asked before it is done. */
export interface CreditReversal {
  transaction_id: number;
  registrations: CreditReversalRow[];
}

/** What carried the money a credit records. */
export type CreditSource = "bank_transaction" | "manual_payment";

/** Why the money was credited, which is not the same question as what carried
 *  it: one transaction the matcher resolved and the same transaction credited
 *  because an organizer paired it are one source with two different decisions
 *  behind them. */
export type CreditOrigin = "auto_vs" | "payment_link" | "reinstate" | "refund_hold" | "recorded";

/** One payment holding a live credit, whichever half of the journal carried it.
 *
 *  One table where the console had three. A transaction the matcher resolved, a
 *  pairing an organizer drew and a cash payment somebody entered are the same
 *  fact — money credited to a fencer — and answering it in three places meant
 *  the pairing view and the credited view listing overlapping rows under
 *  different keys. */
export interface CreditedPayment {
  source_kind: CreditSource;
  source_id: number;
  value_date: string;
  /** A decimal string, as every money figure the API states is. */
  amount: string;
  currency: Currency;
  /** The bank's counterparty, where a statement carried the money. */
  payer_name: string | null;
  /** The organizer who said so, where a person did. */
  recorded_by: string | null;
  method: PaymentMethod | null;
  note: string | null;
  message: string | null;
  origin: CreditOrigin;
  credits: CreditReversalRow[];
}

/** What is to be done with a payment that lies on nobody. Not which table it
 *  belongs to — the credit journal answers that — but what the organizer is
 *  being asked to decide. */
export type Disposition = "proposal" | "refused" | "paired_uncredited" | "none";

/** A registration a pairing names, for a payment that credited nothing. */
export interface PairedRegistration {
  registration_id: number;
  fencer_name: string;
  vs: number | null;
}

/** A payment that arrived and lies on nobody.
 *
 *  Membership is the journal's answer and not the transaction's status: a
 *  pairing marks a transaction resolved even where it credited nothing, and
 *  such a payment used to read as done while its money sat on the account. */
export interface UncreditedPayment extends Transaction {
  disposition: Disposition;
  /** What the proposed fencer still owes, so the organizer confirms against a
   *  balance rather than against a name alone. */
  proposed_outstanding: string | null;
  paired_registrations: PairedRegistration[];
}

/** How money an organizer recorded by hand arrived. */
export type PaymentMethod = "cash" | "transfer" | "card" | "other";

/** A payment the organizer says arrived, which Squire never saw: cash at the
 *  desk, a transfer to another account, a card terminal. Credited exactly as an
 *  ingested transaction is, and never a row in the statement ledger. */
export interface ManualPayment {
  id: number;
  registration_id: number;
  fencer_name: string;
  /** A decimal string, as every money figure the API states is. */
  amount: string;
  currency: Currency;
  received_on: string;
  method: PaymentMethod;
  note: string | null;
  recorded_by: string;
  created_at: string;
  /** Whether removing this payment would return the registration to reserved,
   *  so the console can say what removal will do before it is confirmed. */
  removal_unsettles: boolean;
}

export interface ManualPaymentInput {
  registration_id: number;
  amount: string;
  currency: Currency;
  received_on: string;
  method: PaymentMethod;
  note?: string | null;
}

/** A persisted manual operation as the rules API states it. Payment links are
 *  the `payment_link` kind: they replay opaquely and so never reach the edits
 *  log, which is why the payments phase lists them itself. */
export interface Rule {
  id: number;
  phase: string;
  kind: string;
  target: string;
  payload: Record<string, unknown>;
  created_by: number;
  created_at: string;
}

export interface PaymentInstructions {
  amount: number;
  currency: Currency;
  iban: string;
  /** The domestic form for a Czech account; null for any other country. */
  account_domestic: string | null;
  vs: number;
  message: string;
  expires_at: string | null;
  /** Either code is null where its currency is EUR and the tournament has
   *  recorded no account holder; the transfer details still stand. */
  spayd: string | null;
  qr_png_base64: string | null;
  /** The EUR trio is absent unless the tournament takes EUR as a second option. */
  eur_amount: number | null;
  eur_spayd: string | null;
  eur_qr_png_base64: string | null;
  /** Instructions for a waiting registration's claim: the payment takes the
   *  places waited for only if all are free when it is credited. */
  claim: boolean;
}

export const api = {
  login: (email: string, password: string) =>
    request<{ token: string }>("/api/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    }),
  /** Records a pending signup and mails its verification link; nothing exists
   *  to sign into until the link is followed (spec `fencer-accounts`). */
  signup: (data: {
    email: string;
    password: string;
    display_name: string;
    hr_id?: number;
    /** an alpha-2 code; null states none, even against a confirmed profile */
    nationality: string | null;
    club: string | null;
    language: string;
    return_to?: string;
  }) =>
    request<{ email: string }>("/api/auth/signup", {
      method: "POST",
      body: JSON.stringify(data),
    }),
  verify: (key: string) =>
    request<{ token: string; return_to: string | null }>("/api/auth/verify", {
      method: "POST",
      body: JSON.stringify({ key }),
    }),
  resendVerification: (email: string, password: string) =>
    request<void>("/api/auth/resend-verification", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    }),
  /** Mails a reset link to an account's address; refused with `no_account`
   *  where the address has none (spec `password-reset`). */
  requestPasswordReset: (email: string) =>
    request<{ email: string }>("/api/auth/password-reset", {
      method: "POST",
      body: JSON.stringify({ email }),
    }),
  /** The address a live reset link resets, consuming nothing; `410` for a
   *  link that no longer works. */
  inspectPasswordReset: (key: string) =>
    request<{ email: string }>("/api/auth/password-reset/inspect", {
      method: "POST",
      body: JSON.stringify({ key }),
    }),
  confirmPasswordReset: (key: string, password: string) =>
    request<{ token: string }>("/api/auth/password-reset/confirm", {
      method: "POST",
      body: JSON.stringify({ key, password }),
    }),
  /** Ends every other session; the token returned replaces this browser's.
   *  A wrong current password is `403 wrong_password`. */
  changePassword: (currentPassword: string, newPassword: string) =>
    request<{ token: string }>("/api/account/password", {
      method: "POST",
      body: JSON.stringify({ current_password: currentPassword, new_password: newPassword }),
    }),
  /** Mails a confirmation link to the new address; the account's own address
   *  stays until it is followed (spec `profile-page`, Address change). A wrong
   *  current password is `403 wrong_password`, an address another record
   *  holds `409`. */
  requestEmailChange: (currentPassword: string, newEmail: string) =>
    request<{ email: string }>("/api/account/email", {
      method: "POST",
      body: JSON.stringify({ current_password: currentPassword, new_email: newEmail }),
    }),
  /** The address a live change link would set, consuming nothing; `410` for a
   *  link that no longer works. */
  inspectEmailChange: (key: string) =>
    request<{ email: string }>("/api/account/email/inspect", {
      method: "POST",
      body: JSON.stringify({ key }),
    }),
  /** Sets the address and ends every earlier session; the token returned signs
   *  this browser in. `409 email_taken` where another record took the address
   *  meanwhile. */
  confirmEmailChange: (key: string) =>
    request<{ token: string }>("/api/account/email/confirm", {
      method: "POST",
      body: JSON.stringify({ key }),
    }),
  /** Whether an address may register without an account: refused with
   *  `email_has_account` where it belongs to one. */
  guestCheck: (email: string) =>
    request<void>("/api/auth/guest-check", {
      method: "POST",
      body: JSON.stringify({ email }),
    }),
  tournaments: () => request<Tournament[]>("/api/tournaments"),
  /** The fencer's view: public, and carrying no organizer configuration. */
  tournament: (slug: string) => request<FencerTournament>(`/api/tournaments/${slug}/public`),
  /** The console's view: every field, behind console access. */
  consoleTournament: (slug: string) => request<TournamentDetail>(`/api/tournaments/${slug}`),
  createTournament: (data: { slug: string; display_name: string; date: string }) =>
    request<TournamentDetail>("/api/tournaments", {
      method: "POST",
      body: JSON.stringify(data),
    }),
  // no slug: these belong to the account, not to the tournament being edited
  setupSuggestions: () => request<SetupSuggestions>("/api/tournaments/suggestions"),
  updateTournament: (slug: string, patch: Record<string, unknown>) =>
    request<TournamentDetail>(`/api/tournaments/${slug}`, {
      method: "PATCH",
      body: JSON.stringify(patch),
    }),
  /** Its own request, and the only way a token is recorded: the server checks
   *  it against the bank as it arrives, which the tournament PATCH — a save of
   *  forty fields — is the wrong place to do. `verified` is false where the
   *  bank could not be reached; the token is stored either way. */
  setFioToken: (slug: string, token: string) =>
    request<FioTokenState>(`/api/tournaments/${slug}/fio-token`, {
      method: "PUT",
      body: JSON.stringify({ token }),
    }),
  clearFioToken: (slug: string) =>
    request<FioTokenState>(`/api/tournaments/${slug}/fio-token`, { method: "DELETE" }),
  mail: (slug: string) => request<Mail>(`/api/tournaments/${slug}/mail`),
  mailMessage: (slug: string, id: number) =>
    request<MailMessageText>(`/api/tournaments/${slug}/mail/${id}`),
  contactEmail: (slug: string) => request<ContactEmail>(`/api/tournaments/${slug}/contact-email`),
  /** Mails a link to the address; it is in force only once confirmed. The
   *  owner's own address is the default and takes effect at once. `422
   *  contact_email_is_squires` for an address of Squire's. */
  requestContactEmail: (slug: string, email: string) =>
    request<ContactEmail>(`/api/tournaments/${slug}/contact-email`, {
      method: "PUT",
      body: JSON.stringify({ email }),
    }),
  /** Back to the owner's address, ending any link still out. */
  resetContactEmail: (slug: string) =>
    request<ContactEmail>(`/api/tournaments/${slug}/contact-email`, { method: "DELETE" }),
  /** What a live link would set, consuming nothing; `410` for a dead one. */
  inspectContactEmail: (key: string) =>
    request<ContactEmailLink>("/api/contact-email/inspect", {
      method: "POST",
      body: JSON.stringify({ key }),
    }),
  confirmContactEmail: (key: string) =>
    request<ContactEmailLink>("/api/contact-email/confirm", {
      method: "POST",
      body: JSON.stringify({ key }),
    }),
  // written as a whole, never one flag at a time, so the whole set goes in one
  // request (spec tournament-features)
  setTournamentFlags: (slug: string, flags: TournamentFlags) =>
    request<TournamentDetail>(`/api/tournaments/${slug}/features`, {
      method: "PATCH",
      body: JSON.stringify(flags),
    }),
  /** The tournament's exclusive pairs, replaced whole: the dialog states and
   *  confirms the whole relation at once (design add-discipline-exclusivity
   *  D4). Sent after the discipline calls, once new rows have slugs. */
  putDisciplineExclusions: (slug: string, pairs: ExclusivePair[]) =>
    request<TournamentDetail>(`/api/tournaments/${slug}/discipline-exclusions`, {
      method: "PUT",
      body: JSON.stringify({ pairs }),
    }),
  /** Its own request rather than a field on the mode: the features are a
   *  shape chosen as a whole, and this is a different axis (design D1). */
  setRegistrationsKeptBy: (slug: string, value: RegistrationsKeptBy) =>
    request<TournamentDetail>(`/api/tournaments/${slug}/registrations-kept-by`, {
      method: "PATCH",
      body: JSON.stringify({ registrations_kept_by: value }),
    }),
  /** Settled with nothing passing through Squire. Writes the verdict and no
   *  amount: what has been credited stays exactly as it was, because nothing
   *  arrived (spec payments).
   *
   *  Where Squire handles the payments this is the waiver and the reason is
   *  required; where it does not, the reason is optional and the mark is the
   *  organizer's word that they collected the money themselves. */
  /** The organizer's cancellation: the fencer's own, plus a mail telling them
   *  so (spec registration, An organizer may cancel a registration). */
  /** Mails a guest their registration's current manage link again. */
  resendManageLink: (slug: string, registrationId: number) =>
    request<void>(`/api/tournaments/${slug}/registrations/${registrationId}/manage-link`, {
      method: "POST",
    }),
  cancelRegistrationAsOrganizer: (slug: string, registrationId: number, note: string | null) =>
    request<RegistrationDetail>(`/api/tournaments/${slug}/registrations/${registrationId}/cancel`, {
      method: "POST",
      body: JSON.stringify(note ? { note } : {}),
    }),
  markSettled: (slug: string, registrationId: number, settled: boolean, reason?: string | null) =>
    request<RegistrationDetail>(
      `/api/tournaments/${slug}/registrations/${registrationId}/settled?settled=${settled}` +
        (reason ? `&reason=${encodeURIComponent(reason)}` : ""),
      { method: "POST" },
    ),
  taxonomy: () => request<Record<string, string>>("/api/taxonomy/disciplines"),
  addDiscipline: (slug: string, data: DisciplineInput) =>
    request<Discipline>(`/api/tournaments/${slug}/disciplines`, {
      method: "POST",
      body: JSON.stringify(data),
    }),
  updateDiscipline: (slug: string, disciplineSlug: string, data: DisciplineInput) =>
    request<Discipline>(`/api/tournaments/${slug}/disciplines/${disciplineSlug}`, {
      method: "PATCH",
      body: JSON.stringify(data),
    }),
  deleteDiscipline: (slug: string, disciplineSlug: string) =>
    request<void>(`/api/tournaments/${slug}/disciplines/${disciplineSlug}`, {
      method: "DELETE",
    }),
  addExtraItem: (slug: string, data: ExtraItemInput) =>
    request<ExtraItem>(`/api/tournaments/${slug}/extra-items`, {
      method: "POST",
      body: JSON.stringify(data),
    }),
  updateExtraItem: (slug: string, id: number, data: ExtraItemInput) =>
    request<ExtraItem>(`/api/tournaments/${slug}/extra-items/${id}`, {
      method: "PATCH",
      body: JSON.stringify(data),
    }),
  deleteExtraItem: (slug: string, id: number) =>
    request<void>(`/api/tournaments/${slug}/extra-items/${id}`, { method: "DELETE" }),
  uploadLogo: (slug: string, file: File) => uploadImage(logoUrl(slug), file),
  deleteLogo: (slug: string) => request<void>(logoUrl(slug), { method: "DELETE" }),
  uploadCoverPhoto: (slug: string, file: File) => uploadImage(coverPhotoUrl(slug), file),
  deleteCoverPhoto: (slug: string) => request<void>(coverPhotoUrl(slug), { method: "DELETE" }),
  sheet: (slug: string) => request<Sheet>(`/api/tournaments/${slug}/sheet`),
  /** Creates a rule. `amendment` comes back only for a discipline amendment:
   *  what the correction did to the registration's total, and whether the
   *  fencer was written to — the half of the edit the cell does not show. */
  createRule: (
    slug: string,
    rule: { phase: string; kind: string; target: string; payload: Record<string, unknown> },
  ) =>
    request<{ id: number; amendment?: Amendment | null }>(`/api/tournaments/${slug}/rules`, {
      method: "POST",
      body: JSON.stringify(rule),
    }),
  /** Hands a fencer-list row's seat to somebody else. A rule like any other —
   *  the seat keeps its number, its symbol, its totals and its journal, and
   *  only the person changes (spec `fencer-substitution`). */
  substituteFencer: (slug: string, target: string, substitute: SubstituteIn) =>
    request<{ id: number }>(`/api/tournaments/${slug}/rules`, {
      method: "POST",
      body: JSON.stringify({
        phase: "fencers",
        kind: "row_substitute",
        target,
        payload: substitute,
      }),
    }),
  /** Links an unmatched transaction to one or more registrations by VS. The
   *  first frontend caller of the manual-link endpoint. Rejects with 404 and
   *  `detail.unknown_vs` when a VS resolves to nothing, 409 `already_matched`
   *  when a concurrent poll matched the transaction first. */
  /** Which registrations a payment covers, addressed either way: by variable
   *  symbol where the payer quoted one, by registration id where there is none
   *  to quote. A registration on a tournament whose organizer keeps the roster
   *  carries no symbol at all. */
  linkTransaction: (
    slug: string,
    transaction_id: number,
    vs: number[],
    registration_ids: number[] = [],
  ) =>
    request<{ rule_id: number; applied: number }>(`/api/tournaments/${slug}/payments/link`, {
      method: "POST",
      body: JSON.stringify({ transaction_id, vs, registration_ids }),
    }),
  recordManualPayment: (slug: string, data: ManualPaymentInput) =>
    request<ManualPayment>(`/api/tournaments/${slug}/payments/manual`, {
      method: "POST",
      body: JSON.stringify(data),
    }),
  removeManualPayment: (slug: string, paymentId: number) =>
    request<ManualPayment>(`/api/tournaments/${slug}/payments/manual/${paymentId}`, {
      method: "DELETE",
    }),
  rules: (slug: string, phase: string) =>
    request<Rule[]>(`/api/tournaments/${slug}/rules?phase=${encodeURIComponent(phase)}`),
  deleteRule: (slug: string, ruleId: number) =>
    request<void>(`/api/tournaments/${slug}/rules/${ruleId}`, { method: "DELETE" }),
  hrSearch: (query: string, nationality?: string | null) =>
    request<HRProfile[]>(
      `/api/hr/search?q=${encodeURIComponent(query)}` +
        (nationality ? `&nationality=${encodeURIComponent(nationality)}` : ""),
    ),
  hrNationalities: () => request<string[]>("/api/hr/nationalities"),
  /** The clubs of one country in the fighters index, most fighters first. */
  hrClubs: (country: string) =>
    request<string[]>(`/api/hr/clubs?country=${encodeURIComponent(country)}`),
  /** Records the batch and returns; the parse runs as an operation behind it,
   *  reported by `operations` (spec console-operations). A file whose rows are
   *  all already parsed starts no operation and comes back with its outcome. */
  importTable: (slug: string, file: File): Promise<ImportStarted> =>
    upload<ImportStarted>(`/api/tournaments/${slug}/import`, file),
  /** Import a bank statement from any bank, as a started operation. The ingest
   *  counts land in the operation's outcome, not in this response. Rejects
   *  with 409 `no_statement_parser` where an unrecognised statement arrives on
   *  a deployment with no model configured, and 422
   *  `unsupported_statement_format` for a file that is neither CSV nor XLSX. */
  importStatement: (slug: string, file: File): Promise<OperationStarted & { rows: number }> =>
    upload(`/api/tournaments/${slug}/payments/import-statement`, file),
  /** Pull the tournament's own window from the bank's API. Offered only where
   *  the tournament has a token; without one the endpoint answers 409.
   *
   *  `since` moves the window's start later, and answers one refusal only: 409
   *  `fio_authorization_required`, where Fio will not serve days older than
   *  ninety without the organizer unlocking its history. It cannot widen the
   *  window, and a start past the window's end is refused rather than polled. */
  fioPoll: (slug: string, since?: string) =>
    request<IngestAndMatch>(
      `/api/tournaments/${slug}/payments/fio-poll${since ? `?since=${since}` : ""}`,
      { method: "POST" },
    ),
  /** Hard, total and final: everything the tournament ever imported. The
   *  console confirms before calling (spec table-import, Clearing is warned
   *  about and irreversible). */
  clearImports: (slug: string) =>
    request<ClearResult>(`/api/tournaments/${slug}/import`, { method: "DELETE" }),
  importStatus: (slug: string) => request<ImportStatus>(`/api/tournaments/${slug}/import/status`),
  createManualRow: (slug: string, entry: ManualEntryIn) =>
    request<ManualEntryOut>(`/api/tournaments/${slug}/manual-rows`, {
      method: "POST",
      body: JSON.stringify(entry),
    }),
  /** What clearing the tournament's payments would remove, and what stands in
   *  its way — read before offering the action, so a refusal is stated rather
   *  than discovered. */
  /** How many short payments the tolerance as it stands would now let
   *  through — stated by the tolerance card before the organizer commits. */
  resettleablePayments: (slug: string) =>
    request<{ resettleable: number }>(`/api/tournaments/${slug}/payments/resettle`),
  /** Re-decide those, crediting nothing: the money is already on the
   *  registration and only the verdict on it is asked again. */
  resettlePayments: (slug: string) =>
    request<{ settled: number }>(`/api/tournaments/${slug}/payments/resettle`, {
      method: "POST",
    }),
  clearablePayments: (slug: string) =>
    request<ClearablePayments>(`/api/tournaments/${slug}/payments/clear`),
  /** Remove every payment taken in, and the stored readings behind them. */
  clearPayments: (slug: string) =>
    request<{ payments: number }>(`/api/tournaments/${slug}/payments`, {
      method: "DELETE",
    }),
  /** How many fencer-list rows the next intake will issue registrations for,
   *  and whether it may run yet — what the intake panel states before the
   *  upload, in place of the confirmation there no longer is. */
  /** The active payment links, resolved into the payment and the fencers each
   *  joins — the rule states neither in a form anyone can read. */
  issuableCount: (slug: string) => request<IssuableCount>(`/api/tournaments/${slug}/import/issue`),
  /** Issue registrations where no intake will do it: a tournament whose
   *  payments Squire does not collect has none, so the Payments phase calls
   *  this on arrival. Refused where payments are on — there, intake issues.
   *  Synchronous: it asks no model, so there is no operation to watch. */
  issueRegistrations: (slug: string) =>
    request<IssueReport>(`/api/tournaments/${slug}/import/issue`, { method: "POST" }),
  runMatching: (slug: string) =>
    request<OperationStarted>(`/api/tournaments/${slug}/import/match`, { method: "POST" }),
  runDedup: (slug: string) =>
    request<OperationStarted>(`/api/tournaments/${slug}/import/dedup`, { method: "POST" }),
  /** What the console polls: the tournament's running operation and the most
   *  recent concluded one of each kind (design D7). */
  operations: (slug: string) => request<OperationsReport>(`/api/tournaments/${slug}/operations`),
  dedupGroups: (slug: string) =>
    request<DedupGroup[]>(`/api/tournaments/${slug}/import/dedup/groups`),
  /** `fields` and `note` carry the conclusion as the organizer left it; omitted,
   *  the recommendation stands in (spec `table-import`, The proposal is
   *  corrected before it is confirmed). */
  dedupDecide: (
    slug: string,
    key: string,
    accept: boolean,
    fields?: Record<string, unknown>,
    note?: string,
  ) =>
    request<{ status: string }>(`/api/tournaments/${slug}/import/dedup/decide`, {
      method: "POST",
      body: JSON.stringify({ key, accept, fields, note }),
    }),
  exportSheet: (slug: string, english = false, finances = false) =>
    request<{ worksheets: string[]; fencers: number }>(
      `/api/tournaments/${slug}/export/sheet?english=${english}&finances=${finances}`,
      { method: "POST" },
    ),
  exportSheetConfig: (slug: string) =>
    request<ExportSheetConfig>(`/api/tournaments/${slug}/export/sheet-config`),
  exportTabs: (slug: string) => request<ExportBandTab[]>(`/api/tournaments/${slug}/export/tables`),
  exportRevenue: (slug: string) =>
    request<ExportRevenue>(`/api/tournaments/${slug}/export/revenue`),
  exportSummary: (slug: string) =>
    request<{ lines: ExportSummaryLine[] }>(`/api/tournaments/${slug}/export/summary`),
  exportRoster: (slug: string, format: RosterFormat, body: RosterPrint) =>
    requestBlob(`/api/tournaments/${slug}/export/roster.${format}`, body),
  exportTablesPdf: (slug: string, body: TablesPrint) =>
    requestBlob(`/api/tournaments/${slug}/export/tables.pdf`, body),
  fencingTimeEvents: (slug: string) =>
    request<FencingTimeEvent[]>(`/api/tournaments/${slug}/export/fencing-time`),
  exportFencingTime: (
    slug: string,
    body: { active: boolean; weapons: Record<string, FencingTimeWeapon> },
  ) => requestBlob(`/api/tournaments/${slug}/export/fencing-time`, body),
  exportTable: (slug: string, kind: string, key: string) =>
    request<ExportTable>(
      `/api/tournaments/${slug}/export/table?kind=${encodeURIComponent(kind)}&key=${encodeURIComponent(key)}`,
    ),
  hrStatus: () => request<HRStatus>("/api/hr/status"),
  hrRefresh: () =>
    request<{ status: string; fighters: number }>("/api/hr/refresh", {
      method: "POST",
    }),
  ratingsSnapshot: (slug: string) =>
    request<{ status: string; fencers: number; ratings: number }>(
      `/api/tournaments/${slug}/ratings/snapshot`,
      { method: "POST" },
    ),
  account: () => request<Account>("/api/account"),
  /** The account's own data, kept as a file by the Profile page (spec
   *  `privacy`). Its shape is the file's, read by the person, not the app. */
  accountExport: () => request<unknown>("/api/account/export"),
  deletionImpact: () => request<DeletionImpact>("/api/account/deletion"),
  requestDeletion: (password: string) =>
    request<Account>("/api/account/deletion", {
      method: "POST",
      body: JSON.stringify({ password }),
    }),
  withdrawDeletion: () => request<Account>("/api/account/deletion/withdraw", { method: "POST" }),
  apiTokens: () => request<ApiToken[]>("/api/account/tokens"),
  /** The one response that carries the token itself. A wrong password is
   *  `403 wrong_password`, never a 401, so a typo does not sign out. */
  createApiToken: (body: NewApiToken) =>
    request<{ token: string; created: ApiToken }>("/api/account/tokens", {
      method: "POST",
      body: JSON.stringify(body),
    }),
  revokeApiToken: (id: number) =>
    request<ApiToken>(`/api/account/tokens/${id}/revoke`, { method: "POST" }),
  acceptOrganizerTerms: () => request<Account>("/api/account/organizer-terms", { method: "POST" }),
  /** The address is not among these: it changes only through
   *  `requestEmailChange` and its mailed link. */
  updateAccount: (patch: {
    display_name?: string;
    nationality?: string | null;
    club?: string | null;
    language?: string;
  }) =>
    request<Account>("/api/account", {
      method: "PATCH",
      body: JSON.stringify(patch),
    }),
  bindHr: (hrId: number) =>
    request<Account>("/api/account/hr-binding", {
      method: "POST",
      body: JSON.stringify({ hr_id: hrId }),
    }),
  submitPlea: (message: string | null) =>
    request<Plea>("/api/account/plea", {
      method: "POST",
      body: JSON.stringify({ message }),
    }),
  myPlea: () => request<Plea>("/api/account/plea"),
  cancelPlea: () => request<Plea>("/api/account/plea/cancel", { method: "POST" }),
  team: (slug: string) => request<TeamMember[]>(`/api/tournaments/${slug}/team`),
  addTeamMember: (slug: string, email: string) =>
    request<TeamMember>(`/api/tournaments/${slug}/team`, {
      method: "POST",
      body: JSON.stringify({ email }),
    }),
  removeTeamMember: (slug: string, fencerId: number) =>
    request<void>(`/api/tournaments/${slug}/team/${fencerId}`, { method: "DELETE" }),
  transferOwnership: (slug: string, email: string) =>
    request<TournamentDetail>(`/api/tournaments/${slug}/transfer-ownership`, {
      method: "POST",
      body: JSON.stringify({ email }),
    }),
  assignOwner: (slug: string, email: string) =>
    request<TournamentDetail>(`/api/tournaments/${slug}/assign-owner`, {
      method: "POST",
      body: JSON.stringify({ email }),
    }),
  cancelTournament: (slug: string) =>
    request<TournamentDetail>(`/api/tournaments/${slug}/cancel`, { method: "POST" }),
  publishTournament: (slug: string) =>
    request<TournamentDetail>(`/api/tournaments/${slug}/publish`, { method: "POST" }),
  deleteTournament: (slug: string) =>
    request<void>(`/api/tournaments/${slug}`, { method: "DELETE" }),
  adminAccounts: () => request<AdminAccount[]>("/api/admin/accounts"),
  adminSetRole: (fencerId: number, role: Role) =>
    request<AdminAccount>(`/api/admin/accounts/${fencerId}/role`, {
      method: "PATCH",
      body: JSON.stringify({ role }),
    }),
  adminHrUnbind: (fencerId: number) =>
    request<AdminAccount>(`/api/admin/accounts/${fencerId}/hr-unbind`, { method: "POST" }),
  adminPleas: () => request<PleaQueueItem[]>("/api/admin/pleas"),
  adminDeletions: () => request<AdminDeferredDeletion[]>("/api/admin/deletions"),
  adminEraseIdentity: (fencerId: number) =>
    request<AdminAccount>(`/api/admin/accounts/${fencerId}/erase-identity`, { method: "POST" }),
  adminTournaments: () => request<AdminTournament[]>("/api/admin/tournaments"),
  /** `confirm` is required once the tournament has registrations; the
   *  server refuses with `has_registrations` without it. */
  adminDeleteTournament: (slug: string, confirm: boolean) =>
    request<void>(`/api/admin/tournaments/${slug}${confirm ? "?confirm=true" : ""}`, {
      method: "DELETE",
    }),
  adminGrantPlea: (id: number) =>
    request<{ id: number; state: string }>(`/api/admin/pleas/${id}/grant`, { method: "POST" }),
  adminDenyPlea: (id: number) =>
    request<{ id: number; state: string }>(`/api/admin/pleas/${id}/deny`, { method: "POST" }),
  openTournaments: () => request<OpenTournament[]>("/api/tournaments/open"),
  heldTournaments: () => request<OpenTournament[]>("/api/tournaments/held"),
  myTournaments: () => request<OpenTournament[]>("/api/tournaments/mine"),
  availability: (slug: string) => request<Availability[]>(`/api/tournaments/${slug}/availability`),
  itemAvailability: (slug: string) =>
    request<ItemAvailability[]>(`/api/tournaments/${slug}/item-availability`),
  entrants: (slug: string) => request<Entrants>(`/api/tournaments/${slug}/entrants`),
  myRegistration: (slug: string, key?: ManageKey) =>
    request<RegistrationDetail>(`/api/tournaments/${slug}/my-registration`, {
      headers: managing(key),
    }),
  registerForTournament: (slug: string, data: RegisterPayload) =>
    request<RegistrationDetail>(`/api/tournaments/${slug}/register`, {
      method: "POST",
      body: JSON.stringify(data),
    }),
  /** A guest's identity and selection together: the registration is created
   *  now or not at all (spec `guest-registration`). */
  guestRegister: (slug: string, data: RegisterPayload & { guest: GuestIdentity }) =>
    request<{ registration: RegistrationDetail; manage_key: string }>(
      `/api/tournaments/${slug}/guest-register`,
      { method: "POST", body: JSON.stringify(data) },
    ),
  cancelRegistration: (slug: string, key?: ManageKey) =>
    request<RegistrationDetail>(`/api/tournaments/${slug}/my-registration/cancel`, {
      method: "POST",
      headers: managing(key),
    }),
  previewAmendment: (slug: string, data: RegisterPayload, key?: ManageKey) =>
    request<AmendmentPlacement>(`/api/tournaments/${slug}/my-registration/amend/preview`, {
      method: "POST",
      body: JSON.stringify(data),
      headers: managing(key),
    }),
  amendRegistration: (slug: string, data: RegisterPayload, key?: ManageKey) =>
    request<RegistrationDetail>(`/api/tournaments/${slug}/my-registration/amend`, {
      method: "POST",
      body: JSON.stringify(data),
      headers: managing(key),
    }),
  pricePreview: (slug: string, data: PricePreviewPayload) =>
    request<PricePreview>(`/api/tournaments/${slug}/price-preview`, {
      method: "POST",
      body: JSON.stringify(data),
    }),
  pricePreviewWithCode: (slug: string, data: PricePreviewPayload & { discount_code: string }) =>
    request<PricePreview>(`/api/tournaments/${slug}/price-preview/code`, {
      method: "POST",
      body: JSON.stringify(data),
    }),
  amendmentPricePreview: (
    slug: string,
    data: PricePreviewPayload & { discount_code?: string },
    key?: ManageKey,
  ) =>
    request<PricePreview>(`/api/tournaments/${slug}/my-registration/price-preview`, {
      method: "POST",
      body: JSON.stringify(data),
      headers: managing(key),
    }),
  listDiscountCodes: (slug: string) =>
    request<DiscountCode[]>(`/api/tournaments/${slug}/discount-codes`),
  createDiscountCode: (slug: string, data: DiscountCodePayload) =>
    request<DiscountCode>(`/api/tournaments/${slug}/discount-codes`, {
      method: "POST",
      body: JSON.stringify(data),
    }),
  updateDiscountCode: (slug: string, id: number, data: DiscountCodePayload) =>
    request<DiscountCode>(`/api/tournaments/${slug}/discount-codes/${id}`, {
      method: "PUT",
      body: JSON.stringify(data),
    }),
  deleteDiscountCode: (slug: string, id: number) =>
    request<void>(`/api/tournaments/${slug}/discount-codes/${id}`, { method: "DELETE" }),
  discountCodeRedemptions: (slug: string) =>
    request<DiscountCodeRedemptions>(`/api/tournaments/${slug}/discount-codes/redemptions`),
  paymentInstructions: (slug: string, key?: ManageKey) =>
    request<PaymentInstructions>(`/api/tournaments/${slug}/my-registration/payment`, {
      headers: managing(key),
    }),
  updateRoster: (slug: string, teamId: number, members: RosterMemberInput[], key?: ManageKey) =>
    request<TeamEntry>(`/api/tournaments/${slug}/my-registration/teams/${teamId}/roster`, {
      method: "PUT",
      body: JSON.stringify({ members }),
      headers: managing(key),
    }),
  consoleTeams: (slug: string) =>
    request<ConsoleTeamDiscipline[]>(`/api/tournaments/${slug}/teams`),
  /** The organizer's own roster save: the same diff and the same log as the
   *  entering fencer's, recorded as the organizer's act. */
  consoleUpdateRoster: (slug: string, teamId: number, members: RosterMemberInput[]) =>
    request<ConsoleTeam>(`/api/tournaments/${slug}/teams/${teamId}/roster`, {
      method: "PUT",
      body: JSON.stringify({ members }),
    }),
  /** Cancel one team of a registration, leaving the registration and every
   *  other team and entry on it standing. Money moves, so the answer says what
   *  the registration was worth, what it is worth now, and whether the entering
   *  fencer was told (spec `team-disciplines`, Cancelling one team). */
  cancelTeam: (slug: string, teamId: number) =>
    request<TeamCancelled>(`/api/tournaments/${slug}/teams/${teamId}/cancel`, {
      method: "POST",
    }),
  queue: (slug: string) => request<Queue>(`/api/tournaments/${slug}/queue`),
  queueTeams: (slug: string, disciplineSlug: string) =>
    request<QueueTeam[]>(`/api/tournaments/${slug}/queue/teams/${disciplineSlug}`),
  queueLapsedTeams: (slug: string, disciplineSlug: string) =>
    request<LapsedTeam[]>(`/api/tournaments/${slug}/queue/teams/${disciplineSlug}/lapsed`),
  admitTeam: (slug: string, registrationId: number, teamId: number) =>
    request<RegistrationDetail>(
      `/api/tournaments/${slug}/registrations/${registrationId}/teams/${teamId}/admit`,
      { method: "POST" },
    ),
  returnTeamToWaitlist: (slug: string, registrationId: number, teamId: number) =>
    request<RegistrationDetail>(
      `/api/tournaments/${slug}/registrations/${registrationId}/teams/${teamId}/return-to-waitlist`,
      { method: "POST" },
    ),
  /** Promote one queued placement into a free seat: bills it, opens a payment
   *  window and sends instructions. */
  admitSubstitute: (slug: string, registrationId: number, disciplineSlug: string) =>
    request<RegistrationDetail>(
      `/api/tournaments/${slug}/registrations/${registrationId}/admit/${disciplineSlug}`,
      { method: "POST" },
    ),
  /** The inverse: free the seat and close any payment window. Refused on a
   *  paid registration, whose route is cancellation. */
  returnToQueue: (slug: string, registrationId: number, disciplineSlug: string) =>
    request<RegistrationDetail>(
      `/api/tournaments/${slug}/registrations/${registrationId}/return-to-queue/${disciplineSlug}`,
      { method: "POST" },
    ),
  /** Close seating early. Not reversible, and refused once seating has
   *  settled however it was triggered. */
  settleSeating: (slug: string) =>
    request<{ demoted: number; seating_settled_at: string }>(
      `/api/tournaments/${slug}/settle-seating`,
      { method: "POST" },
    ),
  /** Every payment that arrived and lies on nobody, each stating what is to be
   *  done with it. One table where there were three: proposals, unresolved
   *  money and the money a check refused are one question with the answer to a
   *  second written beside it. */
  orderLines: (slug: string) =>
    request<OrderLines[]>(`/api/tournaments/${slug}/payments/order-lines`),
  uncreditedPayments: (slug: string) =>
    request<UncreditedPayment[]>(`/api/tournaments/${slug}/payments/uncredited`),
  confirmProposal: (slug: string, transactionId: number) =>
    request<{ rule_id: number; applied: number }>(
      `/api/tournaments/${slug}/payments/likely/${transactionId}/confirm`,
      { method: "POST" },
    ),
  rejectProposal: (slug: string, transactionId: number) =>
    request<Transaction>(`/api/tournaments/${slug}/payments/likely/${transactionId}/reject`, {
      method: "POST",
    }),
  /** The whole roster ordered by how well each fencer matches this payment's
   *  own text, with the strongest marked where there is one. */
  transactionRoster: (slug: string, transactionId: number) =>
    request<TransactionRoster>(
      `/api/tournaments/${slug}/payments/transactions/${transactionId}/roster`,
    ),
  reinstateTransaction: (slug: string, transactionId: number) =>
    request<Transaction>(
      `/api/tournaments/${slug}/payments/transactions/${transactionId}/reinstate`,
      { method: "POST" },
    ),
  /** Every payment holding a live credit, the bank's and the hand-recorded
   *  together, each naming who it credited and why. */
  creditedPayments: (slug: string) =>
    request<CreditedPayment[]>(`/api/tournaments/${slug}/payments/credited`),
  reversalPreflight: (slug: string, transactionId: number) =>
    request<CreditReversal>(
      `/api/tournaments/${slug}/payments/transactions/${transactionId}/reversal`,
    ),
  reverseTransactionCredit: (slug: string, transactionId: number) =>
    request<Transaction>(
      `/api/tournaments/${slug}/payments/transactions/${transactionId}/reverse`,
      { method: "POST" },
    ),
  markTransactionForRefund: (slug: string, transactionId: number) =>
    request<Transaction>(
      `/api/tournaments/${slug}/payments/transactions/${transactionId}/mark-for-refund`,
      { method: "POST" },
    ),
};

export interface HRStatus {
  fighters: number;
  last_refresh: {
    at: string;
    status: string;
    fighter_count: number | null;
  } | null;
}

/** One record of a candidate duplicate group, as the console renders it: the
 *  fields a merge decides, plus the number that names the row and the evidence
 *  register it is identified by. A member is drawn from this alone — the
 *  deduplication view joins nothing against the sheet (design D2). */
export interface DedupMember {
  id: string;
  number: number | null;
  name: string | null;
  nationality: string | null;
  email: string | null;
  club: string | null;
  hr_id: number | null;
  hr_name: string | null;
  hr_nationality: string | null;
  hr_club: string | null;
  disciplines: string[];
  weapon_rentals: string[];
  afterparty: boolean;
  notes: string | null;
  problems: string | null;
  registered_at: string | null;
  [key: string]: unknown;
}

/** A merged record and the note explaining it: what the system recommends, and
 *  — once a merge stands — what the organizer confirmed. */
export interface DedupConclusion {
  fields: Record<string, unknown>;
  note: string;
}

/** `merged` is true while the group's merge rule stands, so withdrawing the
 *  merge from the manual-edits log returns the group to `pending` rather than
 *  settling it unmerged (design D3). */
export type DedupVerdict = "pending" | "merged" | "separate";

export interface DedupGroup {
  key: string;
  kind: "same_id" | "surely" | "likely";
  verdict: DedupVerdict;
  /** Whose verdict it is, where one has been reached. A `surely` group merged
   *  by the run reads `llm` until someone disagrees with it. */
  decided_by: "llm" | "organizer" | null;
  members: DedupMember[];
  recommendation: DedupConclusion;
  conclusion: DedupConclusion | null;
}

export interface ImportResult {
  batch_id: number;
  /** rows this upload brought that the tournament did not already hold */
  rows: number;
  /** rows of the file the tournament already held, recognised and not taken in
   *  a second time. Absent on an outcome stored before uploads accumulated —
   *  those runs replaced the batch rather than adding to it, and counted
   *  nothing as recognised */
  skipped?: number;
  parsed: number;
  reused: number;
  unparsed: number;
  problems: { row: number; problems: string }[];
  detail?: string;
}

export interface ClearablePayments {
  /** Transactions the tournament holds, whatever their state. */
  payments: number;
  /** Of those, how many have been credited to a registration. Any at all makes
   *  clearing unavailable: money the tournament acted on is not deletable. */
  credited: number;
}

export interface IssuableCount {
  /** Rows that state who is competing and have no registration yet. */
  pending_rows: number;
  /** Duplicate groups still awaiting a verdict. Intake refuses while any
   *  stands: a merge collapses rows, not registrations, so issuing ahead of
   *  the verdict leaves one person holding two. */
  pending_dedup: number;
  /** Rows the next issuing pass would leave alone, with the reason. Stated
   *  before anything runs, because the question is asked elsewhere — a fencer
   *  who is on the list but not billable is missing from every surface that
   *  addresses a registration. */
  skipped: IssuedSkip[];
}

export interface IssuedSkip {
  row_id: string;
  name: string | null;
  /** `no_discipline` | `no_name` — both describe the row itself. An address
   *  is not among them: a record enrolled by the organizer needs none. */
  reason: string;
}

export interface IssueReport {
  issued: number;
  /** Rows left alone because they already had a registration. */
  already: number;
  skipped: IssuedSkip[];
}

/** The kinds of console work that run as an operation. */
export const OPERATION_KINDS = ["parse", "match", "dedup", "statement"] as const;
export type OperationKind = (typeof OPERATION_KINDS)[number];

/** `interrupted` is not a failure: the process running the work did not
 *  survive, what it committed stands, and running it again finishes it
 *  (spec console-operations, Work interrupted by a restart). */
export type OperationStatus = "running" | "done" | "failed" | "interrupted";

export interface Operation {
  id: number;
  kind: OperationKind;
  status: OperationStatus;
  /** Units of work this run will do — never the size of what it was pointed
   *  at, since rows already decided are reused rather than worked on. */
  total: number;
  done: number;
  started_at: string;
  finished_at: string | null;
  /** For a concluded run, what it produced; for a failed one, `{ error }`. */
  outcome: Record<string, unknown>;
}

export interface OperationsReport {
  running: Operation | null;
  concluded: Operation[];
}

/** The counts a reconciliation pass reports: what arrived, what it matched,
 *  and what it could not. */
export interface IngestAndMatch {
  new: number;
  duplicate: number;
  /** Outgoing transfers the intake dropped: nobody's entry fee, and neither new
   *  nor duplicate. Stated only when there were any — it is what explains a
   *  fifteen-row statement reporting twelve. */
  dropped: number;
  matched: number;
  flagged: number;
  unmatched: number;
  partial: number;
  set_aside: number;
  /** What the issuing pass at the head of this intake did. There is no
   *  confirmation dialog to carry it, so the conclusion does. */
  issued: number;
  already_issued: number;
  skipped: IssuedSkip[];
}

export interface OperationStarted {
  operation_id: number;
}

/** An upload either starts a parse or, when every row is already decided,
 *  comes back with the outcome outright. */
export type ImportStarted = (OperationStarted & { batch_id: number; rows: number }) | ImportResult;

export interface ClearResult {
  rows: number;
  files: number;
}

export interface ImportStatus {
  batch: { id: number; filename: string; uploaded_at: string; rows: number } | null;
  /** Everything ever imported — what a clear would remove, which is more than
   *  the latest batch alone. */
  total: { rows: number; files: number };
}

/** A fencer entered by hand: the fields the tournament's own structure offers
 *  (spec etl-console, Manual entry fields follow the tournament's structure). */
export interface ManualEntryIn {
  name: string;
  nationality?: string | null;
  club?: string | null;
  hr_id?: number | null;
  email?: string | null;
  /** The moment the organizer states the fencer registered; absent means now,
   *  read in the tournament's own zone by the server. */
  registered_at?: string | null;
  disciplines: string[];
  /** The teams the entry names, as the registration form names them; offered
   *  on an automatic tournament only (design add-hand-entered-teams D2). */
  teams?: TeamEntryPayload[];
  /** The items in the registration form's shape, on an automatic tournament;
   *  a manual one states rentals by name and the afterparty as a yes. */
  extras?: ExtraSelectionPayload[];
  weapon_rentals: string[];
  afterparty: boolean;
  notes?: string | null;
  /** The participation condition, offered on an automatic tournament. */
  condition?: string[];
}

/** What a hand entry became: a source row on a manual tournament, a
 *  registration on an automatic one (design manual-entry-registers D1). */
export interface ManualEntryOut {
  row_id: number | null;
  registration_id: number | null;
  /** The teams the entry created, in entry order, whose members the console
   *  then saves as its own roster edit (design add-hand-entered-teams D8). */
  team_ids: number[];
}

export interface SubstituteIn {
  name: string;
  /** The profile the organizer picked, or null where the substitute is not in
   *  HEMA Ratings — a name the index does not carry is accepted as typed. */
  hr_id: number | null;
  nationality: string | null;
  club: string | null;
  /** The seat's address. Required where Squire keeps the registrations, since
   *  the substitution is written to it; optional otherwise. */
  email: string | null;
}

export interface HRProfile {
  hr_id: number;
  name: string;
  nationality: string | null;
  club: string | null;
  claimed: boolean;
  /** the country the index's spelling names, as its alpha-2 code */
  country: string | null;
}

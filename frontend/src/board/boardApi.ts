import { request, requestBlob, upload } from "../api";

/** Board's server answers (backend `app/board/schemas.py`). Kept beside Board
 *  rather than in `api.ts`, so the results console is one directory. */

export interface BoardEntry {
  key: string;
  place: number | null;
  shares: boolean;
  name: string;
  source_name: string;
  club: string | null;
  nationality: string | null;
  hr_id: number | null;
  members: { name: string; club: string | null; nationality: string | null }[] | null;
  /** The rule that brought a hand-added row. */
  added_by: number | null;
}

export interface BoardSource {
  id: number;
  kind: "office" | "table" | "fencing_time";
  label: string;
  rows: number;
  loaded_by: string;
  loaded_at: string;
  superseded_at: string | null;
}

export interface DisciplineBoard {
  slug: string;
  name: string;
  team: boolean;
  source: BoardSource | null;
  published: boolean;
  placed: BoardEntry[];
  unplaced: BoardEntry[];
  order_rules: number;
}

export type PersonField = "name" | "club" | "nationality" | "hr_id";

export interface BoardPerson {
  key: string;
  team: boolean;
  source_names: string[];
  disciplines: string[];
  /** Every value the person's rows carry; more than one where sources disagree. */
  values: Record<PersonField, (string | number | null)[]>;
  corrected: string[];
  /** The live correction on each field, by rule id, for undoing it. */
  rules: Partial<Record<PersonField, number>>;
}

export interface Orphan {
  rule_id: number;
  key: string;
  field: PersonField;
  value: string | number | null;
}

export interface Board {
  disciplines: DisciplineBoard[];
  persons: BoardPerson[];
  orphaned: Orphan[];
}

export interface Replacing {
  has_source: boolean;
  order_rules: number;
  published: boolean;
}

export type ColumnRole =
  | "place"
  | "name"
  | "first_name"
  | "last_name"
  | "club"
  | "nationality"
  | "hr_id"
  | "ignore";

export const COLUMN_ROLES: ColumnRole[] = [
  "place",
  "name",
  "first_name",
  "last_name",
  "club",
  "nationality",
  "hr_id",
  "ignore",
];

export interface Preview {
  columns: { header: string; role: ColumnRole; samples: string[] }[];
  rows: number;
  /** A workbook's sheets in workbook order, and the one previewed; a CSV has none. */
  sheets: string[];
  sheet: string | null;
}

export interface FencingTimeEvent {
  guid: string;
  /** Empty where the event has no name of its own. */
  name: string;
  /** As Fencing Time writes them: Epee, Mixed. */
  weapon: string;
  gender: string;
  start: string | null;
  fencers: number;
  /** Why the event cannot be loaded; null where it can. */
  reason: "team" | "not_final" | null;
  samples: Pick<BoardEntry, "place" | "name" | "club" | "nationality">[];
}

export interface FencingTimePreview {
  events: FencingTimeEvent[];
}

export type OrderOp =
  | { op: "place"; key: string; position?: number }
  | { op: "share"; key: string; on: boolean }
  | { op: "unplace"; key: string }
  | { op: "add"; name: string; club: string | null; nationality: string | null };

export interface JournalEntry {
  rule_id: number;
  action: "created" | "deleted" | "updated";
  actor: string;
  at: string;
  kind: "board_order" | "board_person_field";
  target: string;
  payload: Record<string, unknown>;
}

export interface ResultEntry {
  place: number;
  name: string;
  club: string | null;
  nationality: string | null;
  country: string | null;
  hr_id: number | null;
  members:
    | { name: string; club: string | null; nationality: string | null; country: string | null }[]
    | null;
}

export interface Results {
  disciplines: { slug: string; name: string; team: boolean; standing: ResultEntry[] }[];
}

/** The results printout's images: one per part of at most 50 rows, each as
 *  base64, so one press downloads them all (spec results-print). */
export interface ResultsImages {
  files: { filename: string; data: string }[];
}

const base = (slug: string) => `/api/tournaments/${slug}/board`;
const post = (body?: unknown): RequestInit => ({
  method: "POST",
  body: body === undefined ? undefined : JSON.stringify(body),
});

export const boardApi = {
  board: (slug: string) => request<Board>(base(slug)),
  replacing: (slug: string, discipline: string) =>
    request<Replacing>(`${base(slug)}/${discipline}/replacing`),
  takeRoster: (slug: string, discipline: string) =>
    request<{ rows: number }>(`${base(slug)}/${discipline}/roster`, post()),
  preview: (slug: string, file: File, sheet: string | null = null) =>
    upload<Preview>(`${base(slug)}/preview`, file, sheet === null ? {} : { sheet }),
  loadTable: (
    slug: string,
    discipline: string,
    file: File,
    roles: Record<string, ColumnRole>,
    surnameFirst: boolean,
    sheet: string | null,
  ) =>
    upload<{ rows: number }>(`${base(slug)}/${discipline}/table`, file, {
      roles: JSON.stringify(roles),
      surname_first: String(surnameFirst),
      ...(sheet === null ? {} : { sheet }),
    }),
  previewFencingTime: (slug: string, file: File) =>
    upload<FencingTimePreview>(`${base(slug)}/fencing-time/preview`, file),
  loadFencingTime: (slug: string, discipline: string, file: File, event: string) =>
    upload<{ rows: number }>(`${base(slug)}/${discipline}/fencing-time`, file, { event }),
  order: (slug: string, discipline: string, op: OrderOp) =>
    request<{ rule: number }>(`${base(slug)}/${discipline}/order`, post(op)),
  dropOrder: (slug: string, discipline: string) =>
    request<{ dropped: number }>(`${base(slug)}/${discipline}/drop-order`, post()),
  correct: (slug: string, key: string, field: PersonField, value: string | number | null) =>
    request<{ rule: number }>(`${base(slug)}/persons`, post({ key, field, value })),
  deleteRule: (slug: string, rule: number) =>
    request<void>(`${base(slug)}/rules/${rule}`, { method: "DELETE" }),
  journal: (slug: string) => request<JournalEntry[]>(`${base(slug)}/journal`),
  publish: (slug: string, discipline: string) =>
    request<void>(`${base(slug)}/${discipline}/publish`, post()),
  withdraw: (slug: string, discipline: string) =>
    request<void>(`${base(slug)}/${discipline}/withdraw`, post()),
  resultsPdf: (slug: string, discipline: string, english: boolean) =>
    requestBlob(`${base(slug)}/${discipline}/results.pdf`, { english }),
  resultsPng: (slug: string, discipline: string, english: boolean) =>
    request<ResultsImages>(`${base(slug)}/${discipline}/results.png`, post({ english })),
  /** Every discipline's standing as one workbook (spec results-data-export). */
  allResultsXlsx: (slug: string, english: boolean) =>
    requestBlob(`${base(slug)}/results.xlsx`, { english }),
  /** The same as a document for programs. Its shape is the file's, read by
   *  whoever takes it, not by the app. */
  allResultsJson: (slug: string) => request<unknown>(`${base(slug)}/results.json`),
  results: (slug: string) => request<Results>(`/api/tournaments/${slug}/results`),
};

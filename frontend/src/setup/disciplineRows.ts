import type { ChangeEvent } from "react";

import type {
  Criterion,
  Currency,
  Discipline,
  DisciplineGender,
  DisciplineInput,
  DisciplineKind,
  DisciplineMaterial,
  TournamentDetail,
} from "../api";
import { DISCIPLINE_CAPACITY_MAX } from "../constraints";
import { parseInteger } from "../numeric";
import { sameCriteria } from "../qualification";
import {
  checkMoney,
  checkNumeric,
  checkString,
  type FieldError as FieldErrorValue,
} from "../validation";
import { _int, TAXONOMY_WEAPON_CODES } from "./shared";

type DisciplineDraft = {
  slug: string;
  name: string;
  /** Position among the tournament's disciplines; kept equal to this row's
   *  index in `rows` and swapped, not recomputed, on a move (a move touches
   *  only the two rows involved, keeping the rest undirtied). */
  ordinal: number;
  weapon: string;
  gender: DisciplineGender;
  material: DisciplineMaterial;
  kind: DisciplineKind;
  team_min: string;
  team_max: string;
  capacity: string;
  fee: string;
  fee_eur: string;
  schedule_when: string;
  schedule_where: string;
  ruleset: string;
  /** The qualification conditions as the row's draft holds them: the ones in
   *  force when loaded, replaced whole by the qualification dialog. */
  qualification: Criterion[];
};

export type DisciplineRow = DisciplineDraft & {
  rowId: string;
  isNew: boolean;
  error: string | null;
  // UI-only: whether the weapon field shows the free-text "other" input
  // rather than the taxonomy select (design discipline-identity D4)
  weaponCustom: boolean;
  // The slug the server knows this row by, unchanged by editing `slug`
  // (design discipline-identity-modal D7) — lookups and the PATCH path
  // resolve by this, never by the (now editable) `slug` field.
  originalSlug: string;
  identityFrozen: boolean;
};

/** The row fields typed into an input, each validated under its own name. */
export type RowField =
  | "capacity"
  | "fee"
  | "fee_eur"
  | "team_min"
  | "team_max"
  | "schedule_when"
  | "schedule_where"
  | "ruleset";

/** What a row's input spreads onto itself: its value and handlers, and the
 *  invalid marking while it holds an error. */
export type RowFieldProps = {
  ref: (el: HTMLInputElement | null) => void;
  value: string;
  onChange: (event: ChangeEvent<HTMLInputElement>) => void;
  onBlur: () => void;
  "aria-invalid"?: true;
  "aria-describedby"?: string;
};

export function disciplineToRow(d: Discipline): DisciplineRow {
  return {
    rowId: d.slug,
    slug: d.slug,
    originalSlug: d.slug,
    identityFrozen: d.identity_frozen,
    name: d.name,
    ordinal: d.ordinal,
    weapon: d.weapon,
    gender: d.gender,
    material: d.material,
    weaponCustom: !TAXONOMY_WEAPON_CODES.includes(d.weapon),
    isNew: false,
    error: null,
    kind: d.kind,
    team_min: d.team_min === null ? "" : String(d.team_min),
    team_max: d.team_max === null ? "" : String(d.team_max),
    capacity: String(d.capacity),
    fee: d.fee === null ? "" : String(d.fee),
    fee_eur: d.fee_eur === null ? "" : String(d.fee_eur),
    schedule_when: d.schedule_when ?? "",
    schedule_where: d.schedule_where ?? "",
    ruleset: d.ruleset ?? "",
    qualification: d.qualification,
  };
}

export function originalOf(row: DisciplineRow, detail: TournamentDetail): Discipline | undefined {
  return detail.disciplines.find((d) => d.slug === row.originalSlug);
}

export function disciplineRowDirty(row: DisciplineRow, detail: TournamentDetail): boolean {
  const original = originalOf(row, detail);
  if (!original) return false;
  return (
    original.ordinal !== row.ordinal ||
    original.slug !== row.slug ||
    original.name !== row.name ||
    original.weapon !== row.weapon ||
    original.gender !== row.gender ||
    original.material !== row.material ||
    original.kind !== row.kind ||
    (original.team_min === null ? "" : String(original.team_min)) !== row.team_min ||
    (original.team_max === null ? "" : String(original.team_max)) !== row.team_max ||
    String(original.capacity) !== row.capacity ||
    (original.fee === null ? "" : String(original.fee)) !== row.fee ||
    (original.fee_eur === null ? "" : String(original.fee_eur)) !== row.fee_eur ||
    (original.schedule_when ?? "") !== row.schedule_when ||
    (original.schedule_where ?? "") !== row.schedule_where ||
    (original.ruleset ?? "") !== row.ruleset ||
    !sameCriteria(original.qualification, row.qualification)
  );
}

export function disciplineRowInput(row: DisciplineRow, detail: TournamentDetail): DisciplineInput {
  const original = row.isNew ? undefined : originalOf(row, detail);
  // sent only when the dialog changed them: omitted, the server leaves the
  // stored conditions alone, so a save of a row whose dialog was never opened
  // — or of one while the feature is off — never clears any (design D4)
  const qualificationChanged =
    original === undefined
      ? row.qualification.length > 0
      : !sameCriteria(original.qualification, row.qualification);
  return {
    slug: row.slug || null,
    name: row.name || null,
    ordinal: row.ordinal,
    weapon: row.weapon,
    gender: row.gender,
    material: row.material,
    kind: row.kind,
    team_min: row.kind === "team" ? _int(row.team_min) : null,
    team_max: row.kind === "team" ? _int(row.team_max) : null,
    capacity: _int(row.capacity) ?? 0,
    fee: row.fee === "" ? null : _int(row.fee),
    fee_eur: row.fee_eur === "" ? null : _int(row.fee_eur),
    schedule_when: row.schedule_when || null,
    schedule_where: row.schedule_where || null,
    ruleset: row.ruleset || null,
    ...(qualificationChanged ? { qualification: row.qualification } : {}),
  };
}

/** Per-field checks for one discipline row. Each error's `field` is scoped
 * with the row id (`"capacity-<rowId>"`) so multiple rows' errors coexist in
 * one `useFieldValidation` instance without colliding — a bare backend
 * rejection field is rescoped the same way when a flush fails (design D3,
 * task 6.1/6.4). */
export function disciplineRowChecks(
  row: DisciplineRow,
  currency: Currency,
): Record<RowField, () => FieldErrorValue | null> {
  const scoped = (field: string) => `${field}-${row.rowId}`;
  return {
    capacity: () => {
      const key = scoped("capacity");
      const basic = checkNumeric(key, "DisciplineIn.capacity", row.capacity, { required: true });
      if (basic) return basic;
      const ceiling = DISCIPLINE_CAPACITY_MAX[row.kind];
      const parsed = parseInteger(row.capacity);
      if (parsed.ok && parsed.value > ceiling) {
        return { field: key, code: "out_of_range", params: { min: 1, max: ceiling } };
      }
      return null;
    },
    fee: () => checkMoney(scoped("fee"), row.fee, currency),
    fee_eur: () => checkMoney(scoped("fee_eur"), row.fee_eur, "EUR"),
    team_min: () =>
      row.kind === "team"
        ? checkNumeric(scoped("team_min"), "DisciplineIn.team_min", row.team_min, {
            required: true,
          })
        : null,
    team_max: () => {
      if (row.kind !== "team") return null;
      const maxError = checkNumeric(scoped("team_max"), "DisciplineIn.team_max", row.team_max, {
        required: true,
      });
      if (maxError) return maxError;
      const min = parseInteger(row.team_min);
      const max = parseInteger(row.team_max);
      if (min.ok && max.ok && max.value < min.value) {
        return { field: scoped("team_max"), code: "out_of_range", params: { min: min.value } };
      }
      return null;
    },
    schedule_when: () =>
      checkString(scoped("schedule_when"), "DisciplineIn.schedule_when", row.schedule_when),
    schedule_where: () =>
      checkString(scoped("schedule_where"), "DisciplineIn.schedule_where", row.schedule_where),
    ruleset: () => checkString(scoped("ruleset"), "DisciplineIn.ruleset", row.ruleset),
  };
}

// The price-change warning is about prices specifically, not any edit to a
// row (schedule/ruleset changes are informational, not pricing) — a new row
// necessarily introduces a price, so it always counts.
export function disciplineRowTouchesPrice(row: DisciplineRow, detail: TournamentDetail): boolean {
  if (row.isNew) return true;
  const original = originalOf(row, detail);
  if (!original) return false;
  return (
    (original.fee === null ? "" : String(original.fee)) !== row.fee ||
    (original.fee_eur === null ? "" : String(original.fee_eur)) !== row.fee_eur
  );
}

export function blankDisciplineRow(rowId: string, ordinal: number): DisciplineRow {
  return {
    rowId,
    slug: "",
    originalSlug: "",
    identityFrozen: false,
    name: "",
    ordinal,
    weapon: "",
    gender: "",
    material: "",
    weaponCustom: false,
    isNew: true,
    error: null,
    kind: "individual",
    team_min: "",
    team_max: "",
    capacity: "",
    fee: "",
    fee_eur: "",
    schedule_when: "",
    schedule_where: "",
    ruleset: "",
    qualification: [],
  };
}

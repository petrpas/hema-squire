import type { ChangeEvent } from "react";

import type { Currency, ExtraItem, ExtraItemInput, TournamentDetail } from "../api";
import { EXTRA_ITEM_MAX_QTY_CEILING } from "../constraints";
import {
  checkMoney,
  checkNumeric,
  checkString,
  type FieldError as FieldErrorValue,
} from "../validation";
import { isActionCategory } from "./shared";

/** Binds one text field of a row to its draft and its check. */
export type ExtraFieldProps = (
  field: string,
  value: string,
  onValue: (value: string) => Partial<ExtraRow>,
) => {
  ref: (el: HTMLInputElement | null) => void;
  value: string;
  onChange: (event: ChangeEvent<HTMLInputElement>) => void;
  onBlur: () => void;
  "aria-invalid"?: true;
  "aria-describedby"?: string;
};

export type ExtraRow = Omit<ExtraItem, "id"> & {
  rowId: string;
  id: number | null;
  isNew: boolean;
  error: string | null;
  // The raw text of the choices input, kept separate from the parsed
  // `option_choices` array so typing a comma isn't immediately stripped by
  // re-deriving the field's displayed value from the trimmed/filtered array.
  optionChoicesText: string;
};

export function extraItemToRow(item: ExtraItem): ExtraRow {
  return {
    ...item,
    rowId: String(item.id),
    isNew: false,
    error: null,
    optionChoicesText: item.option_choices.join(", "),
  };
}

export function blankExtraRow(rowId: string): ExtraRow {
  return {
    rowId,
    id: null,
    isNew: true,
    error: null,
    name: "",
    category: "rental",
    price: 0,
    price_eur: null,
    max_qty: 1,
    capacity: null,
    public_roster: true,
    schedule_when: null,
    schedule_where: null,
    remark: null,
    option_label: null,
    option_choices: [],
    optionChoicesText: "",
  };
}

export function extraRowDirty(row: ExtraRow, detail: TournamentDetail): boolean {
  const item = detail.extra_items.find((i) => i.id === row.id);
  if (!item) return false;
  return (
    row.name !== item.name ||
    row.category !== item.category ||
    row.price !== item.price ||
    row.price_eur !== item.price_eur ||
    row.max_qty !== item.max_qty ||
    row.capacity !== item.capacity ||
    row.public_roster !== item.public_roster ||
    (row.schedule_when ?? "") !== (item.schedule_when ?? "") ||
    (row.schedule_where ?? "") !== (item.schedule_where ?? "") ||
    (row.remark ?? "") !== (item.remark ?? "") ||
    (row.option_label ?? "") !== (item.option_label ?? "") ||
    row.option_choices.join(",") !== item.option_choices.join(",")
  );
}

export function extraRowTouchesPrice(row: ExtraRow, detail: TournamentDetail): boolean {
  if (row.isNew) return true;
  const item = detail.extra_items.find((i) => i.id === row.id);
  if (!item) return false;
  return row.price !== item.price || row.price_eur !== item.price_eur;
}

/** Per-field checks for one extra-item row, scoped by row id the same way
 * `disciplineRowChecks` is (design D3, task 6.1/6.4). */
export function extraRowChecks(
  row: ExtraRow,
  currency: Currency,
): Record<string, () => FieldErrorValue | null> {
  const scoped = (field: string) => `${field}-${row.rowId}`;
  return {
    name: () => checkString(scoped("name"), "ExtraItemIn.name", row.name, { required: true }),
    price: () => checkMoney(scoped("price"), String(row.price), currency),
    price_eur: () =>
      checkMoney(scoped("price_eur"), row.price_eur === null ? "" : String(row.price_eur), "EUR"),
    max_qty: () => {
      if (isActionCategory(row.category)) return null;
      const key = scoped("max_qty");
      const basic = checkNumeric(key, "ExtraItemIn.max_qty", String(row.max_qty), {
        required: true,
      });
      if (basic) return basic;
      const ceiling = EXTRA_ITEM_MAX_QTY_CEILING[row.category];
      if (ceiling !== undefined && row.max_qty > ceiling) {
        return { field: key, code: "out_of_range", params: { min: 1, max: ceiling } };
      }
      return null;
    },
    capacity: () =>
      checkNumeric(
        scoped("capacity"),
        "ExtraItemIn.capacity",
        row.capacity === null ? "" : String(row.capacity),
      ),
    schedule_when: () =>
      isActionCategory(row.category)
        ? checkString(scoped("schedule_when"), "ExtraItemIn.schedule_when", row.schedule_when ?? "")
        : null,
    schedule_where: () =>
      isActionCategory(row.category)
        ? checkString(
            scoped("schedule_where"),
            "ExtraItemIn.schedule_where",
            row.schedule_where ?? "",
          )
        : null,
    remark: () =>
      checkString(scoped("remark"), "ExtraItemIn.remark", row.remark ?? "", { multiline: true }),
    option_label: () =>
      checkString(scoped("option_label"), "ExtraItemIn.option_label", row.option_label ?? ""),
  };
}

export function extraRowInput(row: ExtraRow): ExtraItemInput {
  return {
    name: row.name,
    category: row.category,
    price: row.price,
    price_eur: row.price_eur,
    max_qty: row.max_qty,
    capacity: row.capacity,
    public_roster: row.public_roster,
    schedule_when: row.schedule_when || null,
    schedule_where: row.schedule_where || null,
    remark: row.remark || null,
    option_label: row.option_label || null,
    // an option-less item must not carry leftover choices
    option_choices: row.option_label ? row.option_choices : [],
  };
}

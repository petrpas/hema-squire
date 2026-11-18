import type { TFunction } from "i18next";

import type { SheetRow } from "../api";

/** The columns of the export tables, declared once.
 *
 *  Three surfaces read them — the tables on screen, the TSV the copy action
 *  puts on the clipboard, and (through the backend's own list of the same
 *  columns) the spreadsheet — so a column is described here and nowhere else:
 *  its heading key, the text it states, and whether it is the organizer's to
 *  correct. A column added to a table without a value function would be a
 *  header with no cells under it, which the type forbids.
 */
export interface ExportColumn<Row = SheetRow> {
  /** Stable identity, matching the backend's column ids so the two lists can
   *  be compared by eye. Never the heading, which is a translation. */
  id: string;
  /** The rating cell, and only it, opens for editing (spec export-tables, The
   *  rating is the organizer's to correct). */
  editable?: boolean;
  /** States a number — the position, an identifier, a rating, a rank — and so
   *  stands right-aligned, its digits in a column under one another. */
  numeric?: boolean;
  /** A short mark — a nationality code, yes or no — stood in the middle of
   *  its column. */
  centered?: boolean;
  /** `index` is the row's place in the table as displayed, from 0 — read only
   *  by the position column, which states it. */
  value: (row: Row, index: number) => string;
}

const text = (value: unknown): string =>
  value === null || value === undefined ? "" : String(value);

/** The row's place in the table as displayed, from 1: after the filter and in
 *  the tab's order, running straight across a discipline's capacity line. It
 *  travels in the copy, as the order it states is a value the reader may want
 *  to keep, but has no counterpart among the backend's spreadsheet columns
 *  (owner decision, change export-layouts). */
export const POSITION: ExportColumn<unknown> = {
  id: "position",
  numeric: true,
  value: (_row, index) => String(index + 1),
};

export const NAME: ExportColumn = { id: "name", value: (row) => text(row.name) };
export const NATIONALITY: ExportColumn = { id: "nat", value: (row) => text(row.nationality) };
export const CLUB: ExportColumn = { id: "club", value: (row) => text(row.club) };
export const HR_ID: ExportColumn = { id: "hr_id", numeric: true, value: (row) => text(row.hr_id) };
export const DISCIPLINES: ExportColumn = {
  id: "disciplines",
  value: (row) => (row.disciplines ?? []).join(", "),
};

/** Yes or no and nothing else. A registration settled short of its total reads
 *  yes here; what it still owes is stated in the Payments phase, which is where
 *  that shortfall is worked — these tables are read by a check-in desk and
 *  consumed by a spreadsheet downstream, where a column that is sometimes a
 *  word and sometimes a sum can be neither counted nor filtered. */
export function paidColumn(t: TFunction): ExportColumn {
  return { id: "paid", value: (row) => t(row.paid ? "export.yes" : "export.no") };
}

export function ratingColumn(slug: string): ExportColumn {
  return {
    id: "rating",
    editable: true,
    numeric: true,
    value: (row) => text(ratingOf(row, slug)),
  };
}

export function rankColumn(slug: string): ExportColumn {
  return { id: "rank", numeric: true, value: (row) => text(rankOf(row, slug)) };
}

/** What a fencer bought in one category, as the item tab states it: the item,
 *  the answer to its option where it declares one, and the quantity where it is
 *  more than one. */
export function itemsColumn(category: string): ExportColumn {
  return {
    id: "items",
    value: (row) =>
      selectionsOf(row, category)
        .map((selection) => {
          const label =
            selection.option === null || selection.option === undefined || selection.option === ""
              ? selection.name
              : `${selection.name} (${selection.option})`;
          return selection.qty > 1 ? `${label} x${selection.qty}` : label;
        })
        .join(", "),
  };
}

export interface ItemSelection {
  item_id?: number;
  name: string;
  qty: number;
  option: string | null;
}

export function selectionsOf(row: SheetRow, category: string): ItemSelection[] {
  const extras = row.extras as Record<string, ItemSelection[]> | undefined;
  return extras?.[category] ?? [];
}

/** The rating this row states for one discipline: the organizer's correction
 *  where they made one, the fetched figure otherwise. The row carries only the
 *  one value, because the correction is replayed over the fetch before the row
 *  ever leaves the server. */
export function ratingOf(row: SheetRow, slug: string): number | null {
  const ratings = row.ratings as Record<string, number | null> | undefined;
  return ratings?.[slug] ?? null;
}

export function rankOf(row: SheetRow, slug: string): number | null {
  const ranks = row.ranks as Record<string, number | null> | undefined;
  return ranks?.[slug] ?? null;
}

/** The paid column of a table, or none where the table is free: a "no" on
 *  every row would read as a debt nobody has (spec export-tables, A table of
 *  free things has no paid column). */
const paidUnlessFree = (column: ExportColumn, free: boolean): ExportColumn[] =>
  free ? [] : [column];

export const FENCERS_COLUMNS = (t: TFunction, free = false): ExportColumn[] => [
  POSITION,
  NAME,
  NATIONALITY,
  CLUB,
  HR_ID,
  DISCIPLINES,
  ...paidUnlessFree(paidColumn(t), free),
];

/** The position a team discipline's tab states: the team's number, and nothing
 *  on a fighter's row. The tab is read as the discipline's field, and that
 *  field is teams (spec export-tables, Each tab states its own columns and
 *  order).
 *
 *  Numbered from the order the tab displays rather than from the row's index,
 *  which counts fighters too. */
export function teamPositionColumn(numbers: Map<string, number>): ExportColumn {
  return {
    id: "position",
    numeric: true,
    value: (row) => text(numbers.get(row.id)),
  };
}

/** The paid cell of a team discipline's tab: the team's, and empty on a
 *  fighter's row. A fighter holds no registration, and a team is paid for
 *  once. */
export function teamPaidColumn(t: TFunction): ExportColumn {
  return {
    id: "paid",
    value: (row) => (row._team === undefined ? "" : t(row.paid ? "export.yes" : "export.no")),
  };
}

/** The name cell of a team discipline's tab on screen: a fighter's name, or
 *  the team's name alone. Who entered the team is a hint over the name, drawn
 *  by `TeamRosterTable`, and the member count is not stated — the roster
 *  beneath the team shows who is on it (spec export-tables, Each tab states its
 *  own columns and order). The copy and the printout read the flat rows of
 *  `teamFlat` instead. */
export const TEAM_NAME: ExportColumn = { id: "name", value: (row) => text(row.name) };

/** A team discipline's tab: the same columns as an individual one, read by two
 *  kinds of row. A team states its number, its name and paid; a fighter
 *  states its name, nationality, club,
 *  identifier, rating and rank, and no paid of its own. */
export const TEAM_COLUMNS = (
  t: TFunction,
  slug: string,
  numbers: Map<string, number>,
  free = false,
): ExportColumn[] => [
  teamPositionColumn(numbers),
  TEAM_NAME,
  NATIONALITY,
  CLUB,
  HR_ID,
  ratingColumn(slug),
  rankColumn(slug),
  ...paidUnlessFree(teamPaidColumn(t), free),
];

export const ROSTER_COLUMNS = (t: TFunction, slug: string, free = false): ExportColumn[] => [
  POSITION,
  NAME,
  NATIONALITY,
  CLUB,
  HR_ID,
  ratingColumn(slug),
  rankColumn(slug),
  ...paidUnlessFree(paidColumn(t), free),
];

export const ITEM_COLUMNS = (t: TFunction, category: string, free = false): ExportColumn[] => [
  POSITION,
  NAME,
  NATIONALITY,
  CLUB,
  itemsColumn(category),
  ...paidUnlessFree(paidColumn(t), free),
];

/** The visible table as tab-separated values with a header row, in the order
 *  and with the filter on screen.
 *
 *  Marker and layout do not travel: the capacity line is not a row here, and a
 *  manual-edit marking is not a character. What travels is the values (spec
 *  export-tables, A table leaves by the clipboard). */
export function toTsv(columns: ExportColumn[], rows: SheetRow[], header: (id: string) => string) {
  const lines = [columns.map((column) => header(column.id)).join("\t")];
  rows.forEach((row, index) => {
    lines.push(columns.map((column) => column.value(row, index)).join("\t"));
  });
  return lines.join("\n");
}

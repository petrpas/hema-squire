import type { TFunction } from "i18next";

import type { ExportTab, PrintTable, RosterPrint, SeminarList, SheetRow } from "../api";
import {
  CLUB,
  type ExportColumn,
  FENCERS_COLUMNS,
  HR_ID,
  ITEM_COLUMNS,
  NAME,
  NATIONALITY,
  POSITION,
  paidColumn,
  rankColumn,
  selectionsOf,
} from "./columns";
import { activeOnly, narrowed, rosterOrder, teamOrder } from "./ordering";
import { flatTeamRows, teamPrintCells } from "./teamFlat";

/** What a discipline's printed roster carries, cell for cell: the tab's own
 *  columns but the rating, which the template has no column for (spec
 *  roster-print, The roster's columns, title and language). */
export const PRINT_COLUMNS = (t: TFunction, slug: string): ExportColumn[] => [
  POSITION,
  NAME,
  NATIONALITY,
  CLUB,
  HR_ID,
  rankColumn(slug),
  paidColumn(t),
];

/** What one seminar's list states of a person's selection: the answer to its
 *  option and any quantity above one. The seminar's name is the list's title. */
function answerColumn(item: number): ExportColumn {
  return {
    id: "answer",
    value: (row) =>
      selectionsOf(row, "seminar")
        .filter((selection) => selection.item_id === item)
        .map((selection) =>
          [selection.option, selection.qty > 1 ? `x${selection.qty}` : null]
            .filter(Boolean)
            .join(" "),
        )
        .join(", "),
  };
}

/** The phase's switches, which every printout follows. */
export interface PrintSwitches {
  active: boolean;
  seeded: boolean;
}

function cells(columns: ExportColumn[], rows: SheetRow[]): string[][] {
  return rows.map((row, index) => columns.map((column) => column.value(row, index)));
}

/** One seminar's list: who selected it, in the tab's order, numbered from 1.
 *  Judged by its own price, so the active-only switch does not reach a free
 *  one even beside a priced one. */
function seminarTable(
  t: TFunction,
  rows: SheetRow[],
  tab: ExportTab,
  seminar: SeminarList,
  active: boolean,
): PrintTable {
  const taken = rows.filter((row) =>
    selectionsOf(row, tab.key).some((selection) => selection.item_id === seminar.item_id),
  );
  const listed = activeOnly(taken, active && !seminar.free);
  const columns = [POSITION, NAME, NATIONALITY, CLUB, answerColumn(seminar.item_id), paidColumn(t)];
  return {
    kind: "category",
    key: tab.key,
    item: seminar.item_id,
    rows: cells(columns, listed),
    line_after: null,
  };
}

/** A tab as print lists it, for the server to typeset: one table, or one per
 *  seminar on the seminars tab.
 *
 *  `rows` are the tab's rows as read. They are narrowed and put in the tab's
 *  order here by the same functions the table and the copy use, so the printout
 *  lists what is on screen, numbered as on screen, with its rule where the
 *  screen draws its line. A tab printed alone and the PDF of every table both
 *  come through here.
 *
 *  A team discipline is flattened to one row per fighter, eight cells each,
 *  with where each team begins (spec roster-print, A team discipline prints as
 *  a flat roster). The paid cell is always sent: the server leaves it out where
 *  the table is free. */
export function printTables(
  t: TFunction,
  rows: SheetRow[],
  tab: ExportTab,
  { active, seeded }: PrintSwitches,
): PrintTable[] {
  if (tab.kind === "summary" || tab.kind === "revenue") return [];
  if (tab.lists.length > 0) {
    return tab.lists.map((seminar) => seminarTable(t, rows, tab, seminar, active));
  }
  const listed = narrowed(rows, tab, active);
  const table = { kind: tab.kind, key: tab.key };
  if (tab.teams) {
    const teams = teamOrder(listed, tab.line ?? "capacity");
    const flat = flatTeamRows(teams.rows, teams.numbers, teams.line);
    return [
      {
        ...table,
        rows: flat.rows.map((row) => teamPrintCells(t, tab.key, row)),
        line_after: flat.lineAfter,
        team_starts: flat.teamStarts,
      },
    ];
  }
  if (tab.kind === "discipline") {
    const ordered = rosterOrder(listed, tab.key, tab.capacity, tab.line ?? "capacity", seeded);
    return [
      {
        ...table,
        rows: cells(PRINT_COLUMNS(t, tab.key), ordered.rows),
        line_after: ordered.line.after,
      },
    ];
  }
  const columns = tab.kind === "fencers" ? FENCERS_COLUMNS(t) : ITEM_COLUMNS(t, tab.key);
  return [{ ...table, rows: cells(columns, listed), line_after: null }];
}

/** One printed table as the route typesetting a single list takes it. */
export function rosterBody(table: PrintTable, english: boolean): RosterPrint {
  const { kind, key, ...list } = table;
  return { ...(kind === "category" ? { category: key } : { discipline: key }), ...list, english };
}

/** Offers a file the server answered with as a download, as the JSON export
 *  does. */
export function saveBlob(blob: Blob, filename: string) {
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = filename;
  link.click();
  URL.revokeObjectURL(link.href);
}

import { useRef, useState } from "react";

import type { ExclusivePair, TournamentDetail } from "../api";
import { pairKey, seedFor } from "../exclusivity";
import type { DisciplineRow } from "./disciplineRows";

/** A set of exclusive pairs keyed by the rows' `rowId`, never by slug: a slug
 *  edited on an unsaved row would orphan its pairs (design
 *  add-discipline-exclusivity D5). */
export type ExclusionSet = ReadonlySet<string>;

function rowIdsOf(key: string): [string, string] {
  const [a = "", b = ""] = key.split("\u0000");
  return [a, b];
}

/** The payload's slug pairs as rowIds, through each row's `originalSlug`. A
 *  pair naming a row the draft no longer holds is left out. */
export function loadExclusions(
  pairs: readonly ExclusivePair[],
  rows: readonly DisciplineRow[],
): ExclusionSet {
  const bySlug = new Map(rows.filter((row) => !row.isNew).map((row) => [row.originalSlug, row]));
  const loaded = new Set<string>();
  for (const [a, b] of pairs) {
    const first = bySlug.get(a);
    const second = bySlug.get(b);
    if (first !== undefined && second !== undefined) loaded.add(pairKey(first.rowId, second.rowId));
  }
  return loaded;
}

/** The pairs that mean something among these rows: both rows present and
 *  individual. A deleted row's pairs go with it on the server too. */
function among(set: ExclusionSet, rows: readonly DisciplineRow[]): Set<string> {
  const individual = new Set(rows.filter((row) => row.kind === "individual").map((r) => r.rowId));
  return new Set(
    [...set].filter((key) => {
      const [a, b] = rowIdsOf(key);
      return individual.has(a) && individual.has(b);
    }),
  );
}

function sameSet(a: ReadonlySet<string>, b: ReadonlySet<string>): boolean {
  return a.size === b.size && [...a].every((key) => b.has(key));
}

/** A row's pairs replaced by the seed its classification gives it against
 *  every other row, saved or drafted. */
function reseeded(set: ExclusionSet, row: DisciplineRow, rows: readonly DisciplineRow[]) {
  const next = new Set([...set].filter((key) => !rowIdsOf(key).includes(row.rowId)));
  for (const other of seedFor(row, rows)) next.add(pairKey(row.rowId, other.rowId));
  return next;
}

/** The disciplines section's draft of the exclusive pairs (design
 *  add-discipline-exclusivity D5), beside its draft of the rows. */
export function useExclusionDraft(detail: TournamentDetail, rows: readonly DisciplineRow[]) {
  const initialRows = useRef(rows);
  // what the server holds, as rowIds; the draft is compared against it
  const [baseline, setBaseline] = useState<ExclusionSet>(() =>
    loadExclusions(detail.exclusive_pairs, initialRows.current),
  );
  const [draft, setDraft] = useState<ExclusionSet>(baseline);

  const current = among(draft, rows);
  const saved = among(baseline, rows);
  // what the save would write if the organizer touched nothing: the stored
  // pairs plus the seed of every unsaved row, which the server writes alike
  const seeded = new Set(saved);
  for (const row of rows.filter((r) => r.isNew)) {
    for (const other of seedFor(row, rows)) seeded.add(pairKey(row.rowId, other.rowId));
  }

  return {
    /** The pairs as the dialog and the line read them. */
    pairs: current as ExclusionSet,
    /** Whether the save sends the set: whenever it differs from the stored
     *  one, a new row's seed included, so what the organizer saw is stored. */
    differs: !sameSet(current, saved),
    /** Whether the organizer changed anything beyond the seed — what the
     *  section counts as one unsaved change. */
    changed: !sameSet(current, seeded),
    replace: (next: ExclusionSet) => setDraft(next),
    /** A row added, or an unsaved row's identity confirmed: its pairs become
     *  its seed. `rows` is the draft with the row as it now stands. */
    seed: (row: DisciplineRow, all: readonly DisciplineRow[]) =>
      setDraft((prev) => reseeded(prev, row, all)),
    /** A saved row turned into a team discipline holds no pair; anything else
     *  about a saved row seeds nothing (owner, option a). */
    dropRow: (rowId: string) =>
      setDraft((prev) => new Set([...prev].filter((key) => !rowIdsOf(key).includes(rowId)))),
    /** A refetch with nothing pending in the section: both sides follow it. */
    reload: (fresh: TournamentDetail, freshRows: readonly DisciplineRow[]) => {
      const loaded = loadExclusions(fresh.exclusive_pairs, freshRows);
      setBaseline(loaded);
      setDraft(loaded);
    },
    /** The set as slug pairs once the discipline calls are done: a saved row
     *  by the slug the save returned, an untouched one by its original slug.
     *  A row whose creation failed has no slug, and its pairs wait. */
    slugPairs: (savedSlugs: ReadonlyMap<string, string>): ExclusivePair[] => {
      const slugOf = new Map(
        rows.map((row) => [
          row.rowId,
          savedSlugs.get(row.rowId) ?? (row.isNew ? undefined : row.originalSlug),
        ]),
      );
      const pairs: ExclusivePair[] = [];
      for (const key of current) {
        const [a, b] = rowIdsOf(key).map((rowId) => slugOf.get(rowId));
        if (a !== undefined && b !== undefined) pairs.push([a, b]);
      }
      return pairs;
    },
    /** After the set was stored: the draft is what the server now holds. */
    markSaved: () => setBaseline(draft),
  };
}

export type ExclusionDraft = ReturnType<typeof useExclusionDraft>;

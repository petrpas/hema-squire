import type { PoolBout } from "../floorApi";
import { type Draft, scoresOf } from "./drafts";

export interface Figures {
  v: number;
  ts: number;
  tr: number;
  /** This fencer's score against each opponent; null where not fenced. */
  against: Map<string, { score: number; won: boolean } | null>;
}

/** Each fencer's figures from the bouts as they stand on the screen, to be
 *  compared with the paper. The order is the server's alone (design
 *  split-pool-results D8). */
export function figuresOf(
  keys: readonly string[],
  bouts: readonly PoolBout[],
  draftOf: (bout: PoolBout) => Draft,
): Map<string, Figures> {
  const found = new Map<string, Figures>(
    keys.map((key) => [key, { v: 0, ts: 0, tr: 0, against: new Map() }]),
  );
  for (const bout of bouts) {
    const draft = draftOf(bout);
    const scores = scoresOf(draft);
    const sides = [
      { key: bout.a, other: bout.b, own: scores?.[0], theirs: scores?.[1] },
      { key: bout.b, other: bout.a, own: scores?.[1], theirs: scores?.[0] },
    ];
    for (const { key, other, own, theirs } of sides) {
      const row = found.get(key);
      if (row === undefined) continue;
      if (own === undefined || theirs === undefined) {
        if (draft.none) row.against.set(other, null);
        continue;
      }
      row.against.set(other, { score: own, won: own > theirs });
      row.ts += own;
      row.tr += theirs;
      if (own > theirs) row.v += 1;
    }
  }
  return found;
}

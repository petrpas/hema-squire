import type { TFunction } from "i18next";

import type { DrawPool, PoolBout, ReadBout } from "../floorApi";
import { sameDraft } from "../useDrafts";
import { type Draft, draftOf } from "./drafts";

/** The bouts of the pools whose photo waits for its check, by the bout's id. */
export function readBouts(pools: readonly DrawPool[]): Map<number, ReadBout> {
  const found = new Map<number, ReadBout>();
  for (const { bouts, reading } of pools) {
    if (reading?.state !== "ready") continue;
    const byNumber = new Map(reading.bouts.map((read) => [read.number, read]));
    for (const bout of bouts) {
      const read = byNumber.get(bout.ordinal);
      if (read !== undefined) found.set(bout.id, read);
    }
  }
  return found;
}

/** The bout as the form opens over what was read. A score that was not read
 *  gives way to a recorded one, and stays empty without it. */
export function readDraft(bout: PoolBout, read: ReadBout | undefined): Draft {
  const stored = draftOf(bout);
  if (read === undefined) return stored;
  const note = read.note ?? stored.note;
  const complete = read.score_a !== null && read.score_b !== null;
  if (!complete && bout.outcome_a !== null) return { ...stored, note };
  return {
    ...stored,
    a: String(read.score_a ?? ""),
    b: String(read.score_b ?? ""),
    none: false,
    note,
  };
}

/** What is to be compared with the paper at one bout, in words. */
export interface BoutCheck {
  doubts: string[];
  /** The recorded result, where confirming would replace it. */
  recorded: string | null;
}

export function checkOf(t: TFunction, bout: PoolBout, read: ReadBout): BoutCheck {
  const stored = draftOf(bout);
  const differs = bout.outcome_a !== null && !sameDraft(stored, readDraft(bout, read));
  const result = stored.none ? t("floor.pools.noBout") : `${stored.a}:${stored.b}`;
  return {
    doubts: read.doubts.map(({ code, score_a, score_b }) =>
      t(`floor.poolResults.doubts.${code}`, { a: score_a ?? "–", b: score_b ?? "–" }),
    ),
    recorded: differs
      ? t("floor.poolResults.recorded", {
          result: stored.note === "" ? result : `${result}, ${stored.note}`,
        })
      : null,
  };
}

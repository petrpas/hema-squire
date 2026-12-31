import { useState } from "react";

import type { PoolBout } from "../floorApi";
import { type Draft, draftOf, sameDraft } from "./drafts";

export type DraftFields = Partial<Pick<Draft, "a" | "b" | "none" | "note">>;

export interface Drafts {
  /** The bout as it stands on the screen: typed, or as stored. */
  of: (bout: PoolBout) => Draft;
  isUnsaved: (bout: PoolBout) => boolean;
  edit: (bout: PoolBout, fields: DraftFields) => void;
  /** These were stored as given. */
  saved: (sent: ReadonlyMap<number, Draft>) => void;
  /** Give up what was typed over a version someone has replaced. */
  dropStale: (stored: readonly PoolBout[]) => void;
}

/** What is typed and not saved, by bout. It stands above the open pool and the
 *  refreshed view, so neither drops it (design split-pool-results D8). */
export function useDrafts(): Drafts {
  const [drafts, setDrafts] = useState<Record<number, Draft>>({});

  /** The bout's draft, unless it is saved and the stored bout caught up. */
  function live(all: Record<number, Draft>, bout: PoolBout): Draft | undefined {
    const draft = all[bout.id];
    return draft?.saved && bout.version > draft.version ? undefined : draft;
  }

  return {
    of: (bout) => live(drafts, bout) ?? draftOf(bout),
    isUnsaved: (bout) => live(drafts, bout)?.saved === false,
    edit: (bout, fields) =>
      setDrafts((all) => {
        const before = live(all, bout) ?? draftOf(bout);
        // over a save the refresh has not brought back yet, the version is one on
        const version = before.saved ? before.version + 1 : before.version;
        const next = { ...before, ...fields, version, saved: false };
        const { [bout.id]: _, ...rest } = all;
        return sameDraft(next, draftOf(bout)) ? rest : { ...rest, [bout.id]: next };
      }),
    saved: (sent) =>
      setDrafts((all) => {
        const next = { ...all };
        for (const [id, draft] of sent) {
          const now = all[id];
          if (now === undefined) continue;
          // typed on while the save was under way
          next[id] = sameDraft(now, draft)
            ? { ...now, saved: true }
            : { ...now, version: draft.version + 1 };
        }
        return next;
      }),
    dropStale: (stored) =>
      setDrafts((all) => {
        const next = { ...all };
        for (const bout of stored) {
          const draft = all[bout.id];
          if (draft !== undefined && draft.version < bout.version) delete next[bout.id];
        }
        return next;
      }),
  };
}

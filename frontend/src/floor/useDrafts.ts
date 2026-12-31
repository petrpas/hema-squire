import { useState } from "react";

/** What every bout being typed has; the rest is each stage's own (design
 *  rework-floor-bracket-screen D11). */
export interface DraftBase {
  a: string;
  b: string;
  note: string;
  /** The version the typing started from; a stale one is refused. */
  version: number;
  /** Saved, and shown until the stored bout is read again. */
  saved: boolean;
}

export interface Versioned {
  id: number;
  version: number;
}

export type DraftFields<D extends DraftBase> = Partial<Omit<D, "version" | "saved">>;

export interface Drafts<B extends Versioned, D extends DraftBase> {
  /** The bout as it stands on the screen: typed, or as it was opened. */
  of: (bout: B) => D;
  /** What was typed over it, the same object until it is typed over again. */
  typed: (bout: B) => D | undefined;
  isUnsaved: (bout: B) => boolean;
  edit: (bout: B, fields: DraftFields<D>) => void;
  /** These were stored as given. */
  saved: (sent: ReadonlyMap<number, D>) => void;
  /** Give up what was typed over a version someone has replaced. */
  dropStale: (stored: readonly Versioned[]) => void;
}

/** Whether two drafts say the same, saved or not. */
export function sameDraft<D extends DraftBase>(x: D, y: D): boolean {
  const { saved: _x, ...typed } = x;
  const { saved: _y, ...other } = y;
  return JSON.stringify(typed) === JSON.stringify({ ...typed, ...other });
}

/** A typed score, or null where it is missing or not one. */
export function scoreOf(text: string, digits: number): number | null {
  const typed = text.trim();
  return /^\d+$/.test(typed) && typed.length <= digits ? Number(typed) : null;
}

/** Whether a bout ends otherwise than most do: with the winner on the point
 *  target and the loser under it. Time running out or a hit for more points
 *  ends one so as well, so it is only worth a second look. */
export function isOffTarget(scores: readonly [number, number], target: number | null): boolean {
  return target !== null && (Math.max(...scores) !== target || Math.min(...scores) >= target);
}

/** What is typed and not saved, by bout. It stands above the refreshed view and
 *  above what is open, so neither drops it (design split-pool-results D8), and
 *  over what a photo of the sheet gives, so neither does a reading that
 *  arrives. */
export function useDrafts<B extends Versioned, D extends DraftBase>(
  /** The bout before anything is typed: as read from a photo, or as stored. */
  opened: (bout: B) => D,
): Drafts<B, D> {
  const [drafts, setDrafts] = useState<Record<number, D>>({});

  /** The bout's draft, unless it is saved and the stored bout caught up. */
  function live(all: Record<number, D>, bout: B): D | undefined {
    const draft = all[bout.id];
    return draft?.saved && bout.version > draft.version ? undefined : draft;
  }

  return {
    of: (bout) => live(drafts, bout) ?? opened(bout),
    typed: (bout) => live(drafts, bout),
    isUnsaved: (bout) => live(drafts, bout)?.saved === false,
    edit: (bout, fields) =>
      setDrafts((all) => {
        const before = live(all, bout) ?? opened(bout);
        // over a save the refresh has not brought back yet, the version is one on
        const version = before.saved ? before.version + 1 : before.version;
        const next: D = { ...before, ...fields, version, saved: false };
        const { [bout.id]: _, ...rest } = all;
        return sameDraft(next, opened(bout)) ? rest : { ...rest, [bout.id]: next };
      }),
    saved: (sent) =>
      setDrafts((all) => {
        const next = { ...all };
        for (const [id, draft] of sent) {
          // nothing was typed over what a photo gave, which is saved as well
          const now = all[id] ?? draft;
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

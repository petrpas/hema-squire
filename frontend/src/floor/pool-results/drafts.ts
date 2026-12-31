import type { Outcome, PoolBout, ResultIn } from "../floorApi";

/** A bout as it is being typed. */
export interface Draft {
  a: string;
  b: string;
  /** Not fenced: it is saved without scores and counts for nobody. */
  none: boolean;
  note: string;
  /** The version the typing started from; a stale one is refused. */
  version: number;
  /** Saved, and shown until the stored bout is read again. */
  saved: boolean;
}

export function draftOf(bout: PoolBout): Draft {
  const none = bout.outcome_a === "no" || bout.outcome_b === "no";
  return {
    a: none || bout.score_a === null ? "" : String(bout.score_a),
    b: none || bout.score_b === null ? "" : String(bout.score_b),
    none,
    note: bout.note ?? "",
    version: bout.version,
    saved: false,
  };
}

export function sameDraft(x: Draft, y: Draft): boolean {
  return (
    x.a === y.a && x.b === y.b && x.none === y.none && x.note === y.note && x.version === y.version
  );
}

/** A typed score, or null where it is missing or not one. */
function score(text: string): number | null {
  return /^\d{1,2}$/.test(text.trim()) ? Number(text) : null;
}

/** Both scores of a bout that was fenced, once both are typed. */
export function scoresOf(draft: Draft): [number, number] | null {
  const a = score(draft.a);
  const b = score(draft.b);
  return draft.none || a === null || b === null ? null : [a, b];
}

/** Whether a bout ends otherwise than most do: with the winner on the point
 *  target and the loser under it. Time running out or a hit for more points
 *  ends one so as well, so it is only worth a second look. */
export function isUnusual(draft: Draft, target: number | null): boolean {
  const scores = scoresOf(draft);
  if (scores === null || target === null) return false;
  return Math.max(...scores) !== target || Math.min(...scores) >= target;
}

function outcomes(a: number, b: number): [Outcome, Outcome] {
  if (a === b) return ["draw", "draw"];
  return a > b ? ["win", "loss"] : ["loss", "win"];
}

/** What is recorded: the higher score wins and equal ones draw; a bout not
 *  fenced has the outcome No on both sides. Null while a score is missing. */
export function resultOf(draft: Draft): ResultIn | null {
  const scores: [number, number] | null = draft.none ? [0, 0] : scoresOf(draft);
  if (scores === null) return null;
  const [outcome_a, outcome_b] = draft.none ? (["no", "no"] as const) : outcomes(...scores);
  return {
    score_a: scores[0],
    score_b: scores[1],
    outcome_a,
    outcome_b,
    note: draft.note.trim() || null,
    version: draft.version,
  };
}

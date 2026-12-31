import type { Outcome, PoolBout, ResultIn } from "../floorApi";
import { type DraftBase, isOffTarget, scoreOf } from "../useDrafts";

/** A pool bout as it is being typed. */
export interface Draft extends DraftBase {
  /** Not fenced: it is saved without scores and counts for nobody. */
  none: boolean;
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

/** Both scores of a bout that was fenced, once both are typed. */
export function scoresOf(draft: Draft): [number, number] | null {
  const a = scoreOf(draft.a, 2);
  const b = scoreOf(draft.b, 2);
  return draft.none || a === null || b === null ? null : [a, b];
}

/** Whether the scores are worth a second look against the paper. */
export function isUnusual(draft: Draft, target: number | null): boolean {
  const scores = scoresOf(draft);
  return scores !== null && isOffTarget(scores, target);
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

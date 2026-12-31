import type { BracketBout, EliminationResult } from "../floorApi";
import { type DraftBase, isOffTarget, scoreOf } from "../useDrafts";

export type SideName = "a" | "b";

/** An elimination bout as it is being typed. */
export interface Draft extends DraftBase {
  /** The side that did not turn up. */
  out: SideName | null;
}

export const other = (side: SideName): SideName => (side === "a" ? "b" : "a");

export function winnerOf(bout: BracketBout): SideName | null {
  if (bout.outcome_a === null) return null;
  return bout.outcome_a === "win" || bout.outcome_b === "no" ? "a" : "b";
}

export function draftOf(bout: BracketBout): Draft {
  return {
    a: bout.score_a === null ? "" : String(bout.score_a),
    b: bout.score_b === null ? "" : String(bout.score_b),
    out: bout.outcome_a === "no" ? "a" : bout.outcome_b === "no" ? "b" : null,
    note: bout.note ?? "",
    version: bout.version,
    saved: false,
  };
}

/** The scores as typed: both, neither, or what is wrong with them. */
type Scores =
  | { kind: "both"; scores: [number, number] }
  | { kind: "none" }
  | { kind: "missing"; side: SideName }
  | { kind: "invalid"; side: SideName };

export function scoresOf(draft: Draft): Scores {
  const [blankA, blankB] = [draft.a.trim() === "", draft.b.trim() === ""];
  if (blankA && blankB) return { kind: "none" };
  const [a, b] = [scoreOf(draft.a, 3), scoreOf(draft.b, 3)];
  if (a === null && !blankA) return { kind: "invalid", side: "a" };
  if (b === null && !blankB) return { kind: "invalid", side: "b" };
  if (a === null) return { kind: "missing", side: "a" };
  if (b === null) return { kind: "missing", side: "b" };
  return { kind: "both", scores: [a, b] };
}

/** What saving does: sends a result, asks for what it lacks, or nothing. */
export type Decision =
  | { kind: "send"; result: EliminationResult }
  | { kind: "ask"; what: "winner" | "note" }
  | { kind: "ask"; what: "score" | "invalid"; side: SideName }
  | { kind: "nothing" };

/** The result with this side advancing, by the arrow at its row: with the
 *  scores typed, both or none (design rework-floor-bracket-screen D5). */
export function wonBy(bout: BracketBout, draft: Draft, side: SideName, changed: boolean): Decision {
  // whoever is sent on did turn up
  const out = draft.out === side ? null : draft.out;
  if (!changed && winnerOf(bout) === side) return { kind: "nothing" };
  const note = draft.note.trim() || null;
  if (out !== null && note === null) return { kind: "ask", what: "note" };
  const typed = scoresOf(draft);
  if (out === null && typed.kind === "missing") {
    return { kind: "ask", what: "score", side: typed.side };
  }
  if (out === null && typed.kind === "invalid") {
    return { kind: "ask", what: "invalid", side: typed.side };
  }
  const [score_a, score_b] = out === null && typed.kind === "both" ? typed.scores : [null, null];
  const lost = out === null ? "loss" : "no";
  return {
    kind: "send",
    result: {
      score_a,
      score_b,
      outcome_a: side === "a" ? "win" : lost,
      outcome_b: side === "b" ? "win" : lost,
      note,
      version: draft.version,
    },
  };
}

/** What Enter does: the higher score wins. A bout already recorded keeps its
 *  winner where its scores were not touched. */
export function byScore(bout: BracketBout, draft: Draft, changed: boolean): Decision {
  if (!changed) return { kind: "nothing" };
  if (draft.out !== null) return wonBy(bout, draft, other(draft.out), changed);
  const stored = draftOf(bout);
  const typed = scoresOf(draft);
  const untouched = draft.a === stored.a && draft.b === stored.b;
  const winner = stored.out === null ? winnerOf(bout) : null;
  if (winner !== null && (untouched || typed.kind === "none")) {
    return wonBy(bout, draft, winner, changed);
  }
  if (typed.kind === "none") return { kind: "ask", what: "winner" };
  // what is missing or wrong is asked for whoever would win
  if (typed.kind !== "both") return wonBy(bout, draft, "a", changed);
  const [a, b] = typed.scores;
  if (a === b) return { kind: "ask", what: "winner" };
  return wonBy(bout, draft, a > b ? "a" : "b", changed);
}

/** Why the scores are worth a second look against the paper: the bout ended
 *  off its point target, or its winner has no more points than the other. */
export function unusual(
  bout: BracketBout,
  draft: Draft,
  target: number | null,
): "winner" | "target" | null {
  const typed = scoresOf(draft);
  if (draft.out !== null || typed.kind !== "both") return null;
  const [a, b] = typed.scores;
  const winner = winnerOf(bout);
  const stored = draftOf(bout);
  if (winner !== null && draft.a === stored.a && draft.b === stored.b) {
    if (winner === "a" ? a <= b : b <= a) return "winner";
  }
  return isOffTarget(typed.scores, target) ? "target" : null;
}

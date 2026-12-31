import type { BracketMatch } from "../floorApi";

/** The first-round places of one part: the piece of the bracket that is
 *  printed, cut out and fenced on one piste. */
const PART = 16;

/** Which part of the bracket a match stands in. The rounds that follow the
 *  parts are the last one (design rework-floor-bracket-screen D7). */
export function partOf(size: number, match: BracketMatch): number {
  if (size <= PART) return 0;
  const inPart = Math.log2(PART);
  return match.round < inPart ? match.position >> (inPart - 1 - match.round) : size / PART;
}

/** The matches as they are typed in: part by part, in each by round and then
 *  by number. It is the order of Tab and of what Enter goes on to. */
export function inOrder(size: number, matches: readonly BracketMatch[]): BracketMatch[] {
  return [...matches].sort(
    (x, y) =>
      partOf(size, x) - partOf(size, y) || x.round - y.round || Number(x.number) - Number(y.number),
  );
}

export function sameMatch(x: BracketMatch, y: BracketMatch): boolean {
  return x.round === y.round && x.position === y.position;
}

export function isRecorded(match: BracketMatch): boolean {
  return match.bout !== null && match.bout.outcome_a !== null;
}

/** The match to go on to after `from`: the next one that waits for its result
 *  in the same part, from its beginning again; another part's only when this
 *  one has none. */
export function nextOpen(
  size: number,
  matches: readonly BracketMatch[],
  from: BracketMatch,
): BracketMatch | null {
  const ordered = inOrder(size, matches);
  const at = ordered.findIndex((match) => sameMatch(match, from));
  const open = [...ordered.slice(at + 1), ...ordered.slice(0, at)].filter(
    (match) => match.bout !== null && !isRecorded(match),
  );
  return open.find((match) => partOf(size, match) === partOf(size, from)) ?? open[0] ?? null;
}

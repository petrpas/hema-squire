import type {
  BracketMatch,
  BracketShape,
  BracketSide,
  BracketView,
  EliminationResult,
} from "../floorApi";

// A bracket that answers as the server does: every bout from the start, a bout
// to record once both its sides are known, the winner in the next round.

export const NAME = (seed: number) => `Šermíř ${seed}`;

function seedOrder(size: number): number[] {
  let order = [1, 2];
  while (order.length < size) {
    const doubled = order.length * 2;
    order = order.flatMap((seed) => [seed, doubled + 1 - seed]);
  }
  return order;
}

const standing = (seed: number): BracketSide => ({ key: `s${seed}`, seed, waits: null });

function shapeOf(advancing: number, third: boolean): BracketShape {
  const size = 2 ** Math.ceil(Math.log2(advancing));
  const rounds = Math.log2(size);
  const order = seedOrder(size);
  const matches: BracketMatch[] = [];
  let coming: BracketSide[] = [];
  const add = (round: number, position: number, number: number, a: BracketSide, b: BracketSide) =>
    matches.push({
      round,
      position,
      number,
      third: round === rounds - 1 && position === 1,
      a,
      b,
      piste_id: 1,
      starts_at: "2099-12-05T13:20:00Z",
      bout: null,
    });
  const waits = (round: number, number: number, loser = false): BracketSide => ({
    key: null,
    seed: null,
    waits: { round, number, loser },
  });
  for (let position = 0; position < size / 2; position++) {
    const [a = 0, b = 0] = order.slice(2 * position, 2 * position + 2);
    if (Math.max(a, b) > advancing) {
      coming.push(standing(Math.min(a, b)));
      continue;
    }
    const number = matches.length + 1;
    add(0, position, number, standing(a), standing(b));
    coming.push(waits(0, number));
  }
  for (let round = 1; round < rounds; round++) {
    const next: BracketSide[] = [];
    for (let position = 0; position < size / 2 ** (round + 1); position++) {
      const [a, b] = coming.slice(2 * position, 2 * position + 2);
      if (a && b) add(round, position, position + 1, a, b);
      next.push(waits(round, position + 1));
    }
    coming = next;
  }
  if (third && rounds > 1)
    add(rounds - 1, 1, 2, waits(rounds - 2, 1, true), waits(rounds - 2, 2, true));
  return { size, advancing, third_place: third, matches };
}

function names(advancing: number): Record<string, string> {
  return Object.fromEntries(
    Array.from({ length: advancing }, (_, i) => [`s${i + 1}`, NAME(i + 1)] as const),
  );
}

export function proposalView(advancing: number, unplaced: string[] = []): BracketView {
  return {
    state: "waiting",
    pools_closed: true,
    source: null,
    names: names(advancing),
    proposal: { ...shapeOf(advancing, true), unplaced },
    bracket: null,
  };
}

/** The bouts whose sides are known get what is recorded about them. */
function opened(match: BracketMatch): BracketMatch {
  if (match.bout !== null || match.a.key === null || match.b.key === null) return match;
  return {
    ...match,
    bout: {
      id: 100 * (match.round + 1) + match.position,
      version: 0,
      score_a: null,
      score_b: null,
      outcome_a: null,
      outcome_b: null,
      note: null,
    },
  };
}

export function confirmedView(advancing: number, third = true): BracketView {
  const shape = shapeOf(advancing, third);
  return {
    state: "seeded",
    pools_closed: true,
    source: null,
    names: names(advancing),
    proposal: null,
    bracket: { ...shape, matches: shape.matches.map(opened), closed_at: null },
  };
}

export function matchAt(view: BracketView, round: number, position: number): BracketMatch {
  const found = view.bracket?.matches.find((m) => m.round === round && m.position === position);
  if (found === undefined) throw new Error(`no match ${round}:${position}`);
  return found;
}

export const won: Omit<EliminationResult, "version"> = {
  score_a: 7,
  score_b: 4,
  outcome_a: "win",
  outcome_b: "loss",
  note: null,
};

/** The bracket once the bout is recorded so. */
export function recorded(
  view: BracketView,
  id: number,
  result: Omit<EliminationResult, "version"> = won,
): BracketView {
  const { bracket } = view;
  const match = bracket?.matches.find((m) => m.bout?.id === id);
  if (!bracket || !match?.bout) throw new Error(`no bout ${id}`);
  const { version: _, ...stored } = { version: 0, ...result };
  const winner = result.outcome_a === "win" || result.outcome_b === "no" ? "a" : "b";
  const fill = (side: BracketSide): BracketSide =>
    side.waits !== null && side.waits.round === match.round && side.waits.number === match.number
      ? { ...match[side.waits.loser === (winner === "a") ? "b" : "a"], waits: null }
      : side;
  const matches = bracket.matches.map((m) =>
    m === match
      ? { ...m, bout: { id, version: (m.bout?.version ?? 0) + 1, ...stored } }
      : opened({ ...m, a: fill(m.a), b: fill(m.b) }),
  );
  const closed = matches.every((m) => m.bout !== null && m.bout.outcome_a !== null);
  return { ...view, state: closed ? "closed" : "running", bracket: { ...bracket, matches } };
}

/** Every bout of the rounds before `round` won by its first side. */
export function playedTo(view: BracketView, round: number): BracketView {
  let now = view;
  for (;;) {
    const next = now.bracket?.matches.find(
      (m) => m.round < round && m.bout !== null && m.bout.outcome_a === null,
    );
    if (!next?.bout) return now;
    now = recorded(now, next.bout.id);
  }
}

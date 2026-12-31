import type { FloorSetup, PoolBout, PoolsView, StatsRow } from "../floorApi";

// Two pools of three for the tests of the pools' tabs: Adéla, Boris and Cyril
// in the first, Dana, Emil and Filip in the second.

export const NAMES: Record<string, string> = {
  a: "Adéla",
  b: "Boris",
  c: "Cyril",
  d: "Dana",
  e: "Emil",
  f: "Filip",
};

export function bout(id: number, a: string, b: string, fields: Partial<PoolBout> = {}): PoolBout {
  return {
    id,
    ordinal: (id % 10) + 1,
    a,
    b,
    score_a: null,
    score_b: null,
    outcome_a: null,
    outcome_b: null,
    note: null,
    recorded_by: null,
    version: 0,
    ...fields,
  };
}

/** A recorded bout, the first fencer winning. */
export const won: Partial<PoolBout> = {
  score_a: 5,
  score_b: 3,
  outcome_a: "win",
  outcome_b: "loss",
  version: 1,
};

function pool(number: number, keys: string[], bouts: PoolBout[]) {
  return {
    number,
    wave: 1,
    piste_id: number,
    planned_start: null,
    members: keys.map((key, i) => ({
      key,
      seed: number + 2 * i,
      club: null,
      nationality: null,
      team: null,
    })),
    initials: keys.map((key) => NAMES[key]?.slice(0, 1) ?? key),
    bouts,
  };
}

export function stats(key: string, v = 1): StatsRow {
  return { key, v, m: 2, vm: v / 2, ts: 8, tr: 6, ind: 2 };
}

/** Who is not ranked yet is stated, as the server states it: everyone while the
 *  pools run, nobody once they are complete, unless `waiting` says otherwise. */
export function poolsView(
  fields: Partial<PoolsView> = {},
  first: PoolBout[] = [bout(10, "a", "b"), bout(11, "b", "c"), bout(12, "c", "a")],
  second: PoolBout[] = [bout(20, "d", "e"), bout(21, "e", "f"), bout(22, "f", "d")],
): PoolsView {
  const everyone = Object.keys(NAMES);
  const settled = fields.state === "complete" || fields.state === "closed";
  const waiting = fields.waiting ?? { fencers: settled ? [] : everyone, teams: [] };
  const score = { snake: 0, club: 0, nationality: 0, wave: 0, total: 0 };
  return {
    state: "running",
    checkin_closed: true,
    names: NAMES,
    draw: {
      spread: null,
      score,
      drawn_score: score,
      altered: false,
      announced_at: "2099-12-05T08:00:00Z",
      closed_at: null,
      pools: [pool(1, ["a", "b", "c"], first), pool(2, ["d", "e", "f"], second)],
    },
    standings: {
      pools: [],
      ranking: everyone.filter((k) => !waiting.fencers.includes(k)).map((k) => stats(k)),
      warnings: [],
    },
    stopped: [],
    advance: 4,
    waiting,
    ...fields,
  };
}

export const poolsSetup: FloorSetup = {
  disciplines: [
    { id: 2, slug: "LS", name: "Longsword", kind: "individual" },
    { id: 3, slug: "LT", name: "Longsword Teams", kind: "team" },
  ],
  persons: [],
  scope: { plan_schedule: true, multi_day: false, plan_officials: false, fencing_referees: false },
  days: { stored: true, days: [] },
  pistes: [
    { id: 1, name: "A" },
    { id: 2, name: "B" },
  ] as FloorSetup["pistes"],
  formats: [],
  officials: [],
  params: { slack_percent: 10, min_rest_minutes: 10, rotate_referees: false },
  preferences: { pool_size: "larger", club_weight: 10, nationality_weight: 3 },
};

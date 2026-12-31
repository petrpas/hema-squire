import type { DrawPool, PoolBout, PoolsView } from "../floorApi";

export interface Progress {
  done: number;
  total: number;
  complete: boolean;
}

export function isRecorded(bout: PoolBout): boolean {
  return bout.outcome_a !== null;
}

/** How many of a pool's bouts have a result. A missing bout of somebody who
 *  does not continue waits for nobody, so it is not counted (spec floor-pools,
 *  The pools have four states). */
export function progressOf(pool: DrawPool, stopped: readonly string[] = []): Progress {
  const counted = pool.bouts.filter(
    (bout) => isRecorded(bout) || !(stopped.includes(bout.a) || stopped.includes(bout.b)),
  );
  const done = counted.filter(isRecorded).length;
  return { done, total: counted.length, complete: done === counted.length };
}

/** The numbers of the pools that still wait for a result. */
export function incompletePools(view: PoolsView): number[] {
  return (view.draw?.pools ?? [])
    .filter((pool) => !progressOf(pool, view.stopped).complete)
    .map((pool) => pool.number);
}

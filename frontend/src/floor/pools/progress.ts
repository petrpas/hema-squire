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

/** Who has fenced all the bouts of their pool. A missing bout against somebody
 *  who does not continue is not theirs to fence any more; one who stopped has
 *  finished only with every bout recorded. */
export function finishedFencers(view: PoolsView): Set<string> {
  const stopped = view.stopped ?? [];
  const missing = new Set<string>();
  for (const bout of (view.draw?.pools ?? []).flatMap((pool) => pool.bouts)) {
    if (isRecorded(bout)) continue;
    if (stopped.includes(bout.a) || !stopped.includes(bout.b)) missing.add(bout.a);
    if (stopped.includes(bout.b) || !stopped.includes(bout.a)) missing.add(bout.b);
  }
  const everyone = (view.draw?.pools ?? []).flatMap((pool) => pool.members.map((m) => m.key));
  return new Set(everyone.filter((key) => !missing.has(key)));
}

/** The teams with at least as many finished fencers as a team has to have. */
export function finishedTeams(view: PoolsView, fencers: ReadonlySet<string>): Set<string> {
  return new Set(
    (view.teams ?? [])
      .filter((team) => team.members.filter((m) => fencers.has(m)).length >= team.places.length)
      .map((team) => team.key),
  );
}

/** The numbers of the pools that still wait for a result. */
export function incompletePools(view: PoolsView): number[] {
  return (view.draw?.pools ?? [])
    .filter((pool) => !progressOf(pool, view.stopped).complete)
    .map((pool) => pool.number);
}

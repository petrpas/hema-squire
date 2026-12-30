import type { DrawPool } from "../../floorApi";

export interface Wave {
  number: number;
  /** The earliest planned start in the wave. */
  start: string | null;
  pools: DrawPool[];
}

/** Whether the pools stand on pistes in waves. A draw made without a schedule
 *  names neither, whatever Setup says since (spec floor-draw). */
export function isPlaced(schedule: boolean, pools: readonly DrawPool[]): boolean {
  return schedule && pools.every((pool) => pool.piste_id !== null);
}

export function wavesOf(pools: readonly DrawPool[]): Wave[] {
  const found = new Map<number, DrawPool[]>();
  for (const pool of pools) found.set(pool.wave, [...(found.get(pool.wave) ?? []), pool]);
  return [...found]
    .sort(([a], [b]) => a - b)
    .map(([number, held]) => {
      const starts = held.flatMap((pool) => pool.planned_start ?? []);
      starts.sort((a, b) => Date.parse(a) - Date.parse(b));
      return { number, start: starts[0] ?? null, pools: held };
    });
}

/** The pistes the pools stand on, in the order of Setup. */
export function pistesOf(
  pools: readonly DrawPool[],
  pistes: Map<number, string>,
): { id: number; name: string }[] {
  const used = new Set(pools.flatMap((pool) => pool.piste_id ?? []));
  const known = [...pistes].filter(([id]) => used.has(id)).map(([id, name]) => ({ id, name }));
  const gone = [...used].filter((id) => !pistes.has(id)).map((id) => ({ id, name: String(id) }));
  return [...known, ...gone];
}

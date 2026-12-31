import { useCallback, useEffect, useState } from "react";

import {
  type FloorDiscipline,
  type FloorSetup,
  floorApi,
  type PoolsView,
  poolsApi,
} from "../floorApi";
import { usePolled } from "../usePolled";

export interface PoolsState {
  setup: FloorSetup;
  selected: FloorDiscipline;
  /** The discipline whose pools this one takes over; the view is then its. */
  source: FloorDiscipline | undefined;
  view: PoolsView | null;
  failed: boolean;
  reload: () => void;
}

/** The pools of the chosen discipline, which `pools`, `pool-results` and
 *  `ranking` all read (design split-pool-results D1). Refreshed every fifteen
 *  seconds. Null until Setup is read. */
export function usePoolsView(
  slug: string,
  discipline: string | undefined,
  /** The discipline kept across the console, for an address naming none. */
  fallback: string | undefined,
): PoolsState | null {
  const [setup, setSetup] = useState<FloorSetup | null>(null);

  useEffect(() => {
    floorApi.setup(slug).then(setSetup, () => setSetup(null));
  }, [slug]);

  const selected =
    setup?.disciplines.find((d) => d.slug === discipline) ??
    setup?.disciplines.find((d) => d.slug === fallback) ??
    setup?.disciplines[0];
  // a discipline that takes over fences no pools of its own (spec floor-pools)
  const sourceId = setup?.formats.find((f) => f.discipline_id === selected?.id)?.takes_pools_from;
  const source = setup?.disciplines.find((d) => d.id === sourceId);
  const shown = source?.id ?? selected?.id;
  const fetchView = useCallback(
    (): Promise<PoolsView | null> =>
      shown === undefined ? Promise.resolve(null) : poolsApi.view(slug, shown),
    [slug, shown],
  );
  const { data, failed, reload } = usePolled(fetchView, shown);

  if (setup === null || selected === undefined) return null;
  return { setup, selected, source, view: data, failed, reload };
}

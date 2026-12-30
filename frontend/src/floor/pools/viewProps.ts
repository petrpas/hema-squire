import type { PoolsView } from "../floorApi";

/** What every state of the pools tab is given, its work and its panel alike. */
export interface ViewProps {
  slug: string;
  discipline: number;
  view: PoolsView;
  name: (key: string) => string;
  /** The pistes' names by id, in the order of Setup. */
  pistes: Map<number, string>;
  /** Whether a schedule is planned; without one there are no waves (spec
   *  floor-draw). */
  schedule: boolean;
  onChanged: () => void;
}

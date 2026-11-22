import type { Variant, Variants } from "../floorApi";

/** The variants asked for, shared by the tab row that asks and the work that
 *  shows them. */
export interface VariantsState {
  found: Variants | null;
  busy: boolean;
  failed: boolean;
  ask: () => Promise<void>;
  choose: (variant: Variant) => Promise<void>;
}

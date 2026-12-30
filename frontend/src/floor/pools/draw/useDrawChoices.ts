import { useState } from "react";

import type { Category } from "./marks";

/** What is picked for a swap: a fencer, or a whole pool. */
export type Picked = { kind: "fencer"; key: string } | { kind: "pool"; number: number };

interface Choices {
  highlight: Category | null;
  /** "Aktivovat režim výměn" */
  swaps: boolean;
  picked: Picked | null;
}

export interface DrawChoices extends Choices {
  setHighlight: (highlight: Category | null) => void;
  setSwaps: (swaps: boolean) => void;
  setPicked: (picked: Picked | null) => void;
}

const NONE: Choices = { highlight: null, swaps: false, picked: null };

/** How the draw is looked at, shared by the grid and the panel. Nothing is
 *  stored, and another discipline starts anew (design
 *  rework-floor-draw-screen D8). */
export function useDrawChoices(discipline: number | undefined): DrawChoices {
  const [choices, setChoices] = useState(NONE);
  const [chosenFor, setChosenFor] = useState(discipline);
  if (chosenFor !== discipline) {
    setChosenFor(discipline);
    setChoices(NONE);
  }
  return {
    ...choices,
    setHighlight: (highlight) => setChoices((now) => ({ ...now, highlight })),
    setSwaps: (swaps) => setChoices((now) => ({ ...now, swaps, picked: null })),
    setPicked: (picked) => setChoices((now) => ({ ...now, picked })),
  };
}

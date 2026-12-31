import { useState } from "react";

import type { Highlighting } from "./marks";

/** What is picked for a swap: a fencer, or a whole pool. */
export type Picked = { kind: "fencer"; key: string } | { kind: "pool"; number: number };

interface Choices {
  highlight: Highlighting;
  /** "Aktivovat režim výměn" */
  swaps: boolean;
  picked: Picked | null;
}

export interface DrawChoices extends Choices {
  setHighlight: (highlight: Highlighting) => void;
  setSwaps: (swaps: boolean) => void;
  setPicked: (picked: Picked | null) => void;
}

const INITIAL: Choices = { highlight: "none", swaps: false, picked: null };

/** How the draw is looked at, shared by the grid and the panel. Nothing is
 *  stored, and another discipline starts anew (design
 *  rework-floor-draw-screen D8). */
export function useDrawChoices(discipline: number | undefined): DrawChoices {
  const [choices, setChoices] = useState(INITIAL);
  const [chosenFor, setChosenFor] = useState(discipline);
  if (chosenFor !== discipline) {
    setChosenFor(discipline);
    setChoices(INITIAL);
  }
  return {
    ...choices,
    setHighlight: (highlight) => setChoices((now) => ({ ...now, highlight })),
    setSwaps: (swaps) => setChoices((now) => ({ ...now, swaps, picked: null })),
    setPicked: (picked) => setChoices((now) => ({ ...now, picked })),
  };
}

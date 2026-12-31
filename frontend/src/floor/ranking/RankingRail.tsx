import type { ViewProps } from "../pools/viewProps";
import { PoolsGate } from "./PoolsGate";
import { PrintRanking } from "./PrintRanking";
import { useAdvance } from "./useAdvance";

/** The panel of `ranking`: the gate and the print. Both use the counts typed
 *  last, so they are held here (design choose-how-many-advance D7). */
export function RankingRail(props: ViewProps) {
  const advance = useAdvance(props);
  return (
    <>
      <PoolsGate {...props} advance={advance} />
      <PrintRanking {...props} advance={advance} />
    </>
  );
}

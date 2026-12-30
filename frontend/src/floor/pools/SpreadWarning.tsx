import { useTranslation } from "react-i18next";

import type { Spread } from "../floorApi";

/** Teammates cannot be kept apart: a fact of the draw, so nothing dismisses
 *  it (spec floor-draw, A team is spread evenly over the pools). */
export function SpreadWarning({ spread }: { spread: Spread }) {
  const { t } = useTranslation();
  return (
    <p className="floor-missing">
      {t("floor.pools.together", {
        pools: spread.pools,
        largest: spread.largest,
        most: spread.most,
      })}
    </p>
  );
}

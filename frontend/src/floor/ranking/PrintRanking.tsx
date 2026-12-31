import { useTranslation } from "react-i18next";

import { poolsApi } from "../floorApi";
import { openPdf } from "../pdf";
import type { ViewProps } from "../pools/viewProps";

/** "Vytisknout pořadí": the ranking for the wall, once no bout waits for its
 *  result (spec floor-pools, The ranking prints for the wall). */
export function PrintRanking({ slug, discipline, view }: ViewProps) {
  const { t } = useTranslation();
  if (view.state !== "complete" && view.state !== "closed") return null;
  return (
    <section className="rail-card">
      <button
        type="button"
        className="secondary"
        onClick={() => void openPdf(poolsApi.rankingUrl(slug, discipline))}
      >
        {t("floor.ranking.print")}
      </button>
    </section>
  );
}

import { useTranslation } from "react-i18next";

import { poolsApi } from "../floorApi";
import { openPdf } from "../pdf";

/** "Vytisknout skupiny": the pools for the wall and every sheet, once the
 *  draw is announced (spec floor-pools, Pool sheets list the bouts in
 *  order). */
export function PrintSheets({ slug, discipline }: { slug: string; discipline: number }) {
  const { t } = useTranslation();
  return (
    <section className="rail-card">
      <button
        type="button"
        className="secondary"
        onClick={() => void openPdf(poolsApi.sheetsUrl(slug, discipline))}
      >
        {t("floor.pools.printAll")}
      </button>
    </section>
  );
}

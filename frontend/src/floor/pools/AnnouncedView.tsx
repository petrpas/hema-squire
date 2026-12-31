import { useTranslation } from "react-i18next";

import { poolsApi } from "../floorApi";
import { openPdf } from "../pdf";
import { DrawGrid } from "./draw/DrawGrid";
import { isPlaced } from "./draw/places";
import type { ViewProps } from "./viewProps";

/** The announced pools, laid out as the draw was, with nothing left to swap
 *  and each pool's sheet printed beside it (spec floor-pools). */
export function AnnouncedView({ slug, discipline, view, name, pistes, schedule }: ViewProps) {
  const { t } = useTranslation();
  if (view.draw === null) return null;
  return (
    <section className="rail-card">
      <h2>{t("floor.tabs.pools")}</h2>
      <DrawGrid
        pools={view.draw.pools}
        pistes={pistes}
        context={{
          name,
          highlight: null,
          compact: true,
          swaps: false,
          placed: isPlaced(schedule, view.draw.pools),
          picked: null,
          onPick: () => {},
          onPrint: (number) => void openPdf(poolsApi.sheetUrl(slug, discipline, number)),
        }}
      />
    </section>
  );
}

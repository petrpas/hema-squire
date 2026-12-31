import { useTranslation } from "react-i18next";

import type { StatsRow } from "../floorApi";
import { type RankedProps, RankedRows } from "./RankedRows";

/** The fencers' ranking, with every figure that decides it (spec floor-pools,
 *  Standings rank by four criteria). */
export function RankingTable({
  rows,
  seeds,
  ...ranked
}: RankedProps & { rows: StatsRow[]; seeds: ReadonlyMap<string, number> }) {
  const { t } = useTranslation();
  return (
    <div className="floor-ranking-scroll">
      <table className="sheet-table floor-ranking">
        <thead>
          <tr>
            <th scope="col">#</th>
            <th scope="col">{t("floor.data.name")}</th>
            <th scope="col">V</th>
            <th scope="col">M</th>
            <th scope="col">V/M</th>
            <th scope="col">TS</th>
            <th scope="col">TR</th>
            <th scope="col">{t("floor.pools.index")}</th>
            <th scope="col">{t("floor.ranking.seed")}</th>
            <th scope="col">
              <span className="visually-hidden">{t("floor.ranking.action")}</span>
            </th>
          </tr>
        </thead>
        <RankedRows
          rows={rows}
          columns={7}
          figures={(row) => (
            <>
              <td>{row.v}</td>
              <td>{row.m}</td>
              <td>{row.vm.toFixed(2)}</td>
              <td>{row.ts}</td>
              <td>{row.tr}</td>
              <td>{row.ind}</td>
              <td>{seeds.get(row.key)}</td>
            </>
          )}
          {...ranked}
        />
      </table>
    </div>
  );
}

import { Fragment, type ReactNode } from "react";
import { useTranslation } from "react-i18next";

import { StopAction } from "./StopAction";

/** What both rankings are given besides their rows. */
export interface RankedProps {
  /** How many advance; the line stands under the last of them. Undefined
   *  while results are missing. */
  cut?: number;
  stopped: readonly string[];
  name: (key: string) => string;
  /** Marks an entrant "Nepokračuje" or takes the mark back; undefined once the
   *  pools are closed. */
  onStop?: (key: string, stop: boolean) => void;
}

/** The body of a ranking, of fencers or of teams: the place, the name, the
 *  table's own figures, the mark, and the line under the last who advances. */
export function RankedRows<Row extends { key: string }>({
  rows,
  columns,
  figures,
  cut,
  stopped,
  name,
  onStop,
}: RankedProps & {
  rows: Row[];
  /** How many cells `figures` draws. */
  columns: number;
  figures: (row: Row) => ReactNode;
}) {
  const { t } = useTranslation();
  return (
    <tbody>
      {rows.map((row, index) => {
        const out = stopped.includes(row.key);
        return (
          <Fragment key={row.key}>
            <tr>
              <td>{index + 1}</td>
              <th scope="row">
                {name(row.key)}
                {out && <span className="muted"> · {t("floor.ranking.stopped")}</span>}
              </th>
              {figures(row)}
              <td>
                {onStop && <StopAction stopped={out} onStop={(stop) => onStop(row.key, stop)} />}
              </td>
            </tr>
            {cut === index + 1 && (
              <tr className="floor-cut">
                <td colSpan={columns + 3}>
                  {t("floor.pools.advanceCount", { count: cut, total: rows.length })}
                </td>
              </tr>
            )}
          </Fragment>
        );
      })}
    </tbody>
  );
}

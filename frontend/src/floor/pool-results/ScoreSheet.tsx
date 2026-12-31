import { useTranslation } from "react-i18next";

import type { DrawPool } from "../floorApi";
import { figuresOf } from "./figures";
import type { Drafts } from "./useDrafts";

/** The pool's table as the paper sheet has it, following the scores as they
 *  are typed (spec floor-pools, Results are entered one pool at a time). */
export function ScoreSheet({
  pool,
  drafts,
  name,
}: {
  pool: DrawPool;
  drafts: Drafts;
  name: (key: string) => string;
}) {
  const { t } = useTranslation();
  const keys = pool.members.map((member) => member.key);
  const figures = figuresOf(keys, pool.bouts, drafts.of);

  function cell(row: string, column: string): string {
    if (row === column) return "";
    const own = figures.get(row)?.against.get(column);
    return own === null ? "–" : String(own ?? "");
  }

  return (
    <div className="floor-entry-sheet">
      <table className="sheet-table floor-score-sheet">
        <thead>
          <tr>
            <th scope="col">{t("floor.data.name")}</th>
            {keys.map((key, index) => (
              <th
                key={key}
                scope="col"
                title={name(key)}
                className={index === 0 ? "floor-score-part" : undefined}
              >
                {pool.initials[index] ?? index + 1}
              </th>
            ))}
            <th scope="col" className="floor-score-part">
              V
            </th>
            <th scope="col">TS</th>
            <th scope="col">TR</th>
            <th scope="col">{t("floor.pools.index")}</th>
          </tr>
        </thead>
        <tbody>
          {keys.map((row) => {
            const own = figures.get(row);
            return (
              <tr key={row}>
                <th scope="row">{name(row)}</th>
                {keys.map((column, index) => (
                  <td
                    key={column}
                    className={[
                      index === 0 ? "floor-score-part" : "",
                      row === column ? "floor-score-self" : "",
                    ].join(" ")}
                  >
                    {cell(row, column)}
                  </td>
                ))}
                <td className="floor-score-part">{own?.v ?? 0}</td>
                <td>{own?.ts ?? 0}</td>
                <td>{own?.tr ?? 0}</td>
                <td>{(own?.ts ?? 0) - (own?.tr ?? 0)}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}

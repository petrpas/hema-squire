import { useTranslation } from "react-i18next";

import type { DrawPool, PoolBout } from "../floorApi";
import type { Drafts } from "../useDrafts";
import type { Draft } from "./drafts";
import { figuresOf } from "./figures";

/** The pool's table as the paper sheet has it, following the scores as they
 *  are typed (spec floor-pools, Results are entered one pool at a time). */
export function ScoreSheet({
  pool,
  drafts,
  name,
}: {
  pool: DrawPool;
  drafts: Drafts<PoolBout, Draft>;
  name: (key: string) => string;
}) {
  const { t } = useTranslation();
  const keys = pool.members.map((member) => member.key);
  const figures = figuresOf(keys, pool.bouts, drafts.of);

  function cell(row: string, column: string, first: boolean) {
    const own = figures.get(row)?.against.get(column);
    const self = row === column;
    const classes = [
      first ? "floor-score-part" : "",
      self ? "floor-score-self" : "",
      own?.won ? "floor-score-won" : "",
    ];
    return (
      <td key={column} className={classes.filter(Boolean).join(" ") || undefined}>
        {self ? "\u2E3A" : own === null ? "–" : own?.score}
      </td>
    );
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
                {keys.map((column, index) => cell(row, column, index === 0))}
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

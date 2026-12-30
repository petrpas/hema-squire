import { useTranslation } from "react-i18next";

import type { DrawScore } from "../../floorApi";

const PARTS = [
  ["snake", "floor.pools.snake"],
  ["club", "floor.pools.club"],
  ["nationality", "floor.pools.nationality"],
  ["wave", "floor.pools.waveScore"],
  ["total", "floor.pools.total"],
] as const;

/** The draw's score by its parts, and beside it the score as drawn where the
 *  pools differ from those drawn (spec floor-draw). */
export function ScoreTable({
  score,
  drawn,
  waves,
}: {
  score: DrawScore;
  drawn: DrawScore | null;
  /** Without a schedule there are no waves to score. */
  waves: boolean;
}) {
  const { t } = useTranslation();
  return (
    <table className="floor-score">
      <caption>{t("floor.pools.score")}</caption>
      {drawn && (
        <thead>
          <tr>
            <td />
            <th scope="col">{t("floor.pools.scoreNow")}</th>
            <th scope="col">{t("floor.pools.scoreDrawn")}</th>
          </tr>
        </thead>
      )}
      <tbody>
        {PARTS.filter(([part]) => waves || part !== "wave").map(([part, label]) => (
          <tr key={part}>
            <th scope="row">{t(label)}</th>
            <td>{score[part].toFixed(1)}</td>
            {drawn && <td>{drawn[part].toFixed(1)}</td>}
          </tr>
        ))}
      </tbody>
    </table>
  );
}

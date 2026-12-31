import type { ReactNode } from "react";
import { useTranslation } from "react-i18next";

import type { RankedProps } from "./RankedRows";
import { StillFencing } from "./StillFencing";

/** One ranking, of fencers or of teams: its heading with how many are listed
 *  of how many, the table, and who is still fencing under it (spec
 *  floor-pools, The ranking tab lists who has finished). */
export function RankingCard({
  title,
  listed,
  waiting,
  table,
  ...marks
}: {
  title: string;
  /** How many the table lists. */
  listed: number;
  /** The keys of those it does not list yet. */
  waiting: readonly string[];
  table: ReactNode;
} & Pick<RankedProps, "stopped" | "name" | "onStop">) {
  const { t } = useTranslation();
  const total = listed + waiting.length;
  return (
    <section className="rail-card">
      <div className="rail-card-heading">
        <h2>{title}</h2>
        <span className="rail-count">
          <span aria-hidden>
            {listed}/{total}
          </span>
          <span className="visually-hidden">{t("floor.ranking.listed", { listed, total })}</span>
        </span>
      </div>
      {listed === 0 ? <p className="muted">{t("floor.ranking.nobody")}</p> : table}
      <StillFencing waiting={waiting} {...marks} />
    </section>
  );
}

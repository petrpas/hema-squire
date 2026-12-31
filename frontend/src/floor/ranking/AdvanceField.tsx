import { useTranslation } from "react-i18next";

import { FieldNote } from "../setup/shared";
import type { Advance, Count } from "./useAdvance";

/** "Postupuje [16] z 24": how many advance in one discipline, until the pools
 *  are closed (spec floor-pools, How many advance can be changed until the
 *  pools are closed). */
export function AdvanceField({
  count,
  advance,
  named,
}: {
  count: Count;
  advance: Advance;
  /** The discipline is said where there are more of them. */
  named: boolean;
}) {
  const { t } = useTranslation();
  const typed = advance.typed(count);
  return (
    <div className="floor-advance-count">
      {named && <h3>{count.name}</h3>}
      <span>
        {t("floor.ranking.advanceBefore")}
        <input
          type="number"
          inputMode="numeric"
          min={2}
          max={count.most}
          aria-label={t("floor.ranking.advanceField", { name: count.name })}
          value={typed?.text ?? count.advance}
          onChange={(event) => advance.edit(count, event.target.value)}
          onBlur={() => void advance.save(count)}
          onKeyDown={(event) => {
            if (event.key !== "Enter") return;
            event.preventDefault();
            void advance.save(count);
          }}
        />
        {t("floor.ranking.advanceAfter", { total: count.total })}
      </span>
      <FieldNote text={typed?.refusal ?? null} />
    </div>
  );
}

import { useTranslation } from "react-i18next";

import type { Advance, Count } from "./useAdvance";

/** "Postupuje 16 z 24.": how many advance, stated. */
export function AdvanceText({
  count: { name, advance: held, total },
  saved,
  named,
}: {
  count: Count;
  /** What was saved and not read back yet. */
  saved: number | null;
  /** The discipline is said where there are more of them. */
  named: boolean;
}) {
  const { t } = useTranslation();
  const said = { count: saved ?? held, total };
  return (
    <p>
      {named
        ? t("floor.ranking.advanceOf", { name, ...said })
        : t("floor.pools.advanceCount", said)}
    </p>
  );
}

/** The counts of every discipline these pools seed. */
export function AdvanceTexts({ advance }: { advance: Advance }) {
  const named = advance.counts.length > 1;
  return advance.counts.map((count) => (
    <AdvanceText
      key={count.discipline}
      count={count}
      saved={advance.typed(count)?.saved ?? null}
      named={named}
    />
  ));
}

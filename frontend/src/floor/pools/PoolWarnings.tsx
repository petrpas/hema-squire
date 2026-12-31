import { useTranslation } from "react-i18next";

import type { PoolsView } from "../floorApi";

type Warning = NonNullable<PoolsView["standings"]>["warnings"][number];

/** The adopted consistency checks, in words (spec floor-pools, Standings rank
 *  by four criteria). */
export function PoolWarnings({
  warnings,
  name,
}: {
  warnings: Warning[];
  name: (key: string) => string;
}) {
  const { t } = useTranslation();
  if (warnings.length === 0) return null;
  return (
    <ul className="floor-obstacles">
      {warnings.map((w) => (
        <li key={`${w.pool}-${w.code}-${w.subject}`} className="floor-missing">
          {t(`floor.pools.warnings.${w.code}`, {
            pool: w.pool,
            name: name(w.subject),
            expected: w.expected,
            found: w.found,
          })}
        </li>
      ))}
    </ul>
  );
}

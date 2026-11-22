import { useTranslation } from "react-i18next";

/** The choices offered beyond "plánovač": enough for any tournament the
 *  floor plans, and the current value where it is higher. */
const OFFERED = 16;

/** A discipline's pool count as a fixed planner constraint: "plánovač", or
 *  a number (spec floor-plan, Decisions are pinned and unpinned). One
 *  control for Kostra's column and the variant's box without a schedule
 *  (design move-pins-to-skeleton D4). */
export function PoolCountSelect({
  name,
  value,
  disabled,
  onChange,
}: {
  name: string;
  value: number | null;
  disabled?: boolean;
  onChange: (k: number | null) => void;
}) {
  const { t } = useTranslation();
  const top = Math.max(OFFERED, value ?? 0);
  return (
    <select
      className="floor-pool-count"
      aria-label={t("floor.plan.check.kLabel", { name })}
      value={value === null ? "" : String(value)}
      disabled={disabled}
      onChange={(event) => onChange(event.target.value === "" ? null : Number(event.target.value))}
    >
      <option value="">{t("floor.plan.check.planner")}</option>
      {Array.from({ length: top }, (_, i) => i + 1).map((k) => (
        <option key={k} value={String(k)}>
          {k}
        </option>
      ))}
    </select>
  );
}

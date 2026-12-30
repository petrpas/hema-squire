import { useTranslation } from "react-i18next";

/** Offered while nobody has entered the discipline and no count can be told
 *  apart: enough for any tournament the floor plans. */
const ANY = Array.from({ length: 16 }, (_, i) => i + 1);

/** A discipline's pool count as a fixed planner constraint: "plánovač", or
 *  one of the counts the planner considers, with the fixed one among them
 *  whatever it is (spec floor-plan, Decisions are pinned and unpinned). One
 *  control for Kostra's column and the variant's box without a schedule
 *  (design move-pins-to-skeleton D4). */
export function PoolCountSelect({
  name,
  value,
  counts = ANY,
  disabled,
  onChange,
}: {
  name: string;
  value: number | null;
  counts?: number[];
  disabled?: boolean;
  onChange: (k: number | null) => void;
}) {
  const { t } = useTranslation();
  const offered =
    value === null || counts.includes(value) ? counts : [...counts, value].sort((a, b) => a - b);
  return (
    <select
      className="floor-pool-count"
      aria-label={t("floor.plan.check.kLabel", { name })}
      value={value === null ? "" : String(value)}
      disabled={disabled}
      onChange={(event) => onChange(event.target.value === "" ? null : Number(event.target.value))}
    >
      <option value="">{t("floor.plan.check.planner")}</option>
      {offered.map((k) => (
        <option key={k} value={String(k)}>
          {k}
        </option>
      ))}
    </select>
  );
}

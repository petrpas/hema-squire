import { useTranslation } from "react-i18next";

import type { SkeletonDay } from "../floorApi";
import { dayLabel } from "../setup/shared";
import { toneOf } from "./timeline/model";

/** The tournament's days as Setup states them, in date order, a day holding
 *  something to correct marked in words. Nothing adds or removes a day here
 *  (spec floor-plan, owner 2026-11-22). Drawn only for more than one day. */
export function DaySwitch({
  days,
  chosen,
  flagged,
  onChoose,
}: {
  days: SkeletonDay[];
  chosen: number;
  flagged: ReadonlySet<number>;
  onChoose: (index: number) => void;
}) {
  const { t, i18n } = useTranslation();
  if (days.length < 2) return null;
  return (
    <fieldset className="floor-day-switch">
      <legend className="visually-hidden">{t("floor.plan.workbench.days")}</legend>
      {days.map((day, index) => (
        <button
          key={day.date}
          type="button"
          aria-pressed={index === chosen}
          onClick={() => onChoose(index)}
        >
          {t("floor.plan.timeline.dayTab", {
            number: index + 1,
            date: dayLabel(day.date, i18n.language),
          })}
          {flagged.has(index) && (
            <span className="floor-missing"> {t("floor.plan.workbench.dayFlagged")}</span>
          )}
        </button>
      ))}
    </fieldset>
  );
}

/** Which pastel pair stands for which discipline. */
export function DayLegend({ order, names }: { order: number[]; names: Map<number, string> }) {
  return (
    <ul className="floor-tl-legend">
      {order.map((id) => (
        <li key={id}>
          <span className={`floor-tl-swatch ${toneOf(id, order)}`} aria-hidden="true" />
          {names.get(id)}
        </li>
      ))}
    </ul>
  );
}

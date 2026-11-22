import { useTranslation } from "react-i18next";

import type { Variant } from "../../floorApi";
import { dayLabel } from "../../setup/shared";
import { clock, mainShorts } from "../referees";

/** A variant's figures in its context box: per discipline k and the pool
 *  sizes, each day's end, the slack deviation, the exclusion-set load and
 *  any shortage, the bracket collisions, the reserve pistes used and where
 *  main referees are missing (spec floor-plan, The variant's context box).
 *  A plan without a schedule has no times, waves or collisions. */
export function VariantFigures({
  variant,
  names,
}: {
  variant: Variant;
  names: Map<number, string>;
}) {
  const { t, i18n } = useTranslation();
  const { metrics } = variant;
  const reserve = metrics.reserve_used ?? [];
  return (
    <div className="floor-variant-figures">
      <h3 className="floor-detail-label">{t("floor.plan.context.figures")}</h3>
      <ul>
        {variant.choices.map((choice) => (
          <li key={choice.discipline_id}>
            {names.get(choice.discipline_id)}:{" "}
            {choice.k === 0
              ? t("floor.plan.variants.takenOver")
              : t("floor.plan.variants.pools", {
                  count: choice.k,
                  sizes: [...new Set(choice.sizes)].join("/"),
                })}
          </li>
        ))}
      </ul>
      <ul className="muted">
        {Object.entries(metrics.last_end).map(([day, end]) => (
          <li key={day}>
            {t("floor.plan.variants.ends", { day: dayLabel(day, i18n.language), end })}
          </li>
        ))}
        {variant.activities.length > 0 && (
          <>
            <li>{t("floor.plan.variants.deviation", { minutes: metrics.deviation ?? 0 })}</li>
            <li>{t("floor.plan.variants.load", { count: metrics.exclusion_load })}</li>
            <li>{t("floor.plan.variants.collisions", { count: metrics.collisions })}</li>
          </>
        )}
        {metrics.shortage > 0 && (
          <li>{t("floor.plan.variants.shortage", { count: metrics.shortage })}</li>
        )}
        {reserve.length > 0 && (
          <li>{t("floor.plan.variants.reserveUsed", { count: reserve.length })}</li>
        )}
        {mainShorts(variant).map((short) => (
          <li key={`${short.day}-${short.start}`} className="floor-missing">
            {dayLabel(short.day, i18n.language)}{" "}
            {t("floor.plan.workbench.referees.stretch", {
              start: clock(short.start),
              end: clock(short.end),
              count: short.short,
            })}
          </li>
        ))}
      </ul>
    </div>
  );
}

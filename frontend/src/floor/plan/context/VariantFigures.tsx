import { useTranslation } from "react-i18next";

import type { Variant } from "../../floorApi";
import { dayLabel } from "../../setup/shared";
import { reserveCalls } from "../referees";

/** A variant's figures in its context box: per discipline k and the pool
 *  sizes, each day's end, the slack deviation, the exclusion-set load and
 *  any shortage, the bracket collisions, the reserve pistes used, and with
 *  officials planned the reserve referees called, the busiest referee's
 *  load and the wave each fencing referee fences in (spec floor-plan, The
 *  variant's context box). A team discipline with too few pools to keep
 *  teammates apart is warned of here as long as the variant stands.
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
        {(metrics.spread ?? []).map((s) => (
          <li key={`spread-${s.discipline_id}`} className="floor-missing">
            {t("floor.plan.variants.together", {
              discipline: names.get(s.discipline_id) ?? "",
              pools: s.pools,
              largest: s.largest,
              most: s.most,
            })}
          </li>
        ))}
        {metrics.shortage > 0 && (
          <li>{t("floor.plan.variants.shortage", { count: metrics.shortage })}</li>
        )}
        {reserve.length > 0 && (
          <li>{t("floor.plan.variants.reserveUsed", { count: reserve.length })}</li>
        )}
        {reserveCalls(variant).map((call) => (
          <li key={`${call.official_id}-${call.day}-${call.start}`} className="floor-missing">
            {t("floor.plan.workbench.referees.reserveCall", {
              name: call.name,
              discipline: names.get(call.discipline_id) ?? "",
              day: dayLabel(call.day, i18n.language),
              start: call.start,
              end: call.end,
            })}
          </li>
        ))}
        {(metrics.seated ?? []).length > 0 && (
          <li>{t("floor.plan.workbench.referees.maxLoad", { share: metrics.max_load ?? 0 })}</li>
        )}
        {(metrics.fence_waves ?? []).map((w) => (
          <li key={`${w.official_id}-${w.discipline_id}`}>
            {t("floor.plan.workbench.referees.fenceWave", {
              name: w.name,
              discipline: names.get(w.discipline_id) ?? "",
              wave: w.wave,
            })}
          </li>
        ))}
        {(metrics.finals_off ?? []).map((f) => (
          <li key={`off-${f.discipline_id}-${f.segment_id}`} className="floor-missing">
            {t("floor.plan.workbench.referees.finalsOff", {
              discipline: names.get(f.discipline_id) ?? "",
              segment: f.segment,
            })}
          </li>
        ))}
        {(metrics.finals_rest ?? []).map((r) => (
          <li key={`rest-${r.official_id}-${r.discipline_id}`}>
            {t(
              r.pause === null
                ? "floor.plan.workbench.referees.finalsFresh"
                : "floor.plan.workbench.referees.finalsRest",
              {
                name: r.name,
                discipline: names.get(r.discipline_id) ?? "",
                minutes: r.minutes,
                pause: r.pause ?? 0,
              },
            )}
          </li>
        ))}
        {(metrics.fence_shortage ?? []).map((w) => (
          <li key={`${w.official_id}-${w.discipline_id}`} className="floor-missing">
            {t("floor.plan.workbench.referees.fenceShort", {
              name: w.name,
              discipline: names.get(w.discipline_id) ?? "",
            })}
          </li>
        ))}
      </ul>
    </div>
  );
}

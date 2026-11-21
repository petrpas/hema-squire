import { useTranslation } from "react-i18next";

import type { SegmentPlan } from "../floorApi";

/** Minutes from one "HH:MM" to another on the same day. */
export function minutesBetween(from: string, to: string): number {
  const at = (clock: string) => {
    const [hours = "0", mins = "0"] = clock.split(":");
    return Number(hours) * 60 + Number(mins);
  };
  return at(to) - at(from);
}

/** A variant's segments as planned: each with its span, and a fencing one
 *  with its slack against "Rezerva úseku" and what holds it; idle time a
 *  window leaves before a segment (spec floor-plan, The organizer chooses a
 *  variant on the Plan tab). */
export function SegmentLines({ segments }: { segments: SegmentPlan[] }) {
  const { t } = useTranslation();

  function slack(segment: SegmentPlan): string {
    const have = minutesBetween(segment.content_end, segment.end);
    const bound = segment.bound ? ` (${t(`floor.plan.variants.bound.${segment.bound}`)})` : "";
    if (segment.shortfall > 0) {
      return t("floor.plan.variants.slackShort", { have, count: segment.shortfall }) + bound;
    }
    if (segment.surplus > 0) {
      return t("floor.plan.variants.slackOver", { have, count: segment.surplus }) + bound;
    }
    return t("floor.plan.variants.slackFit", { have });
  }

  return (
    <ul className="floor-segment-lines">
      {segments.map((segment) => (
        <li key={`${segment.day}-${segment.start}-${segment.name}`}>
          {t("floor.plan.variants.segment", {
            name: segment.name,
            start: segment.start,
            end: segment.end,
          })}
          {segment.has_items && <span className="muted">, {slack(segment)}</span>}
          {segment.idle_before > 0 && (
            <span className="muted">
              , {t("floor.plan.variants.idle", { minutes: segment.idle_before })}
            </span>
          )}
        </li>
      ))}
    </ul>
  );
}

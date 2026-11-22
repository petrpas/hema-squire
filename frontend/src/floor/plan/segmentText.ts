import type { TFunction } from "i18next";

import type { SegmentPlan } from "../floorApi";

/** Minutes since midnight of an "HH:MM". */
export function clockMinutes(clock: string): number {
  const [hours = "0", mins = "0"] = clock.split(":");
  return Number(hours) * 60 + Number(mins);
}

/** Minutes from one "HH:MM" to another on the same day. */
export function minutesBetween(from: string, to: string): number {
  return clockMinutes(to) - clockMinutes(from);
}

/** A fencing segment's slack against "Rezerva úseku", with what holds it
 *  where it falls short or over (spec floor-plan, The organizer chooses a
 *  variant on the Plan tab). */
export function slackText(t: TFunction, segment: SegmentPlan): string {
  const have = minutesBetween(segment.content_end, segment.end);
  if (segment.shortfall > 0) {
    return t("floor.plan.variants.slackShort", { have, count: segment.shortfall });
  }
  if (segment.surplus > 0) {
    return t("floor.plan.variants.slackOver", { have, count: segment.surplus });
  }
  return t("floor.plan.variants.slackFit", { have });
}

/** What bounds a segment's end, as words; null where nothing is named. */
export function boundText(t: TFunction, segment: SegmentPlan): string | null {
  return segment.bound ? t(`floor.plan.variants.bound.${segment.bound}`) : null;
}

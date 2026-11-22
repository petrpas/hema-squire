import type { TFunction } from "i18next";

import type { SkeletonDay, SkeletonItem } from "../floorApi";

/** Where an incomplete point of the skeleton is named on the Plan tab (spec
 *  floor-plan, The skeleton is edited on the Plan tab): beside a row, or
 *  under the form where it concerns no row. */
export interface Placed {
  /** day index and segment index, or null for under the form */
  at: { day: number; segment: number } | null;
  text: string;
}

function isItem(value: string | undefined): value is SkeletonItem {
  return value === "pools" || value === "elim" || value === "finals";
}

/** The last segment listing an item, in day and skeleton order. */
function lastListing(
  days: SkeletonDay[],
  discipline: number,
  item: SkeletonItem,
): { day: number; segment: number } | null {
  let found: { day: number; segment: number } | null = null;
  for (const [d, day] of days.entries()) {
    for (const [s, segment] of day.segments.entries()) {
      const listed = segment.lanes.some((lane) =>
        lane.items.some((i) => i.discipline_id === discipline && i.item === item),
      );
      if (listed) found = { day: d, segment: s };
    }
  }
  return found;
}

/** Each code of what the skeleton leaves incomplete (`item:`, `order:`,
 *  `pistes:`), placed against the draft: an item listed nowhere under the
 *  form, an item out of order beside its last listing, a lane without a
 *  regular piste beside its segment. */
export function placeMissing(
  t: TFunction,
  codes: string[],
  days: SkeletonDay[],
  names: Map<number, string>,
): Placed[] {
  const out: Placed[] = [];
  for (const code of codes) {
    const [kind, first, second] = code.split(":");
    if (kind === "pistes") {
      const id = Number(first);
      let at: Placed["at"] = null;
      for (const [d, day] of days.entries()) {
        for (const [s, segment] of day.segments.entries()) {
          if (segment.id === id) at = { day: d, segment: s };
        }
      }
      out.push({ at, text: t("floor.plan.workbench.missing.pistes") });
      continue;
    }
    if ((kind !== "item" && kind !== "order") || !isItem(second)) continue;
    const discipline = Number(first);
    const text = t(`floor.plan.workbench.missing.${kind}`, {
      name: names.get(discipline) ?? first,
      item: t(`floor.plan.workbench.itemName.${second}`),
    });
    out.push({ at: kind === "order" ? lastListing(days, discipline, second) : null, text });
  }
  return out;
}

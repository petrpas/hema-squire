import type { TFunction } from "i18next";

import type { FloorPiste, PlanActivity, SegmentPlan, SkeletonItem, Variant } from "../../floorApi";
import { type Block, type Column, clockOf, minutesOf, packed } from "./model";

/** A variant's planned segments; none in a plan without a schedule. */
export function segmentsOf(variant: Variant): SegmentPlan[] {
  return variant.metrics.segments ?? [];
}

/** Which item of the skeleton an activity belongs to. */
export function itemOf(activity: PlanActivity): SkeletonItem {
  if (activity.kind === "pool") return "pools";
  return activity.final ? "finals" : "elim";
}

/** Each activity's segment, by the id it carries, else by the planned
 *  segment of its day whose span holds it (versions stored before
 *  add-plan-workbench D7 carry none). */
export function segmentOfActivity(
  activity: PlanActivity,
  segments: SegmentPlan[],
): SegmentPlan | undefined {
  if (activity.segment_id != null) {
    const found = segments.find(
      (s) => s.day === activity.day && s.segment_id === activity.segment_id,
    );
    if (found !== undefined) return found;
  }
  const start = minutesOf(activity.start);
  return segments.find(
    (s) =>
      s.day === activity.day &&
      s.has_items &&
      minutesOf(s.start) <= start &&
      start < minutesOf(s.end),
  );
}

/** Where each item of the variant runs: `<discipline>:<item>` → the
 *  segments holding part of it, in day and skeleton order. */
export function itemHomes(variant: Variant): Map<string, SegmentPlan[]> {
  const out = new Map<string, SegmentPlan[]>();
  for (const activity of variant.activities) {
    const home = segmentOfActivity(activity, segmentsOf(variant));
    if (home === undefined) continue;
    const key = `${activity.discipline_id}:${itemOf(activity)}`;
    const list = out.get(key) ?? [];
    if (!list.includes(home)) list.push(home);
    out.set(key, list);
  }
  const order = segmentsOf(variant);
  for (const list of out.values()) list.sort((a, b) => order.indexOf(a) - order.indexOf(b));
  return out;
}

/** How many of an item there are: a discipline's pools, its elimination
 *  rounds before the final, or its finals. */
function countOf(activities: PlanActivity[], item: SkeletonItem): number {
  if (item === "pools") return activities.length;
  if (item === "elim") return new Set(activities.map((a) => a.round)).size;
  return activities.length;
}

/** Bouts an item holds: a pool of n fences n(n−1)/2. */
export function boutsOf(activities: PlanActivity[]): number {
  return activities.reduce(
    (sum, a) => sum + (a.kind === "pool" ? (a.size * (a.size - 1)) / 2 : 1),
    0,
  );
}

/** A segment's number on its day's timeline, as the organizer reads it. */
function numberOf(segment: SegmentPlan, segments: SegmentPlan[]): number {
  return segments.filter((s) => s.day === segment.day).indexOf(segment) + 1;
}

/** A variant's columns for one day (spec floor-plan, A variant is drawn on
 *  the skeleton's timeline): per lane a block per discipline and item, "N
 *  ze M" where an item is split across segments, and the lane's slack. */
export function variantColumns({
  t,
  variant,
  date,
  names,
  pistes,
  dayLabel,
}: {
  t: TFunction;
  variant: Variant;
  date: string;
  names: Map<number, string>;
  pistes: FloorPiste[];
  /** a day as a pointer to another day's segment names it */
  dayLabel: (date: string) => string;
}): Column[] {
  const pisteName = new Map(pistes.map((p) => [p.id, p.name]));
  const all = segmentsOf(variant);
  const segments = all.filter((s) => s.day === date);
  const homes = itemHomes(variant);
  const byDiscipline = new Map<number, PlanActivity[]>();
  for (const a of variant.activities) {
    byDiscipline.set(a.discipline_id, [...(byDiscipline.get(a.discipline_id) ?? []), a]);
  }

  return segments.map((segment, index) => {
    const start = minutesOf(segment.start);
    const end = minutesOf(segment.end);
    const base = {
      index,
      segmentId: segment.segment_id,
      name: segment.name,
      start,
      end,
      idleBefore: segment.idle_before,
      head: null,
      window: null,
    };
    if (!segment.has_items) {
      return {
        ...base,
        ceremony: true,
        note: `${segment.start}–${segment.end}`,
        lanes: [],
      };
    }
    const mine = variant.activities.filter((a) => segmentOfActivity(a, all) === segment);
    const laneCount = Math.max(segment.lanes.length, 1);
    const lanes = Array.from({ length: laneCount }, (_, lane) => {
      const here = mine.filter((a) => (a.lane ?? 0) === lane);
      const groups = new Map<string, PlanActivity[]>();
      for (const a of here) {
        const key = `${a.discipline_id}:${itemOf(a)}`;
        groups.set(key, [...(groups.get(key) ?? []), a]);
      }
      const blocks: Block[] = [...groups.entries()].map(([key, acts]) => {
        const first = acts[0];
        const discipline = first?.discipline_id ?? 0;
        const item = first === undefined ? "pools" : itemOf(first);
        const from = Math.min(...acts.map((a) => minutesOf(a.start)));
        const to = Math.max(...acts.map((a) => minutesOf(a.end)));
        const places = homes.get(key) ?? [segment];
        const split = places.length > 1;
        const others = places
          .filter((p) => p !== segment)
          .map((p) =>
            p.day === date
              ? t("floor.plan.timeline.segmentRef", { number: numberOf(p, all) })
              : t("floor.plan.timeline.segmentRefDay", {
                  day: dayLabel(p.day),
                  number: numberOf(p, all),
                }),
          );
        const total = countOf(
          (byDiscipline.get(discipline) ?? []).filter((a) => itemOf(a) === item),
          item,
        );
        const count = countOf(acts, item);
        const what = split
          ? t(`floor.plan.timeline.splitItem.${item}`, { here: count, total })
          : t(`floor.plan.timeline.item.${item}`, { count });
        const on = [...new Set(acts.map((a) => pisteName.get(a.piste_id) ?? String(a.piste_id)))];
        return {
          key,
          kind: "item",
          start: from,
          end: to,
          disciplines: [discipline],
          itemKey: key,
          item,
          title: `${names.get(discipline) ?? discipline} · ${on.join(" ")}`,
          line: `${what} · ${t("floor.plan.timeline.bouts", { count: boutsOf(acts) })} · ${clockOf(from)}–${clockOf(to)}`,
          others,
        };
      });
      const laneEnd = blocks.length > 0 ? Math.max(...blocks.map((b) => b.end)) : start;
      if (laneEnd < end) {
        blocks.push({
          key: `slack-${lane}`,
          kind: "slack",
          start: laneEnd,
          end,
          disciplines: [],
          itemKey: null,
          item: null,
          title: "",
          line: t("floor.plan.timeline.slack", { minutes: end - laneEnd }),
          others: [],
        });
      }
      return { name: segment.lanes[lane] ?? null, tracks: packed(blocks) };
    });
    return { ...base, ceremony: false, note: "", lanes };
  });
}

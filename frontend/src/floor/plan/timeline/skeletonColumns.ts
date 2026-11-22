import type { TFunction } from "i18next";

import type { FloorLane, FloorPiste, FloorSegment, SkeletonDay } from "../../floorApi";
import { ITEMS } from "../skeleton/skeleton";
import { type Block, type Column, minutesOf, packed } from "./model";

/** The least a segment without a determined length is drawn, in minutes. */
const FREE_MIN = 30;

function windowOf(segment: FloorSegment, day: SkeletonDay): [number, number] | null {
  if (segment.window_start === null && segment.window_end === null) return null;
  return [minutesOf(segment.window_start ?? day.start), minutesOf(segment.window_end ?? day.end)];
}

/** A lane's block text: its name where the segment is split, its
 *  disciplines, its items and its pistes, reserve ones marked. */
function laneText(
  t: TFunction,
  lane: FloorLane,
  split: boolean,
  names: Map<number, string>,
  pistes: Map<number, string>,
): { title: string; line: string; disciplines: number[] } {
  const disciplines = [...new Set(lane.items.map((i) => i.discipline_id))];
  const who = disciplines.map((d) => names.get(d) ?? String(d)).join(", ");
  const title = [split ? lane.name : null, who].filter((x) => x).join(" · ");
  const items = ITEMS.filter((item) => lane.items.some((i) => i.item === item)).map((item) =>
    t(`floor.plan.workbench.itemName.${item}`),
  );
  const on = lane.pistes.map((p) =>
    p.reserve
      ? t("floor.plan.timeline.reservePiste", { name: pistes.get(p.piste_id) ?? p.piste_id })
      : (pistes.get(p.piste_id) ?? String(p.piste_id)),
  );
  const parts = [
    items.length > 0 ? items.join(" + ") : t("floor.plan.timeline.nothingTicked"),
    on.length > 0 ? t("floor.plan.timeline.onPistes", { names: on.join(" ") }) : null,
  ];
  return { title, line: parts.filter((x) => x).join(" · "), disciplines };
}

/** A segment's determined length: fixed, else its maximum; null where the
 *  planner decides it. */
function lengthOf(segment: FloorSegment): number | null {
  return segment.fixed ?? segment.max;
}

/** Where a segment with a window is drawn: centred in a window wider than
 *  its length (owner, 2026-11-22), else from its earliest start, or ending
 *  at its latest end where it has only that. */
function anchorOf(segment: FloorSegment): number | null {
  const length = lengthOf(segment);
  if (segment.window_start !== null && segment.window_end !== null && length !== null) {
    const from = minutesOf(segment.window_start);
    const slack = minutesOf(segment.window_end) - from - length;
    return slack > 0 ? from + Math.round(slack / 2) : from;
  }
  if (segment.window_start !== null) return minutesOf(segment.window_start);
  if (segment.window_end !== null) {
    return minutesOf(segment.window_end) - (lengthOf(segment) ?? FREE_MIN);
  }
  return null;
}

/** The Kostra tab's columns. Kostra draws the skeleton as entered and does
 *  not simulate the day (owner, 2026-11-22): a segment with a window stands
 *  in its window; the segments between two such, or between one and the
 *  day's start or end, fill that gap in order. A segment of determined
 *  length takes it, the part of a range beyond its minimum lighter; one the
 *  planner sizes shares what is left, never less than half an hour. */
export function skeletonColumns({
  t,
  day,
  names,
  pistes,
}: {
  t: TFunction;
  day: SkeletonDay;
  names: Map<number, string>;
  pistes: FloorPiste[];
}): Column[] {
  const pisteName = new Map(
    pistes.flatMap((p) => (p.id === null ? [] : [[p.id, p.name] as const])),
  );
  const segments = day.segments;
  const spans: [number, number][] = [];
  let cursor = minutesOf(day.start);
  let i = 0;
  while (i < segments.length) {
    let j = i;
    while (j < segments.length) {
      const next = segments[j];
      if (next !== undefined && anchorOf(next) !== null) break;
      j++;
    }
    const anchored = segments[j];
    const anchor = anchored === undefined ? null : anchorOf(anchored);
    const gapEnd = anchor ?? minutesOf(day.end);
    const free = segments.slice(i, j);
    const taken = free.reduce((sum, s) => sum + (lengthOf(s) ?? 0), 0);
    const open = free.filter((s) => lengthOf(s) === null).length;
    const share = open > 0 ? Math.max(FREE_MIN, (gapEnd - cursor - taken) / open) : 0;
    for (const segment of free) {
      const length = lengthOf(segment) ?? Math.max(share, segment.min ?? 0);
      spans.push([cursor, cursor + length]);
      cursor += length;
    }
    if (anchored !== undefined && anchor !== null) {
      const windowEnd = anchored.window_end === null ? null : minutesOf(anchored.window_end);
      const length =
        lengthOf(anchored) ??
        Math.max(FREE_MIN, anchored.min ?? 0, (windowEnd ?? anchor + FREE_MIN) - anchor);
      spans.push([anchor, anchor + length]);
      cursor = anchor + length;
    }
    i = j + 1;
  }

  return segments.map((segment, index) => {
    const [start, end] = spans[index] ?? [cursor, cursor + FREE_MIN];
    const window = windowOf(segment, day);
    const lower = segment.fixed ?? segment.min ?? 0;
    const upper = lengthOf(segment);
    const open = upper === null;
    // a range's part beyond its minimum is drawn lighter
    const ranged = upper !== null && lower > 0 && lower < upper;
    const ceremony = segment.lanes.length === 0;
    const split = segment.lanes.length > 1;

    const lanes = segment.lanes.map((lane, k) => {
      const text = laneText(t, lane, split, names, pisteName);
      const blocks: Block[] = [];
      blocks.push({
        key: `lane-${k}`,
        kind: open ? "open" : "item",
        start,
        end: ranged ? start + lower : end,
        disciplines: text.disciplines,
        itemKey: null,
        item: null,
        title: text.title,
        line: text.line,
        others: [],
      });
      if (ranged) {
        blocks.push({
          key: `range-${k}`,
          kind: "range",
          start: start + lower,
          end,
          disciplines: text.disciplines,
          itemKey: null,
          item: null,
          title: "",
          line: t("floor.plan.timeline.upTo", { minutes: upper }),
          others: [],
        });
      }
      return { name: lane.name, tracks: packed(blocks) };
    });

    let length = t("floor.plan.timeline.plannerLength");
    if (segment.fixed !== null) {
      length = t("floor.plan.timeline.fixedLength", { minutes: segment.fixed });
    } else if (segment.max !== null) {
      length = t("floor.plan.timeline.rangeLength", { min: segment.min ?? 0, max: segment.max });
    } else if (segment.min !== null) {
      length = t("floor.plan.timeline.atLeast", { minutes: segment.min });
    }
    return {
      index,
      segmentId: segment.id ?? null,
      name: segment.name,
      start,
      end,
      ceremony,
      note: ceremony ? length : "",
      head: length,
      lanes: ceremony ? [] : lanes,
      idleBefore: 0,
      window,
    };
  });
}

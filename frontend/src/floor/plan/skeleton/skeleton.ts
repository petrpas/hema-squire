import type { FloorLane, FloorSegment, SkeletonItem } from "../../floorApi";

/** The three items of a discipline, in order (spec floor-day-skeleton). */
export const ITEMS: SkeletonItem[] = ["pools", "elim", "finals"];

/** A discipline's items: one that takes its pools over has none of its own. */
export function itemsOf(takesFrom: number | null | undefined): SkeletonItem[] {
  return takesFrom == null ? ITEMS : ITEMS.slice(1);
}

export function emptyLane(name: string | null = null): FloorLane {
  return { name, pistes: [], items: [] };
}

export function hasItems(segment: FloorSegment): boolean {
  return segment.lanes.some((lane) => lane.items.length > 0);
}

/** A segment's lanes as the editor shows them: a ceremony, stored with
 *  none, edits as one empty lane. A fencing segment with pistes and nothing
 *  ticked yet keeps its lanes (design add-plan-workbench D3). */
export function editedLanes(segment: FloorSegment): FloorLane[] {
  return segment.lanes.length > 0 ? segment.lanes : [emptyLane()];
}

/** The segments with one moved from its place to another's. */
export function moved<T>(list: T[], from: number, to: number): T[] {
  const out = [...list];
  const [item] = out.splice(from, 1);
  if (item === undefined) return list;
  out.splice(to, 0, item);
  return out;
}

/** A ceremony's length in minutes until another is entered. */
const CEREMONY_MINUTES = 30;

/** A new segment, a ceremony of a fixed half hour until it is given fencing. */
export function newSegment(name: string): FloorSegment {
  return {
    name,
    fixed: CEREMONY_MINUTES,
    min: null,
    max: null,
    window_start: null,
    window_end: null,
    lanes: [],
  };
}

/** Whether nothing fences in the segment: no piste and no item in any lane. */
function isCeremony(segment: FloorSegment): boolean {
  return segment.lanes.every((lane) => lane.pistes.length === 0 && lane.items.length === 0);
}

/** The segment after an edit of its lanes, its length settled: a ceremony's
 *  half hour gives way to the planner with the first piste or item, and comes
 *  back with the last one gone where no length is entered (spec floor-plan, A
 *  ceremony's half hour). */
export function settledLength(before: FloorSegment, after: FloorSegment): FloorSegment {
  if (isCeremony(before) === isCeremony(after)) return after;
  if (isCeremony(before)) {
    return after.fixed === CEREMONY_MINUTES
      ? { ...after, fixed: null, min: null, max: null }
      : after;
  }
  return after.fixed === null && after.min === null && after.max === null
    ? { ...after, fixed: CEREMONY_MINUTES }
    : after;
}

/** The segment with one lane more. A ceremony gets one unnamed lane; an
 *  undivided segment is split, its lanes named "Dráha n" where unnamed. */
export function withLane(
  segment: FloorSegment,
  laneName: (number: number) => string,
): FloorSegment {
  if (segment.lanes.length === 0) return { ...segment, lanes: [emptyLane()] };
  const named = segment.lanes.map((lane, i) => ({ ...lane, name: lane.name || laneName(i + 1) }));
  return { ...segment, lanes: [...named, emptyLane(laneName(segment.lanes.length + 1))] };
}

/** The segment without one lane; one lane left is undivided again. */
export function withoutLane(segment: FloorSegment, index: number): FloorSegment {
  const rest = segment.lanes.filter((_, i) => i !== index);
  return { ...segment, lanes: rest.length === 1 ? rest.map((l) => ({ ...l, name: null })) : rest };
}

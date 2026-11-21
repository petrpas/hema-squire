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
 *  none, edits as one empty lane. */
export function editedLanes(segment: FloorSegment): FloorLane[] {
  return segment.lanes.length > 0 ? segment.lanes : [emptyLane()];
}

/** The day's skeleton read as one line on its row: segment names in order,
 *  a split segment with its lanes after it. */
export function skeletonText(segments: FloorSegment[]): string {
  return segments
    .map((segment) =>
      segment.lanes.length > 1
        ? `${segment.name} (${segment.lanes.map((lane) => lane.name ?? "").join(" | ")})`
        : segment.name,
    )
    .join(" · ");
}

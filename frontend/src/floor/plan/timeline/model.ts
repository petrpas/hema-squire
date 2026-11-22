import type { SkeletonItem } from "../../floorApi";

/** What a block on the day's timeline stands for (design add-plan-workbench
 *  D6): an item of a discipline, the lighter rest of a range, a segment
 *  whose length the planner decides, or slack after a lane's last bout. */
export type BlockKind = "item" | "range" | "open" | "slack";

export interface Block {
  key: string;
  kind: BlockKind;
  /** minutes since midnight */
  start: number;
  end: number;
  /** the disciplines it holds, first the one that colours it */
  disciplines: number[];
  /** `<discipline>:<item>`, shared by the parts of one item in several
   *  segments; null for range, open and slack blocks */
  itemKey: string | null;
  item: SkeletonItem | null;
  title: string;
  line: string;
  /** where the rest of a split item runs, "úsek 4" or "ne 7. 2. · úsek 2" */
  others: string[];
}

/** One lane's row of a column, its blocks packed into tracks so blocks
 *  overlapping in time stand one under another. */
export interface LaneRow {
  name: string | null;
  tracks: Block[][];
}

/** A segment as a column of the day's timeline. */
export interface Column {
  /** the segment's index in the day */
  index: number;
  segmentId: number | null;
  name: string;
  start: number;
  end: number;
  /** a ceremony or a break: one block across every row */
  ceremony: boolean;
  /** what a ceremony's block states: its length, or its planned times */
  note: string;
  lanes: LaneRow[];
  /** minutes left idle before it by a window */
  idleBefore: number;
  /** what its head states under its name: Kostra its entered length, a
   *  variant its planned start (null) */
  head: string | null;
  /** a bracket under the scale, minutes since midnight */
  window: [number, number] | null;
}

/** Blocks into tracks: each block takes the first track it does not
 *  overlap in time, so a lane needs as many tracks as blocks run at once. */
export function packed(blocks: Block[]): Block[][] {
  const tracks: Block[][] = [];
  for (const block of [...blocks].sort((a, b) => a.start - b.start || a.end - b.end)) {
    const free = tracks.find((track) => track.every((b) => b.end <= block.start));
    if (free === undefined) tracks.push([block]);
    else free.push(block);
  }
  return tracks.length > 0 ? tracks : [[]];
}

/** The rows a column needs: its lanes' tracks, one for a ceremony. */
export function rowsOf(column: Column): number {
  if (column.ceremony) return 1;
  return column.lanes.reduce((sum, lane) => sum + lane.tracks.length, 0);
}

/** Minutes since midnight of an "HH:MM". */
export function minutesOf(clock: string): number {
  const [hours = "0", mins = "0"] = clock.split(":");
  return Number(hours) * 60 + Number(mins);
}

/** Minutes since midnight as "HH:MM". */
export function clockOf(minutes: number): string {
  const whole = Math.round(minutes);
  return `${String(Math.floor(whole / 60)).padStart(2, "0")}:${String(whole % 60).padStart(2, "0")}`;
}

/** A discipline's short mark for a tab's summary and a block's label: the
 *  initials of its name's words, "Team Sabre Open" → "TSO". */
export function shortName(name: string): string {
  const initials = name
    .split(/\s+/)
    .filter((word) => word.length > 0)
    .map((word) => word[0]?.toUpperCase() ?? "")
    .join("");
  return initials.slice(0, 3) || name.slice(0, 3);
}

/** A discipline's pastel pair by its place in the tournament's order: the
 *  four pairs of the design tokens, repeating (design D9). */
export function toneOf(discipline: number, order: number[]): string {
  const at = order.indexOf(discipline);
  return `tone-${(Math.max(at, 0) % 4) + 1}`;
}

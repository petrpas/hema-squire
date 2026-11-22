import type { Variant } from "../floorApi";
import { clockMinutes } from "./segmentText";

/** A stretch of a day where more pistes run than the day has main referees. */
export interface MainShort {
  day: string;
  /** minutes since midnight */
  start: number;
  end: number;
  /** pistes without a main referee */
  short: number;
}

/** Every stretch of the variant where a main referee is missing (spec
 *  floor-plan, Referees that are not there). The plan keeps every moment
 *  within the day's referees, so only main referees can fall short. None
 *  where officials are not planned. */
export function mainShorts(variant: Variant): MainShort[] {
  const out: MainShort[] = [];
  for (const { day, main } of variant.metrics.referees ?? []) {
    const blocks = variant.activities
      .filter((a) => a.day === day)
      .map((a) => ({ piste: a.piste_id, start: clockMinutes(a.start), end: clockMinutes(a.end) }));
    const points = [...new Set(blocks.flatMap((b) => [b.start, b.end]))].sort((a, b) => a - b);
    for (const [i, point] of points.entries()) {
      const next = points[i + 1];
      if (next === undefined) break;
      const running = new Set(
        blocks.filter((b) => b.start <= point && point < b.end).map((b) => b.piste),
      ).size;
      const short = running - main;
      const last = out[out.length - 1];
      if (short <= 0) continue;
      // one stretch while the same number of pistes stays short
      if (last !== undefined && last.day === day && last.end === point && last.short === short) {
        last.end = next;
      } else {
        out.push({ day, start: point, end: next, short });
      }
    }
  }
  return out;
}

/** The stretches that fall within a span of a day. */
export function within(shorts: MainShort[], day: string, start: string, end: string): MainShort[] {
  const from = clockMinutes(start);
  const to = clockMinutes(end);
  return shorts.filter((s) => s.day === day && s.start < to && s.end > from);
}

/** Minutes since midnight as "HH:MM". */
export function clock(minutes: number): string {
  return `${String(Math.floor(minutes / 60)).padStart(2, "0")}:${String(minutes % 60).padStart(2, "0")}`;
}

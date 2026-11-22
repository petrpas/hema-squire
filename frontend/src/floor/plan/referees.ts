import type { ReserveCall, Variant } from "../floorApi";
import { clockMinutes } from "./segmentText";

/** The reserve referees the variant calls, block by block (spec floor-plan,
 *  Referees that are not there are shown unasked). None where officials are
 *  not planned. */
export function reserveCalls(variant: Variant): ReserveCall[] {
  return variant.metrics.reserve_calls ?? [];
}

/** The reserve calls that fall within a span of a day. */
export function within(
  calls: ReserveCall[],
  day: string,
  start: string,
  end: string,
): ReserveCall[] {
  const from = clockMinutes(start);
  const to = clockMinutes(end);
  return calls.filter(
    (c) => c.day === day && clockMinutes(c.start) < to && clockMinutes(c.end) > from,
  );
}

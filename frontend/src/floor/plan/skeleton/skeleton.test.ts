import { describe, expect, it } from "vitest";
import type { FloorLane, FloorSegment } from "../../floorApi";
import { emptyLane, newSegment, settledLength, withoutLane } from "./skeleton";

// A segment's length when it starts or stops being a ceremony (spec
// floor-plan, A ceremony's half hour).

const piste: FloorLane = { ...emptyLane(), pistes: [{ piste_id: 1, reserve: false }] };
const item: FloorLane = { ...emptyLane(), items: [{ discipline_id: 1, item: "elim" }] };

const ceremony: FloorSegment = { ...newSegment("Úsek"), lanes: [emptyLane()] };
const fencing: FloorSegment = { ...ceremony, fixed: null, lanes: [item] };

function length({ fixed, min, max }: FloorSegment) {
  return { fixed, min, max };
}

describe("settledLength", () => {
  it.each([
    { given: "piste", lane: piste },
    { given: "item", lane: item },
  ])("leaves the half hour to the planner with the first $given", ({ lane }) => {
    const after = settledLength(ceremony, { ...ceremony, lanes: [lane] });

    expect(length(after)).toEqual({ fixed: null, min: null, max: null });
    expect(after.lanes).toEqual([lane]);
  });

  it("keeps an entered length when the segment is given fencing", () => {
    const entered = { ...ceremony, fixed: 120 };

    expect(settledLength(entered, { ...entered, lanes: [item] }).fixed).toBe(120);
  });

  it("keeps a half hour entered for a segment that already fences", () => {
    const entered = { ...fencing, fixed: 30 };

    expect(settledLength(entered, { ...entered, lanes: [{ ...item, ...piste }] }).fixed).toBe(30);
  });

  it("fixes the half hour again with the last item or lane gone", () => {
    expect(settledLength(fencing, { ...fencing, lanes: [emptyLane()] }).fixed).toBe(30);
    expect(settledLength(fencing, withoutLane(fencing, 0)).fixed).toBe(30);
  });

  it("leaves a range alone both ways", () => {
    const range = { ...fencing, min: 60, max: 90 };
    const emptied = settledLength(range, { ...range, lanes: [] });

    expect(length(emptied)).toEqual({ fixed: null, min: 60, max: 90 });
    expect(length(settledLength(emptied, range))).toEqual({ fixed: null, min: 60, max: 90 });
  });
});

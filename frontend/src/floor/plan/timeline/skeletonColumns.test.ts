import { describe, expect, it } from "vitest";
import i18n from "../../../i18n";
import type { FloorSegment, SkeletonDay } from "../../floorApi";
import { clockOf } from "./model";
import { skeletonColumns } from "./skeletonColumns";

// Kostra draws the skeleton as entered, not a simulated day (spec floor-plan,
// The skeleton is edited on the Kostra tab): windows hold their segments in
// place, the rest fill the gaps, a segment the planner sizes takes at least
// half an hour.

const t = i18n.getFixedT("cs");

function segment(name: string, fields: Partial<FloorSegment> = {}): FloorSegment {
  return {
    name,
    fixed: null,
    min: null,
    max: null,
    window_start: null,
    window_end: null,
    lanes: [],
    ...fields,
  };
}

function spans(segments: FloorSegment[]): string[] {
  const day: SkeletonDay = {
    date: "2099-12-05",
    start: "09:00",
    end: "19:00",
    stored: true,
    segments,
  };
  return skeletonColumns({ t, day, names: new Map(), pistes: [] }).map(
    (c) => `${c.name} ${clockOf(c.start)}–${clockOf(c.end)}`,
  );
}

describe("Kostra's layout", () => {
  it("stands a windowed segment in its window and fills the gaps around it", () => {
    expect(
      spans([
        segment("Zahájení", { fixed: 30 }),
        segment("Skupiny"),
        segment("Oběd", { fixed: 60, window_start: "12:00", window_end: "13:00" }),
        segment("Eliminace", { min: 120 }),
        segment("Závěr", { fixed: 30 }),
      ]),
    ).toEqual([
      "Zahájení 09:00–09:30",
      "Skupiny 09:30–12:00",
      "Oběd 12:00–13:00",
      "Eliminace 13:00–18:30",
      "Závěr 18:30–19:00",
    ]);
  });

  it("draws an entered length as entered, whatever came before", () => {
    const lunch = segment("Oběd", { fixed: 60, window_start: "12:00", window_end: "13:00" });
    expect(spans([segment("Skupiny", { fixed: 300 }), lunch])).toEqual([
      "Skupiny 09:00–14:00",
      "Oběd 12:00–13:00",
    ]);
  });

  it("centres a segment in a window wider than its length", () => {
    expect(
      spans([
        segment("Skupiny"),
        segment("Oběd", { fixed: 60, window_start: "11:00", window_end: "16:00" }),
        segment("Eliminace"),
      ]),
    ).toEqual(["Skupiny 09:00–13:00", "Oběd 13:00–14:00", "Eliminace 14:00–19:00"]);
  });

  it("gives a segment the planner sizes at least half an hour", () => {
    expect(
      spans([
        segment("Skupiny", { fixed: 170 }),
        segment("Finále"),
        segment("Oběd", { fixed: 60, window_start: "12:00", window_end: "13:00" }),
      ]),
    ).toEqual(["Skupiny 09:00–11:50", "Finále 11:50–12:20", "Oběd 12:00–13:00"]);
  });

  it("shares the rest of a gap among the segments the planner sizes", () => {
    expect(
      spans([segment("A", { fixed: 60 }), segment("B"), segment("C"), segment("D", { fixed: 60 })]),
    ).toEqual(["A 09:00–10:00", "B 10:00–14:00", "C 14:00–18:00", "D 18:00–19:00"]);
  });
});

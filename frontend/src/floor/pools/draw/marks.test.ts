import { describe, expect, it } from "vitest";

import type { DrawMember } from "../../floorApi";
import { assignMarks, type Category, MARKS, markLook } from "./marks";

// Which values are marked and how (spec floor-draw, One category is
// highlighted at a time; design rework-floor-draw-screen D7).

/** One fencer per value, seeded in the order given. */
function sharing(category: Category, values: string[]): DrawMember[] {
  return values.map((value, index) => ({
    key: `f${index}`,
    seed: index + 1,
    club: null,
    nationality: null,
    team: null,
    [category]: value,
  }));
}

describe("the marks' order", () => {
  it("marks the most shared first, equals by name, and never a value of one", () => {
    const members = sharing("club", [
      "Vlci",
      "Draci",
      "Sovy",
      "Sovy",
      "Draci",
      "Vlci",
      "Sovy",
      "X",
    ]);

    expect([...assignMarks(members, "club").marks]).toEqual([
      ["Sovy", 0],
      ["Draci", 1],
      ["Vlci", 2],
    ]);
  });

  it("leaves the most frequent nationality unmarked", () => {
    const members = sharing("nationality", ["PL", "CZ", "DE", "CZ", "PL", "CZ", "DE", "DE", "CZ"]);

    expect([...assignMarks(members, "nationality").marks]).toEqual([
      ["DE", 0],
      ["PL", 1],
    ]);
  });

  it("takes the better seeded of two nationalities as frequent for the home one", () => {
    const members = sharing("nationality", ["PL", "CZ", "CZ", "PL"]);

    expect([...assignMarks(members, "nationality").marks.keys()]).toEqual(["CZ"]);
    // wherever swaps put them
    expect([...assignMarks([...members].reverse(), "nationality").marks.keys()]).toEqual(["CZ"]);
  });

  it("counts the nineteenth shared value as unmarked", () => {
    const clubs = Array.from({ length: 19 }, (_, n) => `Klub ${String(n).padStart(2, "0")}`);
    const { marks, unmarked } = assignMarks(sharing("club", [...clubs, ...clubs]), "club");

    expect(marks.size).toBe(MARKS);
    expect(marks.has("Klub 18")).toBe(false);
    expect(unmarked).toBe(1);
  });
});

describe("a mark's look", () => {
  const looks = Array.from({ length: MARKS }, (_, index) => markLook(index));

  it("is different for each of the eighteen", () => {
    expect(new Set(looks.map((look) => `${look.hue} ${look.style}`)).size).toBe(18);
  });

  it("differs from its neighbour's in hue and in line style", () => {
    for (const [index, look] of looks.slice(1).entries()) {
      expect(look.hue).not.toBe(looks[index]?.hue);
      expect(look.style).not.toBe(looks[index]?.style);
    }
  });
});

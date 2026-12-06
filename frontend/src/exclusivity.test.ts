import { describe, expect, it } from "vitest";

import { blockers, type Classified, opposed, seedFor } from "./exclusivity";

function d(
  weapon: string,
  gender: "" | "M" | "W" = "",
  material: "" | "Plastic" = "",
  team = false,
): Classified {
  return { kind: team ? "team" : "individual", weapon, gender, material };
}

// the classification table the backend's test_discipline_exclusivity states too
const SEED_TABLE: Array<[string, Classified, Classified, boolean]> = [
  ["M/W", d("LS", "M"), d("LS", "W"), true],
  ["M/O", d("LS", "M"), d("LS"), false],
  ["W/O", d("LS", "W"), d("LS"), false],
  ["same classification", d("LS"), d("LS"), false],
  ["same gender", d("LS", "M"), d("LS", "M"), false],
  ["steel/plastic", d("LS", "M"), d("LS", "W", "Plastic"), false],
  ["other weapon", d("LS", "M"), d("SA", "W"), false],
  ["custom weapon", d("Dussack", "M"), d("Dussack", "W"), true],
  ["team", d("LS", "M"), d("LS", "W", "", true), false],
];

describe("the seed rule", () => {
  it.each(SEED_TABLE)("%s", (_case, a, b, expected) => {
    expect(opposed(a, b)).toBe(expected);
    expect(opposed(b, a)).toBe(expected);
  });

  it("seeds a row against every other row, never itself", () => {
    const men = d("LS", "M");
    const women = d("LS", "W");
    const plasticWomen = d("LS", "W", "Plastic");
    const open = d("LS");
    expect(seedFor(men, [men, women, plasticWomen, open])).toEqual([women]);
  });
});

describe("blockers", () => {
  const pairs: Array<[string, string]> = [
    ["LSM", "LSW"],
    ["RA", "SA"],
  ];

  it("greys the other side of a selected discipline, read from either side", () => {
    expect(blockers("LSW", ["LSM"], pairs, new Set())).toEqual(["LSM"]);
    expect(blockers("LSM", ["LSW"], pairs, new Set())).toEqual(["LSW"]);
  });

  it("blocks nothing while nothing exclusive is selected", () => {
    expect(blockers("LSW", ["RA"], pairs, new Set())).toEqual([]);
    expect(blockers("LSW", [], pairs, new Set())).toEqual([]);
  });

  it("a selected row is never greyed", () => {
    expect(blockers("LSW", ["LSM", "LSW"], pairs, new Set())).toEqual([]);
  });

  it("a pair the registration holds is not greyed", () => {
    expect(blockers("SA", ["RA"], pairs, new Set(["RA", "SA"]))).toEqual([]);
  });

  it("holding one side only is not holding the pair", () => {
    expect(blockers("SA", ["RA"], pairs, new Set(["RA"]))).toEqual(["RA"]);
  });
});

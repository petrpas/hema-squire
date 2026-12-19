import { describe, expect, it } from "vitest";

import { COUNTRY_CODES, countries, LEADING_COUNTRIES, pickerSections } from "./countries";
import { flagUrl } from "./entrants/flags";

describe("countries", () => {
  it("lists each ISO 3166-1 country once, each with a flag Squire serves", () => {
    expect(new Set(COUNTRY_CODES).size).toBe(249);
    expect(COUNTRY_CODES.filter((code) => !flagUrl(code))).toEqual([]);
  });

  it("puts the leading five first and the rest in the language's order", () => {
    const { leading, rest } = pickerSections(countries("cs"), "");
    expect(leading.map((c) => c.code)).toEqual([...LEADING_COUNTRIES]);
    expect(rest.map((c) => c.code)).not.toContain("CZ");
    expect(rest).toHaveLength(249 - 5);
    // Czech collation: Č between C and D, not after Z; Ch after H
    const names = rest.map((c) => c.name);
    expect(names.indexOf("Čína")).toBeGreaterThan(names.indexOf("Cookovy ostrovy"));
    expect(names.indexOf("Čína")).toBeLessThan(names.indexOf("Dánsko"));
    expect(names.indexOf("Chile")).toBeGreaterThan(names.indexOf("Honduras"));
  });

  it("narrows to one alphabetical list when typed into", () => {
    const { leading, rest } = pickerSections(countries("en"), "slo");
    expect(leading).toEqual([]);
    expect(rest.map((c) => c.code)).toEqual(["SK", "SI"]);
  });

  it("matches the English name, the code, and disregards diacritics", () => {
    const czech = countries("cs");
    expect(pickerSections(czech, "germ").rest.map((c) => c.code)).toEqual(["DE"]);
    expect(pickerSections(czech, "at").rest.map((c) => c.code)).toContain("AT");
    expect(pickerSections(czech, "cesko").rest.map((c) => c.code)).toEqual(["CZ"]);
  });

  it("puts a name beginning with what was typed before a later word matching", () => {
    expect(pickerSections(countries("en"), "pol").rest.map((c) => c.code)).toEqual(["PL", "PF"]);
    expect(pickerSections(countries("en"), "at").rest[0]?.code).toBe("AT");
  });
});

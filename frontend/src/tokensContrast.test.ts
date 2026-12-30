import { describe, expect, it } from "vitest";

import css from "./tokens.css?raw";

// Every pastel's -ink reaches 4.5:1 on its own tint, in both skins (spec
// design-system, Skins; A fourth pastel tint). Read from tokens.css itself,
// so a value changed there is checked where it lives.

const PASTELS = ["seal-green", "file-blue", "form-yellow", "ledger-red"];

function block(selector: string): Map<string, string> {
  const start = css.indexOf(`${selector} {`);
  const body = css.slice(start, css.indexOf("\n}", start));
  const values = new Map<string, string>();
  for (const match of body.matchAll(/--([a-z0-9-]+):\s*(#[0-9a-f]{6})/g)) {
    const [, name, hex] = match;
    if (name && hex) values.set(name, hex);
  }
  return values;
}

function luminance(hex: string): number {
  const channel = (offset: number) => {
    const value = Number.parseInt(hex.slice(offset, offset + 2), 16) / 255;
    return value <= 0.03928 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4;
  };
  return 0.2126 * channel(1) + 0.7152 * channel(3) + 0.0722 * channel(5);
}

function contrast(a: string, b: string): number {
  const [dark, light] = [luminance(a), luminance(b)].sort((x, y) => x - y);
  return ((light ?? 0) + 0.05) / ((dark ?? 0) + 0.05);
}

/** Chroma in OKLab: how saturated a color is. */
function chroma(hex: string): number {
  const [r = 0, g = 0, b = 0] = [1, 3, 5].map((offset) => {
    const value = Number.parseInt(hex.slice(offset, offset + 2), 16) / 255;
    return value <= 0.04045 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4;
  });
  const l = Math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b);
  const m = Math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b);
  const s = Math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b);
  return Math.hypot(
    1.9779984951 * l - 2.428592205 * m + 0.4505937099 * s,
    0.0259040371 * l + 0.7827717662 * m - 0.808675766 * s,
  );
}

// The draw's marks are legible lines and never a second saturated color (spec
// design-system, The draw's marks).
describe("the draw's marks", () => {
  const tokens = block(":root");
  it.each([1, 2, 3, 4, 5, 6])("mark %i is legible and muted", (number) => {
    const mark = tokens.get(`mark-${number}`) ?? "";
    expect(mark).not.toBe("");
    expect(contrast(mark, tokens.get("paper-raised") ?? "")).toBeGreaterThanOrEqual(3);
    expect(chroma(mark)).toBeLessThan(chroma(tokens.get("stamp") ?? ""));
  });
});

describe.each([
  ["day", ":root"],
  ["night", '[data-skin="night"]'],
])("the %s skin's pastels", (_skin, selector) => {
  const tokens = block(selector);
  it.each(PASTELS)("%s carries legible ink", (pastel) => {
    const tint = tokens.get(pastel);
    const ink = tokens.get(`${pastel}-ink`);
    expect(tint).toBeDefined();
    expect(ink).toBeDefined();
    expect(contrast(tint ?? "", ink ?? "")).toBeGreaterThanOrEqual(4.5);
  });
});

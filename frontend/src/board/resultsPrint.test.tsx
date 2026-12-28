// @vitest-environment jsdom
import { act } from "react";
import { createRoot } from "react-dom/client";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import i18n from "../i18n";
import { boardApi, type DisciplineBoard } from "./boardApi";
import ResultsPrintCard from "./ResultsPrintCard";

// The results printout's card in Pořadí's panel: when it is offered, its
// English tick, and that a split PNG downloads every image (spec
// results-print).

(globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true;

function discipline(placed: number): DisciplineBoard {
  const entry = (index: number) => ({
    key: `k${index}`,
    place: index + 1,
    shares: false,
    name: `Šermíř ${index}`,
    source_name: `Šermíř ${index}`,
    club: null,
    nationality: null,
    hr_id: null,
    members: null,
    added_by: null,
  });
  return {
    slug: "LS",
    name: "Longsword",
    team: false,
    source: null,
    published: false,
    placed: Array.from({ length: placed }, (_, index) => entry(index)),
    unplaced: [],
    order_rules: 0,
  };
}

let host: HTMLDivElement;
let downloads: string[];

function mount(board: DisciplineBoard, anyPlaced = board.placed.length > 0) {
  host = document.createElement("div");
  document.body.append(host);
  const root = createRoot(host);
  act(() => root.render(<ResultsPrintCard slug="cup" discipline={board} anyPlaced={anyPlaced} />));
  return root;
}

const buttons = () => [...host.querySelectorAll<HTMLButtonElement>(".export-actions button")];

beforeEach(() => {
  downloads = [];
  URL.createObjectURL = vi.fn(() => "blob:results");
  URL.revokeObjectURL = vi.fn();
  vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(function (
    this: HTMLAnchorElement,
  ) {
    downloads.push(this.download);
  });
});

afterEach(async () => {
  vi.restoreAllMocks();
  host.remove();
  await i18n.changeLanguage("en");
});

describe("the results print card", () => {
  it("offers all four files once a row is placed, published or not", () => {
    const root = mount(discipline(3));
    expect(buttons().map((button) => button.textContent)).toEqual(["PDF", "PNG", "XLSX", "JSON"]);
    expect(buttons().every((button) => !button.disabled)).toBe(true);
    act(() => root.unmount());
  });

  it("disables all four while nothing is placed anywhere, and says why", () => {
    const root = mount(discipline(0));
    expect(buttons().every((button) => button.disabled)).toBe(true);
    expect(host.textContent).toContain(i18n.t("board.print.nothingPlaced"));
    act(() => root.unmount());
  });

  it("keeps XLSX and JSON while only another discipline has placed rows", () => {
    const root = mount(discipline(0), true);
    expect(buttons().map((button) => button.disabled)).toEqual([true, true, false, false]);
    act(() => root.unmount());
  });

  it("downloads all disciplines' files, the English tick reaching the workbook", async () => {
    await i18n.changeLanguage("cs");
    const xlsx = vi.spyOn(boardApi, "allResultsXlsx").mockResolvedValue(new Blob(["x"]));
    const json = vi.spyOn(boardApi, "allResultsJson").mockResolvedValue({ version: 1 });
    const root = mount(discipline(3));
    act(() => host.querySelector<HTMLInputElement>(".rail-check input")?.click());

    await act(async () => buttons()[2]?.click());
    await act(async () => buttons()[3]?.click());

    expect(xlsx).toHaveBeenCalledWith("cup", true);
    expect(json).toHaveBeenCalledWith("cup");
    expect(downloads).toEqual(["cup-results.xlsx", "cup-results.json"]);
    act(() => root.unmount());
  });

  it("offers the English tick only to an organizer not already in English", async () => {
    await i18n.changeLanguage("en");
    let root = mount(discipline(3));
    expect(host.querySelector(".rail-check")).toBeNull();
    act(() => root.unmount());
    host.remove();

    await i18n.changeLanguage("cs");
    root = mount(discipline(3));
    expect(host.querySelector(".rail-check")?.textContent).toBe(
      i18n.getFixedT("cs")("board.print.english"),
    );
    act(() => root.unmount());
  });

  it("downloads every image of a split PNG in order and counts them", async () => {
    const png = vi.spyOn(boardApi, "resultsPng").mockResolvedValue({
      files: [
        { filename: "cup-LS-results-1.png", data: btoa("one") },
        { filename: "cup-LS-results-2.png", data: btoa("two") },
      ],
    });
    const root = mount(discipline(71));
    const pngButton = buttons()[1];

    await act(async () => pngButton?.click());

    expect(png).toHaveBeenCalledWith("cup", "LS", false);
    expect(downloads).toEqual(["cup-LS-results-1.png", "cup-LS-results-2.png"]);
    expect(host.textContent).toContain(i18n.t("board.print.images", { count: 2 }));
    act(() => root.unmount());
  });

  it("says nothing of a count when the PNG is one image", async () => {
    vi.spyOn(boardApi, "resultsPng").mockResolvedValue({
      files: [{ filename: "cup-LS-results.png", data: btoa("one") }],
    });
    const root = mount(discipline(3));

    await act(async () => buttons()[1]?.click());

    expect(downloads).toEqual(["cup-LS-results.png"]);
    expect(host.textContent).not.toContain(i18n.t("board.print.images", { count: 1 }));
    act(() => root.unmount());
  });
});

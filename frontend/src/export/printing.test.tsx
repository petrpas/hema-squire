// @vitest-environment jsdom
import { act } from "react";
import { createRoot, type Root } from "react-dom/client";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { api, type ExportBandTab, type SheetRow } from "../api";
import i18n from "../i18n";
import ExportTables from "./ExportTables";
import { printTables } from "./roster";

// The printouts of the Export phase: an item category's list, the seminars one
// list each, and every table as one PDF (spec roster-print).

(globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true;

const t = i18n.getFixedT(i18n.language);

function row(id: string, name: string, fields: Record<string, unknown> = {}): SheetRow {
  return {
    id,
    name,
    nationality: "CZE",
    club: "Klub",
    hr_id: null,
    disciplines: ["SA"],
    substitute_for: [],
    queued_since: {},
    paid: false,
    ...fields,
  } as unknown as SheetRow;
}

function tab(kind: ExportBandTab["kind"], key = "", fields: Partial<ExportBandTab> = {}) {
  return {
    kind,
    key,
    label: key || kind,
    capacity: null,
    line: null,
    teams: false,
    free: false,
    lists: [],
    count: 0,
    queued: 0,
    ...fields,
  } satisfies ExportBandTab;
}

const RAPIER = { item_id: 1, name: "Rapier", free: true };
const MESSER = { item_id: 2, name: "Messer", free: false };
const SEMINARS = tab("category", "seminar", { lists: [RAPIER, MESSER] });
const MERCH = tab("category", "merch", { free: true });
const SABRE = tab("discipline", "SA", { capacity: 10, line: "queue" });
const BAND = [tab("fencers"), SABRE, MERCH, SEMINARS, tab("summary"), tab("revenue")];

const chosen = (item_id: number, option: string | null = null, qty = 1) => ({
  item_id,
  name: "x",
  qty,
  option,
});
const both = row("reg:1", "Both One", {
  extras: { seminar: [chosen(1), chosen(2, "basic", 2)], merch: [chosen(3)] },
  ratings: { SA: 1000 },
});
const messer = row("reg:2", "Messer Two", {
  paid: true,
  extras: { seminar: [chosen(2)] },
  ratings: { SA: 1500 },
});
const ROWS = [both, messer];

describe("the seminars' lists", () => {
  const lists = (active: boolean) =>
    printTables(t, ROWS, SEMINARS, { active, seeded: false }).map((table) => [
      table.item,
      table.rows.map((cells) => cells.slice(0, 2)),
    ]);

  it("puts whoever selected two on both, each numbered from 1", () => {
    expect(lists(false)).toEqual([
      [1, [["1", "Both One"]]],
      [
        2,
        [
          ["1", "Both One"],
          ["2", "Messer Two"],
        ],
      ],
    ]);
  });

  it("narrows the priced one to the paid and leaves the free one whole", () => {
    expect(lists(true)).toEqual([
      [1, [["1", "Both One"]]],
      [2, [["1", "Messer Two"]]],
    ]);
  });

  it("states the answer and the quantity, not the seminar's name", () => {
    const [, second] = printTables(t, ROWS, SEMINARS, { active: false, seeded: false });
    expect(second?.rows.map((cells) => cells[4])).toEqual(["basic x2", ""]);
  });
});

describe("the phase's printouts", () => {
  let root: Root;
  let host: HTMLDivElement;
  let saved: string[];

  beforeEach(async () => {
    saved = [];
    URL.createObjectURL = vi.fn(() => "blob:x");
    URL.revokeObjectURL = vi.fn();
    vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(function (
      this: HTMLAnchorElement,
    ) {
      saved.push(this.download);
    });
    vi.spyOn(api, "exportTabs").mockResolvedValue(BAND);
    vi.spyOn(api, "exportTable").mockImplementation(async (_slug, kind, key) => ({
      ...(BAND.find((entry) => entry.kind === kind && entry.key === key) ?? SABRE),
      rows: ROWS,
      ratings_fetched_at: null,
      ratings_missing: 0,
      qualification: [],
      qualification_failing: 0,
      qualification_accepted: 0,
    }));
    vi.spyOn(api, "exportSummary").mockResolvedValue({ lines: [] });
    vi.spyOn(api, "exportRevenue").mockReturnValue(new Promise(() => {}));
    vi.spyOn(api, "exportSheetConfig").mockResolvedValue({
      configured: false,
      service_account: null,
      output_sheet_url: null,
    });
    vi.spyOn(api, "exportRoster").mockResolvedValue(new Blob());
    vi.spyOn(api, "exportTablesPdf").mockResolvedValue(new Blob());
    host = document.createElement("div");
    document.body.append(host);
    root = createRoot(host);
    await act(async () =>
      root.render(
        <ExportTables
          slug="cup"
          edits={[]}
          english={false}
          onEnglishChange={() => {}}
          onChanged={() => {}}
          revision={0}
          renderRail={(panel) => panel}
        />,
      ),
    );
  });

  afterEach(async () => {
    await act(async () => root.unmount());
    host.remove();
    vi.restoreAllMocks();
  });

  const button = (name: string) =>
    [...host.querySelectorAll<HTMLButtonElement>(".export-actions button")].find(
      (candidate) => candidate.querySelector(".visually-hidden")?.textContent === name,
    );
  const check = (name: string) =>
    [...host.querySelectorAll("label.rail-check")]
      .find((label) => label.textContent === name)
      ?.querySelector("input");
  const click = (element: HTMLElement | null | undefined) => {
    expect(element).toBeTruthy();
    return act(async () => element?.click());
  };
  const open = (index: number) =>
    click(host.querySelectorAll<HTMLButtonElement>("nav button")[index]);

  it("offers PDF and PNG on a discipline and an item category only", async () => {
    const offered: boolean[] = [];
    for (const index of BAND.keys()) {
      await open(index);
      offered.push(button(t("export.pdf")) !== undefined && button(t("export.png")) !== undefined);
    }
    expect(offered).toEqual([false, true, true, true, false, false]);
  });

  it("offers no switch on a free table and keeps it on for the next priced one", async () => {
    await click(check(t("export.activeOnly")));
    await open(2);
    expect(check(t("export.activeOnly"))).toBeUndefined();
    expect(host.querySelectorAll("tbody tr")).toHaveLength(2);
    await open(1);
    expect(check(t("export.activeOnly"))?.checked).toBe(true);
    expect(host.querySelectorAll("tbody tr")).toHaveLength(1);
  });

  it("prints the seminars as one PDF and as numbered images, stating how many", async () => {
    await open(3);
    await click(button(t("export.pdf")));
    expect(vi.mocked(api.exportTablesPdf).mock.calls[0]?.[1]).toMatchObject({
      summary: false,
      finances: false,
      tables: [{ item: 1 }, { item: 2 }],
    });
    await click(button(t("export.png")));
    expect(saved).toEqual(["cup-seminar.pdf", "cup-seminar-1.png", "cup-seminar-2.png"]);
    expect(host.textContent).toContain(t("export.images", { count: 2 }));
  });

  it("saves no image where one of them fails", async () => {
    vi.mocked(api.exportRoster).mockRejectedValueOnce(new Error("no"));
    await open(3);
    await click(button(t("export.png")));
    expect(saved).toEqual([]);
    expect(host.textContent).toContain(t("export.printFailed"));
  });

  it("gives a list printed alone no number", async () => {
    await open(2);
    await click(button(t("export.png")));
    expect(saved).toEqual(["cup-merch.png"]);
  });

  it("prints every table as each prints alone, whichever tab is open", async () => {
    await open(1);
    await click(check(t("export.seedByRating")));
    await click(button(t("export.pdf")));
    const alone = vi.mocked(api.exportRoster).mock.calls[0]?.[2];
    await open(2);
    await click(check(t("export.finances")));
    await click(button(t("export.printAll")));
    const body = vi.mocked(api.exportTablesPdf).mock.calls[0]?.[1];
    expect(body).toMatchObject({ summary: true, finances: true, english: false });
    expect(body?.tables.map((table) => [table.kind, table.key, table.item])).toEqual([
      ["fencers", "", undefined],
      ["discipline", "SA", undefined],
      ["category", "merch", undefined],
      ["category", "seminar", 1],
      ["category", "seminar", 2],
    ]);
    // seeded, as the tab stands
    expect(alone?.rows.map((cells) => cells[1])).toEqual(["Messer Two", "Both One"]);
    expect(body?.tables[1]?.rows).toEqual(alone?.rows);
    expect(saved).toEqual(["cup-SA.pdf", "cup-export.pdf"]);
  });

  it("states a failed PDF of every table in its own card, the button back", async () => {
    vi.mocked(api.exportTablesPdf).mockRejectedValueOnce(new Error("no"));
    await click(button(t("export.printAll")));
    const card = button(t("export.printAll"))?.closest(".rail-card");
    expect(card?.textContent).toContain(t("export.printFailed"));
    expect(button(t("export.printAll"))?.disabled).toBe(false);
  });
});

// @vitest-environment jsdom
import { act } from "react";
import { createRoot, type Root } from "react-dom/client";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { ApiError } from "../../api";
import i18n from "../../i18n";
import { type FloorSetup, floorApi, type PoolsView, poolsApi } from "../floorApi";
import * as pdf from "../pdf";
import { bout, poolsSetup, poolsView, won } from "../pools/poolsFixture";
import RankingTab from "./RankingTab";

// The ranking in each state of the pools, the mark and the close gate (spec
// floor-pools).

(globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true;

const t = i18n.getFixedT("cs");

let host: HTMLElement | null = null;
let root: Root | null = null;

async function settle() {
  for (let i = 0; i < 6; i++) {
    await act(async () => {
      await Promise.resolve();
    });
  }
}

function button(label: string): HTMLButtonElement | undefined {
  return [...(host?.querySelectorAll("button") ?? [])].find((b) => b.textContent === label);
}

async function click(element: HTMLElement | null | undefined) {
  if (!element) throw new Error("nothing to click");
  act(() => element.click());
  await settle();
}

beforeEach(() => void i18n.changeLanguage("cs"));

afterEach(() => {
  act(() => root?.unmount());
  host?.remove();
  host = null;
  vi.useRealTimers();
  vi.restoreAllMocks();
});

const changed = vi.fn();

async function open(view: PoolsView, setup: FloorSetup = poolsSetup, discipline = "LS") {
  changed.mockClear();
  vi.spyOn(floorApi, "setup").mockResolvedValue(setup);
  const read = vi.spyOn(poolsApi, "view").mockResolvedValue(view);
  host = document.createElement("div");
  document.body.append(host);
  root = createRoot(host);
  act(() =>
    root?.render(
      <MemoryRouter>
        <RankingTab slug="cup" discipline={discipline} onChanged={changed} />
      </MemoryRouter>,
    ),
  );
  await settle();
  return read;
}

const done = (first: number, keys: string) =>
  [0, 1, 2].map((i) => bout(first + i, keys[i] ?? "", keys[(i + 1) % 3] ?? "", won));
const complete = (fields: Partial<PoolsView> = {}) =>
  poolsView({ state: "complete", ...fields }, done(10, "abc"), done(20, "def"));

/** Each table's rows: a name, or "—" for the line of who advances. */
function order(table = 0): string[] {
  const rows = host?.querySelectorAll(".floor-ranking")[table]?.querySelectorAll("tbody tr") ?? [];
  return [...rows].map((tr) =>
    tr.className === "floor-cut" ? "—" : (tr.querySelector("th")?.firstChild?.textContent ?? ""),
  );
}
const panel = () => host?.querySelector("aside")?.textContent;

describe("the ranking", () => {
  it("says it is provisional while results are missing, and names the pools", async () => {
    await open(poolsView({}, done(10, "abc")));

    expect(host?.textContent).toContain(t("floor.ranking.provisional", { pools: "2" }));
    expect(order()).toEqual(["Adéla", "Boris", "Cyril", "Dana", "Emil", "Filip"]);
    expect(button(t("floor.pools.close"))).toBeUndefined();
    expect(panel()).toContain(t("floor.ops.idle.running"));
  });

  it("draws the line under the last who advances once complete", async () => {
    await open(complete());

    expect(order()).toEqual(["Adéla", "Boris", "Cyril", "Dana", "—", "Emil", "Filip"]);
    expect(host?.querySelector(".floor-cut")?.textContent).toBe(
      t("floor.pools.advanceCount", { count: 4, total: 6 }),
    );
  });

  it("states the seed, which decides the last tie", async () => {
    await open(complete());

    const cells = host?.querySelector(".floor-ranking tbody tr")?.querySelectorAll("td") ?? [];
    expect([...cells].map((td) => td.textContent).slice(1, 8)).toEqual([
      "1",
      "2",
      "0.50",
      "8",
      "6",
      "2",
      "1",
    ]);
  });

  it("puts the teams first, with their figure and places, and the line in their table", async () => {
    const teams = [
      { key: "team:1", figure: 14 / 3, places: [3, 5, 6], members: ["a", "b", "c"] },
      { key: "team:2", figure: 5, places: [2, 4, 9], members: ["d", "e", "f"] },
    ];
    await open(
      complete({
        teams,
        advance: 1,
        names: { ...poolsView().names, "team:1": "Vlci", "team:2": "Draci" },
      }),
      poolsSetup,
      "LT",
    );

    expect(order(0)).toEqual(["Vlci", "—", "Draci"]);
    expect(order(1)).not.toContain("—");
    const text = host?.querySelector(".floor-ranking")?.textContent;
    expect(text).toContain("4.673, 5, 6");
    expect(text).toContain("5.02, 4, 9");
  });
});

describe("who has finished", () => {
  const standing = (table: number) =>
    [
      ...(host?.querySelectorAll(".floor-ranking")[table]?.querySelectorAll(".floor-finished") ??
        []),
    ].map((th) => th.firstChild?.textContent);

  it("stands out: fencers with every bout, and teams with enough of them", async () => {
    // Boris and Cyril still have a bout to fence; the second pool is done
    const first = [bout(10, "a", "b", won), bout(11, "b", "c"), bout(12, "c", "a", won)];
    await open(
      poolsView(
        {
          teams: [
            { key: "team:1", figure: 1.5, places: [1, 2], members: ["a", "b", "d"] },
            { key: "team:2", figure: 3.5, places: [3, 4], members: ["c", "e"] },
          ],
          names: { ...poolsView().names, "team:1": "Vlci", "team:2": "Draci" },
        },
        first,
        done(20, "def"),
      ),
      poolsSetup,
      "LT",
    );

    expect(standing(0)).toEqual(["Vlci"]);
    expect(standing(1)).toEqual(["Adéla", "Dana", "Emil", "Filip"]);
  });

  it("is not whoever stopped with bouts missing, though their opponents are", async () => {
    const first = [bout(10, "a", "b", won), bout(11, "b", "c"), bout(12, "c", "a")];
    await open(poolsView({ stopped: ["c"] }, first));

    expect(standing(0)).toEqual(["Adéla", "Boris"]);
  });
});

describe("the mark", () => {
  it("is set and taken back in the row", async () => {
    const stop = vi.spyOn(poolsApi, "stop").mockResolvedValue(undefined);
    const resume = vi.spyOn(poolsApi, "resume").mockResolvedValue(undefined);
    const read = await open(complete());
    read.mockResolvedValue(complete({ stopped: ["a"] }));

    await click(button(t("floor.ranking.stop")));
    expect(stop).toHaveBeenCalledWith("cup", 2, "a");
    expect(changed).toHaveBeenCalled();
    expect(host?.querySelector(".floor-ranking tbody th")?.textContent).toContain(
      t("floor.ranking.stopped"),
    );

    await click(button(t("floor.ranking.resume")));
    expect(resume).toHaveBeenCalledWith("cup", 2, "a");
  });

  it("cannot change once the pools are closed", async () => {
    await open(complete({ state: "closed", stopped: ["f"] }));

    expect(order()).toContain("—");
    expect(host?.textContent).toContain(t("floor.ranking.stopped"));
    expect(button(t("floor.ranking.stop"))).toBeUndefined();
    expect(button(t("floor.ranking.resume"))).toBeUndefined();
  });
});

describe("the gate", () => {
  it("states who advances, who is marked and the warnings before it closes", async () => {
    const close = vi.spyOn(poolsApi, "close").mockResolvedValue(undefined);
    const warning = { pool: 1, code: "touches_asymmetric", subject: "", expected: 41, found: 39 };
    const view = complete({ stopped: ["f"] });
    if (view.standings) view.standings.warnings = [warning];
    await open(view);

    await click(button(t("floor.pools.close")));
    const dialog = host?.querySelector("dialog");
    expect(dialog?.textContent).toContain(t("floor.pools.advanceCount", { count: 4, total: 6 }));
    expect(dialog?.textContent).toContain(t("floor.ranking.stoppedList", { names: "Filip" }));
    expect(dialog?.textContent).toContain(t("floor.pools.warnings.touches_asymmetric", warning));
    expect(close).not.toHaveBeenCalled();

    await click(dialog?.querySelector<HTMLElement>(".btn-primary"));
    expect(close).toHaveBeenCalledWith("cup", 2);
    expect(changed).toHaveBeenCalled();
  });

  it("says why closed pools cannot be reopened", async () => {
    vi.spyOn(poolsApi, "reopenPools").mockRejectedValue(
      new ApiError(409, { reason: "results_recorded", items: ["r1:1"] }),
    );
    await open(complete({ state: "closed" }));

    await click(button(t("floor.pools.reopenPools")));

    expect(host?.querySelector("[role=alert]")?.textContent).toBe(
      t("floor.pools.refusals.results_recorded"),
    );
  });
});

describe("printing the ranking", () => {
  it.each(["complete", "closed"] as const)("opens the PDF of %s pools", async (state) => {
    const opened = vi.spyOn(pdf, "openPdf").mockResolvedValue(undefined);
    await open(complete({ state }));

    await click(button(t("floor.ranking.print")));

    expect(opened).toHaveBeenCalledWith("/api/tournaments/cup/floor/pools/2/ranking.pdf");
  });

  it("is not offered while a bout waits for its result", async () => {
    await open(poolsView({}, done(10, "abc")));

    expect(button(t("floor.ranking.print"))).toBeUndefined();
  });
});

it("sends a discipline that takes over to the same tab of its source", async () => {
  const taking = {
    ...poolsSetup,
    formats: [{ discipline_id: 3, takes_pools_from: 2 }],
  } as unknown as FloorSetup;
  const read = await open(complete(), taking, "LT");

  expect(read).toHaveBeenCalledWith("cup", 2);
  expect(host?.querySelector(".floor-work p")?.textContent).toContain(
    t("floor.pools.sourceState", { state: t("floor.today.steps.pools.complete") }),
  );
  expect(host?.querySelector(".floor-work p a")?.getAttribute("href")).toBe(
    "/organizer/cup/floor/ranking/LS",
  );
  expect(host?.querySelector(".floor-ranking")).toBeNull();
  // the source prints for both
  expect(button(t("floor.ranking.print"))).toBeUndefined();
});

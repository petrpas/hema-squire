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

const placed = () => [...(host?.querySelectorAll("[aria-describedby]") ?? [])];
/** The places a team's figure was computed from, and whom each names. */
const places = () => placed().map((place) => place.textContent);
const whose = () =>
  placed().map(
    (place) => document.getElementById(place.getAttribute("aria-describedby") ?? "")?.textContent,
  );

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
/** What stands opposite each table's heading, as it is seen. */
const counts = () =>
  [...(host?.querySelectorAll(".rail-count [aria-hidden]") ?? [])].map((c) => c.textContent);
/** Who is still fencing under each table: null while closed. */
const fencing = (table = 0) => {
  const list = host?.querySelectorAll(".floor-still-fencing")[table]?.querySelector("ul");
  return list
    ? [...list.querySelectorAll("li > span")].map((s) => s.firstChild?.textContent)
    : null;
};
const stillFencing = (count: number) => button(t("floor.ranking.stillFencing", { count }));
/** The first pool is fenced, the second is not. */
const half = { fencers: ["d", "e", "f"], teams: [] };
const teamNames = { ...poolsView().names, "team:1": "Vlci", "team:2": "Draci" };
const panel = () => host?.querySelector("aside")?.textContent;

describe("the ranking", () => {
  it("says it is provisional while results are missing, and names the pools", async () => {
    await open(poolsView({ waiting: half }, done(10, "abc")));

    expect(host?.textContent).toContain(t("floor.ranking.provisional", { pools: "2" }));
    expect(order()).toEqual(["Adéla", "Boris", "Cyril"]);
    expect(button(t("floor.pools.close"))).toBeUndefined();
    expect(panel()).toContain(t("floor.ops.idle.running"));
    // who advances is said of the whole discipline, not of the three listed
    expect(panel()).toContain(t("floor.pools.advanceCount", { count: 4, total: 6 }));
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
        names: teamNames,
      }),
      poolsSetup,
      "LT",
    );

    expect(order(0)).toEqual(["Vlci", "—", "Draci"]);
    expect(order(1)).not.toContain("—");
    const text = host?.querySelector(".floor-ranking")?.textContent;
    expect(text).toContain("4.67");
    expect(text).toContain("5.0");
    expect(places()).toEqual(["3", "5", "6", "2", "4"]);
  });

  it("names whose each place is, as the members' table places them", async () => {
    const teams = [{ key: "team:1", figure: 3, places: [1, 5], members: ["a", "e"] }];
    await open(complete({ teams, advance: 1, names: teamNames }), poolsSetup, "LT");

    const members = order(1);
    expect(whose()).toEqual([members[0], members[4]]);
  });
});

describe("who has finished", () => {
  it("is counted opposite the heading, in words for assistive technology", async () => {
    await open(poolsView({ waiting: half }, done(10, "abc")));

    expect(counts()).toEqual(["3/6"]);
    expect(host?.querySelector(".rail-count .visually-hidden")?.textContent).toBe(
      t("floor.ranking.listed", { listed: 3, total: 6 }),
    );
  });

  it("is counted for teams and for members apart", async () => {
    const teams = [{ key: "team:1", figure: 1.5, places: [1, 2], members: ["a", "b", "d"] }];
    const waiting = { fencers: ["d", "e", "f"], teams: ["team:2"] };
    await open(poolsView({ teams, waiting, advance: 2, names: teamNames }), poolsSetup, "LT");

    expect(counts()).toEqual(["1/2", "3/6"]);
    expect(order(0)).toEqual(["Vlci"]);
    expect(panel()).toContain(t("floor.pools.advanceCount", { count: 2, total: 2 }));
  });

  it("is nobody yet: a sentence stands in place of the table", async () => {
    await open(poolsView());

    expect(counts()).toEqual(["0/6"]);
    expect(host?.textContent).toContain(t("floor.ranking.nobody"));
    expect(host?.querySelector(".floor-ranking")).toBeNull();
  });
});

describe("who is still fencing", () => {
  it("is named by name only once opened", async () => {
    await open(poolsView({ waiting: { fencers: ["f", "d", "e"], teams: [] } }, done(10, "abc")));

    expect(stillFencing(3)?.getAttribute("aria-expanded")).toBe("false");
    expect(fencing()).toBeNull();
    expect(host?.textContent).not.toContain("Dana");

    await click(stillFencing(3));
    expect(stillFencing(3)?.getAttribute("aria-expanded")).toBe("true");
    expect(fencing()).toEqual(["Dana", "Emil", "Filip"]);
  });

  it("is marked there, and moves to the ranking", async () => {
    const stop = vi.spyOn(poolsApi, "stop").mockResolvedValue(undefined);
    const read = await open(poolsView({ waiting: half }, done(10, "abc")));
    const left = { fencers: ["e", "f"], teams: [] };
    read.mockResolvedValue(poolsView({ waiting: left, stopped: ["d"] }, done(10, "abc")));

    await click(stillFencing(3));
    await click(host?.querySelector<HTMLElement>(".floor-still-fencing li button"));

    expect(stop).toHaveBeenCalledWith("cup", 2, "d");
    expect(order()).toEqual(["Adéla", "Boris", "Cyril", "Dana"]);
    expect(fencing()).toEqual(["Emil", "Filip"]);
    expect(counts()).toEqual(["4/6"]);
  });

  it("holds a marked team too few of whose members have finished, to take it back", async () => {
    const resume = vi.spyOn(poolsApi, "resume").mockResolvedValue(undefined);
    const waiting = { fencers: [], teams: ["team:1", "team:2"] };
    await open(
      poolsView({ teams: [], waiting, stopped: ["team:1"], names: teamNames }),
      poolsSetup,
      "LT",
    );

    await click(stillFencing(2));
    expect(fencing()).toEqual(["Draci", "Vlci"]);
    expect(host?.querySelector(".floor-still-fencing")?.textContent).toContain(
      t("floor.ranking.stopped"),
    );
    await click(button(t("floor.ranking.resume")));

    expect(resume).toHaveBeenCalledWith("cup", 3, "team:1");
  });

  it("is not offered with nobody waiting", async () => {
    await open(complete());

    expect(counts()).toEqual(["6/6"]);
    expect(host?.querySelector(".floor-still-fencing")).toBeNull();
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

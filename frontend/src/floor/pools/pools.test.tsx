// @vitest-environment jsdom
import { act } from "react";
import { createRoot, type Root } from "react-dom/client";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { ApiError } from "../../api";
import i18n from "../../i18n";
import { type DrawPool, type FloorSetup, floorApi, type PoolsView, poolsApi } from "../floorApi";
import * as pdf from "../pdf";
import PoolsTab from "./PoolsTab";
import { won } from "./poolsFixture";

// The pools and their sheets (specs floor-draw, floor-pools).

(globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true;

const t = i18n.getFixedT("cs");

const pool: DrawPool = {
  number: 1,
  wave: 1,
  piste_id: 3,
  planned_start: null,
  members: [
    { key: "a", seed: 1, club: null, nationality: null, team: null },
    { key: "b", seed: 3, club: null, nationality: null, team: null },
    { key: "c", seed: 5, club: null, nationality: null, team: null },
  ],
  initials: ["A", "B", "C"],
  bouts: [
    {
      id: 11,
      ordinal: 1,
      a: "a",
      b: "b",
      score_a: null,
      score_b: null,
      outcome_a: null,
      outcome_b: null,
      note: null,
      recorded_by: null,
      version: 0,
    },
    {
      id: 12,
      ordinal: 2,
      a: "b",
      b: "c",
      score_a: null,
      score_b: null,
      outcome_a: null,
      outcome_b: null,
      note: null,
      recorded_by: null,
      version: 0,
    },
  ],
};

const view: PoolsView = {
  state: "waiting",
  checkin_closed: true,
  names: { a: "Adéla", b: "Boris", c: "Cyril" },
  draw: {
    spread: null,
    score: { snake: 1, club: 10, nationality: 0.5, wave: 0, total: 11.5 },
    drawn_score: { snake: 1, club: 10, nationality: 0.5, wave: 0, total: 11.5 },
    altered: false,
    announced_at: null,
    closed_at: null,
    pools: [pool],
  },
};

let host: HTMLElement | null = null;
let root: Root | null = null;

async function settle() {
  for (let i = 0; i < 4; i++) {
    await act(async () => {
      await Promise.resolve();
    });
  }
}

function mount(node: React.ReactNode) {
  host = document.createElement("div");
  document.body.append(host);
  root = createRoot(host);
  act(() => root?.render(node));
}

beforeEach(() => void i18n.changeLanguage("cs"));

afterEach(() => {
  act(() => root?.unmount());
  host?.remove();
  host = null;
  vi.restoreAllMocks();
});

const setup: FloorSetup = {
  disciplines: [{ id: 2, slug: "TM", name: "Longsword Teams", kind: "team" }],
  persons: [],
  scope: {
    plan_schedule: true,
    multi_day: false,
    plan_officials: false,
    fencing_referees: false,
  },
  days: { stored: true, days: [] },
  pistes: [],
  formats: [],
  officials: [],
  params: { slack_percent: 10, min_rest_minutes: 10, rotate_referees: false },
  preferences: { pool_size: "larger", club_weight: 10, nationality_weight: 3 },
};

type Spread = NonNullable<PoolsView["draw"]>["spread"];

/** The tab at the one discipline, its pools in `state`. */
async function openTab(state: PoolsView["state"], spread: Spread = null) {
  const draw = view.draw;
  if (draw === null) throw new Error("no draw");
  vi.spyOn(floorApi, "setup").mockResolvedValue(setup);
  vi.spyOn(poolsApi, "view").mockResolvedValue({ ...view, state, draw: { ...draw, spread } });
  mount(
    <MemoryRouter>
      <PoolsTab slug="cup" />
    </MemoryRouter>,
  );
  await settle();
}

describe("teams spread over the pools", () => {
  const spread = { pools: 2, largest: 3, most: 2 };
  const open = (state: PoolsView["state"]) => openTab(state, spread);

  const warning = () =>
    [...(host?.querySelectorAll("p") ?? [])].find(
      (p) => p.textContent === t("floor.pools.together", spread),
    );

  it.each(["waiting", "running", "complete"] as const)(
    "warns while the draw is %s, with nothing to dismiss it",
    async (state) => {
      await open(state);

      expect(warning()).toBeDefined();
      expect(warning()?.querySelector("button")).toBeNull();
    },
  );

  it("warns no more once the pools are closed", async () => {
    await open("closed");

    expect(host?.querySelector(".floor-draw-pool")).not.toBeNull();
    expect(warning()).toBeUndefined();
  });

  it("names the teams and the waves a refused draw could not reconcile", async () => {
    await open("waiting");
    vi.spyOn(poolsApi, "draw").mockRejectedValue(
      new ApiError(409, {
        reason: "teams_not_spread",
        items: { teams: ["Draci", "Vlci"], waves: [1, 3] },
      }),
    );
    const redraw = [...(host?.querySelectorAll("button") ?? [])].find(
      (b) => b.textContent === t("floor.pools.redraw"),
    );
    act(() => redraw?.click());
    await settle();

    expect(host?.querySelector('[role="alert"]')?.textContent).toBe(
      t("floor.pools.refusals.teams_not_spread", { teams: "Draci, Vlci", waves: "1, 3" }),
    );
  });
});

describe("printing every pool's sheet", () => {
  const button = () =>
    [...(host?.querySelectorAll("button") ?? [])].find(
      (b) => b.textContent === t("floor.pools.printAll"),
    );

  it.each(["running", "complete", "closed"] as const)(
    "opens the discipline's PDF from the panel of %s pools",
    async (state) => {
      const opened = vi.spyOn(pdf, "openPdf").mockResolvedValue(undefined);
      await openTab(state);

      act(() => button()?.click());

      expect(opened).toHaveBeenCalledWith("/api/tournaments/cup/floor/pools/2/sheets");
    },
  );

  it("is not offered before the announcement", async () => {
    await openTab("waiting");

    expect(host?.textContent).toContain(t("floor.pools.announce"));
    expect(button()).toBeUndefined();
  });
});

describe("the announced pools", () => {
  it.each(["running", "complete", "closed"] as const)(
    "stay readable while %s, with their prints and nothing to swap, enter or close",
    async (state) => {
      const opened = vi.spyOn(pdf, "openPdf").mockResolvedValue(undefined);
      await openTab(state);

      const shown = host?.querySelector(".floor-draw-pool");
      expect(shown?.textContent).toContain("Adéla");
      expect(host?.querySelector("input")).toBeNull();
      const buttons = [...(shown?.querySelectorAll("button") ?? [])];
      expect(buttons.map((b) => b.textContent)).toEqual([t("floor.pools.print", { number: 1 })]);
      act(() => buttons[0]?.click());
      expect(opened).toHaveBeenCalledWith("/api/tournaments/cup/floor/pools/2/sheets/1");
      expect(host?.textContent).not.toContain(t("floor.pools.close"));
    },
  );
});

describe("reopening the draw", () => {
  const button = (label: string, within: Element | null | undefined = host) =>
    [...(within?.querySelectorAll("button") ?? [])].find((b) => b.textContent === label);
  const action = t("floor.pools.reopenDraw.action");
  const dialog = () => host?.querySelector("dialog");
  const offer = () => host?.querySelector(".floor-ops");
  const altered: PoolsView = { ...view, draw: view.draw && { ...view.draw, altered: true } };
  const scored: PoolsView = {
    ...view,
    state: "running",
    draw: view.draw && {
      ...view.draw,
      pools: [{ ...pool, bouts: pool.bouts.map((b, i) => (i === 0 ? { ...b, ...won } : b)) }],
    },
  };

  /** The confirmation, over an announced draw with no result. */
  async function openDialog(invalidated: string[]) {
    await openTab("running");
    const reopen = vi.spyOn(poolsApi, "reopen").mockResolvedValue(undefined);
    vi.spyOn(poolsApi, "reopenPreview").mockResolvedValue({ invalidated, refusals: [] });
    act(() => button(action, offer())?.click());
    await settle();
    return reopen;
  }

  async function confirm() {
    act(() => button(action, dialog())?.click());
    await settle();
  }

  it("lists what the server says it cancels, and waits to be confirmed", async () => {
    const reopen = await openDialog(["sheets", "stopped"]);

    const listed = [...(dialog()?.querySelectorAll("li") ?? [])].map((li) => li.textContent);
    expect(listed).toEqual([
      t("floor.pools.reopenDraw.invalidated.sheets"),
      t("floor.pools.reopenDraw.invalidated.stopped"),
    ]);
    expect(reopen).not.toHaveBeenCalled();

    act(() => button(t("common.cancel"), dialog())?.click());
    expect(dialog()).toBeNull();
    expect(reopen).not.toHaveBeenCalled();
  });

  it("shows the draw with its swaps once confirmed", async () => {
    const reopen = await openDialog(["sheets"]);
    vi.spyOn(poolsApi, "view").mockResolvedValue(altered);
    await confirm();

    expect(reopen).toHaveBeenCalledWith("cup", 2);
    expect(dialog()).toBeNull();
    expect(button(t("floor.pools.reset"))).toBeDefined();
    expect(button(t("floor.pools.announce"))).toBeDefined();
  });

  it("gives way to a line once a bout has a result", async () => {
    await openTab("running");
    vi.spyOn(poolsApi, "view").mockResolvedValue(scored);
    vi.spyOn(poolsApi, "reopenPreview").mockResolvedValue({
      invalidated: ["sheets"],
      refusals: ["1:1"],
    });
    // the view had not shown the result yet: nothing is left to confirm
    act(() => button(action, offer())?.click());
    await settle();

    expect(dialog()).toBeNull();
    expect(button(action)).toBeUndefined();
    expect(offer()?.textContent).toContain(t("floor.pools.reopenDraw.recorded"));
  });

  it("states a refusal and reads the pools again", async () => {
    const reopen = await openDialog(["sheets"]);
    reopen.mockRejectedValue(new ApiError(409, { reason: "bouts_recorded", items: ["1:1"] }));
    vi.spyOn(poolsApi, "view").mockResolvedValue(scored);
    await confirm();

    expect(host?.querySelector('[role="alert"]')?.textContent).toBe(
      t("floor.pools.refusals.bouts_recorded"),
    );
    expect(button(action)).toBeUndefined();
    expect(offer()?.textContent).toContain(t("floor.pools.reopenDraw.recorded"));
  });
});

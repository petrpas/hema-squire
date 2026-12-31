// @vitest-environment jsdom
import { act } from "react";
import { createRoot, type Root } from "react-dom/client";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { ApiError } from "../../api";
import i18n from "../../i18n";
import { type DrawPool, type FloorSetup, floorApi, type PoolsView, poolsApi } from "../floorApi";
import * as pdf from "../pdf";
import { PoolSheet } from "./PoolSheet";
import PoolsTab from "./PoolsTab";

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

function input(label: string): HTMLInputElement | null | undefined {
  return host?.querySelector<HTMLInputElement>(`input[aria-label="${label}"]`);
}

function type(element: HTMLInputElement | null | undefined, value: string) {
  if (!element) return;
  const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value")?.set;
  act(() => {
    setter?.call(element, value);
    element.dispatchEvent(new Event("input", { bubbles: true }));
  });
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

    expect(host?.textContent).toContain(t("floor.pools.closedTitle"));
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

describe("the sheet", () => {
  it("saves a whole paper sheet at once", async () => {
    const transcribe = vi.spyOn(poolsApi, "transcribe").mockResolvedValue(undefined);
    mount(
      <PoolSheet
        slug="cup"
        discipline={2}
        pool={pool}
        name={(k) => view.names[k] ?? k}
        locked={false}
        onChanged={() => {}}
      />,
    );

    type(input(t("floor.pools.scoreOf", { name: "Adéla" })), "5");
    type(host?.querySelectorAll<HTMLInputElement>('input[type="number"]')[1], "3");
    type(host?.querySelectorAll<HTMLInputElement>('input[type="number"]')[2], "2");
    type(host?.querySelectorAll<HTMLInputElement>('input[type="number"]')[3], "5");
    const save = [...(host?.querySelectorAll("button") ?? [])].find((b) =>
      b.textContent?.startsWith(t("floor.pools.saveSheet", { count: 2 }).slice(0, 10)),
    );
    act(() => save?.click());
    await settle();

    expect(transcribe).toHaveBeenCalledWith("cup", 2, [
      {
        id: 11,
        score_a: 5,
        score_b: 3,
        outcome_a: "win",
        outcome_b: "loss",
        note: null,
        version: 0,
      },
      {
        id: 12,
        score_a: 2,
        score_b: 5,
        outcome_a: "loss",
        outcome_b: "win",
        note: null,
        version: 0,
      },
    ]);
  });
});

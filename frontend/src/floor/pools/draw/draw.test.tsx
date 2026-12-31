// @vitest-environment jsdom
import { act } from "react";
import { createRoot, type Root } from "react-dom/client";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { ApiError } from "../../../api";
import i18n from "../../../i18n";
import {
  type DrawMember,
  type DrawPool,
  type FloorSetup,
  floorApi,
  type PoolsView,
  poolsApi,
} from "../../floorApi";
import PoolsTab from "../PoolsTab";

// The draw before it is announced, its work and its panel together (specs
// floor-draw, floor-console).

(globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true;

const t = i18n.getFixedT("cs");

const member = (key: string, seed: number, more: Partial<DrawMember> = {}): DrawMember => ({
  key,
  seed,
  club: null,
  nationality: "CZ",
  team: null,
  ...more,
});

const pool = (
  number: number,
  wave: number,
  piste: number | null,
  members: DrawMember[],
): DrawPool => ({
  number,
  wave,
  piste_id: piste,
  planned_start: piste === null ? null : `2026-12-05T${wave === 1 ? "09" : "11"}:00:00`,
  members,
  initials: members.map((m) => m.key),
  bouts: [],
});

/** Five pools on three pistes; piste 3 has none in the second wave. */
const placed = [
  pool(1, 1, 31, [
    member("jan", 1, { club: "Duelanti od sv. Rocha" }),
    member("eva", 6, { club: "Duelanti od sv. Rocha", team: "Draci" }),
    member("petr", 11, { club: "Digladior" }),
  ]),
  pool(2, 1, 32, [member("ota", 2), member("iva", 7, { nationality: "PL" })]),
  pool(3, 1, 33, [member("dan", 3), member("lea", 8, { nationality: "PL" })]),
  pool(4, 2, 31, [member("max", 4), member("ida", 9)]),
  pool(5, 2, 32, [member("rek", 5), member("zoe", 10)]),
];

const score = { snake: 4, club: 10, nationality: 0.5, wave: 0, total: 14.5 };

function drawn(pools: DrawPool[], more: Partial<NonNullable<PoolsView["draw"]>> = {}): PoolsView {
  return {
    state: "waiting",
    checkin_closed: true,
    names: { jan: "Jan Novák", eva: "Eva Malá", petr: "Petr Dlouhý" },
    draw: {
      spread: null,
      score,
      drawn_score: score,
      altered: false,
      announced_at: null,
      closed_at: null,
      pools,
      ...more,
    },
  };
}

const setup = (schedule: boolean, kind: "individual" | "team"): FloorSetup => ({
  disciplines: [{ id: 2, slug: "LS", name: "Longsword Open", kind }],
  persons: [],
  scope: {
    plan_schedule: schedule,
    multi_day: false,
    plan_officials: false,
    fencing_referees: false,
  },
  days: { stored: true, days: [] },
  pistes: [
    { id: 31, name: "Alfa", finals: false },
    { id: 32, name: "Beta", finals: false },
    { id: 33, name: "Gama", finals: false },
    { id: 34, name: "Delta", finals: false },
  ],
  formats: [],
  officials: [],
  params: { slack_percent: 10, min_rest_minutes: 10, rotate_referees: false },
  preferences: { pool_size: "larger", club_weight: 10, nationality_weight: 3 },
});

let host: HTMLElement;
let root: Root;

async function settle() {
  for (let i = 0; i < 4; i++) {
    await act(async () => {
      await Promise.resolve();
    });
  }
}

async function open(
  view: PoolsView,
  { schedule = true, kind = "individual" as "individual" | "team" } = {},
) {
  vi.spyOn(floorApi, "setup").mockResolvedValue(setup(schedule, kind));
  vi.spyOn(poolsApi, "view").mockResolvedValue(view);
  host = document.createElement("div");
  document.body.append(host);
  root = createRoot(host);
  act(() =>
    root.render(
      <MemoryRouter>
        <PoolsTab slug="cup" />
      </MemoryRouter>,
    ),
  );
  await settle();
}

const work = () => host.querySelector(".floor-work") as HTMLElement;
const tile = (name: string) =>
  [...work().querySelectorAll<HTMLElement>(".floor-tile")].find((e) =>
    e.textContent?.includes(name),
  ) as HTMLElement;
const button = (label: string) =>
  [...host.querySelectorAll<HTMLButtonElement>("button")].find((b) => b.textContent === label);
const control = (label: string) =>
  [...host.querySelectorAll("label")]
    .find((l) => l.textContent === label)
    ?.querySelector("input") as HTMLInputElement;
const head = (number: number) => button(t("floor.pools.pool", { number })) as HTMLButtonElement;

async function click(element: HTMLElement | undefined) {
  act(() => element?.click());
  await settle();
}

const choose = (choice: string) => click(control(t(`floor.pools.highlight.${choice}`)));
const lines = (name: string) =>
  [...tile(name).querySelectorAll(".floor-tile-line")].map((line) => line.textContent);
const allowSwaps = () => click(control(t("floor.pools.allowSwaps")));
const pressed = () =>
  [...work().querySelectorAll('[aria-pressed="true"]')].map((e) => e.textContent);

beforeEach(() => void i18n.changeLanguage("cs"));

afterEach(() => {
  act(() => root.unmount());
  host.remove();
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

describe("the grid", () => {
  it("lays the pools by waves and pistes, and leaves a cell with none empty", async () => {
    await open(drawn(placed));

    const heads = [...work().querySelectorAll("thead th")].slice(1).map((e) => e.textContent);
    expect(heads).toHaveLength(2);
    expect(heads[0]).toContain(t("floor.pools.waveHead", { wave: 1 }));
    expect(heads[0]).toMatch(/0?9:00/);
    const rows = [...work().querySelectorAll("tbody tr")].map((row) => [
      row.querySelector("th")?.textContent,
      ...[...row.querySelectorAll("td")].map((cell) => cell.querySelector("h3")?.textContent ?? ""),
    ]);
    // Delta has no pool of the discipline, so it has no row
    expect(rows).toEqual([
      ["Alfa", "Skupina 1", "Skupina 4"],
      ["Beta", "Skupina 2", "Skupina 5"],
      ["Gama", "Skupina 3", ""],
    ]);
    expect(work().querySelectorAll("tbody tr:last-child td")[1]?.textContent).toBe("");
  });

  it("states a pool's fencers and bouts in its head", async () => {
    await open(drawn(placed));

    const first = work().querySelector(".floor-draw-pool-head")?.textContent;
    expect(first).toContain(t("floor.pools.fencerCount", { count: 3 }));
    expect(first).toContain(t("floor.pools.boutCount", { count: 3 }));
  });

  it("is a list by number that names no wave and no piste without a schedule", async () => {
    await open(drawn([4, 2, 1, 3].map((n) => pool(n, 1, null, [member(`x${n}`, n + 5)]))), {
      schedule: false,
    });

    expect([...work().querySelectorAll("h3")].map((e) => e.textContent)).toEqual([
      "Skupina 1",
      "Skupina 2",
      "Skupina 3",
      "Skupina 4",
    ]);
    expect(host.querySelector("table.floor-draw-grid")).toBeNull();
    expect(work().textContent).not.toContain(t("floor.pools.waveHead", { wave: 1 }));
    expect(host.querySelector(".floor-score")?.textContent).not.toContain(
      t("floor.pools.waveScore"),
    );
  });

  it("stands wave under wave on a narrow screen, each pool naming its piste", async () => {
    vi.stubGlobal("matchMedia", () => ({
      matches: true,
      addEventListener: () => {},
      removeEventListener: () => {},
    }));
    await open(drawn(placed));

    const waves = [...work().querySelectorAll(".floor-draw-wave")].map((wave) =>
      [...wave.querySelectorAll("h4")].map((e) => e.textContent),
    );
    expect(waves).toEqual([
      ["Skupina 1", "Skupina 2", "Skupina 3"],
      ["Skupina 4", "Skupina 5"],
    ]);
    expect(work().querySelector(".floor-draw-pool-head")?.textContent).toContain("Alfa");
  });
});

describe("a tile", () => {
  it("states the name and seed alone until more is chosen", async () => {
    await open(drawn(placed));
    expect(lines("Jan Novák")).toEqual(["Jan Novák1."]);

    await choose("detail");
    expect(lines("Jan Novák")).toEqual(["Jan Novák1.", "CZ · Duelanti od sv. Rocha"]);

    await choose("none");
    expect(lines("Jan Novák")).toEqual(["Jan Novák1."]);

    await choose("club");
    expect(lines("Jan Novák")).toEqual(["Jan Novák1.", "CZ · Duelanti od sv. Rocha"]);
  });

  it("names the team between them in a team discipline, once more is chosen", async () => {
    await open(drawn(placed), { kind: "team" });
    expect(lines("Eva Malá")).toEqual(["Eva Malá6."]);

    const full = ["Eva Malá6.", "Draci", "CZ · Duelanti od sv. Rocha"];
    await choose("detail");
    expect(lines("Eva Malá")).toEqual(full);

    await choose("club");
    expect(lines("Eva Malá")).toEqual(full);
  });

  it("is not framed with nothing or the details chosen", async () => {
    await open(drawn(placed));
    expect(work().querySelector(".floor-mark")).toBeNull();

    await choose("detail");

    expect(work().querySelector(".floor-mark")).toBeNull();
  });

  it("is framed in its club's mark once the club is highlighted", async () => {
    await open(drawn(placed));

    await choose("club");

    const marked = [...work().querySelectorAll(".floor-mark")];
    expect(marked).toEqual([tile("Jan Novák"), tile("Eva Malá")]);
    expect(new Set(marked.map((e) => e.className)).size).toBe(1);
  });
});

describe("the panel", () => {
  const offered = () =>
    [...host.querySelectorAll<HTMLInputElement>('[name="floor-draw-highlight"]')].map((input) => [
      input.closest("label")?.textContent,
      input.checked,
    ]);

  it("offers nothing, chosen, then the details, then what can be highlighted", async () => {
    await open(drawn(placed));

    expect(offered()).toEqual([
      ["nic", true],
      ["detail", false],
      ["klub", false],
      ["národnost", false],
    ]);
  });

  it("offers the team to highlight in a team discipline", async () => {
    await open(drawn(placed), { kind: "team" });

    expect(offered().slice(-1)).toEqual([["tým", false]]);
  });

  it("redraws a draw as drawn at once, with nothing to take back", async () => {
    const draw = vi.spyOn(poolsApi, "draw").mockResolvedValue(undefined);
    await open(drawn(placed));
    expect(button(t("floor.pools.reset"))).toBeUndefined();
    expect(host.querySelector(".floor-score thead")).toBeNull();

    await click(button(t("floor.pools.redraw")));

    expect(draw).toHaveBeenCalledWith("cup", 2);
  });

  it("asks before a redraw loses swaps, and shows the score as drawn beside", async () => {
    const draw = vi.spyOn(poolsApi, "draw").mockResolvedValue(undefined);
    const reset = vi.spyOn(poolsApi, "reset").mockResolvedValue(undefined);
    await open(drawn(placed, { altered: true, score: { ...score, club: 20, total: 24.5 } }));
    const total = [...host.querySelectorAll(".floor-score tbody tr:last-child td")];
    expect(total.map((e) => e.textContent)).toEqual(["24.5", "14.5"]);

    await click(button(t("floor.pools.redraw")));

    const dialog = host.querySelector("dialog");
    expect(dialog?.textContent).toContain(t("floor.pools.redrawLoses"));
    expect(draw).not.toHaveBeenCalled();
    await click(dialog?.querySelector<HTMLButtonElement>(".btn-primary") ?? undefined);
    expect(draw).toHaveBeenCalledTimes(1);

    await click(button(t("floor.pools.reset")));
    expect(reset).toHaveBeenCalledWith("cup", 2);
  });
});

describe("swaps", () => {
  it("start off, with no tile and no pool to follow", async () => {
    await open(drawn(placed));

    expect(control(t("floor.pools.allowSwaps")).checked).toBe(false);
    expect(work().querySelectorAll(".floor-draw-grid button")).toHaveLength(0);
  });

  it("move a pool's first seed as any other", async () => {
    const swap = vi.spyOn(poolsApi, "swap").mockResolvedValue(undefined);
    await open(drawn(placed));
    await allowSwaps();

    await click(tile("Jan Novák"));
    expect(tile("Jan Novák").getAttribute("aria-pressed")).toBe("true");
    await click(tile("ota"));

    expect(swap).toHaveBeenCalledWith("cup", 2, "jan", "ota");
  });

  it("swap two fencers of different pools", async () => {
    const swap = vi.spyOn(poolsApi, "swap").mockResolvedValue(undefined);
    await open(drawn(placed));
    await allowSwaps();

    await click(tile("Eva Malá"));
    expect(tile("Eva Malá").getAttribute("aria-pressed")).toBe("true");
    await click(tile("iva"));

    expect(swap).toHaveBeenCalledWith("cup", 2, "eva", "iva");
    expect(pressed()).toEqual([]);
  });

  it("move the choice within a pool, and release it when picked again", async () => {
    const swap = vi.spyOn(poolsApi, "swap").mockResolvedValue(undefined);
    await open(drawn(placed));
    await allowSwaps();

    await click(tile("Eva Malá"));
    await click(tile("Petr Dlouhý"));
    expect(tile("Eva Malá").getAttribute("aria-pressed")).toBe("false");
    expect(tile("Petr Dlouhý").getAttribute("aria-pressed")).toBe("true");
    await click(tile("Petr Dlouhý"));

    expect(pressed()).toEqual([]);
    expect(swap).not.toHaveBeenCalled();
  });

  it("swap two pools by their heads, and name who a refusal is over", async () => {
    const swapPools = vi
      .spyOn(poolsApi, "swapPools")
      .mockRejectedValue(new ApiError(409, { reason: "pool_wave", items: ["Jan Novák"] }));
    await open(drawn(placed));
    await allowSwaps();

    await click(head(1));
    expect(head(1).getAttribute("aria-pressed")).toBe("true");
    await click(head(5));

    expect(swapPools).toHaveBeenCalledWith("cup", 2, 1, 5);
    expect(work().querySelector('[role="alert"]')?.textContent).toBe(
      t("floor.pools.refusals.pool_wave", { names: "Jan Novák" }),
    );
  });

  it("offer no pool to swap without a schedule", async () => {
    await open(drawn([1, 2].map((n) => pool(n, 1, null, [member(`x${n}`, n + 5)]))), {
      schedule: false,
    });
    await allowSwaps();

    expect(tile("x1").tagName).toBe("BUTTON");
    expect(head(1)).toBeUndefined();
  });
});

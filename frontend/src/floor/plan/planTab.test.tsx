// @vitest-environment jsdom
import { act } from "react";
import { createRoot, type Root } from "react-dom/client";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import i18n from "../../i18n";
import {
  type FloorSetup,
  floorApi,
  type PlanActivity,
  type PlanState,
  planApi,
  type SegmentPlan,
  type Variant,
} from "../floorApi";
import { ScheduleGrid } from "../schedule/ScheduleGrid";
import PlanTab from "./PlanTab";

// The Plan tab (spec floor-plan): choosing a variant, the publish gate's
// obstacles, and the schedule grid's change marks.

(globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true;

const t = i18n.getFixedT("cs");

const setup: FloorSetup = {
  disciplines: [
    { id: 1, slug: "LS", name: "Longsword", kind: "individual" },
    { id: 2, slug: "SB", name: "Sabre", kind: "individual" },
  ],
  persons: [],
  scope: { plan_schedule: true, multi_day: false, plan_officials: false },
  days: {
    stored: true,
    days: [
      {
        date: "2099-12-05",
        start: "09:00",
        end: "19:00",
        segments: [
          {
            id: 1,
            name: "Turnaj",
            fixed: null,
            min: null,
            max: null,
            window_start: null,
            window_end: null,
            lanes: [
              {
                name: null,
                pistes: [
                  { piste_id: 11, reserve: false },
                  { piste_id: 12, reserve: false },
                ],
                items: [{ discipline_id: 1, item: "pools" }],
              },
            ],
          },
        ],
      },
    ],
  },
  pistes: [
    { id: 11, name: "1" },
    { id: 12, name: "2" },
  ],
  formats: [],
  officials: [],
  params: { slack_percent: 10, min_rest_minutes: 10 },
  preferences: { pool_size: "larger", club_weight: 10, nationality_weight: 3 },
};

function activity(id: string, piste: number, start: string, end: string): PlanActivity {
  return {
    id,
    discipline_id: 1,
    kind: "pool",
    ordinal: Number(id.split(":")[2] ?? 1),
    round: 0,
    piste_id: piste,
    day: "2099-12-05",
    start,
    end,
    final: false,
    size: 5,
  };
}

const metrics = {
  last_end: { "2099-12-05": "12:00" },
  exclusion_load: 0,
  collisions: 0,
  shortage: 0,
  average_pool: 5,
};

function variant(key: string, k: number): Variant {
  return {
    key,
    choices: [{ discipline_id: 1, k, sizes: [5, 5] }],
    metrics,
    activities: [activity("LS:pool:1", 11, "09:00", "09:45")],
  };
}

function plan(fields: Partial<PlanState> = {}): PlanState {
  return {
    working: null,
    published: null,
    history: [],
    diff: [],
    pins: [],
    obstacles: [],
    sensitivity: null,
    setup_missing: [],
    ...fields,
  };
}

let host: HTMLElement | null = null;
let root: Root | null = null;

async function settle() {
  for (let i = 0; i < 4; i++) {
    await act(async () => {
      await Promise.resolve();
    });
  }
}

async function mount(state: PlanState) {
  vi.spyOn(planApi, "state").mockResolvedValue(state);
  vi.spyOn(floorApi, "setup").mockResolvedValue(setup);
  host = document.createElement("div");
  document.body.append(host);
  root = createRoot(host);
  act(() => root?.render(<PlanTab slug="cup" onChanged={() => {}} />));
  await settle();
}

function button(text: string): HTMLButtonElement | undefined {
  return [...(host?.querySelectorAll("button") ?? [])].find((b) => b.textContent === text);
}

beforeEach(() => void i18n.changeLanguage("cs"));

afterEach(() => {
  act(() => root?.unmount());
  host?.remove();
  host = null;
  vi.restoreAllMocks();
});

describe("the Plan tab", () => {
  it("chooses the second variant as the working version", async () => {
    await mount(plan());
    vi.spyOn(planApi, "variants").mockResolvedValue({
      variants: [variant("1:2@0", 2), variant("1:3@0", 3)],
      infeasible: null,
      capped: [],
      empty: [],
    });
    const choose = vi.spyOn(planApi, "choose").mockResolvedValue(undefined);

    act(() => button(t("floor.plan.variants.ask"))?.click());
    await settle();
    const chooseButtons = [...(host?.querySelectorAll("button") ?? [])].filter(
      (b) => b.textContent === t("floor.plan.variants.choose"),
    );
    expect(chooseButtons).toHaveLength(2);
    expect(host?.textContent).toContain(t("floor.plan.variants.default"));
    // asking is the tab's operation, in its panel; choosing stays with each variant
    expect(button(t("floor.plan.variants.ask"))?.closest("aside.rail")).not.toBeNull();
    for (const choice of chooseButtons) expect(choice.closest(".floor-work")).not.toBeNull();

    act(() => chooseButtons[1]?.click());
    await settle();

    expect(choose).toHaveBeenCalledWith("cup", "1:3@0");
  });

  it("lists the obstacles and holds the publish gate shut", async () => {
    const working = {
      version: 2,
      status: "working" as const,
      created_at: "2099-12-01T10:00:00Z",
      choices: [],
      metrics,
      activities: [],
    };
    await mount(plan({ working, obstacles: ["shortage:1:2"] }));

    const publish = button(t("floor.plan.working.publish"));

    expect(host?.textContent).toContain(
      t("floor.plan.obstacles.shortage", { a: "Longsword", b: "Sabre" }),
    );
    expect(publish?.disabled).toBe(true);
    expect(publish?.closest("aside.rail")?.getAttribute("aria-label")).toBe(
      `${t("rail.operations")} · ${t("floor.tabs.plan")}`,
    );
  });

  it("names the pin that leaves no variant", async () => {
    await mount(plan());
    vi.spyOn(planApi, "variants").mockResolvedValue({
      variants: [],
      infeasible: {
        reason: "pin",
        subject: { kind: "k", target: "2", k: 3 },
        minutes: 0,
        detail: "",
      },
      capped: [],
      empty: [],
    });

    act(() => button(t("floor.plan.variants.ask"))?.click());
    await settle();

    expect(host?.textContent).toContain(t("floor.plan.infeasible.pin.k", { name: "Sabre", k: 3 }));
  });
});

describe("the schedule grid", () => {
  it("states a moved, an added and a removed activity in words", () => {
    host = document.createElement("div");
    document.body.append(host);
    root = createRoot(host);
    act(() =>
      root?.render(
        <ScheduleGrid
          day="2099-12-05"
          activities={[
            activity("LS:pool:1", 12, "10:20", "11:05"),
            activity("LS:pool:3", 11, "09:00", "09:45"),
          ]}
          removed={[activity("LS:pool:2", 11, "10:00", "10:45")]}
          changes={[
            {
              activity: "LS:pool:1",
              kind: "moved",
              before: [11, "2099-12-05", "10:40"],
              after: [12, "2099-12-05", "10:20"],
            },
            {
              activity: "LS:pool:3",
              kind: "added",
              before: null,
              after: [11, "2099-12-05", "09:00"],
            },
            {
              activity: "LS:pool:2",
              kind: "removed",
              before: [11, "2099-12-05", "10:00"],
              after: null,
            },
          ]}
          setup={setup}
        />,
      ),
    );

    const marks = [...(host?.querySelectorAll(".floor-grid-mark") ?? [])].map((m) =>
      m.textContent?.trim(),
    );
    expect(marks.sort()).toEqual(
      [
        t("floor.schedule.change.added"),
        t("floor.schedule.change.moved"),
        t("floor.schedule.change.removed"),
      ].sort(),
    );
  });

  it("places an activity off the five-minute columns on whole grid lines", () => {
    host = document.createElement("div");
    document.body.append(host);
    root = createRoot(host);
    act(() =>
      root?.render(
        <ScheduleGrid
          day="2099-12-05"
          activities={[
            activity("LS:pool:1", 11, "09:00", "10:29"),
            activity("LS:pool:2", 11, "10:29", "11:58"),
          ]}
          removed={[]}
          changes={[]}
          setup={setup}
        />,
      ),
    );

    // a fractional line is invalid CSS: the browser drops the placement and
    // auto-flows every activity into the first columns
    const placed = [...(host?.querySelectorAll<HTMLElement>(".floor-grid-activity") ?? [])].map(
      (cell) => cell.style.gridColumn,
    );
    expect(placed).toEqual(["2 / span 18", "19 / span 19"]);
  });

  it("draws a ceremony across the piste rows and names the slack", () => {
    const segment = (fields: Partial<SegmentPlan>): SegmentPlan => ({
      segment_id: 1,
      name: "",
      lanes: [],
      has_items: true,
      day: "2099-12-05",
      start: "09:00",
      end: "09:00",
      content_end: "09:00",
      shortfall: 0,
      surplus: 0,
      idle_before: 0,
      bound: null,
      ...fields,
    });
    host = document.createElement("div");
    document.body.append(host);
    root = createRoot(host);
    act(() =>
      root?.render(
        <ScheduleGrid
          day="2099-12-05"
          activities={[activity("LS:pool:1", 11, "09:30", "10:15")]}
          removed={[]}
          changes={[]}
          segments={[
            segment({ name: "Zahájení", has_items: false, start: "09:00", end: "09:30" }),
            segment({
              segment_id: 2,
              name: "Skupiny",
              start: "09:30",
              end: "10:20",
              content_end: "10:15",
            }),
          ]}
          setup={setup}
        />,
      ),
    );

    const band = [...(host?.querySelectorAll(".floor-grid-segment") ?? [])].map(
      (cell) => cell.textContent,
    );
    expect(band).toEqual(["Zahájení", "Skupiny"]);
    const ceremony = host?.querySelector<HTMLElement>(".floor-grid-ceremony");
    // both pistes the day's segment lists, under the band
    expect(ceremony?.textContent).toBe("Zahájení");
    expect(ceremony?.style.gridRow).toBe("3 / span 2");
    expect(host?.querySelector(".floor-grid-slack")?.textContent).toBe(t("floor.schedule.slack"));
  });
});

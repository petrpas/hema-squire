// @vitest-environment jsdom
import { act } from "react";
import { createRoot, type Root } from "react-dom/client";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ApiError } from "../../api";
import i18n from "../../i18n";
import {
  type FloorFormatOut,
  type FloorLane,
  type FloorSegment,
  type FloorSetup,
  floorApi,
  type Infeasible,
  type Pin,
  type PlanActivity,
  type PlanState,
  planApi,
  type SegmentPlan,
  type Skeleton,
  type StoredPlan,
  type Variant,
} from "../floorApi";
import { ScheduleGrid } from "../schedule/ScheduleGrid";
import PlanTab, { type PlanDraft } from "./PlanTab";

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
  scope: {
    plan_schedule: true,
    multi_day: false,
    plan_officials: false,
    fencing_referees: false,
  },
  days: { stored: true, days: [{ date: "2099-12-05", start: "09:00", end: "19:00" }] },
  pistes: [
    { id: 11, name: "1" },
    { id: 12, name: "2" },
  ],
  formats: [],
  officials: [],
  params: { slack_percent: 10, min_rest_minutes: 10, rotate_referees: false },
  preferences: { pool_size: "larger", club_weight: 10, nationality_weight: 3 },
};

const bothPistes: FloorLane = {
  name: null,
  pistes: [
    { piste_id: 11, reserve: false },
    { piste_id: 12, reserve: false },
  ],
  items: [{ discipline_id: 1, item: "pools" }],
};

function ceremony(id: number, name: string): FloorSegment {
  return {
    id,
    name,
    fixed: 30,
    min: null,
    max: null,
    window_start: null,
    window_end: null,
    lanes: [],
  };
}

const skeleton: Skeleton = {
  stored: true,
  k: {},
  days: [
    {
      date: "2099-12-05",
      start: "09:00",
      end: "19:00",
      stored: true,
      segments: [
        ceremony(1, "Zahájení"),
        { ...ceremony(2, "Skupiny"), fixed: null, lanes: [bothPistes] },
        ceremony(3, "Vyhlášení"),
      ],
    },
  ],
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

function planned(fields: Partial<SegmentPlan>): SegmentPlan {
  return {
    segment_id: 1,
    name: "",
    lanes: [],
    has_items: false,
    day: "2099-12-05",
    start: "09:00",
    end: "09:00",
    content_end: "09:00",
    shortfall: 0,
    surplus: 0,
    idle_before: 0,
    bound: null,
    ...fields,
  };
}

// the skeleton's three segments as a variant plans them
const segments = [
  planned({ segment_id: 1, name: "Zahájení", start: "09:00", end: "09:30" }),
  planned({
    segment_id: 2,
    name: "Skupiny",
    has_items: true,
    start: "09:30",
    end: "10:00",
    content_end: "09:45",
  }),
  planned({ segment_id: 3, name: "Vyhlášení", start: "10:00", end: "10:30" }),
];

function variant(key: string, k: number): Variant {
  return {
    key,
    choices: [{ discipline_id: 1, k, sizes: [5, 5] }],
    metrics: { ...metrics, segments },
    activities: [activity("LS:pool:1", 11, "09:30", "09:45")],
  };
}

const two = {
  variants: [variant("1:2@0", 2), variant("1:3@0", 3)],
  infeasible: null,
  capped: [],
  empty: [],
};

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

/** The draft as the tab hands it to the console's leave dialog. */
let draft: PlanDraft | null = null;

function holdDraft(next: PlanDraft | null) {
  draft = next;
}

async function mount(state: PlanState, answer: FloorSetup = setup) {
  vi.spyOn(planApi, "state").mockResolvedValue(state);
  vi.spyOn(floorApi, "setup").mockResolvedValue(answer);
  vi.spyOn(planApi, "skeleton").mockResolvedValue(structuredClone(skeleton));
  host = document.createElement("div");
  document.body.append(host);
  root = createRoot(host);
  act(() =>
    root?.render(
      <PlanTab slug="cup" onChanged={() => {}} onDirtyChange={() => {}} onDraft={holdDraft} />,
    ),
  );
  await settle();
}

function button(text: string): HTMLButtonElement | undefined {
  return [...(host?.querySelectorAll("button") ?? [])].find((b) => b.textContent === text);
}

async function ask() {
  const asking = button(t("floor.plan.variants.ask")) ?? button(t("floor.plan.tabs.askAgain"));
  act(() => asking?.click());
  await settle();
}

function tab(label: string): HTMLButtonElement | undefined {
  return [...(host?.querySelectorAll<HTMLButtonElement>("[role=tab]") ?? [])].find((b) =>
    b.textContent?.startsWith(label),
  );
}

/** Selects a segment on the timeline by its number from 1. */
function select(number: number) {
  const heads = host?.querySelectorAll<HTMLButtonElement>(".floor-tl-pick") ?? [];
  act(() => heads[number - 1]?.click());
}

function detail(): HTMLElement | null {
  return host?.querySelector<HTMLElement>(".floor-detail") ?? null;
}

function type(input: HTMLInputElement | null | undefined, value: string) {
  if (!input) throw new Error("no field");
  const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value")?.set;
  act(() => {
    setter?.call(input, value);
    input.dispatchEvent(new Event("input", { bubbles: true }));
  });
}

function stored(from: Variant, version: number, status: "working" | "published") {
  return {
    version,
    status,
    created_at: "2099-12-01T10:00:00Z",
    choices: from.choices,
    metrics: from.metrics,
    activities: from.activities,
  };
}

beforeEach(() => void i18n.changeLanguage("cs"));

afterEach(() => {
  act(() => root?.unmount());
  host?.remove();
  host = null;
  vi.restoreAllMocks();
});

describe("the Plan tab", () => {
  it("opens on Kostra with no variants yet and no operations panel", async () => {
    await mount(plan());

    expect(tab(t("floor.plan.tabs.kostra"))?.getAttribute("aria-selected")).toBe("true");
    expect(host?.textContent).toContain(t("floor.plan.tabs.none"));
    expect(host?.querySelector("aside.rail")).toBeNull();
    expect(button(t("floor.plan.variants.ask"))?.className).toBe("btn-primary");
  });

  it("asks with the draft, so the skeleton is saved before planning", async () => {
    await mount(plan());
    const variants = vi.spyOn(planApi, "variants").mockResolvedValue(two);

    select(2);
    type(detail()?.querySelector<HTMLInputElement>("input.floor-detail-name"), "Skupiny LS");
    await ask();

    const sent = variants.mock.calls[0]?.[1];
    expect(sent?.days[0]?.segments[1]?.name).toBe("Skupiny LS");
    // the answer opens on the first variant
    expect(tab(t("floor.plan.variants.number", { number: 1 }))?.getAttribute("aria-selected")).toBe(
      "true",
    );
  });

  it("saves the skeleton without planning, enabled only with a draft", async () => {
    await mount(plan());
    const save = vi.spyOn(planApi, "saveSkeleton").mockResolvedValue(undefined);
    const variants = vi.spyOn(planApi, "variants");
    expect(button(t("floor.plan.tabs.save"))?.disabled).toBe(true);

    select(2);
    type(detail()?.querySelector<HTMLInputElement>("input.floor-detail-name"), "Skupiny LS");
    act(() => button(t("floor.plan.tabs.save"))?.click());
    await settle();

    expect(save.mock.calls[0]?.[1]?.days[0]?.segments[1]?.name).toBe("Skupiny LS");
    expect(variants).not.toHaveBeenCalled();
  });

  it("cycles a piste through ne, běžně and rezerva", async () => {
    await mount(plan());
    select(2);
    const piste = () => detail()?.querySelector<HTMLButtonElement>("button.floor-piste") ?? null;
    const state = () => piste()?.getAttribute("aria-label")?.split(", ").pop();

    expect(state()).toBe(t("floor.setup.serves.regular"));
    act(() => piste()?.click());
    expect(state()).toBe(t("floor.setup.serves.reserve"));
    act(() => piste()?.click());
    expect(state()).toBe(t("floor.setup.serves.no"));
    act(() => piste()?.click());
    expect(state()).toBe(t("floor.setup.serves.regular"));
  });

  it("marks the variants stale after an edit, until asked again", async () => {
    await mount(plan());
    vi.spyOn(planApi, "variants").mockResolvedValue(two);
    await ask();
    expect(host?.textContent).not.toContain(t("floor.plan.workbench.stale"));

    act(() => tab(t("floor.plan.tabs.kostra"))?.click());
    select(3);
    type(detail()?.querySelector<HTMLInputElement>("input.floor-detail-name"), "Konec");
    expect(host?.textContent).toContain(t("floor.plan.workbench.stale"));
    expect(tab(t("floor.plan.variants.number", { number: 2 }))).toBeDefined();

    await ask();
    expect(host?.textContent).not.toContain(t("floor.plan.workbench.stale"));
  });

  it("marks a refused save on the timeline and at its field, planning nothing", async () => {
    await mount(plan());
    vi.spyOn(planApi, "variants").mockRejectedValue(
      new ApiError(422, {
        errors: [{ field: "0.segments.2.window_end", code: "window_outside_day" }],
      }),
    );
    await ask();

    const heads = host?.querySelectorAll(".floor-tl-head") ?? [];
    expect(heads[2]?.textContent).toContain(t("floor.plan.workbench.dayFlagged"));
    select(3);
    expect(detail()?.querySelector(".field-error")).not.toBeNull();
    expect(host?.textContent).toContain(t("floor.plan.tabs.none"));
  });

  it.each([
    { by: "saving", field: "days.0.segments.0.name" },
    { by: "asking", field: "skeleton.days.0.segments.0.name" },
  ])(
    "marks a name the request model refuses on $by at its field, segment and day",
    async ({ by, field }) => {
      const twoDays: Skeleton = structuredClone(skeleton);
      const first = twoDays.days[0]!;
      twoDays.days.push({ ...structuredClone(first), date: "2099-12-06" });
      await mount(plan());
      vi.spyOn(planApi, "skeleton").mockResolvedValue(twoDays);
      act(() => root?.unmount());
      root = createRoot(host!);
      act(() => root?.render(<PlanTab slug="cup" onChanged={() => {}} onDirtyChange={() => {}} />));
      await settle();
      const refusal = new ApiError(422, { errors: [{ field, code: "too_short" }] });
      vi.spyOn(planApi, "saveSkeleton").mockRejectedValue(refusal);
      vi.spyOn(planApi, "variants").mockRejectedValue(refusal);

      type(detail()?.querySelector<HTMLInputElement>("input.floor-detail-name"), "");
      if (by === "asking") await ask();
      else {
        act(() => button(t("floor.plan.tabs.save"))?.click());
        await settle();
      }

      expect(detail()?.querySelector(".field-error")?.textContent).toBe(
        t("floor.errors.too_short"),
      );
      const flagged = t("floor.plan.workbench.dayFlagged");
      const heads = [...(host?.querySelectorAll(".floor-tl-head") ?? [])];
      expect(heads.map((head) => head.textContent?.includes(flagged))).toEqual([
        true,
        false,
        false,
      ]);
      const days = [...(host?.querySelectorAll(".floor-day-switch button") ?? [])];
      expect(days.map((day) => day.textContent?.includes(flagged))).toEqual([true, false]);
      // the context box says the same, naming the segment without its empty name
      expect(host?.querySelector(".floor-check-list")?.textContent).toBe(
        `${t("floor.plan.check.whereDayUnnamed", { day: 1, number: 1 })}: ${t("floor.errors.too_short")}`,
      );
    },
  );

  it("answers stored for a stored save whose reload fails, and holds no draft", async () => {
    await mount(plan());
    vi.spyOn(planApi, "saveSkeleton").mockResolvedValue(undefined);
    type(detail()?.querySelector<HTMLInputElement>("input.floor-detail-name"), "Nástup");
    vi.spyOn(planApi, "skeleton").mockRejectedValue(new Error("offline"));

    let outcome: unknown;
    await act(async () => {
      outcome = await draft?.save();
    });

    expect(outcome).toEqual({ kind: "stored" });
    expect(button(t("floor.plan.tabs.save"))?.disabled).toBe(true);
  });

  it("keeps the selected segment across Kostra and a variant, and comes back to edit it", async () => {
    await mount(plan());
    vi.spyOn(planApi, "variants").mockResolvedValue(two);
    await ask();
    act(() => tab(t("floor.plan.tabs.kostra"))?.click());
    select(3);

    act(() => tab(t("floor.plan.variants.number", { number: 2 }))?.click());
    expect(detail()?.textContent).toContain(t("floor.plan.detail.number", { number: 3, count: 3 }));
    expect(detail()?.textContent).toContain(t("floor.plan.detail.readOnly"));

    act(() => button(t("floor.plan.detail.edit"))?.click());
    expect(tab(t("floor.plan.tabs.kostra"))?.getAttribute("aria-selected")).toBe("true");
    expect(detail()?.querySelector<HTMLInputElement>("input.floor-detail-name")?.value).toBe(
      "Vyhlášení",
    );
  });

  it("labels an item split across segments and marks its parts together", async () => {
    const twoFencing: Skeleton = structuredClone(skeleton);
    const day = twoFencing.days[0];
    if (day === undefined) throw new Error("no day");
    day.segments[2] = { ...ceremony(3, "Odpoledne"), fixed: null, lanes: [bothPistes] };
    vi.spyOn(planApi, "skeleton").mockResolvedValue(twoFencing);
    const split: Variant = {
      ...variant("1:2@0", 2),
      metrics: {
        ...metrics,
        segments: [
          segments[0] as SegmentPlan,
          segments[1] as SegmentPlan,
          planned({
            segment_id: 3,
            name: "Odpoledne",
            has_items: true,
            start: "10:00",
            end: "10:30",
            content_end: "10:15",
          }),
        ],
      },
      activities: [
        { ...activity("LS:pool:1", 11, "09:30", "09:45"), segment_id: 2, lane: 0 },
        { ...activity("LS:pool:2", 11, "10:00", "10:15"), segment_id: 3, lane: 0 },
      ],
    };
    await mount(plan());
    vi.spyOn(planApi, "skeleton").mockResolvedValue(twoFencing);
    vi.spyOn(planApi, "variants").mockResolvedValue({ ...two, variants: [split] });
    await ask();

    const parts = [...(host?.querySelectorAll<HTMLButtonElement>(".floor-tl-split") ?? [])];
    expect(parts).toHaveLength(2);
    const label = t("floor.plan.timeline.splitItem.pools", { here: 1, total: 2 });
    expect(parts.every((b) => b.textContent?.includes(label))).toBe(true);
    expect(parts[0]?.textContent).toContain(t("floor.plan.timeline.segmentRef", { number: 3 }));

    act(() => parts[0]?.click());
    expect(host?.querySelectorAll(".floor-tl-linked")).toHaveLength(2);
  });

  it("turns the variant's button from choosing to publishing to published", async () => {
    const [first, second] = two.variants as [Variant, Variant];
    await mount(plan({ working: stored(first, 2, "working") }));
    vi.spyOn(planApi, "variants").mockResolvedValue(two);
    const choose = vi.spyOn(planApi, "choose").mockResolvedValue(undefined);
    await ask();

    expect(tab(t("floor.plan.variants.number", { number: 1 }))?.textContent).toContain(
      t("floor.plan.tabs.working"),
    );
    expect(button(t("floor.plan.working.publish"))).toBeDefined();
    act(() => tab(t("floor.plan.variants.number", { number: 2 }))?.click());
    expect(button(t("floor.plan.working.publish"))).toBeUndefined();
    act(() => button(t("floor.plan.action.choose"))?.click());
    await settle();
    expect(choose).toHaveBeenCalledWith("cup", second.key);

    act(() => root?.unmount());
    host?.remove();
    await mount(plan({ published: stored(first, 3, "published") }));
    vi.spyOn(planApi, "variants").mockResolvedValue(two);
    await ask();
    const published = button(t("floor.plan.action.published", { version: 3 }));
    expect(published?.disabled).toBe(true);
  });

  it("keeps a tab for the working version that no new variant matches", async () => {
    const other = { ...variant("1:4@0", 4) };
    await mount(plan({ working: stored(other, 5, "working") }));

    const kept = tab(t("floor.plan.tabs.workingTab"));
    expect(kept?.textContent).toContain(t("floor.plan.tabs.working"));
    act(() => kept?.click());
    expect(button(t("floor.plan.working.publish"))).toBeDefined();
  });

  it("lists the obstacles and holds publication shut", async () => {
    const working = stored(variant("1:2@0", 2), 2, "working");
    await mount(plan({ working, obstacles: ["shortage:1:2"] }));
    act(() => tab(t("floor.plan.tabs.workingTab"))?.click());

    expect(host?.textContent).toContain(
      t("floor.plan.obstacles.shortage", { a: "Longsword", b: "Sabre" }),
    );
    expect(button(t("floor.plan.working.publish"))?.disabled).toBe(true);
  });

  it("says which variant cannot be published, beside a reserve called", async () => {
    await mount(plan());
    const [first, second] = [variant("1:2@0", 2), variant("1:3@0", 3)];
    const short: Variant = {
      ...second,
      metrics: {
        ...second.metrics,
        shortage: 24,
        reserve_calls: [
          {
            official_id: 7,
            name: "Petr Dvořák",
            discipline_id: 1,
            day: "2099-12-05",
            start: "09:30",
            end: "09:45",
          },
        ],
      },
    };
    vi.spyOn(planApi, "variants").mockResolvedValue({ ...two, variants: [first, short] });
    await ask();

    const note = t("floor.plan.variants.unpublishable");
    const one = tab(t("floor.plan.variants.number", { number: 1 }))?.textContent;
    const other = tab(t("floor.plan.variants.number", { number: 2 }))?.textContent;
    expect(one).toContain(t("floor.plan.variants.default"));
    expect(one).not.toContain(note);
    expect(other).toContain(note);
    expect(other).toContain(t("floor.plan.workbench.referees.reserve"));
  });

  it("marks no default where no variant can be published", async () => {
    await mount(plan());
    const only = variant("1:2@0", 2);
    vi.spyOn(planApi, "variants").mockResolvedValue({
      ...two,
      variants: [{ ...only, metrics: { ...only.metrics, shortage: 1 } }],
    });
    await ask();

    const shown = tab(t("floor.plan.variants.number", { number: 1 }));
    expect(shown?.getAttribute("aria-selected")).toBe("true");
    expect(shown?.textContent).toContain(t("floor.plan.variants.unpublishable"));
    expect(shown?.textContent).not.toContain(t("floor.plan.variants.default"));
  });

  it("shows a reserve called without a click, and nothing where none is", async () => {
    await mount(plan(), { ...setup, scope: { ...setup.scope, plan_officials: true } });
    const refereed = (calls: boolean): Variant => ({
      ...variant("1:2@0", 2),
      metrics: {
        ...metrics,
        segments,
        referees: [{ day: "2099-12-05", available: 4, main: 2 }],
        reserve_calls: calls
          ? [
              {
                official_id: 7,
                name: "Petr Dvořák",
                discipline_id: 1,
                day: "2099-12-05",
                start: "09:30",
                end: "09:45",
              },
            ]
          : [],
      },
      activities: [
        activity("LS:pool:1", 11, "09:30", "09:45"),
        activity("LS:pool:2", 12, "09:30", "09:45"),
      ],
    });
    const variants = vi
      .spyOn(planApi, "variants")
      .mockResolvedValue({ ...two, variants: [refereed(true)] });
    await ask();

    const reserve = t("floor.plan.workbench.referees.reserve");
    expect(tab(t("floor.plan.variants.number", { number: 1 }))?.textContent).toContain(reserve);
    expect(host?.querySelectorAll(".floor-tl-head")[1]?.textContent).toContain(reserve);
    expect(host?.textContent).toContain("Petr Dvořák");
    expect(host?.textContent).not.toContain(t("floor.plan.workbench.referees.unchecked"));

    variants.mockResolvedValue({ ...two, variants: [refereed(false)] });
    await ask();
    expect(host?.textContent).not.toContain(reserve);
  });

  it("states each referee's load of a segment beside its pistes', and no aggregate", async () => {
    await mount(plan(), { ...setup, scope: { ...setup.scope, plan_officials: true } });
    const busy: Variant = {
      ...variant("1:2@0", 2),
      metrics: {
        ...metrics,
        segments,
        referees: [{ day: "2099-12-05", available: 4, main: 2 }],
        // Skupiny spans 30 minutes: Jan 15 of them, Eva 30
        seated: [
          { segment_id: 2, official_id: 1, name: "Jan Novák", minutes: 15 },
          { segment_id: 2, official_id: 2, name: "Eva", minutes: 30 },
        ],
      },
      activities: [
        activity("LS:pool:1", 11, "09:30", "09:45"),
        activity("LS:pool:2", 12, "09:30", "09:45"),
      ],
    };
    vi.spyOn(planApi, "variants").mockResolvedValue({ ...two, variants: [busy] });
    await ask();
    select(2);

    const load = detail()?.querySelector(".floor-piste-load")?.textContent ?? "";
    expect(load).toContain(t("floor.plan.detail.refereeLoad"));
    expect(load).toContain("Jan Novák50 %");
    // the most loaded first
    expect(load.indexOf("Eva100 %")).toBeLessThan(load.indexOf("Jan Novák"));
  });

  it("says referees go unchecked where they are not planned", async () => {
    await mount(plan());
    vi.spyOn(planApi, "variants").mockResolvedValue(two);
    await ask();

    expect(host?.textContent).toContain(t("floor.plan.workbench.referees.unchecked"));
  });

  it("offers no pools for a discipline that takes them over", async () => {
    const takes: FloorFormatOut = {
      discipline_id: 2,
      pool_min: 5,
      pool_max: 7,
      advance: null,
      third_place: true,
      referees_pool: 1,
      referees_elim: 1,
      slot_pool_bout: 4,
      slot_elim_bout: 6,
      pause_between_pools: 10,
      slot_team_match: null,
      points_pool: null,
      points_elim: null,
      points_team_bout: null,
      takes_pools_from: 1,
      stored: true,
      missing: [],
    };
    await mount(plan(), { ...setup, formats: [takes] });
    select(2);
    const add = detail()?.querySelector<HTMLSelectElement>("select.floor-lane-add-discipline");
    if (!add) throw new Error("no select");
    act(() => {
      add.value = "2";
      add.dispatchEvent(new Event("change", { bubbles: true }));
    });

    const toggles = [...(detail()?.querySelectorAll("button.floor-item-toggle") ?? [])]
      .map((b) => b.getAttribute("aria-label"))
      .filter((label) => label?.includes("Sabre"));
    expect(toggles).toHaveLength(2);
    expect(toggles.some((label) => label?.endsWith(t("floor.plan.workbench.itemName.pools")))).toBe(
      false,
    );
  });

  it("names an incomplete point in the skeleton check with its segment", async () => {
    await mount(plan({ skeleton_missing: ["pistes:2", "item:2:finals"] }));

    const check = host?.querySelector(".floor-context")?.textContent ?? "";
    expect(check).toContain(
      `${t("floor.plan.check.where", { number: 2, name: "Skupiny" })}: ${t("floor.plan.workbench.missing.pistes")}`,
    );
    expect(check).toContain(
      t("floor.plan.workbench.missing.item", {
        name: "Sabre",
        item: t("floor.plan.workbench.itemName.finals"),
      }),
    );
    expect(check).toContain(t("floor.plan.check.none"));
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

    await ask();

    expect(host?.textContent).toContain(t("floor.plan.infeasible.pin.k", { name: "Sabre", k: 3 }));
  });

  const overrun: Infeasible = {
    reason: "overrun",
    subject: { date: "2099-12-05", segment: "Skupiny" },
    minutes: 100,
    detail: "fixed",
    fixed: 30,
    short: null,
  };

  it.each([
    {
      held: "its fixed length",
      infeasible: overrun,
      reads: t("floor.plan.infeasible.overrunFixed", {
        segment: "Skupiny",
        fixed: 30,
        needed: 130,
      }),
    },
    {
      held: "its maximum",
      infeasible: { ...overrun, detail: "max", fixed: null },
      reads: t("floor.plan.infeasible.overrunSegment", {
        segment: "Skupiny",
        minutes: 100,
        bound: t("floor.plan.variants.bound.max"),
      }),
    },
  ])("names a segment held by $held, and no referee unasked", async ({ infeasible, reads }) => {
    await mount(plan());
    vi.spyOn(planApi, "variants").mockResolvedValue({
      variants: [],
      infeasible,
      capped: [],
      empty: [],
    });

    await ask();

    // the whole text: nothing about a referee follows it
    expect(host?.querySelector(".floor-missing")?.textContent).toBe(reads);
  });

  it("leaves a new segment's length to the planner once it is given a discipline", async () => {
    await mount(plan());
    act(() => button(t("floor.plan.skeleton.add"))?.click());
    const mode = () =>
      detail()?.querySelector<HTMLInputElement>("input[type=radio]:checked")?.closest("label")
        ?.textContent;
    expect(mode()).toBe(t("floor.plan.detail.mode.fixed"));

    act(() => button(t("floor.plan.skeleton.addFencing"))?.click());
    // an empty lane is still a ceremony
    expect(mode()).toBe(t("floor.plan.detail.mode.fixed"));
    const add = detail()?.querySelector<HTMLSelectElement>("select.floor-lane-add-discipline");
    if (!add) throw new Error("no select");
    act(() => {
      add.value = "2";
      add.dispatchEvent(new Event("change", { bubbles: true }));
    });
    const elimination = () => button(t("floor.plan.workbench.itemName.elim"));
    act(() => elimination()?.click());
    expect(mode()).toBe(t("floor.plan.detail.mode.planner"));

    act(() => elimination()?.click());
    expect(mode()).toBe(t("floor.plan.detail.mode.fixed"));
  });

  // spec floor-plan, Decisions are pinned and unpinned; design move-pins-to-skeleton
  it("reads where an item is listed in words", async () => {
    await mount(plan());

    const cells = [...(host?.querySelectorAll(".floor-check-table td") ?? [])].map(
      (cell) => cell.textContent,
    );
    expect(cells).toContain(t("floor.plan.check.segments", { count: 1, numbers: "2" }));
    expect(cells.some((text) => text?.startsWith("D1"))).toBe(false);
  });

  it("fixes a pool count in Kostra as part of the draft, saved with the skeleton", async () => {
    await mount(plan());
    const save = vi.spyOn(planApi, "saveSkeleton").mockResolvedValue(undefined);
    const pin = vi.spyOn(planApi, "pin");
    expect(button(t("floor.plan.tabs.save"))?.disabled).toBe(true);

    const count = host?.querySelector<HTMLSelectElement>(
      `select[aria-label="${t("floor.plan.check.kLabel", { name: "Longsword" })}"]`,
    );
    if (!count) throw new Error("no pool count");
    act(() => {
      count.value = "3";
      count.dispatchEvent(new Event("change", { bubbles: true }));
    });
    expect(button(t("floor.plan.tabs.save"))?.disabled).toBe(false);
    act(() => button(t("floor.plan.tabs.save"))?.click());
    await settle();

    expect(save.mock.calls[0]?.[1]?.k).toEqual({ "1": 3 });
    expect(pin).not.toHaveBeenCalled();
  });

  it("offers the pool counts the planner considers, and the fixed one beside them", async () => {
    await mount(plan({ pool_counts: { "1": [3, 4] } }));
    const options = (name: string) => {
      const count = host?.querySelector<HTMLSelectElement>(
        `select[aria-label="${t("floor.plan.check.kLabel", { name })}"]`,
      );
      return [...(count?.options ?? [])].map((o) => o.value);
    };

    expect(options("Longsword")).toEqual(["", "3", "4"]);
    // nobody has entered Sabre yet: no count can be ruled out
    expect(options("Sabre")).toHaveLength(17);

    act(() => root?.unmount());
    host?.remove();
    const noSchedule = { ...setup, scope: { ...setup.scope, plan_schedule: false } };
    const fixed: Pin = { id: 9, kind: "k", target: "1", value: { k: 2 }, gate: null };
    await mount(plan({ pool_counts: { "1": [3, 4] }, pins: [fixed] }), noSchedule);
    vi.spyOn(planApi, "variants").mockResolvedValue(two);
    await ask();
    expect(options("Longsword")).toEqual(["", "2", "3", "4"]);
  });

  it("warns of a variant that cannot keep teammates apart, and lets it be published", async () => {
    const spread = { discipline_id: 1, pools: 2, largest: 3, most: 2 };
    const [first] = two.variants;
    if (!first) throw new Error("no variant");
    const warned = { ...first, metrics: { ...first.metrics, spread: [spread] } };
    const stored: StoredPlan = {
      ...warned,
      version: 1,
      status: "working",
      created_at: "2099-12-01T10:00:00Z",
    };
    await mount(plan({ working: stored }));
    vi.spyOn(planApi, "variants").mockResolvedValue({ ...two, variants: [warned] });
    await ask();

    expect(host?.querySelector(".floor-variant-figures")?.textContent).toContain(
      t("floor.plan.variants.together", { discipline: "Longsword", ...spread }),
    );
    expect(button(t("floor.plan.working.publish"))?.disabled).toBe(false);
  });

  it("lists an announced draw's pool count with the step that fixed it", async () => {
    const drawn: Pin = { id: 8, kind: "pools", target: "2", value: { pools: 5 }, gate: "draw:2" };
    await mount(plan({ pins: [drawn] }));
    vi.spyOn(planApi, "variants").mockResolvedValue(two);
    await ask();

    expect(host?.querySelector(".floor-pins")?.textContent).toBe(
      `${t("floor.plan.pins.k", { name: "Sabre", k: "5" })} ${t("floor.plan.pins.gate", {
        gate: t("floor.tabs.pools"),
      })}`,
    );
  });

  it("offers no pin in a variant's segment detail", async () => {
    await mount(plan());
    vi.spyOn(planApi, "variants").mockResolvedValue(two);
    await ask();
    select(2);

    expect(detail()).not.toBeNull();
    expect(detail()?.querySelector("select.floor-pool-count")).toBeNull();
    expect(detail()?.textContent).not.toContain(t("floor.plan.detail.pinned"));
  });

  it("lists what a gate fixed on the variant, with no removal and no form", async () => {
    const gated: Pin = { id: 7, kind: "n", target: "2", value: { n: 12 }, gate: "checkin:2" };
    await mount(plan({ pins: [gated] }));
    vi.spyOn(planApi, "variants").mockResolvedValue(two);
    await ask();

    const box = [...(host?.querySelectorAll("section.rail-card") ?? [])].find(
      (section) => section.querySelector("h2")?.textContent === t("floor.plan.pins.title"),
    );
    expect(box?.textContent).toContain(t("floor.plan.pins.n", { name: "Sabre", n: "12" }));
    expect(box?.querySelector("button")).toBeNull();
    expect(box?.querySelector("select")).toBeNull();
  });

  it("without a schedule, gives each discipline its own pool count row, stored at once", async () => {
    const noSchedule = { ...setup, scope: { ...setup.scope, plan_schedule: false } };
    await mount(plan(), noSchedule);
    vi.spyOn(planApi, "variants").mockResolvedValue(two);
    const pin = vi.spyOn(planApi, "pin").mockResolvedValue({
      id: 9,
      kind: "k",
      target: "2",
      value: { k: 2 },
      gate: null,
    });
    await ask();

    const box = [...(host?.querySelectorAll("section.rail-card") ?? [])].find(
      (section) => section.querySelector("h2")?.textContent === t("floor.plan.pins.title"),
    );
    const counts = [...(box?.querySelectorAll<HTMLSelectElement>("select") ?? [])];
    expect(counts.map((c) => c.getAttribute("aria-label"))).toEqual([
      t("floor.plan.check.kLabel", { name: "Longsword" }),
      t("floor.plan.check.kLabel", { name: "Sabre" }),
    ]);
    const sabre = counts[1];
    if (!sabre) throw new Error("no Sabre row");
    act(() => {
      sabre.value = "2";
      sabre.dispatchEvent(new Event("change", { bubbles: true }));
    });
    await settle();

    expect(pin).toHaveBeenCalledWith("cup", { kind: "k", target: "2", value: { k: 2 } });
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
          lanes={[bothPistes]}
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

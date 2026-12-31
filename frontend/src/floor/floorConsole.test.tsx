// @vitest-environment jsdom
import { act } from "react";
import { createRoot, type Root } from "react-dom/client";
import { MemoryRouter, Outlet, Route, Routes, useLocation } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { type Account, ApiError, api, type TournamentDetail } from "../api";
import i18n from "../i18n";
import * as routes from "../routes";
import FloorRoute from "./FloorRoute";
import {
  bracketApi,
  checkinApi,
  type FloorSetup,
  type FloorSummary,
  floorApi,
  officialsApi,
  planApi,
  poolsApi,
  sheetApi,
} from "./floorApi";

// The floor console's rail and frame (spec floor-console): the tabs in a fixed
// order, "Rozvrh" after Plán only where a schedule is planned, each an icon
// named only in its hint, the default tab following publication, a badge
// meaning "waiting" said in words; each tab's operations in a panel on the
// right, a drawer on a narrow screen; and the discipline chosen on a step tab
// kept across the console.

(globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true;

const t = i18n.getFixedT("cs");

const tournament = {
  slug: "cup",
  display_name: "Cup",
  date: "2099-12-05",
  registrations_kept_by: "squire",
  is_event: false,
} as unknown as TournamentDetail;

const keptByOrganizer = {
  ...tournament,
  registrations_kept_by: "organizer",
} as unknown as TournamentDetail;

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
  days: {
    stored: false,
    days: [{ date: "2099-12-05", start: "09:00", end: "19:00" }],
  },
  pistes: [],
  formats: [],
  officials: [],
  params: { slack_percent: 10, min_rest_minutes: 10, rotate_referees: false },
  preferences: { pool_size: "larger", club_weight: 10, nationality_weight: 3 },
};

function summary(fields: Partial<FloorSummary> = {}): FloorSummary {
  return {
    plan_published: false,
    badges: { setup: false },
    setup_missing: [],
    ...fields,
  };
}

function stubViewport(narrow: boolean) {
  vi.stubGlobal("matchMedia", () => ({
    matches: narrow,
    addEventListener: () => {},
    removeEventListener: () => {},
  }));
}

const onLogout = vi.fn();

/** Where the router stands, with the query. */
let place = "";

function Place() {
  const { pathname, search } = useLocation();
  place = `${pathname}${search}`;
  return null;
}

let host: HTMLElement | null = null;
let root: Root | null = null;

async function open(
  path: string,
  answer: FloorSummary = summary(),
  detail: TournamentDetail = tournament,
) {
  vi.spyOn(api, "consoleTournament").mockResolvedValue(detail);
  vi.spyOn(api, "account").mockResolvedValue({ id: 1 } as unknown as Account);
  vi.spyOn(floorApi, "summary").mockResolvedValue(answer);
  vi.spyOn(floorApi, "setup").mockResolvedValue(setup);
  vi.spyOn(floorApi, "roster").mockRejectedValue(new Error("not under test"));
  vi.spyOn(sheetApi, "view").mockRejectedValue(new Error("not under test"));
  vi.spyOn(checkinApi, "desk").mockRejectedValue(new Error("not under test"));
  vi.spyOn(planApi, "state").mockRejectedValue(new Error("not under test"));
  vi.spyOn(checkinApi, "today").mockRejectedValue(new Error("not under test"));
  vi.spyOn(poolsApi, "view").mockRejectedValue(new Error("not under test"));
  vi.spyOn(bracketApi, "view").mockRejectedValue(new Error("not under test"));
  host = document.createElement("div");
  document.body.append(host);
  root = createRoot(host);
  act(() =>
    root?.render(
      <MemoryRouter initialEntries={[path]}>
        <Place />
        <Routes>
          <Route element={<Outlet context={{ onLogout }} />}>
            <Route path="organizer/:slug/floor" element={<FloorRoute />} />
            <Route path="organizer/:slug/floor/:tab" element={<FloorRoute />} />
            <Route path="organizer/:slug/floor/:tab/:discipline" element={<FloorRoute />} />
          </Route>
          <Route path="*" element={null} />
        </Routes>
      </MemoryRouter>,
    ),
  );
  for (let i = 0; i < 4; i++) {
    await act(async () => {
      await Promise.resolve();
    });
  }
}

function tabs(): HTMLButtonElement[] {
  return [...(host?.querySelectorAll<HTMLButtonElement>(".floor-rail [role=tab]") ?? [])];
}

function click(element: Element | null | undefined) {
  act(() => void element?.dispatchEvent(new MouseEvent("click", { bubbles: true })));
}

async function settle() {
  for (let i = 0; i < 4; i++) {
    await act(async () => {
      await Promise.resolve();
    });
  }
}

function railTab(id: string): HTMLButtonElement | undefined {
  return tabs().find((tab) => tab.id === `floor-tab-${id}`);
}

function strip(): string | undefined {
  return host?.querySelector(".floor-strip [aria-selected=true]")?.textContent ?? undefined;
}

function selected(): string | undefined {
  return tabs().find((tab) => tab.getAttribute("aria-selected") === "true")?.id;
}

beforeEach(() => {
  onLogout.mockClear();
  void i18n.changeLanguage("cs");
  stubViewport(false);
});

afterEach(() => {
  act(() => root?.unmount());
  host?.remove();
  host = null;
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

describe("the floor console's tabs", () => {
  it("offers ten in their fixed order where no schedule is planned", async () => {
    await open("/organizer/cup/floor/data", summary({ plan_schedule: false }));

    expect(tabs().map((tab) => tab.getAttribute("aria-label"))).toEqual([
      t("floor.tabs.setup"),
      t("floor.tabs.data"),
      t("floor.tabs.plan"),
      t("floor.tabs.today"),
      t("floor.tabs.checkin"),
      t("floor.tabs.pools"),
      t("floor.tabs.pool-results"),
      t("floor.tabs.ranking"),
      t("floor.tabs.bracket"),
      t("floor.tabs.results"),
    ]);
  });

  it("offers Rozvrh right after Plán where a schedule is planned", async () => {
    await open("/organizer/cup/floor/data", summary({ plan_schedule: true }));

    expect(tabs()).toHaveLength(11);
    expect(tabs()[3]?.getAttribute("aria-label")).toBe(t("floor.tabs.schedule"));
  });

  it("draws an icon and names the tab only in its hint", async () => {
    await open("/organizer/cup/floor/data", summary({ plan_schedule: false }));

    const today = tabs()[3];
    expect(today?.querySelector("svg")).not.toBeNull();
    expect(today?.querySelector(".floor-rail-hint")?.textContent).toBe(t("floor.tabs.today"));
  });

  it("lands on Setup before a plan is published", async () => {
    await open("/organizer/cup/floor");

    expect(selected()).toBe("floor-tab-setup");
  });

  it("lands on the overview once a plan is published, also from a tab that does not exist", async () => {
    await open("/organizer/cup/floor/nowhere", summary({ plan_published: true }));

    expect(selected()).toBe("floor-tab-today");
  });

  it("badges only the tab that waits", async () => {
    await open("/organizer/cup/floor/data", summary({ badges: { setup: true, data: false } }));

    const marked = tabs().filter((tab) => tab.querySelector(".floor-rail-badge") !== null);
    expect(marked.map((tab) => tab.id)).toEqual(["floor-tab-setup"]);
    expect(marked[0]?.getAttribute("aria-label")).toBe(
      `${t("floor.tabs.setup")}, ${t("floor.tabs.waiting")}`,
    );
  });

  it("lands on the default tab from Rozvrh where no schedule is planned", async () => {
    await open("/organizer/cup/floor/schedule", summary({ plan_schedule: false }));

    expect(selected()).toBe("floor-tab-setup");
    expect(host?.querySelector(".floor-schedule")).toBeNull();
  });

  it("keeps the same tabs on a narrow screen", async () => {
    stubViewport(true);
    await open("/organizer/cup/floor/data", summary({ plan_schedule: true }));

    expect(tabs()).toHaveLength(11);
    expect(tabs()[3]?.getAttribute("aria-label")).toBe(t("floor.tabs.schedule"));
  });

  it("draws no operations panel on Přehled, and the matrix takes the width", async () => {
    await open("/organizer/cup/floor/today");

    expect(host?.querySelector("aside.rail")).toBeNull();
  });

  it("puts a tab's operations in a panel titled after it", async () => {
    await open("/organizer/cup/floor/data", summary(), keptByOrganizer);

    const panel = host?.querySelector("aside.rail");
    expect(panel?.getAttribute("aria-label")).toBe(
      `${t("rail.operations")} · ${t("floor.tabs.data")}`,
    );
    expect(panel?.textContent).toContain(t("floor.data.toImport"));
  });

  it("opens the operations as a drawer on a narrow screen", async () => {
    stubViewport(true);
    await open("/organizer/cup/floor/data", summary(), keptByOrganizer);
    expect(host?.querySelector("aside.rail")).toBeNull();
    const opener = host?.querySelector<HTMLButtonElement>(".floor-ops-open");
    expect(opener?.textContent).toBe(t("floor.ops.open"));

    click(opener);

    const drawer = host?.querySelector("dialog.modal-drawer");
    expect(drawer?.querySelector("aside.rail")?.textContent).toContain(t("floor.data.toImport"));
  });

  it("offers no drawer control where a tab has no operations", async () => {
    stubViewport(true);
    await open("/organizer/cup/floor/today");

    expect(host?.querySelector(".floor-ops-open")).toBeNull();
  });

  it("keeps the discipline chosen on a step tab through a detour", async () => {
    await open("/organizer/cup/floor/pools/SB", summary({ plan_published: true }));
    expect(strip()).toBe("Sabre");

    click(railTab("today"));
    await settle();
    click(railTab("bracket"));
    await settle();

    expect(selected()).toBe("floor-tab-bracket");
    expect(strip()).toBe("Sabre");
  });

  it("carries the discipline chosen on Data to the desk", async () => {
    await open("/organizer/cup/floor/data/SB", summary({ plan_published: true }));
    expect(strip()).toBe("Sabre");
    const open_ = {
      closed: false,
      closed_at: null,
      entered: 0,
      present: 0,
      persons_entered: 0,
      persons_arrived: 0,
      n: null,
    };
    vi.spyOn(checkinApi, "desk").mockResolvedValue({
      persons: [],
      teams: [],
      disciplines: setup.disciplines.map((d) => ({
        ...d,
        team_min: null,
        team_max: null,
        ...open_,
      })),
    } as unknown as Awaited<ReturnType<typeof checkinApi.desk>>);

    click(railTab("checkin"));
    await settle();

    expect(selected()).toBe("floor-tab-checkin");
    expect(strip()).toBe("Sabre");
  });

  it("chooses a step tab's discipline from a strip of tabs, not a drop-down", async () => {
    await open("/organizer/cup/floor/pools");

    expect(host?.querySelector(".floor-work select")).toBeNull();
    expect(strip()).toBe("Longsword");
    click(
      [...(host?.querySelectorAll(".floor-strip [role=tab]") ?? [])].find(
        (tab) => tab.textContent === "Sabre",
      ),
    );
    await settle();

    expect(strip()).toBe("Sabre");
  });

  it("asks before leaving Setup with an unsaved piste", async () => {
    await open("/organizer/cup/floor/setup");
    const pistesTab = [
      ...(host?.querySelectorAll<HTMLButtonElement>(".setup-tabs [role=tab]") ?? []),
    ].find((tab) => tab.textContent === t("floor.setup.tabs.pistes"));
    act(() => void pistesTab?.dispatchEvent(new MouseEvent("click", { bubbles: true })));
    const add = [...(host?.querySelectorAll("button") ?? [])].find(
      (button) => button.textContent === t("floor.setup.pistes.add"),
    );
    act(() => void add?.dispatchEvent(new MouseEvent("click", { bubbles: true })));
    const data = tabs().find((tab) => tab.id === "floor-tab-data");

    act(() => void data?.dispatchEvent(new MouseEvent("click", { bubbles: true })));

    expect(host?.querySelector("dialog")?.textContent).toContain(t("console.leaveSetup.title"));
    expect(selected()).toBe("floor-tab-setup");
  });

  it("asks before leaving Plan with the skeleton's draft unsaved", async () => {
    await openEditedPlan();

    click(railTab("data"));

    expect(dialog()?.textContent).toContain(t("floor.leavePlan.title"));
    expect(selected()).toBe("floor-tab-plan");
  });

  it("saves the skeleton's draft and leaves, from the leave dialog", async () => {
    const save = await openEditedPlan();
    click(railTab("data"));

    click(dialogButton("floor.leavePlan.save"));
    await settle();

    expect(save.mock.calls[0]?.[1]?.days[0]?.segments[0]?.name).toBe("Zahájení turnaje");
    expect(selected()).toBe("floor-tab-data");
  });
});

/** Two segments, so that the refused one need not be the one shown. */
const segments = ["Zahájení", "Vyhlášení"].map((name, i) => ({
  id: i + 1,
  name,
  fixed: 30,
  min: null,
  max: null,
  window_start: null,
  window_end: null,
  lanes: [],
}));

/** Opens Plan and renames its first segment, leaving the draft unsaved. */
async function openEditedPlan() {
  await open("/organizer/cup/floor/data");
  vi.spyOn(planApi, "state").mockResolvedValue({
    working: null,
    published: null,
    history: [],
    diff: [],
    pins: [],
    obstacles: [],
    sensitivity: null,
    setup_missing: [],
  });
  vi.spyOn(planApi, "skeleton").mockResolvedValue({
    stored: true,
    k: {},
    days: [{ date: "2099-12-05", start: "09:00", end: "19:00", stored: true, segments }],
  });
  vi.spyOn(officialsApi, "view").mockRejectedValue(new Error("not under test"));
  const save = vi.spyOn(planApi, "saveSkeleton").mockResolvedValue(undefined);
  click(railTab("plan"));
  await settle();
  const name = nameField();
  act(() => {
    if (name) {
      const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value")?.set;
      setter?.call(name, "Zahájení turnaje");
      name.dispatchEvent(new Event("input", { bubbles: true }));
    }
  });
  return save;
}

async function openEditedSetup() {
  await open("/organizer/cup/floor/setup");
  const named = (text: string) =>
    [...(host?.querySelectorAll("button") ?? [])].find((b) => b.textContent === text);
  click(named(t("floor.setup.tabs.pistes")));
  click(named(t("floor.setup.pistes.add")));
}

function nameField(): HTMLInputElement | null {
  return host?.querySelector<HTMLInputElement>("input.floor-detail-name") ?? null;
}

function dialog(): HTMLDialogElement | null {
  return host?.querySelector("dialog") ?? null;
}

function dialogButton(key: string): HTMLButtonElement | undefined {
  return [...(dialog()?.querySelectorAll("button") ?? [])].find((b) => b.textContent === t(key));
}

function link(text: string): HTMLAnchorElement | undefined {
  return [...(host?.querySelectorAll<HTMLAnchorElement>(".topbar a") ?? [])].find(
    (a) => a.textContent === text,
  );
}

/** A click the way a browser sends one: cancelable, which the router and the
 *  guard both rely on. Answers whether the browser would still follow it. */
function follow(element: Element | undefined, init: MouseEventInit = {}): boolean {
  let followed = true;
  act(() => {
    followed =
      element?.dispatchEvent(
        new MouseEvent("click", { bubbles: true, cancelable: true, ...init }),
      ) ?? false;
  });
  return followed;
}

const refusedName = new ApiError(422, {
  errors: [{ field: "days.0.segments.1.name", code: "too_short" }],
});

describe("a save refused or failed on the way out", () => {
  it("keeps the dialog open with each reason and its segment", async () => {
    const save = await openEditedPlan();
    save.mockRejectedValue(refusedName);
    click(railTab("data"));

    click(dialogButton("floor.leavePlan.save"));
    await settle();

    expect(selected()).toBe("floor-tab-plan");
    expect(dialog()?.textContent).toContain(t("floor.leavePlan.refused"));
    expect(dialog()?.querySelector("li")?.textContent).toBe(
      `${t("floor.plan.check.where", { number: 2, name: "Vyhlášení" })}: ${t("floor.errors.too_short")}`,
    );
  });

  it("goes to the refused segment from a variant", async () => {
    const save = await openEditedPlan();
    vi.spyOn(planApi, "variants").mockResolvedValue({
      variants: [
        {
          key: "v",
          choices: [],
          metrics: {
            last_end: {},
            exclusion_load: 0,
            collisions: 0,
            shortage: 0,
            average_pool: 5,
            segments: [],
          },
          activities: [],
        },
      ],
      infeasible: null,
      capped: [],
      empty: [],
    });
    const kostra = () => host?.querySelector(".floor-plan-tab-kostra");
    const askButton = [...(host?.querySelectorAll("button") ?? [])].find(
      (b) => b.textContent === t("floor.plan.variants.ask"),
    );
    // asking reads the skeleton back, so the edit is made again after it
    click(askButton);
    await settle();
    click(kostra());
    const addSegment = [...(host?.querySelectorAll("button") ?? [])].find(
      (b) => b.textContent === t("floor.plan.skeleton.add"),
    );
    click(addSegment);
    click(host?.querySelectorAll(".floor-plan-tab")[1]);
    expect(kostra()?.getAttribute("aria-selected")).toBe("false");
    save.mockRejectedValue(refusedName);
    click(railTab("data"));
    click(dialogButton("floor.leavePlan.save"));
    await settle();

    click(dialogButton("floor.leavePlan.correct"));

    expect(dialog()).toBeNull();
    expect(kostra()?.getAttribute("aria-selected")).toBe("true");
    expect(nameField()?.value).toBe("Vyhlášení");
    expect(host?.querySelector(".floor-detail .field-error")?.textContent).toBe(
      t("floor.errors.too_short"),
    );
  });

  it("discards and leaves after a refusal", async () => {
    const save = await openEditedPlan();
    save.mockRejectedValue(refusedName);
    click(railTab("data"));
    click(dialogButton("floor.leavePlan.save"));
    await settle();

    click(dialogButton("floor.leavePlan.confirm"));
    await settle();

    expect(selected()).toBe("floor-tab-data");
    expect(save).toHaveBeenCalledTimes(1);
  });

  it("says a save failed, and leaves once a second one is stored", async () => {
    const save = await openEditedPlan();
    save.mockRejectedValueOnce(new Error("offline"));
    click(railTab("data"));
    click(dialogButton("floor.leavePlan.save"));
    await settle();
    expect(dialog()?.textContent).toContain(t("floor.leavePlan.failed"));

    click(dialogButton("floor.leavePlan.save"));
    await settle();

    expect(selected()).toBe("floor-tab-data");
  });

  it("does nothing on Escape while saving", async () => {
    const save = await openEditedPlan();
    let store: () => void = () => {};
    save.mockReturnValue(
      new Promise<undefined>((resolve) => {
        store = () => resolve(undefined);
      }),
    );
    click(railTab("data"));
    click(dialogButton("floor.leavePlan.save"));

    // the key itself is stopped, since the browser closes a dialog on the
    // second Escape whatever its `cancel` handler says
    const key = new KeyboardEvent("keydown", { key: "Escape", bubbles: true, cancelable: true });
    act(() => void document.body.dispatchEvent(key));
    act(() => void dialog()?.dispatchEvent(new Event("cancel", { cancelable: true })));
    expect(key.defaultPrevented).toBe(true);
    expect(dialog()).not.toBeNull();

    store();
    await settle();
    expect(selected()).toBe("floor-tab-data");
  });
});

describe("the top bar with unsaved changes", () => {
  it.each([
    { tab: "Plan", edit: openEditedPlan, confirm: "floor.leavePlan.confirm" },
    { tab: "Setup", edit: openEditedSetup, confirm: "console.leaveSetup.confirm" },
  ])(
    "asks at the logo and at a stage link on $tab, and leaves for its address",
    async ({ edit, confirm }) => {
      await edit();

      follow(link(t("app.title")));
      expect(dialog()).not.toBeNull();
      click(dialogButton("common.cancel"));
      expect(dialog()).toBeNull();
      expect(place).toMatch(/^\/organizer\/cup\/floor\//);

      follow(link(t("stage.post")));
      expect(dialog()).not.toBeNull();
      click(dialogButton(confirm));
      await settle();
      expect(place).toBe(routes.boardPath("cup"));
    },
  );

  it("lets a click that opens a new browser tab through", async () => {
    await openEditedPlan();

    expect(follow(link(t("app.title")), { ctrlKey: true })).toBe(true);
    expect(dialog()).toBeNull();
  });

  it("asks nothing without a draft", async () => {
    await open("/organizer/cup/floor/setup");

    follow(link(t("app.title")));
    await settle();

    expect(place).toBe(routes.home());
  });

  it("signs out only once the dialog is answered", async () => {
    await openEditedPlan();
    click(host?.querySelector(".account-menu-trigger"));
    const signOut = [...(host?.querySelectorAll(".account-menu-dropdown button") ?? [])].find(
      (b) => b.textContent === t("menu.logout"),
    );

    click(signOut);
    expect(dialog()?.textContent).toContain(t("floor.leavePlan.title"));
    expect(onLogout).not.toHaveBeenCalled();

    click(dialogButton("floor.leavePlan.confirm"));
    expect(onLogout).toHaveBeenCalledTimes(1);
  });
});

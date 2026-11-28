// @vitest-environment jsdom
import { act } from "react";
import { createRoot, type Root } from "react-dom/client";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import i18n from "../../i18n";
import { type FloorFormatOut, type FloorSetup, floorApi } from "../floorApi";
import FloorSetupTab from "./FloorSetupTab";

// Floor Setup's tabs (spec floor-setup): which tabs scope shows, where Setup
// opens, drafts kept across tabs, the skeleton dialog as a draft, the team
// points sentence and the take-over offered by weapon.

(globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true;

const t = i18n.getFixedT("cs");

function format(discipline_id: number, fields: Partial<FloorFormatOut> = {}): FloorFormatOut {
  return {
    discipline_id,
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
    takes_pools_from: null,
    stored: true,
    missing: [],
    ...fields,
  };
}

function setup(fields: Partial<FloorSetup> = {}): FloorSetup {
  return {
    disciplines: [
      { id: 1, slug: "LS", name: "Longsword", kind: "individual", weapon: "LS" },
      { id: 2, slug: "SB", name: "Sabre", kind: "individual", weapon: "SB" },
      { id: 3, slug: "LT", name: "Longsword Teams", kind: "team", weapon: "ls", team_min: 3 },
    ],
    persons: [],
    scope: { plan_schedule: true, multi_day: true, plan_officials: false, fencing_referees: false },
    days: {
      stored: true,
      days: [
        { date: "2099-12-05", start: "09:00", end: "19:00" },
        { date: "2099-12-06", start: "09:00", end: "19:00" },
      ],
    },
    pistes: [{ id: 7, name: "A" }],
    formats: [format(1), format(2), format(3, { slot_team_match: 25, points_team_bout: 5 })],
    officials: [],
    params: { slack_percent: 10, min_rest_minutes: 10, rotate_referees: false },
    preferences: { pool_size: "larger", club_weight: 10, nationality_weight: 3 },
    ...fields,
  };
}

let host: HTMLElement | null = null;
let root: Root | null = null;
let dirty = false;

async function mount(answer: FloorSetup, missing: string[] = []) {
  vi.spyOn(floorApi, "setup").mockResolvedValue(answer);
  host = document.createElement("div");
  document.body.append(host);
  root = createRoot(host);
  act(() =>
    root?.render(
      <FloorSetupTab
        slug="cup"
        missing={missing}
        onSaved={() => {}}
        onDirtyChange={(value) => {
          dirty = value;
        }}
      />,
    ),
  );
  for (let i = 0; i < 3; i++) {
    await act(async () => {
      await Promise.resolve();
    });
  }
}

function tabs(): HTMLButtonElement[] {
  return [...(host?.querySelectorAll<HTMLButtonElement>(".setup-tabs [role=tab]") ?? [])];
}

function tab(label: string): HTMLButtonElement | undefined {
  return tabs().find((button) => button.textContent?.startsWith(label));
}

function visible(): HTMLElement | null {
  return host?.querySelector<HTMLElement>("[role=tabpanel]:not([hidden])") ?? null;
}

function click(element: Element | null | undefined) {
  act(() => void element?.dispatchEvent(new MouseEvent("click", { bubbles: true })));
}

/** A button by its accessible name: the visually hidden label of an icon button. */
function labelled(scope: Element | null | undefined, label: string) {
  return [...(scope?.querySelectorAll("button") ?? [])].find((b) => b.title === label);
}

function buttonIn(scope: Element | null | undefined, label: string) {
  return [...(scope?.querySelectorAll("button") ?? [])].find((b) => b.textContent === label);
}

beforeEach(() => {
  void i18n.changeLanguage("cs");
  dirty = false;
});

afterEach(() => {
  act(() => root?.unmount());
  host?.remove();
  host = null;
  vi.restoreAllMocks();
});

describe("floor Setup's tabs", () => {
  it("offers what scope plans, in order", async () => {
    await mount(setup());

    expect(tabs().map((button) => button.textContent)).toEqual([
      t("floor.setup.tabs.scope"),
      t("floor.setup.tabs.schedule"),
      t("floor.setup.tabs.formats"),
      t("floor.setup.tabs.pistes"),
      t("floor.setup.tabs.params"),
    ]);
  });

  it("offers only scope and disciplines without a schedule", async () => {
    await mount(
      setup({
        scope: {
          plan_schedule: false,
          multi_day: false,
          plan_officials: false,
          fencing_referees: false,
        },
      }),
    );

    expect(tabs().map((button) => button.textContent)).toEqual([
      t("floor.setup.tabs.scope"),
      t("floor.setup.tabs.formats"),
    ]);
  });

  it("opens where something is missing, and marks that tab", async () => {
    await mount(setup(), ["format:2"]);

    expect(tab(t("floor.setup.tabs.formats"))?.getAttribute("aria-selected")).toBe("true");
    expect(tab(t("floor.setup.tabs.formats"))?.querySelector(".tab-mark")).not.toBeNull();
  });

  it("keeps an unsaved edit across a tab switch and marks it", async () => {
    await mount(setup());
    click(tab(t("floor.setup.tabs.params")));
    const rest = visible()?.querySelector<HTMLInputElement>("#floor-param-min-rest");
    act(() => {
      if (rest) {
        const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value")?.set;
        setter?.call(rest, "25");
        rest.dispatchEvent(new Event("input", { bubbles: true }));
      }
    });

    click(tab(t("floor.setup.tabs.pistes")));
    click(tab(t("floor.setup.tabs.params")));

    expect(visible()?.querySelector<HTMLInputElement>("#floor-param-min-rest")?.value).toBe("25");
    expect(tab(t("floor.setup.tabs.params"))?.querySelector(".tab-dirty-mark")).not.toBeNull();
    expect(dirty).toBe(true);
  });
});

describe("the schedule tab", () => {
  it("holds the frame only: date, od, do", async () => {
    await mount(setup());
    click(tab(t("floor.setup.tabs.schedule")));

    const heads = [...(visible()?.querySelectorAll("thead th") ?? [])].map((th) => th.textContent);
    expect(heads.slice(0, 3)).toEqual([
      t("floor.setup.days.date"),
      t("floor.setup.days.start"),
      t("floor.setup.days.end"),
    ]);
    expect(heads).toHaveLength(4);
    // no field and no dialog for the skeleton
    expect(visible()?.querySelector(".floor-segment")).toBeNull();
    expect(buttonIn(visible(), t("floor.setup.edit"))).toBeUndefined();
  });

  it("marks Rozvrh unsaved after a changed day, and saves nothing by itself", async () => {
    const save = vi.spyOn(floorApi, "save").mockResolvedValue(undefined);
    await mount(setup());
    click(tab(t("floor.setup.tabs.schedule")));
    const start = visible()?.querySelector<HTMLInputElement>("tbody tr input[type=time]");
    act(() => {
      if (start) {
        const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value")?.set;
        setter?.call(start, "08:00");
        start.dispatchEvent(new Event("input", { bubbles: true }));
      }
    });

    click(tab(t("floor.setup.tabs.pistes")));

    expect(tab(t("floor.setup.tabs.schedule"))?.querySelector(".tab-dirty-mark")).not.toBeNull();
    expect(dirty).toBe(true);
    expect(save).not.toHaveBeenCalled();
  });
});

describe("the disciplines tab", () => {
  it("states a team's points per bout and the match total", async () => {
    await mount(setup());
    click(tab(t("floor.setup.tabs.formats")));

    expect(visible()?.textContent).toContain(t("floor.setup.formats.teamTotal", { total: 45 }));
  });

  it("offers a take-over from the same weapon only", async () => {
    await mount(setup());
    click(tab(t("floor.setup.tabs.formats")));
    const teams = [...(visible()?.querySelectorAll(".floor-format") ?? [])].find(
      (section) => section.querySelector("h3")?.textContent === "Longsword Teams",
    );
    const options = [...(teams?.querySelectorAll("select option") ?? [])].map((o) => o.textContent);

    expect(options).toEqual([t("floor.setup.formats.ownPools"), "Longsword"]);
  });
});

describe("finals marks", () => {
  it("saves a piste's finals tick", async () => {
    const save = vi.spyOn(floorApi, "save").mockResolvedValue(undefined);
    await mount(setup());
    click(tab(t("floor.setup.tabs.pistes")));
    click(
      visible()?.querySelector(
        `input[aria-label="${t("floor.setup.pistes.finalsOf", { name: "A" })}"]`,
      ),
    );
    click(buttonIn(visible(), t("floor.setup.save")));
    await act(async () => {
      await Promise.resolve();
    });

    expect(save).toHaveBeenCalledWith("cup", "pistes", [{ id: 7, name: "A", finals: true }]);
  });

  it("offers finálový per discipline and states it on the row", async () => {
    const eva = {
      id: 4,
      name: "Eva",
      person_key: null,
      serves: [{ discipline_id: 1, reserve: false, main: true, finals: false }],
      days: [],
      link_lost: false,
    };
    await mount(
      setup({
        scope: {
          plan_schedule: true,
          multi_day: false,
          plan_officials: true,
          fencing_referees: false,
        },
        officials: [eva],
      }),
    );
    click(tab(t("floor.setup.tabs.officials")));
    click(labelled(visible(), t("floor.setup.officials.editServes")));
    click(
      document.querySelector(`input[aria-label="Longsword: ${t("floor.setup.serves.finals")}"]`),
    );
    click(buttonIn(document.querySelector(".floor-serves-dialog"), t("floor.setup.done")));

    expect(visible()?.textContent).toContain(`Longsword (${t("floor.setup.serves.finals")})`);
  });
});

const eva = {
  id: 4,
  name: "Eva",
  person_key: "p:1",
  serves: [{ discipline_id: 1, reserve: false, main: true, finals: false }],
  days: [],
  link_lost: false,
};

function officialsSetup(fencing: boolean): FloorSetup {
  return setup({
    scope: {
      plan_schedule: true,
      multi_day: false,
      plan_officials: true,
      fencing_referees: fencing,
    },
    persons: [{ key: "p:1", name: "Eva" }],
    officials: [eva],
  });
}

describe("the scope tab", () => {
  it("nests the ticks and keeps its hints behind markers", async () => {
    await mount(setup());

    const items = [...(visible()?.querySelectorAll(".floor-scope-item") ?? [])];
    expect(items.map((item) => item.className.split(" ")[1] ?? "")).toEqual([
      "",
      "floor-nested",
      "floor-nested",
      "floor-nested-2",
    ]);
    expect(visible()?.querySelectorAll(".help-hint")).toHaveLength(2);
    // no hint stands as running text
    expect(visible()?.querySelector(".floor-scope p")).toBeNull();
  });

  it("turns off the fencing referees with the referees", async () => {
    await mount(officialsSetup(true));
    const boxes = () => [
      ...(visible()?.querySelectorAll<HTMLInputElement>("input[type=checkbox]") ?? []),
    ];
    const officials = boxes()[2];
    expect(boxes()[3]?.checked).toBe(true);

    click(officials);

    expect(boxes()[3]?.checked).toBe(false);
    expect(boxes()[3]?.disabled).toBe(true);
  });
});

describe("the officials tab", () => {
  it("asks Šermuje jako only with fencing referees", async () => {
    await mount(officialsSetup(false));
    click(tab(t("floor.setup.tabs.officials")));
    expect(visible()?.textContent).not.toContain(t("floor.setup.officials.person"));
    expect(visible()?.querySelector("select")).toBeNull();
    act(() => root?.unmount());
    host?.remove();

    await mount(officialsSetup(true));
    click(tab(t("floor.setup.tabs.officials")));
    expect(visible()?.textContent).toContain(t("floor.setup.officials.person"));
  });

  it("offers the reserve tick only with vedlejší or hlavní", async () => {
    const save = vi.spyOn(floorApi, "save").mockResolvedValue(undefined);
    await mount(officialsSetup(false));
    click(tab(t("floor.setup.tabs.officials")));
    click(labelled(visible(), t("floor.setup.officials.editServes")));
    const dialog = document.querySelector(".floor-serves-dialog");
    const reserve = (name: string) =>
      dialog?.querySelector<HTMLInputElement>(
        `input[aria-label="${t("floor.setup.serves.reserveOf", { name })}"]`,
      );
    const role = (name: string, which: string) =>
      dialog?.querySelector(`input[aria-label="${name}: ${t(`floor.setup.serves.${which}`)}"]`);

    click(role("Longsword", "side"));
    click(reserve("Longsword"));
    click(role("Sabre", "finals"));
    expect(reserve("Sabre")?.disabled).toBe(true);
    click(buttonIn(dialog, t("floor.setup.done")));
    click(buttonIn(visible(), t("floor.setup.save")));
    await act(async () => {
      await Promise.resolve();
    });

    expect(save).toHaveBeenCalledWith("cup", "officials", [
      expect.objectContaining({
        serves: [
          { discipline_id: 1, reserve: true, main: false, finals: false },
          { discipline_id: 2, reserve: false, main: true, finals: true },
        ],
      }),
    ]);
  });
});

describe("referees per bout", () => {
  it("states the main referee and stores 1 + the side referees", async () => {
    const save = vi.spyOn(floorApi, "save").mockResolvedValue(undefined);
    await mount(officialsSetup(false));
    click(tab(t("floor.setup.tabs.formats")));
    const stage = t("floor.setup.formats.referees_elim");
    const side = visible()?.querySelector<HTMLInputElement>(
      `input[aria-label="${t("floor.setup.formats.refereesSideOf", { stage })}"]`,
    );
    expect(side?.value).toBe("0");
    expect(visible()?.textContent).toContain(t("floor.setup.formats.refereesMain"));
    act(() => {
      if (side) {
        const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value")?.set;
        setter?.call(side, "1");
        side.dispatchEvent(new Event("input", { bubbles: true }));
      }
    });
    click(buttonIn(visible(), t("floor.setup.save")));
    await act(async () => {
      await Promise.resolve();
    });

    const sent = save.mock.calls[0]?.[2] as FloorFormatOut[] | undefined;
    expect(sent?.[0]?.referees_elim).toBe(2);
  });
});

describe("the pistes tab", () => {
  it("shows no plan-derived column", async () => {
    await mount(setup());
    click(tab(t("floor.setup.tabs.pistes")));

    const heads = [...(visible()?.querySelectorAll("thead th") ?? [])].map((th) => th.textContent);
    expect(heads).toHaveLength(3);
    expect(visible()?.querySelector("thead .help-hint")).not.toBeNull();
  });
});

describe("the parameters tab", () => {
  it("says where the minimum rest applies", async () => {
    await mount(setup());
    click(tab(t("floor.setup.tabs.params")));

    const lines = [...(visible()?.querySelectorAll(".floor-param-explained") ?? [])];
    const rest = lines[1]?.textContent ?? "";
    // pools to elimination, two disciplines, the finals, and half between rounds
    for (const part of ["skupinami a eliminací", "dvěma disciplínami", "před finále", "polovinu"]) {
      expect(rest).toContain(part);
    }
  });
});

describe("rotating referees", () => {
  const scoped = (plan_officials: boolean) =>
    setup({
      scope: { plan_schedule: true, multi_day: true, plan_officials, fencing_referees: false },
    });

  it("is not offered without the officials", async () => {
    await mount(scoped(false));
    click(tab(t("floor.setup.tabs.params")));

    expect(visible()?.querySelector("#floor-param-rotate")).toBeNull();
    expect(visible()?.textContent).not.toContain(t("floor.setup.params.rotate_referees"));
  });

  it("is a preference, off, with a line saying what it does", async () => {
    await mount(scoped(true));
    click(tab(t("floor.setup.tabs.params")));

    const tick = visible()?.querySelector<HTMLInputElement>("#floor-param-rotate");
    expect(tick?.checked).toBe(false);
    const row = tick?.closest("tr");
    expect(row?.textContent).toContain(t("floor.setup.params.kind.preference"));
    expect(row?.nextElementSibling?.textContent).toBe(t("floor.setup.params.rotate_refereesHint"));
  });
});

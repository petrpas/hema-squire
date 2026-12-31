// @vitest-environment jsdom
import { act } from "react";
import { createRoot, type Root } from "react-dom/client";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import i18n from "../../i18n";
import { checkinApi, type Desk, type DeskDiscipline, type Today } from "../floorApi";
import TodayTab from "../today/TodayTab";
import { POLL_MS } from "../usePolled";
import CheckinTab from "./CheckinTab";
import { disciplineOf, entryOf, personOf, teamDesk } from "./deskFixture";

// The desk and the overview (specs floor-checkin, floor-today).

(globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true;

const t = i18n.getFixedT("cs");

// Longsword and Sabre: Adéla entered both and is absent, Boris is here
const desk: Desk = {
  persons: [
    personOf("Boris Zeman", {
      key: "reg:2",
      club: "Praha",
      arrived: true,
      entries: [entryOf(2, { entry_key: "reg:2@2", enters: true })],
    }),
    personOf("Adéla Nováková", {
      key: "reg:1",
      club: "Brno",
      entries: [
        entryOf(1, { entry_key: "reg:1@1", paid: false }),
        entryOf(2, { entry_key: "reg:1@2" }),
      ],
    }),
  ],
  disciplines: [
    disciplineOf(1, "Longsword", { slug: "LS", entered: 1, persons_entered: 1 }),
    disciplineOf(2, "Sabre", {
      slug: "SB",
      entered: 2,
      present: 1,
      persons_entered: 2,
      persons_arrived: 1,
    }),
  ],
  teams: [],
};

const teams = teamDesk([
  {
    name: "UbitaTeam",
    fencers: ["Adam Gibson", "Eva Malá", "Jan Cibulka", "Petr Dvořák"],
    arrived: ["Adam Gibson", "Eva Malá", "Jan Cibulka"],
  },
  { name: "KebuTeam", fencers: ["Ota Bílý", "Iva Černá", "Jana Nová"], arrived: [] },
]);

const today: Today = {
  rows: [
    {
      discipline_id: 2,
      slug: "SB",
      name: "Sabre",
      steps: { checkin: "closed", pools: "waiting", bracket: "waiting", results: "waiting" },
    },
    {
      discipline_id: 1,
      slug: "LS",
      name: "Longsword",
      steps: { checkin: "open", pools: "waiting", bracket: "waiting", results: "waiting" },
    },
  ],
  waiting: [{ tab: "checkin", discipline: "LS", code: "checkin_open" }],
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

async function render(node: React.ReactNode) {
  host = document.createElement("div");
  document.body.append(host);
  root = createRoot(host);
  act(() => root?.render(<MemoryRouter>{node}</MemoryRouter>));
  await settle();
}

beforeEach(() => void i18n.changeLanguage("cs"));

afterEach(() => {
  act(() => root?.unmount());
  host?.remove();
  host = null;
  vi.restoreAllMocks();
  vi.useRealTimers();
});

function names(): (string | null)[] {
  return [...(host?.querySelectorAll(".floor-desk .desk-name") ?? [])].map((e) => e.textContent);
}

/** The row whose name is `name`. */
function row(name: string): HTMLTableRowElement {
  const cell = [...(host?.querySelectorAll(".floor-desk .desk-name") ?? [])].find(
    (e) => e.textContent === name,
  );
  const found = cell?.closest("tr");
  if (!found) throw new Error(`no row for ${name}`);
  return found;
}

function actions(name: string): (string | null)[] {
  return [...row(name).querySelectorAll("button")].map((b) => b.getAttribute("title"));
}

async function click(element: HTMLElement | null | undefined) {
  if (!element) throw new Error("nothing to click");
  act(() => element.click());
  await settle();
}

async function type(value: string) {
  const input = host?.querySelector<HTMLInputElement>("input[type=search]");
  if (!input) throw new Error("no search");
  act(() => {
    Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value")?.set?.call(input, value);
    input.dispatchEvent(new Event("input", { bubbles: true }));
  });
  await settle();
}

function panel(): string {
  return host?.querySelector("aside.rail")?.textContent ?? "";
}

/** What the desk answers from now on. */
function answer(body: Desk) {
  return vi.spyOn(checkinApi, "desk").mockResolvedValue(body);
}

/** The desk with one discipline's row changed. */
function withDiscipline(body: Desk, id: number, over: Partial<DeskDiscipline>): Desk {
  return {
    ...body,
    disciplines: body.disciplines.map((d) => (d.id === id ? { ...d, ...over } : d)),
  };
}

describe("everybody", () => {
  it("ticks a person once for every discipline, and offers no withdrawal", async () => {
    answer(desk);
    const arrive = vi.spyOn(checkinApi, "arrive").mockResolvedValue(undefined);
    await render(<CheckinTab slug="cup" />);
    expect(host?.querySelectorAll(".floor-desk tbody button")).toHaveLength(0);

    // the name is part of the tick's target
    await click(row("Adéla Nováková").querySelector<HTMLElement>("th label"));

    expect(arrive).toHaveBeenCalledWith("cup", "reg:1");
    expect(arrive).toHaveBeenCalledTimes(1);
  });

  it("names the disciplines entered and those unpaid", async () => {
    answer(desk);
    await render(<CheckinTab slug="cup" />);

    const cells = [...row("Adéla Nováková").querySelectorAll("td")].map((td) => td.textContent);
    expect(cells.slice(-2)).toEqual(["Longsword, Sabre", "Ne (Longsword)"]);
    expect(row("Boris Zeman").lastElementChild?.textContent).toBe("Ano");
  });

  it("marks a member outside the lineup", async () => {
    const [first, ...rest] = teams.persons;
    if (first === undefined) throw new Error("the fixture has persons");
    const out = { ...first, entries: first.entries.map((e) => ({ ...e, fielded: false })) };
    answer({ ...teams, persons: [out, ...rest] });
    await render(<CheckinTab slug="cup" />);

    expect(row(first.name).textContent).toContain(t("floor.checkin.outsideLineup"));
  });

  it("switches the order from its heading, which says so", async () => {
    answer({ ...desk, persons: [personOf("Eva Malá"), personOf("Zoe Adam")] });
    await render(<CheckinTab slug="cup" />);
    const heading = host?.querySelector<HTMLElement>(".sort-header");
    expect(heading?.textContent).toBe(t("floor.checkin.bySurname"));
    expect(names()).toEqual(["Zoe Adam", "Eva Malá"]);

    await click(heading);
    expect(heading?.textContent).toBe(t("floor.checkin.byFirst"));
    expect(names()).toEqual(["Eva Malá", "Zoe Adam"]);

    await click(heading);
    expect(names()).toEqual(["Zoe Adam", "Eva Malá"]);
  });

  it("keeps a row ticked under the filter until the filter changes", async () => {
    const poll = answer(desk);
    vi.spyOn(checkinApi, "arrive").mockResolvedValue(undefined);
    await render(<CheckinTab slug="cup" />);
    const filter = host?.querySelector<HTMLInputElement>(".desk-tools input[type=checkbox]");
    await click(filter);
    expect(names()).toEqual(["Adéla Nováková"]);

    poll.mockResolvedValue({
      ...desk,
      persons: desk.persons.map((person) => ({ ...person, arrived: true })),
    });
    await click(row("Adéla Nováková").querySelector<HTMLElement>("input"));
    expect(names()).toEqual(["Adéla Nováková"]);

    await click(filter);
    await click(filter);
    expect(host?.textContent).toContain(t("floor.checkin.nobody"));
  });

  it("states its fencers and no gate", async () => {
    answer(teams);
    await render(<CheckinTab slug="cup" />);
    expect(panel()).toContain(`${t("floor.checkin.fencersLabel")}3 / 7`);
    expect(panel()).not.toContain(t("floor.checkin.teamsLabel"));
    expect(host?.querySelector("aside.rail button")).toBeNull();
  });

  it("leads the strip also where there is one discipline", async () => {
    answer(teams);
    await render(<CheckinTab slug="cup" />);
    const strip = [...(host?.querySelectorAll(".floor-strip [role=tab]") ?? [])];
    expect(strip.map((tab) => tab.textContent)).toEqual([t("floor.ops.all"), "TS"]);
    expect(strip[0]?.getAttribute("aria-selected")).toBe("true");
  });
});

describe("an individual discipline", () => {
  it("lists its entrants alone, with a withdrawal for whoever has arrived", async () => {
    answer(desk);
    const withdraw = vi.spyOn(checkinApi, "withdraw").mockResolvedValue(undefined);
    await render(<CheckinTab slug="cup" discipline="SB" />);

    expect(names()).toEqual(["Adéla Nováková", "Boris Zeman"]);
    expect(host?.querySelectorAll("input[type=checkbox]")).toHaveLength(0);
    expect(actions("Adéla Nováková")).toEqual([]);
    expect(row("Adéla Nováková").className).toBe("desk-out");
    expect(actions("Boris Zeman")).toEqual([t("floor.checkin.withdraw")]);
    // where the italics come from, and the way to the ticks
    const link = [...(host?.querySelectorAll("a") ?? [])].find(
      (a) => a.textContent === t("floor.checkin.toEverybody"),
    );
    expect(link?.getAttribute("href")).toBe("/organizer/cup/floor/checkin");

    await click(row("Boris Zeman").querySelector("button"));
    expect(withdraw).toHaveBeenCalledWith("cup", "reg:2@2");
  });

  it("offers the undo to a withdrawn entrant, arrived or not", async () => {
    answer({
      ...desk,
      persons: desk.persons.map((person) => ({
        ...person,
        entries: person.entries.map((e) => ({ ...e, withdrawn: true, enters: false })),
      })),
    });
    const undo = vi.spyOn(checkinApi, "undoWithdrawal").mockResolvedValue(undefined);
    await render(<CheckinTab slug="cup" discipline="LS" />);

    expect(names()).toEqual(["Adéla Nováková"]);
    expect(row("Adéla Nováková").className).toBe("row-deleted");
    expect(actions("Adéla Nováková")).toEqual([t("floor.checkin.undoWithdraw")]);
    await click(row("Adéla Nováková").querySelector("button"));
    expect(undo).toHaveBeenCalledWith("cup", "reg:1@1");
  });

  it("offers nothing on a row once closed, and states N with its unit", async () => {
    answer(withDiscipline(desk, 2, { closed: true, n: 29 }));
    await render(<CheckinTab slug="cup" discipline="SB" />);

    expect(host?.querySelectorAll(".floor-desk tbody button")).toHaveLength(0);
    expect(panel()).toContain(t("floor.checkin.closedAt", { n: "29 šermířů" }));
    expect(panel()).toContain(t("floor.checkin.reopen"));
  });

  it("states the close gate's impact before confirming", async () => {
    answer(desk);
    vi.spyOn(checkinApi, "impact").mockResolvedValue({
      n: 29,
      n_pool: 29,
      feasible: true,
      k: 5,
      sizes: [6, 5],
      published_k: 6,
      range: null,
      day: "2099-12-05",
      end_change: -25,
    });
    await render(<CheckinTab slug="cup" discipline="SB" />);
    expect(panel()).toContain(`${t("floor.checkin.fencersLabel")}1 / 2`);
    expect(panel()).not.toContain(t("floor.checkin.teamsLabel"));

    // the gate is the tab's operation, in its panel, not in the list
    await click(host?.querySelector<HTMLElement>("aside.rail button"));

    const text = host?.querySelector("dialog")?.textContent ?? "";
    expect(text).toContain("N = 29 šermířů");
    expect(text).toContain(t("floor.checkin.impact.poolsInstead", { k: 5, was: 6 }));
    expect(text).toContain(t("floor.checkin.impact.earlier", { count: 25 }));
  });
});

describe("a team discipline", () => {
  it("lists every team by name, its fencers beneath it", async () => {
    answer(teams);
    await render(<CheckinTab slug="cup" discipline="TS" />);

    expect(names()).toEqual([
      "KebuTeam",
      "Ota Bílý",
      "Iva Černá",
      "Jana Nová",
      "UbitaTeam",
      "Jan Cibulka",
      "Petr Dvořák",
      "Adam Gibson",
      "Eva Malá",
    ]);
    const present = row("UbitaTeam").querySelector(".desk-standing")?.textContent;
    expect(present).toBe(`3 / 4, ${t("floor.checkin.teamPresent")}`);
    expect(row("Petr Dvořák").className).toBe("desk-out");
    expect(row("Adam Gibson").className).toBe("");
    const absent = row("KebuTeam").querySelector(".desk-standing")?.textContent;
    expect(absent).toBe(`0 / 3, ${t("floor.checkin.teamShort", { count: 3 })}`);
    expect(row("KebuTeam").className).toContain("desk-out");
  });

  it("withdraws the team, from the team's row alone", async () => {
    answer(teams);
    const withdraw = vi.spyOn(checkinApi, "withdraw").mockResolvedValue(undefined);
    await render(<CheckinTab slug="cup" discipline="TS" />);

    expect(host?.querySelectorAll(".floor-desk tbody button")).toHaveLength(1);
    expect(host?.querySelectorAll("input[type=checkbox]")).toHaveLength(0);
    await click(row("UbitaTeam").querySelector("button"));
    expect(withdraw).toHaveBeenCalledWith("cup", "team:UbitaTeam");
  });

  it("is searched by a fencer, who brings the whole team", async () => {
    answer(teams);
    await render(<CheckinTab slug="cup" discipline="TS" />);
    await type("gibson");
    expect(names()).toHaveLength(5);
    await type("nikdo takový");
    expect(host?.textContent).toContain(t("floor.checkin.nobody"));
  });

  it("counts teams and fencers apart, in the panel and before closing", async () => {
    answer(teams);
    vi.spyOn(checkinApi, "impact").mockResolvedValue({
      n: 17,
      n_pool: 62,
      feasible: true,
      k: 10,
      sizes: [7, 6],
      published_k: null,
      range: null,
      day: null,
      end_change: null,
    });
    await render(<CheckinTab slug="cup" discipline="TS" />);
    expect(panel()).toContain(`${t("floor.checkin.teamsLabel")}1 / 2`);
    expect(panel()).toContain(`${t("floor.checkin.fencersLabel")}3 / 7`);
    expect(panel()).toContain(t("floor.checkin.presentFrom", { count: 3 }));

    await click(host?.querySelector<HTMLElement>("aside.rail button"));
    expect(host?.querySelector("dialog")?.textContent).toContain("N = 17 týmů (62 šermířů)");
  });
});

describe("the overview", () => {
  it("states each step in words and links cells and waiting items to their step", async () => {
    vi.spyOn(checkinApi, "today").mockResolvedValue(today);
    await render(<TodayTab slug="cup" />);

    const sabre = [...(host?.querySelectorAll("tbody tr") ?? [])][0];
    const links = [...(sabre?.querySelectorAll("a") ?? [])];
    expect(links[0]?.textContent).toBe(t("floor.today.state.closed"));
    expect(links[1]?.getAttribute("href")).toBe("/organizer/cup/floor/pools/SB");
    const waiting = host?.querySelector(".rail-card a");
    expect(waiting?.getAttribute("href")).toBe("/organizer/cup/floor/checkin/LS");
  });

  it.each([
    ["waiting", "pools"],
    ["taken_over", "pools"],
    ["running", "pool-results"],
    ["complete", "ranking"],
    ["closed", "ranking"],
  ])("leads from %s pools to %s", async (state, tab) => {
    const [row] = today.rows;
    if (row === undefined) throw new Error("no row");
    vi.spyOn(checkinApi, "today").mockResolvedValue({
      ...today,
      rows: [{ ...row, steps: { ...row.steps, pools: state } }],
    });
    await render(<TodayTab slug="cup" />);

    expect(host?.querySelectorAll("tbody a")[1]?.getAttribute("href")).toBe(
      `/organizer/cup/floor/${tab}/${row.slug}`,
    );
  });

  it("refreshes every fifteen seconds and says when it last succeeded", async () => {
    vi.useFakeTimers();
    const fetch = vi
      .spyOn(checkinApi, "today")
      .mockResolvedValueOnce(today)
      .mockRejectedValueOnce(new Error("offline"));
    await render(<TodayTab slug="cup" />);
    expect(fetch).toHaveBeenCalledTimes(1);

    await act(async () => {
      vi.advanceTimersByTime(POLL_MS);
    });
    await settle();

    expect(fetch).toHaveBeenCalledTimes(2);
    // the last data stays, and the failure is stated in words
    expect(host?.querySelector("tbody")).not.toBeNull();
    expect(host?.textContent).toContain(t("floor.today.stale", { time: "" }).split(";")[0] ?? "");
  });
});

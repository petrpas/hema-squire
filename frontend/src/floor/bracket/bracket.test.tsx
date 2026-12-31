// @vitest-environment jsdom
import { act } from "react";
import { createRoot, type Root } from "react-dom/client";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { ApiError } from "../../api";
import i18n from "../../i18n";
import { type BracketView, bracketApi, type FloorSetup, floorApi } from "../floorApi";
import { poolsSetup } from "../pools/poolsFixture";
import { POLL_MS } from "../usePolled";
import BracketTab from "./BracketTab";
import {
  confirmedView,
  matchAt,
  NAME,
  playedTo,
  proposalView,
  recorded,
  won,
} from "./bracketFixture";

// The bracket as a tree, its results typed into it, and its panel (spec
// floor-bracket).

(globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true;

const t = i18n.getFixedT("cs");

let host: HTMLElement | null = null;
let root: Root | null = null;

async function settle() {
  for (let i = 0; i < 8; i++) {
    await act(async () => {
      await Promise.resolve();
    });
  }
}

const setup: FloorSetup = {
  ...poolsSetup,
  formats: [
    {
      discipline_id: 2,
      points_elim: 7,
      points_final: 10,
      points_team_bout: null,
      takes_pools_from: null,
    },
    { discipline_id: 3, points_elim: null, points_team_bout: 5, takes_pools_from: null },
  ] as FloorSetup["formats"],
};

/** Opens the tab over a bracket that records what it is sent. */
async function open(first: BracketView, discipline = "LS") {
  const server = { view: first };
  vi.spyOn(floorApi, "setup").mockResolvedValue(setup);
  const read = vi.spyOn(bracketApi, "view").mockImplementation(async () => server.view);
  const record = vi
    .spyOn(bracketApi, "record")
    .mockImplementation(async (_slug, _discipline, bout, { version: _, ...result }) => {
      server.view = recorded(server.view, bout, result);
      return server.view;
    });
  host = document.createElement("div");
  document.body.append(host);
  root = createRoot(host);
  act(() =>
    root?.render(
      <MemoryRouter>
        <BracketTab slug="cup" discipline={discipline} />
      </MemoryRouter>,
    ),
  );
  await settle();
  return { server, read, record };
}

beforeEach(() => void i18n.changeLanguage("cs"));

afterEach(() => {
  act(() => root?.unmount());
  host?.remove();
  host = null;
  vi.useRealTimers();
  vi.restoreAllMocks();
});

function card(round: number, position: number): HTMLElement {
  const found = host?.querySelector<HTMLElement>(`[data-match="${round}:${position}"]`);
  if (!found) throw new Error(`no card ${round}:${position}`);
  return found;
}
const cards = () => [...(host?.querySelectorAll<HTMLElement>("[data-match]") ?? [])];
const sides = (round: number, position: number) =>
  [...card(round, position).querySelectorAll(".floor-side-name")].map((s) => s.textContent);
const panel = () => host?.querySelector("aside");

function part<E extends HTMLElement>(round: number, position: number, name: string): E {
  const found = card(round, position).querySelector<E>(`[data-part="${name}"]`);
  if (!found) throw new Error(`no ${name} at ${round}:${position}`);
  return found;
}
const score = (round: number, position: number, side: "a" | "b") =>
  part<HTMLInputElement>(round, position, side);
function arrow(round: number, position: number, side: "a" | "b"): HTMLButtonElement {
  const found = part(round, position, `arrow-${side}`).querySelector("button");
  if (!found) throw new Error("no arrow");
  return found;
}
function named(within: Element | null | undefined, label: string): HTMLButtonElement {
  const found = [...(within?.querySelectorAll("button") ?? [])].find(
    (b) => b.textContent === label,
  );
  if (!found) throw new Error(`no button ${label}`);
  return found;
}

function type(element: HTMLInputElement | HTMLSelectElement, value: string) {
  const proto =
    element instanceof HTMLSelectElement ? HTMLSelectElement.prototype : HTMLInputElement.prototype;
  act(() => {
    Object.getOwnPropertyDescriptor(proto, "value")?.set?.call(element, value);
    const event = element instanceof HTMLSelectElement ? "change" : "input";
    element.dispatchEvent(new Event(event, { bubbles: true }));
  });
}

async function press(element: HTMLElement, key = "Enter") {
  act(() => {
    element.focus();
    element.dispatchEvent(new KeyboardEvent("keydown", { key, bubbles: true, cancelable: true }));
  });
  await settle();
}

async function click(element: HTMLElement) {
  act(() => element.click());
  await settle();
}

/** The scores typed and saved by Enter. */
async function enter(round: number, position: number, a: string, b: string) {
  type(score(round, position, "a"), a);
  type(score(round, position, "b"), b);
  await press(score(round, position, "b"));
}

const focused = () =>
  document.activeElement?.closest("[data-match]")?.getAttribute("data-match") ?? null;
const said = (round: number, position: number) =>
  card(round, position).querySelector('[role="alert"]')?.textContent ?? null;

describe("the tree", () => {
  it("draws every bout from the start, each side naming the bout it waits for", async () => {
    await open(confirmedView(16));

    expect(cards()).toHaveLength(16);
    expect(sides(1, 1)).toEqual(["vítěz OF 3", "vítěz OF 4"]);
    expect(sides(3, 1)).toEqual(["poražený SF 1", "poražený SF 2"]);
    expect(card(0, 2).textContent).toContain(t("floor.pools.piste", { name: "A" }));
    // what can be recorded has fields, what waits has none
    expect(card(0, 2).classList).toContain("open");
    expect(card(0, 2).querySelectorAll("input")).toHaveLength(2);
    expect(card(1, 1).classList).toContain("waiting");
    expect(card(1, 1).querySelector("input")).toBeNull();
  });

  it("leaves byes out, their fencers standing in the second round", async () => {
    await open(confirmedView(20));

    const first = cards().filter((c) => c.dataset.match?.startsWith("0:"));
    expect(first).toHaveLength(4);
    const second = Array.from({ length: 8 }, (_, i) => sides(1, i)).flat();
    for (let seed = 1; seed <= 12; seed++) expect(second).toContain(NAME(seed));
  });

  it("stands the same in a proposal, with nothing to record", async () => {
    const places = () => cards().map((c) => [c.dataset.match, c.parentElement?.style.gridRow]);
    await open(proposalView(20));
    const proposed = places();
    expect(host?.querySelector(".floor-tree input, .floor-tree button")).toBeNull();

    act(() => root?.unmount());
    host?.remove();
    await open(confirmedView(20));

    expect(places()).toEqual(proposed);
  });

  it("tells the winner from the other side", async () => {
    await open(playedTo(confirmedView(4), 2));

    expect(card(0, 0).classList).toContain("recorded");
    expect(arrow(0, 0, "a").getAttribute("aria-pressed")).toBe("true");
    expect(arrow(0, 0, "b").getAttribute("aria-pressed")).toBe("false");
  });
});

describe("a result typed into the tree", () => {
  it("is saved by Enter with the higher score winning, and goes on to the next", async () => {
    const { record } = await open(confirmedView(16));

    await enter(0, 1, "7", "4");

    expect(record).toHaveBeenCalledWith("cup", 2, 101, { ...won, version: 0 });
    expect(sides(1, 0)[1]).toBe(NAME(8));
    expect(focused()).toBe("0:2");
    expect(document.activeElement).toBe(score(0, 2, "a"));
  });

  it("needs no score where the arrow says who advances", async () => {
    const { record } = await open(confirmedView(16));
    const [name] = card(0, 0).querySelectorAll<HTMLElement>(".floor-side-name");

    if (name) await click(name);
    expect(record).not.toHaveBeenCalled();
    await click(arrow(0, 0, "b"));

    expect(record).toHaveBeenCalledWith("cup", 2, 100, {
      score_a: null,
      score_b: null,
      outcome_a: "loss",
      outcome_b: "win",
      note: null,
      version: 0,
    });
    expect(score(0, 0, "a").value).toBe("");
    expect(sides(1, 0)[0]).toBe(NAME(16));
  });

  it("asks for the winner of an equal score", async () => {
    const { record } = await open(confirmedView(16));

    await enter(0, 0, "5", "5");
    expect(record).not.toHaveBeenCalled();
    expect(document.activeElement).toBe(arrow(0, 0, "a"));
    await press(arrow(0, 0, "a"), "ArrowDown");
    expect(document.activeElement).toBe(arrow(0, 0, "b"));
    await click(arrow(0, 0, "b"));

    expect(record.mock.calls[0]?.[3]).toMatchObject({ score_a: 5, score_b: 5, outcome_b: "win" });
    // the winner has no more points than the other
    expect(card(0, 0).querySelector(".note-marker-unusual")).not.toBeNull();
    expect(focused()).toBe("0:1");
  });

  it("asks for the other score where only one is typed", async () => {
    const { record } = await open(confirmedView(16));

    type(score(0, 0, "a"), "5");
    await press(score(0, 0, "a"));
    expect(said(0, 0)).toBe(t("floor.bracket.asks.score"));
    expect(document.activeElement).toBe(score(0, 0, "b"));
    await click(arrow(0, 0, "a"));

    expect(record).not.toHaveBeenCalled();
  });

  it("does nothing on Enter over what is recorded already", async () => {
    const { record } = await open(recorded(confirmedView(16), 100));

    await press(score(0, 0, "a"));

    expect(record).not.toHaveBeenCalled();
  });

  it("keeps the winner of a bout whose note alone changed", async () => {
    const against = { ...won, outcome_a: "loss", outcome_b: "win" } as const;
    const { record } = await open(recorded(confirmedView(16), 100, against));

    await click(named(card(0, 0), t("floor.bracket.exceptions")));
    type(part<HTMLInputElement>(0, 0, "note"), "zranění");
    await press(part(0, 0, "note"));

    expect(record.mock.calls[0]?.[3]).toEqual({ ...against, note: "zranění", version: 1 });
  });

  it("records who did not turn up, with a note and no score", async () => {
    const { record } = await open(confirmedView(16));
    await click(named(card(0, 0), t("floor.bracket.exceptions")));
    const who = card(0, 0).querySelector("select");
    if (who) type(who, "a");

    await press(part(0, 0, "note"));
    expect(said(0, 0)).toBe(t("floor.bracket.asks.note"));
    type(part<HTMLInputElement>(0, 0, "note"), "zranění");
    await press(part(0, 0, "note"));

    expect(record.mock.calls).toHaveLength(1);
    expect(record.mock.calls[0]?.[3]).toEqual({
      score_a: null,
      score_b: null,
      outcome_a: "no",
      outcome_b: "win",
      note: "zranění",
      version: 0,
    });
    expect(card(0, 0).textContent).toContain(t("floor.bracket.absent"));
  });

  it("marks a bout that ended off its target, the final by its own", async () => {
    const semis = recorded(confirmedView(4, false), 100, { ...won, score_a: 6 });
    await open(recorded(recorded(semis, 101), 200, { ...won, score_a: 10 }));

    const marked = (round: number, position: number) =>
      card(round, position).querySelector(".note-marker-unusual") !== null;
    expect([marked(0, 0), marked(0, 1), marked(1, 0)]).toEqual([true, false, false]);
  });

  it("marks no team match under its target, only one won against the score", async () => {
    const short = recorded(confirmedView(4, false), 100, { ...won, score_a: 12, score_b: 9 });
    await open(recorded(short, 101, { ...won, score_a: 4, score_b: 6 }), "LT");

    expect(card(0, 0).querySelector(".note-marker-unusual")).toBeNull();
    expect(card(0, 1).querySelector(".note-marker-unusual")).not.toBeNull();
  });

  it("is deleted, and its winner leaves the next round", async () => {
    const before = confirmedView(16);
    const { server } = await open(recorded(before, 100));
    const remove = vi.spyOn(bracketApi, "deleteResult").mockImplementation(async () => {
      server.view = before;
      return before;
    });
    expect(sides(1, 0)[0]).toBe(NAME(1));

    await click(named(card(0, 0), t("floor.bracket.delete")));

    expect(remove).toHaveBeenCalledWith("cup", 2, 100, 1);
    expect(sides(1, 0)[0]).toBe("vítěz OF 1");
    expect(card(0, 0).classList).toContain("open");
  });

  it("states a refusal at its bout, naming the one that stands in the way", async () => {
    await open(playedTo(confirmedView(16), 2));
    vi.spyOn(bracketApi, "record").mockRejectedValue(
      new ApiError(409, { reason: "next_recorded", items: ["r2:1"] }),
    );

    await click(arrow(0, 0, "b"));

    expect(said(0, 0)).toBe(t("floor.bracket.refusals.next_recorded", { bouts: "Čtvrtfinále 1" }));
  });

  it("takes a score typed right after a refusal, while the bracket is read again", async () => {
    const { read, record } = await open(playedTo(confirmedView(16), 2));
    record.mockRejectedValueOnce(new ApiError(409, { reason: "next_recorded", items: ["r2:1"] }));
    const answer = read.getMockImplementation();
    let release = () => {};
    read.mockImplementationOnce(async (...asked) => {
      await new Promise<void>((resolve) => {
        release = resolve;
      });
      return (await answer?.(...asked)) as BracketView;
    });

    await click(arrow(0, 0, "b"));
    type(score(0, 0, "a"), "9");
    await press(score(0, 0, "a"));
    release();
    await settle();

    expect(record).toHaveBeenCalledTimes(2);
    expect(record.mock.calls[1]?.[3]).toMatchObject({ score_a: 9, score_b: 4, outcome_a: "win" });
    expect(said(0, 0)).toBeNull();
    expect(card(0, 0).textContent).not.toContain(t("floor.poolResults.unsaved"));
  });

  it("gives way to the fencers of a bout that changed meanwhile", async () => {
    const { server } = await open(playedTo(confirmedView(8), 1));
    type(score(1, 0, "a"), "7");
    type(score(1, 0, "b"), "2");
    const other = { ...won, outcome_a: "loss", outcome_b: "win" } as const;
    server.view = recorded(confirmedView(8), 100, other);
    server.view = recorded(recorded(recorded(server.view, 101), 102), 103);
    const semi = matchAt(server.view, 1, 0);
    if (semi.bout) semi.bout.version = 5;
    vi.spyOn(bracketApi, "record").mockRejectedValue(new ApiError(409, "stale_version"));

    await press(score(1, 0, "b"));

    expect(said(1, 0)).toBe(t("floor.bracket.refusals.stale_version"));
    expect(sides(1, 0)).toEqual([NAME(8), NAME(4)]);
    expect(score(1, 0, "a").value).toBe("");
  });

  it("survives a refresh while it is typed, and is marked as unsaved", async () => {
    vi.useFakeTimers();
    const { server, read } = await open(confirmedView(16));
    type(score(0, 0, "a"), "5");
    server.view = recorded(server.view, 101);
    const reads = read.mock.calls.length;

    act(() => vi.advanceTimersByTime(POLL_MS));
    await settle();

    expect(read.mock.calls.length).toBeGreaterThan(reads);
    expect(score(0, 1, "a").value).toBe("7");
    expect(score(0, 0, "a").value).toBe("5");
    expect(card(0, 0).textContent).toContain(t("floor.poolResults.unsaved"));
  });
});

describe("where the entry goes on", () => {
  it("stays in its part of sixteen, and leaves it only when nothing waits there", async () => {
    await open(confirmedView(32));

    // the last bout of the second part, typed first
    await enter(0, 15, "7", "4");
    expect(focused()).toBe("0:8");
    for (let position = 8; position < 14; position++) await enter(0, position, "7", "4");
    expect(focused()).toBe("0:14");
    await enter(0, 14, "7", "4");
    // the next round of the same part, not the first part
    expect(focused()).toBe("1:4");
    for (const [round, position] of [
      [1, 4],
      [1, 5],
      [1, 6],
      [1, 7],
      [2, 2],
      [2, 3],
    ] as const) {
      await enter(round, position, "7", "4");
    }
    expect(focused()).toBe("3:1");
    await enter(3, 1, "7", "4");
    expect(focused()).toBe("0:0");
  });

  it("lets Tab go from score to score in the same order", async () => {
    await open(confirmedView(32));

    const stops = [
      ...(host?.querySelectorAll<HTMLElement>(
        ".floor-tree :is(input, button, select):not([tabindex='-1'])",
      ) ?? []),
    ];

    expect(stops.every((stop) => stop instanceof HTMLInputElement)).toBe(true);
    expect(stops.slice(0, 4)).toEqual([
      score(0, 0, "a"),
      score(0, 0, "b"),
      score(0, 1, "a"),
      score(0, 1, "b"),
    ]);
    // the first part's rounds stand before the second part
    const order = cards().map((c) => c.dataset.match);
    expect(order.indexOf("3:0")).toBeLessThan(order.indexOf("0:8"));
  });

  it("does not pull the hands back from another bout", async () => {
    const { server } = await open(confirmedView(16));
    let answer = () => {};
    vi.spyOn(bracketApi, "record").mockImplementation(
      () =>
        new Promise((resolve) => {
          answer = () => {
            server.view = recorded(server.view, 100);
            resolve(server.view);
          };
        }),
    );
    await enter(0, 0, "7", "4");
    act(() => score(0, 5, "a").focus());

    answer();
    await settle();

    expect(card(0, 0).classList).toContain("recorded");
    expect(focused()).toBe("0:5");
  });
});

describe("the panel", () => {
  it("confirms after saying how many advance and who has no place", async () => {
    const { server } = await open(proposalView(20, ["s20"]));
    const confirm = vi.spyOn(bracketApi, "confirm").mockImplementation(async () => {
      server.view = confirmedView(20);
    });

    await click(named(panel(), t("floor.bracket.confirm")));
    const dialog = host?.querySelector("dialog");
    expect(confirm).not.toHaveBeenCalled();
    expect(dialog?.textContent).toContain(t("floor.bracket.advancing", { count: 20 }));
    expect(dialog?.textContent).toContain(t("floor.bracket.places", { count: 32 }));
    expect(dialog?.textContent).toContain(t("floor.bracket.unplaced", { names: NAME(20) }));
    await click(named(dialog, t("floor.bracket.confirm")));

    expect(confirm).toHaveBeenCalledWith("cup", 2);
    expect(host?.querySelector(".floor-tree input")).not.toBeNull();
  });

  it("says that the advancement was confirmed meanwhile, over the confirmed bracket", async () => {
    const { server } = await open(proposalView(16));
    vi.spyOn(bracketApi, "confirm").mockImplementation(async () => {
      server.view = confirmedView(16);
      throw new ApiError(409, "bracket_confirmed");
    });

    await click(named(panel(), t("floor.bracket.confirm")));
    await click(named(host?.querySelector("dialog"), t("floor.bracket.confirm")));

    expect(panel()?.textContent).toContain(t("floor.bracket.refusals.bracket_confirmed"));
    expect(panel()?.textContent).toContain(t("floor.bracket.recorded", { done: 0, total: 16 }));
  });

  it("names the last bouts that are missing, and leads to them", async () => {
    let view = playedTo(confirmedView(16), 1);
    for (const position of [0, 1, 3]) view = recorded(view, 200 + position);
    await open(recorded(view, 300));

    expect(panel()?.textContent).toContain(t("floor.bracket.recorded", { done: 12, total: 16 }));
    const missing = [...(panel()?.querySelectorAll(".floor-bracket-missing button") ?? [])];
    expect(missing.map((b) => b.textContent)).toEqual([
      "Čtvrtfinále 3",
      "Semifinále 2",
      "Finále",
      "O 3. místo",
    ]);
    await click(named(panel(), "Čtvrtfinále 3"));
    expect(document.activeElement).toBe(score(1, 2, "a"));
    // one that waits for its fencers has no field yet
    await click(named(panel(), "Finále"));
    expect(document.activeElement).toBe(card(3, 0));
  });

  it("names nobody while many are missing, and offers reopening before a result", async () => {
    const reopen = vi
      .spyOn(bracketApi, "reopen")
      .mockRejectedValue(new ApiError(409, { reason: "results_recorded", items: ["r1:1"] }));
    await open(confirmedView(16));
    expect(panel()?.querySelector(".floor-bracket-missing")).toBeNull();

    await click(named(panel(), t("floor.bracket.reopen")));

    expect(reopen).toHaveBeenCalled();
    expect(panel()?.textContent).toContain(t("floor.bracket.refusals.results_recorded"));
  });

  it("leads on to the results once the bracket is closed", async () => {
    await open(playedTo(confirmedView(4), 2));

    expect(panel()?.textContent).toContain(t("floor.bracket.closed"));
    expect(panel()?.querySelector("a")?.getAttribute("href")).toContain("results/LS");
  });
});

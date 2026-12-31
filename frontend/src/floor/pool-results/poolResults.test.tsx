// @vitest-environment jsdom
import { act } from "react";
import { createRoot, type Root } from "react-dom/client";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { ApiError } from "../../api";
import i18n from "../../i18n";
import { type FloorSetup, floorApi, type PoolsView, poolsApi } from "../floorApi";
import { bout, NAMES, poolsSetup, poolsView, won } from "../pools/poolsFixture";
import { POLL_MS } from "../usePolled";
import PoolResultsTab from "./PoolResultsTab";

// Results are entered one pool at a time (spec floor-pools).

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
        <PoolResultsTab slug="cup" discipline={discipline} onChanged={changed} />
      </MemoryRouter>,
    ),
  );
  await settle();
  return read;
}

function field(label: string): HTMLInputElement {
  const found = host?.querySelector<HTMLInputElement>(`input[aria-label="${label}"]`);
  if (!found) throw new Error(`no field ${label}`);
  return found;
}
const score = (n: number, key: string) =>
  field(t("floor.poolResults.scoreOf", { n, name: NAMES[key] }));
const note = (n: number) => field(t("floor.poolResults.noteOf", { n }));

function type(element: HTMLInputElement, value: string) {
  const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value")?.set;
  act(() => {
    setter?.call(element, value);
    element.dispatchEvent(new Event("input", { bubbles: true }));
  });
}

const rowScores = (n: number) =>
  host?.querySelectorAll<HTMLInputElement>(`.floor-bout:nth-child(${n}) input[type="number"]`) ??
  [];

/** The first bout, Adéla against Boris. */
function typeFirst(a: string, b: string) {
  type(score(1, "a"), a);
  type(score(1, "b"), b);
}

const listed = () => [
  ...(host?.querySelectorAll<HTMLButtonElement>(".floor-entry-list button") ?? []),
];

/** Where a fencer's row meets their own column. */
const SELF = "\u2E3A";

/** A fencer's row of the table: the scores, then V, TS, TR and the index. */
function row(key: string): string[] {
  const found = [...(host?.querySelectorAll(".floor-score-sheet tbody tr") ?? [])].find(
    (tr) => tr.querySelector("th")?.textContent === NAMES[key],
  );
  return [...(found?.querySelectorAll("td") ?? [])].map((td) => td.textContent ?? "");
}

describe("the list of pools", () => {
  it("states each pool's piste and progress, and what is complete in words", async () => {
    await open(
      poolsView({}, [bout(10, "a", "b", won), bout(11, "b", "c", won), bout(12, "c", "a", won)]),
    );

    const [first, second] = listed().map((b) => b.textContent);
    expect(first).toContain(t("floor.pools.piste", { name: "A" }));
    expect(first).toContain(t("floor.poolResults.progress", { done: 3, total: 3 }));
    expect(first).toContain(t("floor.poolResults.complete"));
    expect(second).toContain(t("floor.poolResults.progress", { done: 0, total: 3 }));
    expect(second).not.toContain(t("floor.poolResults.complete"));
    expect(host?.querySelector("aside")?.textContent).toContain(
      t("floor.poolResults.completePools", { done: 1, total: 2 }),
    );
  });

  it("does not wait for the missing bouts of someone who does not continue", async () => {
    await open(
      poolsView({ stopped: ["c"] }, [
        bout(10, "a", "b", won),
        bout(11, "b", "c"),
        bout(12, "c", "a"),
      ]),
    );

    expect(listed()[0]?.textContent).toContain(t("floor.poolResults.complete"));
  });
});

describe("typed scores", () => {
  it("survive opening another pool, which is marked as unsaved meanwhile", async () => {
    await open(poolsView());
    typeFirst("5", "2");

    await click(listed()[1]);
    expect(score(1, "d").value).toBe("");
    expect(listed()[0]?.textContent).toContain(t("floor.poolResults.unsaved"));
    expect(listed()[1]?.textContent).not.toContain(t("floor.poolResults.unsaved"));

    await click(listed()[0]);
    expect([score(1, "a").value, score(1, "b").value]).toEqual(["5", "2"]);
  });

  it("survive a refresh that brings another result of the same bout", async () => {
    vi.useFakeTimers();
    const read = await open(poolsView());
    typeFirst("5", "2");
    read.mockResolvedValue(
      poolsView({}, [bout(10, "a", "b", won), bout(11, "b", "c", won), bout(12, "c", "a")]),
    );

    await act(async () => {
      vi.advanceTimersByTime(POLL_MS);
    });
    await settle();

    expect(score(1, "b").value).toBe("2");
    // a bout nobody is editing follows the refresh
    expect(score(2, "b").value).toBe("5");
  });

  it("move the table before anything is saved", async () => {
    await open(poolsView({}, [bout(10, "a", "b"), bout(11, "b", "c", won), bout(12, "c", "a")]));
    expect(row("b")).toEqual(["", SELF, "5", "1", "5", "3", "2"]);

    typeFirst("4", "1");
    type(score(3, "c"), "2");
    type(score(3, "a"), "2");

    // a draw is nobody's victory
    expect(row("a")).toEqual([SELF, "4", "2", "1", "6", "3", "3"]);
    expect(row("b")).toEqual(["1", SELF, "5", "1", "6", "7", "-1"]);
    expect(row("c")).toEqual(["2", "3", SELF, "0", "5", "7", "-2"]);
  });

  it("are given up when someone recorded the bout meanwhile, and theirs is shown", async () => {
    const read = await open(poolsView());
    typeFirst("5", "2");
    type(score(2, "b"), "1");
    type(score(2, "c"), "5");
    vi.spyOn(poolsApi, "transcribe").mockRejectedValue(new ApiError(409, "stale_version"));
    read.mockResolvedValue(
      poolsView({}, [bout(10, "a", "b", won), bout(11, "b", "c"), bout(12, "c", "a")]),
    );

    await click(button(t("floor.pools.saveSheet", { count: 2 })));

    expect(host?.querySelector("[role=alert]")?.textContent).toBe(
      t("floor.pools.refusals.stale_version"),
    );
    expect(score(1, "b").value).toBe("3");
    // the bout nobody else touched keeps what was typed
    expect(score(2, "c").value).toBe("5");
  });
});

describe("an unusual score", () => {
  const mark = () =>
    host?.querySelector<HTMLButtonElement>(`button[aria-label="${t("marker.unusual")}"]`);
  const formats = [{ discipline_id: 2, points_pool: 5 }] as FloorSetup["formats"];

  it("is marked unless the winner alone reached the point target", async () => {
    await open(poolsView(), { ...poolsSetup, formats });

    typeFirst("5", "");
    expect(mark()).toBeNull();
    for (const [a, b] of [
      ["6", "3"],
      ["2", "3"],
      ["5", "5"],
    ] as const) {
      typeFirst(a, b);
      expect(mark()).not.toBeNull();
    }
    // the reason is told when asked for, and Tab passes the mark by
    expect(mark()?.tabIndex).toBe(-1);
    const reason = t("floor.poolResults.unusual", { target: 5 });
    expect(host?.textContent).not.toContain(reason);
    await click(mark());
    expect(host?.textContent).toContain(reason);

    typeFirst("0", "5");
    expect(mark()).toBeNull();
  });

  it("is not told where the format states no point target", async () => {
    await open(poolsView());
    typeFirst("6", "3");
    expect(mark()).toBeNull();
  });
});

it("lets Tab go from score to score, and then to saving", async () => {
  await open(poolsView());
  typeFirst("5", "3");

  const stops = [
    ...(host?.querySelectorAll<HTMLElement>(
      ".floor-entry-bouts input, .floor-entry-bouts button",
    ) ?? []),
  ].filter((element) => element.tabIndex >= 0);
  expect(stops).toEqual([
    ...[1, 2, 3].flatMap((n) => [...rowScores(n)]),
    button(t("floor.pools.saveSheet", { count: 1 })),
  ]);
});

describe("saving", () => {
  it("records a whole paper sheet at once", async () => {
    const transcribe = vi.spyOn(poolsApi, "transcribe").mockResolvedValue(undefined);
    await open(poolsView());
    typeFirst("5", "3");
    type(score(2, "b"), "2");
    type(score(2, "c"), "5");

    await click(button(t("floor.pools.saveSheet", { count: 2 })));

    const shared = { note: null, version: 0 };
    expect(transcribe).toHaveBeenCalledWith("cup", 2, [
      { id: 10, score_a: 5, score_b: 3, outcome_a: "win", outcome_b: "loss", ...shared },
      { id: 11, score_a: 2, score_b: 5, outcome_a: "loss", outcome_b: "win", ...shared },
    ]);
    // the badge of Pořadí may now be due
    expect(changed).toHaveBeenCalled();
    expect(listed()[0]?.textContent).not.toContain(t("floor.poolResults.unsaved"));
  });

  it("records a bout not fenced without scores, with its note", async () => {
    const record = vi.spyOn(poolsApi, "record").mockResolvedValue(undefined);
    await open(poolsView());
    type(score(1, "a"), "3");
    await click(host?.querySelector<HTMLInputElement>(".floor-bout-none input"));
    type(note(1), "zranění");

    expect([score(1, "a").value, score(1, "a").disabled]).toEqual(["", true]);
    expect(row("a")[1]).toBe("–");
    await click(button(t("floor.setup.save")));

    expect(record).toHaveBeenCalledWith("cup", 10, {
      score_a: 0,
      score_b: 0,
      outcome_a: "no",
      outcome_b: "no",
      note: "zranění",
      version: 0,
    });
  });

  it("offers nothing to change once the pools are closed", async () => {
    await open(poolsView({ state: "closed" }));

    const fields = [...(host?.querySelectorAll<HTMLInputElement>(".floor-bouts input") ?? [])];
    expect(fields.length).toBeGreaterThan(0);
    expect(fields.every((f) => f.disabled)).toBe(true);
  });
});

it("has nothing to record before the announcement, and links to the draw", async () => {
  await open(poolsView({ state: "waiting" }));

  expect(host?.textContent).toContain(t("floor.pools.notAnnounced"));
  expect(host?.querySelector(".floor-work p a")?.getAttribute("href")).toBe(
    "/organizer/cup/floor/pools/LS",
  );
});

// @vitest-environment jsdom
import { act } from "react";
import { createRoot, type Root } from "react-dom/client";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { ApiError } from "../../api";
import i18n from "../../i18n";
import { floorApi, type PoolsView, poolsApi, type TakenBy } from "../floorApi";
import * as pdf from "../pdf";
import { bout, poolsSetup, poolsView, won } from "../pools/poolsFixture";
import { POLL_MS } from "../usePolled";
import RankingTab from "./RankingTab";

// How many advance, as it is typed on `ranking` (spec floor-pools, How many
// advance can be changed until the pools are closed).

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

const WOMEN: TakenBy = {
  discipline_id: 7,
  name: "Longsword Women",
  advance: 8,
  most: 14,
  total: 14,
};

const done = (first: number, keys: string) =>
  [0, 1, 2].map((i) => bout(first + i, keys[i] ?? "", keys[(i + 1) % 3] ?? "", won));
const complete = (fields: Partial<PoolsView> = {}) =>
  poolsView({ state: "complete", most: 6, ...fields }, done(10, "abc"), done(20, "def"));

/** Opens the tab over a format that keeps what it is sent. */
async function open(view: PoolsView) {
  const server = { view };
  vi.spyOn(floorApi, "setup").mockResolvedValue(poolsSetup);
  vi.spyOn(poolsApi, "view").mockImplementation(async () => server.view);
  const set = vi.spyOn(poolsApi, "setAdvance").mockImplementation(async (_slug, id, advance) => {
    server.view =
      id === 2
        ? { ...server.view, advance }
        : {
            ...server.view,
            taken_by: server.view.taken_by?.map((one) =>
              one.discipline_id === id ? { ...one, advance } : one,
            ),
          };
  });
  host = document.createElement("div");
  document.body.append(host);
  root = createRoot(host);
  act(() =>
    root?.render(
      <MemoryRouter>
        <RankingTab slug="cup" discipline="LS" onChanged={() => {}} />
      </MemoryRouter>,
    ),
  );
  await settle();
  return { server, set };
}

beforeEach(() => void i18n.changeLanguage("cs"));

afterEach(() => {
  act(() => root?.unmount());
  host?.remove();
  host = null;
  vi.useRealTimers();
  vi.restoreAllMocks();
});

const panel = () => host?.querySelector("aside");
const dialog = () => host?.querySelector("dialog");

function field(name = "Longsword"): HTMLInputElement {
  const label = t("floor.ranking.advanceField", { name });
  const found = host?.querySelector<HTMLInputElement>(`input[aria-label="${label}"]`);
  if (!found) throw new Error(`no field of ${name}`);
  return found;
}

function type(text: string, element = field()) {
  act(() => {
    element.focus();
    Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value")?.set?.call(element, text);
    element.dispatchEvent(new Event("input", { bubbles: true }));
  });
}

async function enter(element = field()) {
  act(() => {
    element.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", bubbles: true }));
  });
  await settle();
}

/** A click, which takes the focus from the field first. */
async function click(label: string, within: Element | null | undefined = host) {
  const found = [...(within?.querySelectorAll("button") ?? [])].find(
    (b) => b.textContent === label,
  );
  if (!found) throw new Error(`no button ${label}`);
  act(() => found.focus());
  act(() => found.click());
  await settle();
}

/** Under which place the line stands. */
function line(): number {
  const rows = [...(host?.querySelectorAll(".floor-ranking tbody tr") ?? [])];
  return rows.findIndex((row) => row.className === "floor-cut");
}

const tooMany = (max: number) =>
  new ApiError(422, { errors: [{ field: "advance", code: "out_of_range", params: { max } }] });
const print = () => t("floor.ranking.print");
const closing = () => t("floor.pools.close");

describe("the field", () => {
  it("is filled in from the format, and left alone sends nothing", async () => {
    const { set } = await open(complete());
    const close = vi.spyOn(poolsApi, "close").mockResolvedValue(undefined);

    expect(field().value).toBe("4");
    expect(panel()?.textContent).toContain(t("floor.ranking.advanceAfter", { total: 6 }));
    type("4");
    await click(closing());
    await click(closing(), dialog());

    expect(set).not.toHaveBeenCalled();
    expect(close).toHaveBeenCalledWith("cup", 2);
  });

  it("is saved by Enter, and the line moves", async () => {
    const { set } = await open(complete());
    expect(line()).toBe(4);

    type("3");
    await enter();

    expect(set.mock.calls).toEqual([["cup", 2, 3]]);
    expect(line()).toBe(3);
    expect(field().value).toBe("3");
  });

  it("goes back to what holds when it is left empty", async () => {
    const { set } = await open(complete());

    type("");
    await enter();

    expect(set).not.toHaveBeenCalled();
    expect(field().value).toBe("4");
  });

  it("keeps the number being typed over a refresh", async () => {
    vi.useFakeTimers();
    const { server } = await open(complete());
    type("5");
    server.view = complete({ advance: 2 });

    act(() => vi.advanceTimersByTime(POLL_MS));
    await settle();

    expect(line()).toBe(2);
    expect(field().value).toBe("5");
  });

  it("states the bound where the number is refused", async () => {
    const { set } = await open(complete());
    set.mockRejectedValue(tooMany(5));

    type("6");
    await enter();

    expect(panel()?.querySelector("[role=alert]")?.textContent).toBe(
      t("floor.errors.out_of_range_max", { max: 5 }),
    );
    expect(field().value).toBe("6");
  });
});

describe("the number typed last", () => {
  it("is the one that prints", async () => {
    const { set } = await open(complete());
    const order: string[] = [];
    const keep = set.getMockImplementation();
    set.mockImplementation(async (...sent) => {
      await Promise.resolve();
      await keep?.(...sent);
      order.push("saved");
    });
    vi.spyOn(pdf, "openPdf").mockImplementation(async () => void order.push("printed"));

    type("3");
    await click(print());

    // leaving the field and the print both ask for the save, which is one
    expect(order).toEqual(["saved", "printed"]);
    expect(set).toHaveBeenCalledTimes(1);
  });

  it("neither prints nor closes where it is refused", async () => {
    const { set } = await open(complete());
    set.mockRejectedValue(tooMany(5));
    const opened = vi.spyOn(pdf, "openPdf").mockResolvedValue(undefined);

    type("6");
    await click(print());
    await click(closing());

    expect(opened).not.toHaveBeenCalled();
    expect(dialog()).toBeNull();
  });
});

describe("a discipline that takes the pools over", () => {
  it("has its own field, which changes its own count", async () => {
    const { set } = await open(complete({ taken_by: [WOMEN] }));
    expect(field("Longsword Women").value).toBe("8");
    expect([...(panel()?.querySelectorAll("h3") ?? [])].map((h) => h.textContent)).toEqual([
      "Longsword",
      "Longsword Women",
    ]);

    type("4", field("Longsword Women"));
    await enter(field("Longsword Women"));

    expect(set.mock.calls).toEqual([["cup", 7, 4]]);
    expect([field().value, field("Longsword Women").value]).toEqual(["4", "4"]);
    expect(line()).toBe(4);
  });

  it("is counted in the confirmation, by the number typed last", async () => {
    await open(complete({ taken_by: [WOMEN] }));

    type("6", field("Longsword Women"));
    await click(closing());

    const said = (name: string, count: number, total: number) =>
      t("floor.ranking.advanceOf", { name, count, total });
    expect(dialog()?.textContent).toContain(said("Longsword", 4, 6));
    expect(dialog()?.textContent).toContain(said("Longsword Women", 6, 14));
  });

  it("is stated without a field once the pools are closed", async () => {
    await open(complete({ state: "closed", taken_by: [WOMEN] }));

    expect(panel()?.querySelector("input")).toBeNull();
    expect(panel()?.textContent).toContain(
      t("floor.ranking.advanceOf", { name: "Longsword Women", count: 8, total: 14 }),
    );
  });
});

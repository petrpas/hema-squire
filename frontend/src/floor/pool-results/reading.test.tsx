// @vitest-environment jsdom
import { act } from "react";
import { createRoot, type Root } from "react-dom/client";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { ApiError } from "../../api";
import i18n from "../../i18n";
import {
  floorApi,
  type PoolBout,
  type PoolsView,
  poolsApi,
  type ReadBout,
  type SheetReading,
} from "../floorApi";
import { bout, poolsSetup, poolsView, won } from "../pools/poolsFixture";
import { POLL_MS } from "../usePolled";
import PoolResultsTab from "./PoolResultsTab";

// The organizer checks a reading before it is recorded (spec
// floor-sheet-photo).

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

beforeEach(() => void i18n.changeLanguage("cs"));

afterEach(() => {
  act(() => root?.unmount());
  host?.remove();
  host = null;
  vi.useRealTimers();
  vi.restoreAllMocks();
});

const readAs = (
  number: number,
  a: number | null,
  b: number | null,
  fields: Partial<ReadBout> = {},
): ReadBout => ({ number, score_a: a, score_b: b, note: null, doubts: [], ...fields });

const doubt = (code: ReadBout["doubts"][number]["code"], a: number | null = null, b = a) => ({
  code,
  score_a: a,
  score_b: b,
});

/** The first pool, its bouts 10 to 12, with a photo of its sheet. */
function photographed(reading: Partial<SheetReading>, first?: PoolBout[]): PoolsView {
  const view = poolsView({}, first);
  const pool = view.draw?.pools[0];
  if (pool === undefined) throw new Error("the fixture has no pool");
  pool.reading = {
    token: "t1",
    state: "ready",
    sent_at: "2099-12-05T10:00:00Z",
    bouts: [readAs(1, 5, 3), readAs(2, 1, 5), readAs(3, 4, 5)],
    ...reading,
  };
  return view;
}

async function open(view: PoolsView) {
  vi.spyOn(floorApi, "setup").mockResolvedValue(poolsSetup);
  const read = vi.spyOn(poolsApi, "view").mockResolvedValue(view);
  host = document.createElement("div");
  document.body.append(host);
  root = createRoot(host);
  act(() =>
    root?.render(
      <MemoryRouter>
        <PoolResultsTab slug="cup" discipline="LS" onChanged={() => {}} />
      </MemoryRouter>,
    ),
  );
  await settle();
  return read;
}

const rows = () => [...(host?.querySelectorAll<HTMLElement>(".floor-bout") ?? [])];
const inputs = (n: number) => [
  ...(rows()[n - 1]?.querySelectorAll<HTMLInputElement>('input[type="number"]') ?? []),
];
const typed = (n: number) => inputs(n).map((input) => input.value);
const remark = (n: number) => rows()[n - 1]?.querySelector(".floor-bout-check")?.textContent;
const listed = (n: number) =>
  host?.querySelectorAll(".floor-entry-list button")[n - 1]?.textContent ?? "";

function type(n: number, side: 0 | 1, value: string) {
  const element = inputs(n)[side];
  const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value")?.set;
  act(() => {
    setter?.call(element, value);
    element?.dispatchEvent(new Event("input", { bubbles: true }));
  });
}

const button = (key: string) =>
  [...(host?.querySelectorAll("button") ?? [])].find((b) => b.textContent === t(key));

async function press(key: string) {
  const found = button(key);
  if (!found) throw new Error(`no button ${key}`);
  act(() => found.click());
  await settle();
}

async function refresh() {
  await act(async () => {
    vi.advanceTimersByTime(POLL_MS);
  });
  await settle();
}

const CONFIRM = "floor.poolResults.reading.confirm";
const DISCARD = "floor.poolResults.reading.discard";

describe("a pool whose photo was read", () => {
  it("opens filled in, marked in the list, with the doubts and their reasons", async () => {
    await open(
      photographed({
        bouts: [
          readAs(1, 5, 3, { doubts: [doubt("table", 5, 2)] }),
          readAs(2, null, 5, { note: "zranění", doubts: [doubt("missing"), doubt("names")] }),
          readAs(3, 4, 5),
        ],
      }),
    );

    expect([typed(1), typed(2), typed(3)]).toEqual([
      ["5", "3"],
      ["", "5"],
      ["4", "5"],
    ]);
    expect(remark(1)).toBe(t("floor.poolResults.doubts.table", { a: 5, b: 2 }));
    expect(remark(2)).toBe(
      `${t("floor.poolResults.doubts.missing")} ${t("floor.poolResults.doubts.names")}`,
    );
    expect(remark(3)).toBeUndefined();
    expect(listed(1)).toContain(t("floor.poolResults.toCheck"));
    // nothing was typed, so nothing would be lost
    expect(listed(1)).not.toContain(t("floor.poolResults.unsaved"));
    expect(listed(2)).not.toContain(t("floor.poolResults.toCheck"));
  });

  it("records every complete bout as corrected, and settles the reading", async () => {
    const save = vi.spyOn(poolsApi, "transcribe").mockResolvedValue(undefined);
    const read = await open(
      photographed({ bouts: [readAs(1, 1, 5), readAs(2, null, null), readAs(3, 4, 5)] }),
    );
    type(1, 0, "7");
    read.mockResolvedValue(poolsView());

    await press(CONFIRM);

    const shared = { note: null, version: 0 };
    expect(save).toHaveBeenCalledWith(
      "cup",
      2,
      [
        { id: 10, score_a: 7, score_b: 5, outcome_a: "win", outcome_b: "loss", ...shared },
        { id: 12, score_a: 4, score_b: 5, outcome_a: "loss", outcome_b: "win", ...shared },
      ],
      "t1",
    );
    // what was confirmed stays on the screen until it is read again
    expect([typed(1), typed(3)]).toEqual([
      ["7", "5"],
      ["4", "5"],
    ]);
    expect(button(CONFIRM)).toBeUndefined();
  });

  it("shows a recorded result beside a different one, which confirming replaces", async () => {
    await open(
      photographed({}, [
        bout(10, "a", "b", won),
        bout(11, "b", "c", { ...won, note: "karta" }),
        bout(12, "c", "a"),
      ]),
    );

    // the same result is nothing to compare
    expect(remark(1)).toBeUndefined();
    expect(typed(2)).toEqual(["1", "5"]);
    expect(remark(2)).toBe(t("floor.poolResults.recorded", { result: "5:3, karta" }));
  });

  it("keeps a recorded result where the photo gave no score", async () => {
    await open(
      photographed({ bouts: [readAs(1, 5, null), readAs(2, 1, 5), readAs(3, 4, 5)] }, [
        bout(10, "a", "b", won),
        bout(11, "b", "c"),
        bout(12, "c", "a"),
      ]),
    );

    expect(typed(1)).toEqual(["5", "3"]);
  });

  it("records nothing over a change made meanwhile, and shows the present state", async () => {
    const read = await open(photographed({}));
    type(2, 0, "2");
    vi.spyOn(poolsApi, "transcribe").mockRejectedValue(new ApiError(409, "stale_version"));
    read.mockResolvedValue(
      photographed({}, [bout(10, "a", "b"), bout(11, "b", "c", won), bout(12, "c", "a")]),
    );

    await press(CONFIRM);

    expect(host?.querySelector("[role=alert]")?.textContent).toBe(
      t("floor.pools.refusals.stale_version"),
    );
    expect(typed(2)).toEqual(["1", "5"]);
    expect(remark(2)).toBe(t("floor.poolResults.recorded", { result: "5:3" }));
  });

  it("is discarded without a trace in the results", async () => {
    const discard = vi.spyOn(poolsApi, "discardReading").mockResolvedValue(undefined);
    const read = await open(photographed({}));
    read.mockResolvedValue(poolsView());

    await press(DISCARD);

    expect(discard).toHaveBeenCalledWith("cup", 2, "t1");
    expect([typed(1), typed(2)]).toEqual([
      ["", ""],
      ["", ""],
    ]);
  });
});

it("scores typed by hand survive a reading that arrives", async () => {
  vi.useFakeTimers();
  const read = await open(photographed({ state: "reading", bouts: [] }));
  expect(listed(1)).toContain(t("floor.poolResults.beingRead"));
  type(1, 0, "2");
  type(1, 1, "5");
  read.mockResolvedValue(photographed({}));

  await refresh();

  expect(typed(1)).toEqual(["2", "5"]);
  // the bouts nobody touched are filled in
  expect(typed(2)).toEqual(["1", "5"]);
});

it("a photo that was not read says so, and leaves the form to the hand", async () => {
  const record = vi.spyOn(poolsApi, "record").mockResolvedValue(undefined);
  await open(photographed({ state: "failed", bouts: [] }));

  expect(listed(1)).toContain(t("floor.poolResults.notRead"));
  expect(listed(1)).not.toContain(t("floor.poolResults.toCheck"));
  expect(host?.textContent).toContain(t("floor.poolResults.reading.failed"));
  type(1, 0, "5");
  type(1, 1, "3");
  await press("floor.setup.save");
  expect(record).toHaveBeenCalled();
});

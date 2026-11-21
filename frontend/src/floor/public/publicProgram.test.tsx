// @vitest-environment jsdom
import { act } from "react";
import { createRoot, type Root } from "react-dom/client";
import { afterEach, describe, expect, it, vi } from "vitest";

import { publicFloorApi } from "../floorApi";
import { PublicProgram } from "./PublicProgram";

// The public Program (spec floor-public): the day's segments with their
// planned starts come first, ceremonies among them.

(globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true;

let host: HTMLElement | null = null;
let root: Root | null = null;

afterEach(() => {
  act(() => root?.unmount());
  host?.remove();
  host = null;
  vi.restoreAllMocks();
});

describe("the public program", () => {
  it("lists the day's segments, ceremonies included", async () => {
    vi.spyOn(publicFloorApi, "program").mockResolvedValue({
      segments: [
        { day: "2099-12-05", start: "09:00", name: "Zahájení" },
        { day: "2099-12-05", start: "09:30", name: "Skupiny" },
        { day: "2099-12-05", start: "15:40", name: "Vyhlášení šavle" },
      ],
      disciplines: [],
    });
    host = document.createElement("div");
    document.body.append(host);
    root = createRoot(host);
    act(() => root?.render(<PublicProgram slug="cup" />));
    await act(async () => {
      await Promise.resolve();
    });

    const rows = [...(host?.querySelectorAll("tbody tr") ?? [])].map((row) => row.textContent);
    expect(rows).toEqual(["09:00Zahájení", "09:30Skupiny", "15:40Vyhlášení šavle"]);
  });
});

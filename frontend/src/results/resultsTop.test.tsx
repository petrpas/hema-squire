// @vitest-environment jsdom
import { act } from "react";
import { createRoot } from "react-dom/client";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";

import { boardApi, type ResultEntry } from "../board/boardApi";
import ResultsTab from "./ResultsTab";

// The public results draw places 1 to 4 strong, place and name, as the
// printout prints them (spec board-publication).

(globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true;

const entry = (place: number, name: string): ResultEntry => ({
  place,
  name,
  club: null,
  nationality: null,
  country: null,
  hr_id: null,
  members: null,
});

afterEach(() => vi.restoreAllMocks());

describe("the public results' top places", () => {
  it("are places 1 to 4, shared places included, and no further", async () => {
    vi.spyOn(boardApi, "results").mockResolvedValue({
      disciplines: [
        {
          slug: "LS",
          name: "Longsword",
          team: false,
          standing: [
            entry(1, "Jan"),
            entry(2, "Petr"),
            entry(3, "Eva"),
            entry(4, "Ota"),
            entry(4, "Ivo"),
            entry(6, "Adam"),
          ],
        },
      ],
    });
    const host = document.createElement("div");
    document.body.append(host);
    const root = createRoot(host);

    await act(async () =>
      root.render(
        <MemoryRouter>
          <ResultsTab slug="cup" discipline="LS" />
        </MemoryRouter>,
      ),
    );

    const strong = [...host.querySelectorAll("tbody strong")].map((cell) => cell.textContent);
    expect(strong).toEqual(["1", "Jan", "2", "Petr", "3", "Eva", "4", "Ota", "4", "Ivo"]);
    act(() => root.unmount());
    host.remove();
  });
});

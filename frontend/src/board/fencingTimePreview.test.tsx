// @vitest-environment jsdom
import { act } from "react";
import { createRoot } from "react-dom/client";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import i18n from "../i18n";
import type { FencingTimeEvent } from "./boardApi";
import FencingTimePreview from "./FencingTimePreview";

// Choosing a Fencing Time file's event: what can be chosen, what cannot and
// why (spec board-sources, A Fencing Time file is loaded only through its
// preview).

(globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true;

function event(guid: string, reason: FencingTimeEvent["reason"] = null): FencingTimeEvent {
  return {
    guid,
    name: "",
    weapon: "Epee",
    gender: "Mixed",
    start: "2026-02-07T09:00:00",
    fencers: 42,
    reason,
    samples:
      reason === null
        ? [{ place: 1, name: `Winner of ${guid}`, club: "Dýka Test", nationality: "CZ" }]
        : [],
  };
}

let host: HTMLDivElement;
let unmount: () => void;
const onConfirm = vi.fn();

function mount(events: FencingTimeEvent[]) {
  const root = createRoot(host);
  act(() =>
    root.render(
      <FencingTimePreview
        fileName="epee.ftx4"
        discipline="Longsword"
        events={events}
        replacing={{ has_source: false, order_rules: 0, published: false }}
        error={null}
        busy={false}
        onConfirm={onConfirm}
        onClose={() => {}}
      />,
    ),
  );
  unmount = () => act(() => root.unmount());
}

const radio = (guid: string) => host.querySelector<HTMLInputElement>(`input[value="${guid}"]`)!;
const load = () => host.querySelector<HTMLButtonElement>(".btn-primary")!;

beforeEach(async () => {
  onConfirm.mockReset();
  await i18n.changeLanguage("en");
  host = document.createElement("div");
  document.body.append(host);
});

afterEach(() => {
  unmount();
  host.remove();
});

describe("the Fencing Time preview", () => {
  it("lists an event that cannot be loaded with its reason, and does not let it be chosen", () => {
    mount([event("done"), event("teams", "team"), event("running", "not_final")]);
    for (const [guid, reason] of [
      ["teams", "team"],
      ["running", "not_final"],
    ] as const) {
      expect(radio(guid).disabled).toBe(true);
      expect(radio(guid).closest("label")?.textContent).toContain(
        i18n.t(`board.fencingTime.reason.${reason}`),
      );
    }
    act(() => radio("teams").click());
    expect(radio("teams").checked).toBe(false);
  });

  it("opens with the only loadable event chosen and its first rows shown", () => {
    mount([event("running", "not_final"), event("done")]);
    expect(radio("done").checked).toBe(true);
    expect(host.textContent).toContain("Winner of done");
    act(() => load().click());
    expect(onConfirm).toHaveBeenCalledWith("done");
  });

  it("leaves the choice open between two, and loads the one chosen", () => {
    mount([event("first"), event("second")]);
    expect(load().disabled).toBe(true);
    act(() => radio("second").click());
    expect(host.textContent).toContain("Winner of second");
    act(() => load().click());
    expect(onConfirm).toHaveBeenCalledWith("second");
  });
});

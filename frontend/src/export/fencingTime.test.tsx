// @vitest-environment jsdom
import { act } from "react";
import { createRoot } from "react-dom/client";
import { renderToStaticMarkup } from "react-dom/server";
import { afterEach, describe, expect, it, vi } from "vitest";

import { api } from "../api";
import ExportPanel from "../ExportPanel";
import i18n from "../i18n";
import FencingTimeAction from "./FencingTimeAction";

// The Fencing Time download (spec `fencing-time-export`).

(globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true;

afterEach(() => vi.restoreAllMocks());

describe("the Fencing Time action", () => {
  it("is absent where the tournament has no individual discipline", () => {
    const html = renderToStaticMarkup(
      <ExportPanel
        slug="cup"
        english={false}
        finances={false}
        onFinancesChange={() => {}}
        onPrintAll={async () => {}}
      />,
    );
    expect(html).not.toContain(i18n.t("export.fencingTime"));
  });

  it("sends the offered weapons with the organizer's change, under the tabs' switch", async () => {
    HTMLDialogElement.prototype.showModal = () => {};
    HTMLDialogElement.prototype.close = () => {};
    vi.spyOn(api, "fencingTimeEvents").mockResolvedValue([
      { slug: "LS", name: "Longsword Open", weapon: "Epee" },
      { slug: "LSW", name: "Longsword Women", weapon: "Foil" },
    ]);
    const asked = vi.spyOn(api, "exportFencingTime").mockRejectedValue(new Error("offline"));
    const host = document.body.appendChild(document.createElement("div"));
    const root = createRoot(host);
    await act(async () => root.render(<FencingTimeAction slug="cup" active />));
    await act(async () => host.querySelector("button")?.click());

    const selects = host.querySelectorAll("select");
    expect([...selects].map((select) => select.value)).toEqual(["Epee", "Foil"]);
    await act(async () => {
      selects[0]!.value = "Saber";
      selects[0]!.dispatchEvent(new Event("change", { bubbles: true }));
    });
    await act(async () => host.querySelector<HTMLButtonElement>(".btn-primary")?.click());
    expect(asked).toHaveBeenCalledWith("cup", {
      active: true,
      weapons: { LS: "Saber", LSW: "Foil" },
    });
    // a failed download keeps the dialog and its choices
    expect(host.textContent).toContain(i18n.t("export.failed"));
    await act(async () => root.unmount());
    host.remove();
  });
});

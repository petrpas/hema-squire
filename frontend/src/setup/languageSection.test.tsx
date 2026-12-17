// @vitest-environment jsdom
import { act } from "react";
import { createRoot } from "react-dom/client";
import { afterEach, expect, it, vi } from "vitest";

import { ApiError, api, type TournamentDetail } from "../api";
import i18n from "../i18n";
import { LanguageSection } from "./LanguageSection";
import { SaverRegistry } from "./shared";

// The communication language on `TOURNAMENT`: a pick is a pending change of
// the tab, written only by its save control; a non-owner is told the language
// and offered no control (spec setup-navigation, Section allocation to tabs).

(globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true;

let host: HTMLElement | null = null;

afterEach(() => {
  host?.remove();
  host = null;
  vi.restoreAllMocks();
});

function mount(isOwner: boolean) {
  host = document.createElement("div");
  document.body.append(host);
  const registry = new SaverRegistry();
  const detail = {
    slug: "cup",
    language: "cs",
    registrations_kept_by: "squire",
    feature_payments: true,
    feature_extras: false,
    feature_teams: false,
    feature_qualification: false,
  } as unknown as TournamentDetail;
  act(() =>
    createRoot(host!).render(
      <LanguageSection slug="cup" detail={detail} isOwner={isOwner} registry={registry} />,
    ),
  );
  const pending = () =>
    registry.forTab("tournament").reduce((sum, entry) => sum + entry.saver.pendingCount, 0);
  const flush = () => registry.forTab("tournament")[0]!.saver.flush();
  return { registry, pending, flush };
}

function pick(value: string) {
  const select = host!.querySelector("select")!;
  act(() => {
    select.value = value;
    select.dispatchEvent(new Event("change", { bubbles: true }));
  });
}

it("a pick writes nothing and is a pending change of the tab", () => {
  const update = vi.spyOn(api, "updateTournament");
  const { pending } = mount(true);

  pick("en");

  expect(update).not.toHaveBeenCalled();
  expect(pending()).toBe(1);
});

it("picking the stored language again leaves nothing to save", () => {
  const { pending } = mount(true);

  pick("en");
  pick("cs");

  expect(pending()).toBe(0);
});

it("the save sends the language alone", async () => {
  const update = vi
    .spyOn(api, "updateTournament")
    .mockResolvedValue({} as unknown as TournamentDetail);
  const { flush } = mount(true);

  pick("en");
  const outcomes = await flush();

  expect(update).toHaveBeenCalledWith("cup", { language: "en" });
  expect(outcomes).toEqual([{ change: "language", section: "language", error: null }]);
});

it("a refusal over a missing item names it and the tab it is supplied on", async () => {
  vi.spyOn(api, "updateTournament").mockRejectedValue(
    new ApiError(422, { reason: "setup_incomplete", missing: ["bank_account_holder"] }),
  );
  const { flush } = mount(true);

  pick("en");
  const [outcome] = await flush();

  expect(outcome?.error).toContain(i18n.t("setup.missing.bank_account_holder"));
  expect(outcome?.error).toContain(i18n.t("setup.tabs.payments"));
});

it("a non-owner is told the language and offered no control", () => {
  const { pending } = mount(false);

  expect(host!.querySelector("select")).toBeNull();
  expect(host!.textContent).toContain("Čeština");
  expect(pending()).toBe(0);
});

// @vitest-environment jsdom
import { act } from "react";
import { createRoot, type Root } from "react-dom/client";
import { afterEach, beforeEach, expect, it, vi } from "vitest";

import { api, type ExtraCategory, type ExtraItem, type TournamentDetail } from "../api";
import i18n from "../i18n";
import { ExtraItemsSection } from "./ExtraItemsSection";
import { SaverRegistry } from "./shared";

// The organizer's choice of whether a side event's attendees are listed
// publicly (spec public-entrants, The organizer chooses which side events are
// listed).

(globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true;

let host: HTMLElement;
let root: Root;
let registry: SaverRegistry;

beforeEach(async () => {
  await i18n.changeLanguage("cs");
  vi.spyOn(api, "itemAvailability").mockResolvedValue([]);
});

afterEach(() => {
  act(() => root.unmount());
  host.remove();
  vi.restoreAllMocks();
});

function item(category: ExtraCategory, public_roster: boolean): ExtraItem {
  return {
    id: 7,
    name: "Ubytovna",
    category,
    price: 300,
    price_eur: null,
    max_qty: 1,
    capacity: null,
    public_roster,
    schedule_when: null,
    schedule_where: null,
    remark: null,
    option_label: null,
    option_choices: [],
  };
}

async function mount(items: ExtraItem[]) {
  registry = new SaverRegistry();
  host = document.createElement("div");
  document.body.append(host);
  root = createRoot(host);
  const detail = {
    slug: "cup",
    local_currency: "CZK",
    currency_mode: "local",
    extra_items: items,
  } as unknown as TournamentDetail;
  await act(async () => {
    root.render(
      <ExtraItemsSection detail={detail} slug="cup" pricingWarning={false} registry={registry} />,
    );
  });
}

const choice = () => host.querySelector<HTMLInputElement>('input[type="checkbox"]');

function file(category: ExtraCategory) {
  const select = host.querySelector("select") as HTMLSelectElement;
  act(() => {
    select.value = category;
    select.dispatchEvent(new Event("change", { bubbles: true }));
  });
}

it("offers the choice only where a roster could be public", async () => {
  await mount([item("seminar", true)]);
  const offered = (
    ["seminar", "other_action", "afterparty", "rental", "merch", "other_item"] as const
  ).filter((category) => {
    file(category);
    return choice() !== null;
  });
  expect(offered).toEqual(["seminar", "other_action"]);
});

it("starts a new item listed", async () => {
  await mount([]);
  const add = [...host.querySelectorAll("button")].find((b) =>
    b.textContent?.includes(i18n.t("setup.extras.add")),
  );
  act(() => add?.click());
  file("other_action");
  expect(choice()?.checked).toBe(true);
});

it("saves an unticked item as unlisted", async () => {
  const update = vi.spyOn(api, "updateExtraItem").mockResolvedValue(item("other_action", false));
  await mount([item("other_action", true)]);

  act(() => choice()?.click());
  await act(async () => {
    for (const { saver } of registry.all()) await saver.flush();
  });

  expect(update).toHaveBeenCalledWith("cup", 7, expect.objectContaining({ public_roster: false }));
});

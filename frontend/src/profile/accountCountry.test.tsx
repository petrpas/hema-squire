// @vitest-environment jsdom
import { act } from "react";
import { createRoot } from "react-dom/client";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { type Account, api } from "../api";
import i18n from "../i18n";
import AccountSection from "./AccountSection";
import HRBoundSection from "./HRBoundSection";

// The Profile page states and edits the account's nationality and club, for
// every account, and the bound HR section no longer repeats them (spec
// profile-page, change add-signup-nationality-club).

(globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true;

let host: HTMLElement | null = null;

function render(node: React.ReactNode) {
  host = document.createElement("div");
  document.body.append(host);
  const root = createRoot(host);
  act(() => root.render(node));
  return host;
}

function account(fields: Partial<Account>): Account {
  return {
    id: 1,
    email: "eva@example.com",
    display_name: "Eva Malá",
    hr_id: null,
    nationality: null,
    country: null,
    club: null,
    language: "en",
    ...fields,
  } as Account;
}

function wide() {
  vi.stubGlobal("matchMedia", (query: string) => ({
    matches: query.includes("min-width: 768px"),
    media: query,
    addEventListener: () => {},
    removeEventListener: () => {},
  }));
}

function type(input: HTMLInputElement | null | undefined, value: string) {
  const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value")?.set;
  act(() => {
    setter?.call(input, value);
    input?.dispatchEvent(new Event("input", { bubbles: true }));
  });
}

function click(element: Element | null | undefined) {
  return act(async () => {
    element?.dispatchEvent(new MouseEvent("click", { bubbles: true }));
  });
}

async function save(page: Element) {
  await click(page.querySelector(".param-save"));
}

beforeEach(async () => {
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
  vi.spyOn(api, "hrClubs").mockResolvedValue([]);
  await i18n.changeLanguage("en");
});

afterEach(() => {
  host?.remove();
  host = null;
});

describe("the account section's country and club", () => {
  it("lets an unbound account state both", async () => {
    wide();
    const held = account({});
    const update = vi.spyOn(api, "updateAccount").mockResolvedValue(held);
    const page = render(<AccountSection account={held} onUpdated={() => {}} />);

    await click(page.querySelector(".nat-trigger"));
    type(page.querySelector<HTMLInputElement>(".nat-filter"), "slovakia");
    act(() => {
      page
        .querySelector(".nat-filter")
        ?.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", bubbles: true }));
    });
    type(page.querySelector<HTMLInputElement>("#account-club"), "Fénix Bratislava");
    await save(page);

    expect(update).toHaveBeenCalledWith(
      expect.objectContaining({ nationality: "SK", club: "Fénix Bratislava" }),
    );
  });

  it("lets a bound account change its club without touching its country", async () => {
    const held = account({
      hr_id: 10234,
      nationality: "Czech Republic",
      country: "CZ",
      club: "Prague HEMA",
    });
    const update = vi.spyOn(api, "updateAccount").mockResolvedValue(held);
    const page = render(<AccountSection account={held} onUpdated={() => {}} />);

    // an older spelling is shown as its country
    expect(page.querySelector(".nat-trigger")?.textContent).toBe("CZ");
    expect(page.querySelector(".nat-trigger img")?.getAttribute("alt")).toBe("Czechia");

    type(page.querySelector<HTMLInputElement>("#account-club"), "Šerm Brno");
    await save(page);
    const sent = update.mock.calls[0]?.[0];
    expect(sent?.club).toBe("Šerm Brno");
    // the older spelling shown as its country is not an edit
    expect(sent && "nationality" in sent).toBe(false);
  });
});

describe("the bound HR section", () => {
  it("states the HRID and the name, not the club or the nationality", () => {
    const page = render(
      <HRBoundSection
        account={account({ hr_id: 10234, nationality: "CZ", country: "CZ", club: "Prague HEMA" })}
      />,
    );
    const text = page.textContent ?? "";
    expect(text).toContain("10234");
    expect(text).toContain("Eva Malá");
    expect(text).not.toContain("Prague HEMA");
    expect(text).not.toContain(i18n.t("column.nationality"));
  });
});

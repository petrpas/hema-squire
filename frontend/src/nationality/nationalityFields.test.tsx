// @vitest-environment jsdom
import { act, useState } from "react";
import { createRoot } from "react-dom/client";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { api, type GuestIdentity, type HRProfile } from "../api";
import i18n from "../i18n";
import SignupForm from "../SignupForm";
import ClubField, { forgetClubs } from "./ClubField";
import NationalityPicker from "./NationalityPicker";

// The account form's nationality and club (change add-signup-nationality-club):
// a country chosen from flags, the leading five above a rule, a club offered
// from the chosen country's HEMA Ratings clubs and kept as typed.

(globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true;

let host: HTMLElement | null = null;

function mount(node: React.ReactNode) {
  host = document.createElement("div");
  document.body.append(host);
  const root = createRoot(host);
  act(() => root.render(node));
  return host;
}

async function settle() {
  await act(async () => {
    for (let i = 0; i < 6; i++) await Promise.resolve();
  });
}

/** A screen at least 768px wide, or a phone where `wide` is false. */
function viewport(wide: boolean) {
  vi.stubGlobal("matchMedia", (query: string) => ({
    matches: wide && query.includes("min-width: 768px"),
    media: query,
    addEventListener: () => {},
    removeEventListener: () => {},
  }));
}

function type(input: HTMLInputElement | null | undefined, value: string) {
  if (!input) throw new Error("no field");
  // React tracks the value it last rendered; the native setter makes the
  // change register as one
  const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value")?.set;
  setter?.call(input, value);
  input.dispatchEvent(new Event("input", { bubbles: true }));
}

function key(target: Element | null | undefined, name: string) {
  target?.dispatchEvent(new KeyboardEvent("keydown", { key: name, bubbles: true }));
}

function click(element: Element | null | undefined) {
  return act(async () => {
    element?.dispatchEvent(new MouseEvent("click", { bubbles: true }));
  });
}

function choose(option: Element | null | undefined) {
  act(() => {
    option?.dispatchEvent(new MouseEvent("mousedown", { bubbles: true, cancelable: true }));
  });
}

function optionNames(page: Element): string[] {
  return [...page.querySelectorAll('[role="option"]')].map((o) => o.textContent ?? "");
}

function Picker({ initial = null }: { initial?: string | null }) {
  const [value, setValue] = useState<string | null>(initial);
  return (
    <>
      <NationalityPicker id="nat" label="Nationality" value={value} onChange={setValue} />
      <output>{value ?? "none"}</output>
    </>
  );
}

beforeEach(async () => {
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
  forgetClubs();
  await i18n.changeLanguage("en");
});

afterEach(() => {
  host?.remove();
  host = null;
});

describe("the nationality picker", () => {
  it("lists the empty entry, the leading five, a rule, then the rest by name", async () => {
    viewport(true);
    await i18n.changeLanguage("cs");
    const page = mount(<Picker />);
    await click(page.querySelector(".nat-trigger"));

    const names = optionNames(page);
    expect(names.slice(0, 6)).toEqual([
      i18n.t("nationality.none"),
      "Česko",
      "Slovensko",
      "Německo",
      "Polsko",
      "Rakousko",
    ]);
    expect(names).toHaveLength(1 + 249);
    // the rule sits on the first country after the five
    const ruled = page.querySelectorAll(".nat-ruled");
    expect(ruled).toHaveLength(1);
    expect(ruled[0]?.textContent).toBe(names[6]);
    expect(page.querySelectorAll(".nat-option img")).toHaveLength(249);
  });

  it("narrows to one alphabetical list as the fencer types", async () => {
    viewport(true);
    const page = mount(<Picker />);
    await click(page.querySelector(".nat-trigger"));
    act(() => type(page.querySelector<HTMLInputElement>(".nat-filter"), "slo"));

    expect(optionNames(page)).toEqual(["Slovakia", "Slovenia"]);
    expect(page.querySelector(".nat-ruled")).toBeNull();
  });

  it("draws Russia's flag without its colors, and Russia can be chosen", async () => {
    viewport(true);
    const page = mount(<Picker />);
    await click(page.querySelector(".nat-trigger"));
    act(() => type(page.querySelector<HTMLInputElement>(".nat-filter"), "russia"));

    const russia = page.querySelector('[role="option"]');
    expect(russia?.querySelector("img")?.classList.contains("entrant-flag-mono")).toBe(true);
    choose(russia);
    expect(page.querySelector("output")?.textContent).toBe("RU");
  });

  it("chooses with the keyboard, then clears with the empty entry", async () => {
    viewport(true);
    const page = mount(<Picker />);
    await click(page.querySelector(".nat-trigger"));
    const filter = page.querySelector<HTMLInputElement>(".nat-filter");
    act(() => type(filter, "pol"));
    act(() => key(filter, "Enter"));
    expect(page.querySelector("output")?.textContent).toBe("PL");
    expect(page.querySelector(".nat-trigger")?.textContent).toBe("PL");
    expect(page.querySelector('[role="listbox"]')).toBeNull();

    await click(page.querySelector(".nat-trigger"));
    choose(page.querySelector('[role="option"]'));
    expect(page.querySelector("output")?.textContent).toBe("none");
  });

  it("states a spelling no country is read from, and keeps it", () => {
    const page = mount(<Picker initial="Bohemia" />);
    expect(page.querySelector(".nat-trigger")?.textContent).toBe("Bohemia");
    expect(page.querySelector(".nat-trigger img")).toBeNull();
  });

  it("opens as a step of its own on a phone", async () => {
    viewport(false);
    const page = mount(<Picker />);
    await click(page.querySelector(".nat-trigger"));
    expect(page.querySelector(".screen-step .nat-list")).not.toBeNull();
    // no keyboard is summoned over the list on a phone
    expect(document.activeElement?.classList.contains("nat-filter")).toBe(false);
    await click(page.querySelector(".screen-step-foot button"));
    expect(page.querySelector(".screen-step")).toBeNull();
  });
});

describe("the club field", () => {
  function Club({ country }: { country: string | null }) {
    const [value, setValue] = useState("");
    return <ClubField id="club" country={country} value={value} onChange={setValue} />;
  }

  function offered(page: Element): string[] {
    return [...page.querySelectorAll(".suggestion-value")].map((v) => v.textContent ?? "");
  }

  it("offers the chosen country's clubs, folded, at most eight", async () => {
    const clubs = vi
      .spyOn(api, "hrClubs")
      .mockResolvedValue([
        "Šerm Brno",
        "Prague HEMA",
        ...Array.from({ length: 10 }, (_, i) => `Brno ${i}`),
      ]);
    const page = mount(<Club country="CZ" />);
    await settle();
    const input = page.querySelector<HTMLInputElement>("input");
    act(() => input?.dispatchEvent(new FocusEvent("focus", { bubbles: true })));
    act(() => input?.focus());
    act(() => type(input, "serm"));

    expect(clubs).toHaveBeenCalledWith("CZ");
    expect(offered(page)).toEqual(["Šerm Brno"]);
    act(() => type(input, "brno"));
    expect(offered(page)).toHaveLength(8);
    expect(offered(page)[0]).toBe("Šerm Brno");
  });

  it("is a plain field with no country chosen", async () => {
    const clubs = vi.spyOn(api, "hrClubs");
    const page = mount(<Club country={null} />);
    await settle();
    const input = page.querySelector<HTMLInputElement>("input");
    act(() => input?.focus());
    act(() => type(input, "brno"));
    expect(clubs).not.toHaveBeenCalled();
    expect(page.querySelector(".suggestion-list")).toBeNull();
  });
});

describe("the account form", () => {
  function fieldOrder(form: Element | null): string[] {
    return [
      ...(form?.querySelectorAll(
        "input[name], select, .nat-trigger, .signup-hr-find, button.link-button",
      ) ?? []),
    ]
      .map((el) =>
        el.classList.contains("nat-trigger")
          ? "nationality"
          : el.tagName === "SELECT"
            ? "language"
            : (el.getAttribute("name") ?? ""),
      )
      .filter(Boolean);
  }

  it("orders e-mail, password, name, nationality and club, then language", () => {
    const page = mount(<SignupForm variant={{ kind: "account" }} onCancel={() => {}} />);
    expect(fieldOrder(page.querySelector("form"))).toEqual([
      "email",
      "password",
      "display_name",
      "nationality",
      "club",
      "language",
    ]);
    // the HR step sits between the name and the row
    const find = [...page.querySelectorAll("button")].find(
      (b) => b.textContent === i18n.t("signup.hr.find"),
    );
    const name = page.querySelector('input[name="display_name"]');
    const row = page.querySelector(".signup-nat-club");
    expect(name?.compareDocumentPosition(find as Node)).toBe(Node.DOCUMENT_POSITION_FOLLOWING);
    expect(find?.compareDocumentPosition(row as Node)).toBe(Node.DOCUMENT_POSITION_FOLLOWING);
  });

  it("sends the country and the club, an emptied club as null", async () => {
    viewport(true);
    vi.spyOn(api, "hrClubs").mockResolvedValue([]);
    const signup = vi.spyOn(api, "signup").mockResolvedValue({ email: "eva@example.com" });
    const page = mount(<SignupForm variant={{ kind: "account" }} onCancel={() => {}} />);
    const form = page.querySelector("form");
    act(() => {
      type(form?.querySelector('input[name="email"]'), "eva@example.com");
      type(form?.querySelector('input[name="password"]'), "correct-horse");
      type(form?.querySelector('input[name="display_name"]'), "Eva Malá");
    });
    await click(form?.querySelector(".nat-trigger"));
    act(() => type(form?.querySelector<HTMLInputElement>(".nat-filter"), "slovakia"));
    act(() => key(form?.querySelector(".nat-filter"), "Enter"));
    act(() => type(form?.querySelector('input[name="club"]'), "   "));
    await act(async () => {
      form?.dispatchEvent(new Event("submit", { bubbles: true, cancelable: true }));
    });
    await settle();

    expect(signup).toHaveBeenCalledWith(
      expect.objectContaining({ nationality: "SK", club: null, display_name: "Eva Malá" }),
    );
  });

  it("fills both from a confirmed profile and leaves them editable", async () => {
    viewport(true);
    vi.spyOn(api, "hrClubs").mockResolvedValue([]);
    vi.spyOn(api, "hrNationalities").mockResolvedValue(["Czech Republic"]);
    const profile: HRProfile = {
      hr_id: 10234,
      name: "Jan Novák",
      nationality: "Czech Republic",
      club: "Prague HEMA",
      claimed: false,
      country: "CZ",
    };
    vi.spyOn(api, "hrSearch").mockResolvedValue([profile]);
    const onGuest = vi.fn<(identity: GuestIdentity) => void>();
    vi.spyOn(api, "guestCheck").mockResolvedValue(undefined);
    const page = mount(<SignupForm variant={{ kind: "guest", onGuest }} onCancel={() => {}} />);
    const form = page.querySelector("form");
    act(() => {
      type(form?.querySelector('input[name="email"]'), "jan@example.com");
      type(form?.querySelector('input[name="display_name"]'), "Jan Novak");
    });

    // open the HR step, narrow by nationality, search, pick, confirm
    await click(
      [...(form?.querySelectorAll("button") ?? [])].find(
        (b) => b.textContent === i18n.t("signup.hr.find"),
      ),
    );
    await settle();
    const step = form?.querySelector(".rail-card");
    const nationality = step?.querySelector<HTMLSelectElement>("select");
    act(() => {
      if (!nationality) throw new Error("no nationality filter");
      nationality.value = "Czech Republic";
      nationality.dispatchEvent(new Event("change", { bubbles: true }));
    });
    await click(step?.querySelector(".hr-search-actions button"));
    await settle();
    await click(step?.querySelector(".match-results button"));
    await click(
      [...(form?.querySelectorAll("button") ?? [])].find(
        (b) => b.textContent === i18n.t("signup.hr.confirmButton"),
      ),
    );

    expect(form?.querySelector(".nat-trigger")?.textContent).toBe("CZ");
    const club = form?.querySelector<HTMLInputElement>('input[name="club"]');
    expect(club?.value).toBe("Prague HEMA");
    act(() => type(club, "Šerm Brno"));
    await act(async () => {
      form?.dispatchEvent(new Event("submit", { bubbles: true, cancelable: true }));
    });
    await settle();
    expect(onGuest).toHaveBeenCalledWith(
      expect.objectContaining({ hr_id: 10234, nationality: "CZ", club: "Šerm Brno" }),
    );
  });

  it("closes the open list on Escape before the form", async () => {
    viewport(true);
    const onCancel = vi.fn();
    const page = mount(<SignupForm variant={{ kind: "account" }} onCancel={onCancel} />);
    await click(page.querySelector(".nat-trigger"));
    act(() => key(page.querySelector(".nat-filter"), "Escape"));
    expect(page.querySelector('[role="listbox"]')).toBeNull();
    expect(onCancel).not.toHaveBeenCalled();
  });
});

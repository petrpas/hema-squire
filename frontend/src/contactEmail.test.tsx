// @vitest-environment jsdom
import { act } from "react";
import { createRoot } from "react-dom/client";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ApiError, api, type ContactEmail } from "./api";
import i18n from "./i18n";
import { mount, mounted, settle } from "./publicDetailFixture";
import { confirmContact } from "./routes";
import { ContactEmailSection } from "./setup/ContactEmailSection";

// The tournament's contact address (spec tournament-contact-email): what Setup
// says about it, and the screen its confirmation link opens.

(globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true;

const OWNER = "eva@example.com";
const CLUB = "info@klub.cz";
const DEFAULT: ContactEmail = { email: OWNER, is_default: true, pending: null };

beforeEach(async () => {
  vi.restoreAllMocks();
  await i18n.changeLanguage("en");
});

afterEach(() => {
  mounted.host?.remove();
  mounted.host = null;
  document.body.innerHTML = "";
});

async function section(contact: ContactEmail) {
  vi.spyOn(api, "contactEmail").mockResolvedValue(contact);
  const host = document.createElement("div");
  mounted.host = host;
  document.body.append(host);
  const root = createRoot(host);
  act(() => root.render(<ContactEmailSection slug="cup" />));
  await settle();
  return host;
}

function click(element: Element | null | undefined) {
  return act(async () => {
    element?.dispatchEvent(new MouseEvent("click", { bubbles: true }));
  });
}

function buttonNamed(host: HTMLElement, key: string) {
  return [...host.querySelectorAll("button")].find((button) => button.textContent === i18n.t(key));
}

async function ask(host: HTMLElement, address: string) {
  const input = host.querySelector("input");
  const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value")?.set;
  act(() => {
    setter?.call(input, address);
    input?.dispatchEvent(new Event("input", { bubbles: true }));
  });
  await act(async () => {
    host
      .querySelector("form")
      ?.dispatchEvent(new Event("submit", { bubbles: true, cancelable: true }));
  });
}

describe("the contact address section", () => {
  it("states the owner's address as the default, and that fencers see it", async () => {
    const host = await section(DEFAULT);
    expect(host.querySelector(".contact-email-in-force")?.textContent).toBe(
      i18n.t("setup.contactEmail.default", { email: OWNER }),
    );
    expect(host.textContent).toContain(i18n.t("setup.contactEmail.visible"));
    expect(host.querySelector(".contact-email-pending")).toBeNull();
    // nothing to return from
    expect(buttonNamed(host, "setup.contactEmail.useDefault")).toBeUndefined();
  });

  it("states a set address and returns to the owner's", async () => {
    const reset = vi.spyOn(api, "resetContactEmail").mockResolvedValue(DEFAULT);
    const host = await section({ email: CLUB, is_default: false, pending: null });
    expect(host.querySelector(".contact-email-in-force")?.textContent).toBe(
      i18n.t("setup.contactEmail.set", { email: CLUB }),
    );
    await click(buttonNamed(host, "setup.contactEmail.useDefault"));
    expect(reset).toHaveBeenCalledWith("cup");
    expect(host.querySelector(".contact-email-in-force")?.textContent).toContain(OWNER);
  });

  it("keeps the address in force while another awaits confirmation", async () => {
    const request = vi
      .spyOn(api, "requestContactEmail")
      .mockResolvedValue({ ...DEFAULT, pending: CLUB });
    const host = await section(DEFAULT);
    await ask(host, ` ${CLUB} `);
    expect(request).toHaveBeenCalledWith("cup", CLUB);
    expect(host.querySelector(".contact-email-in-force")?.textContent).toContain(OWNER);
    expect(host.querySelector(".contact-email-pending")?.textContent).toContain(CLUB);
    expect(buttonNamed(host, "setup.contactEmail.cancelPending")).toBeDefined();
  });

  it("says why an address of Squire's is refused", async () => {
    vi.spyOn(api, "requestContactEmail").mockRejectedValue(
      new ApiError(422, "contact_email_is_squires"),
    );
    const host = await section(DEFAULT);
    await ask(host, "cup@mail.hemasquire.eu");
    const input = host.querySelector("input");
    expect(input?.getAttribute("aria-invalid")).toBe("true");
    const reason = document.getElementById(input?.getAttribute("aria-describedby") ?? "");
    expect(reason?.textContent).toBe(i18n.t("setup.contactEmail.squires"));
  });

  it.each(["cs", "en"])("explains in %s what arrives there, beside the heading", async (lang) => {
    await i18n.changeLanguage(lang);
    const host = await section(DEFAULT);
    const marker = host.querySelector("h2 .help-hint-marker");
    const hint = document.getElementById(marker?.getAttribute("aria-describedby") ?? "");
    expect(hint?.textContent).toBe(i18n.getFixedT(lang)("setup.contactEmail.hint"));
  });
});

describe("the contact address link", () => {
  const LINK = { email: CLUB, tournament: "Cup" };

  beforeEach(() => {
    vi.spyOn(api, "openTournaments").mockResolvedValue([]);
  });

  it("confirms nothing until told to, then says what is in force", async () => {
    vi.spyOn(api, "inspectContactEmail").mockResolvedValue(LINK);
    const confirm = vi.spyOn(api, "confirmContactEmail").mockResolvedValue(LINK);
    const page = mount(confirmContact("live"));
    await settle();
    const card = page.querySelector(".contact-confirm");
    expect(card?.textContent).toContain(i18n.t("confirmContact.meaning", LINK));
    expect(confirm).not.toHaveBeenCalled();

    await click(card?.querySelector("button"));
    await settle();
    expect(confirm).toHaveBeenCalledWith("live");
    expect(page.querySelector(".contact-confirm")?.textContent).toContain(
      i18n.t("confirmContact.done", LINK),
    );
    expect(page.querySelector(".contact-confirm button")).toBeNull();
  });

  it("states a dead link", async () => {
    vi.spyOn(api, "inspectContactEmail").mockRejectedValue(
      new ApiError(410, "contact_email_link_invalid"),
    );
    const page = mount(confirmContact("used"));
    await settle();
    expect(page.querySelector(".contact-confirm-dead")?.textContent).toBe(
      i18n.t("confirmContact.invalid"),
    );
  });
});

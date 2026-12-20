// @vitest-environment jsdom
import { act } from "react";
import { createRoot } from "react-dom/client";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "../App";
import { type Account, type ApiToken, api, setToken } from "../api";
import i18n from "../i18n";
import { profile } from "../routes";

// The API tab lists, makes and revokes personal access tokens (spec
// profile-page, The API tab manages personal access tokens).

(globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true;

let host: HTMLElement | null = null;

const ORGANIZER = {
  id: 1,
  email: "me@example.com",
  display_name: "Me",
  hr_id: null,
  nationality: null,
  club: null,
  language: "en",
  role: "organizer",
  is_deployment_owner: false,
  organized_count: 1,
  organizer_terms_due: false,
  organizer_terms_version: null,
  organizer_terms_accepted_at: null,
  deletion_effective_at: null,
  api_tab: true,
} as Account;

// built at run time, so no token-shaped literal sits in the repository for
// the secret scanner to find
const SECRET = `hsq_pat_${"x".repeat(39)}Wq7z`;

const TOKEN: ApiToken = {
  id: 7,
  name: "CI",
  hint: "Wq7z",
  grants: [{ area: "setup", level: "write", tournament: null }],
  created_at: "2026-12-20T10:00:00Z",
  expires_at: "2099-03-20T10:00:00Z",
  last_used_at: null,
  revoked_at: null,
  ended: null,
  activity: [],
  activity_count: 0,
};

async function settle() {
  await act(async () => {
    for (let i = 0; i < 8; i++) await Promise.resolve();
  });
}

async function mount(at: string) {
  host = document.createElement("div");
  document.body.append(host);
  const root = createRoot(host);
  act(() =>
    root.render(
      <MemoryRouter initialEntries={[at]}>
        <App />
      </MemoryRouter>,
    ),
  );
  await settle();
  return host;
}

function button(label: string, within: ParentNode = document): HTMLButtonElement {
  const found = [...within.querySelectorAll("button")].find(
    (candidate) => candidate.textContent === label,
  );
  if (!found) throw new Error(`no button ${label}`);
  return found;
}

function type(input: HTMLInputElement, value: string) {
  const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value")?.set;
  setter?.call(input, value);
  input.dispatchEvent(new Event("input", { bubbles: true }));
}

beforeEach(async () => {
  vi.restoreAllMocks();
  setToken("t");
  vi.spyOn(api, "hrNationalities").mockResolvedValue([]);
  await i18n.changeLanguage("en");
});

afterEach(() => {
  host?.remove();
  host = null;
  setToken(null);
});

describe("the API tab", () => {
  it("is absent for a plain fencer, even by address", async () => {
    vi.spyOn(api, "account").mockResolvedValue({
      ...ORGANIZER,
      role: "fencer",
      organized_count: 0,
      api_tab: false,
    });
    const tokens = vi.spyOn(api, "apiTokens").mockResolvedValue([]);
    const page = await mount(profile("api"));
    const tabs = [...page.querySelectorAll('[role="tab"]')].map((tab) => tab.textContent);
    expect(tabs).not.toContain(i18n.t("profile.tabs.api"));
    expect(page.querySelector('[role="tab"][aria-selected="true"]')?.textContent).toBe(
      i18n.t("profile.tabs.profile"),
    );
    expect(tokens).not.toHaveBeenCalled();
  });

  it("shows a new token once, and only its hint after the dialog closes", async () => {
    vi.spyOn(api, "account").mockResolvedValue(ORGANIZER);
    vi.spyOn(api, "apiTokens").mockResolvedValue([]);
    const create = vi
      .spyOn(api, "createApiToken")
      .mockResolvedValue({ token: SECRET, created: TOKEN });
    const page = await mount(profile("api"));
    expect(page.querySelector('[role="tab"][aria-selected="true"]')?.textContent).toBe(
      i18n.t("profile.tabs.api"),
    );

    act(() => button(i18n.t("profile.api.create")).click());
    const dialog = document.querySelector("form.modal") as HTMLFormElement;
    act(() => type(dialog.querySelector('input[name="token-name"]') as HTMLInputElement, "CI"));
    act(() =>
      (dialog.querySelectorAll('input[name="token-setup"]')[2] as HTMLInputElement).click(),
    );
    act(() =>
      type(dialog.querySelector('input[name="current-password"]') as HTMLInputElement, "pw"),
    );
    act(() => dialog.requestSubmit());
    await settle();

    expect(create).toHaveBeenCalledWith({
      name: "CI",
      validity_days: 90,
      setup: "write",
      data: "off",
      password: "pw",
    });
    expect(document.body.textContent).toContain(SECRET);
    expect(document.body.textContent).toContain(i18n.t("profile.api.made.once"));

    act(() => button(i18n.t("common.close")).click());
    expect(document.body.textContent).not.toContain(SECRET);
    expect(page.textContent).toContain("hsq_pat_…Wq7z");
  });

  it("refuses to send a token with both areas off", async () => {
    vi.spyOn(api, "account").mockResolvedValue(ORGANIZER);
    vi.spyOn(api, "apiTokens").mockResolvedValue([]);
    const create = vi.spyOn(api, "createApiToken");
    await mount(profile("api"));
    act(() => button(i18n.t("profile.api.create")).click());
    const dialog = document.querySelector("form.modal") as HTMLFormElement;
    act(() => type(dialog.querySelector('input[name="token-name"]') as HTMLInputElement, "CI"));
    act(() =>
      type(dialog.querySelector('input[name="current-password"]') as HTMLInputElement, "pw"),
    );
    act(() => dialog.requestSubmit());
    await settle();
    expect(create).not.toHaveBeenCalled();
    expect(dialog.textContent).toContain(i18n.t("profile.api.form.nothing"));
  });

  it("revokes only once confirmed", async () => {
    vi.spyOn(api, "account").mockResolvedValue(ORGANIZER);
    vi.spyOn(api, "apiTokens").mockResolvedValue([TOKEN]);
    const revoke = vi
      .spyOn(api, "revokeApiToken")
      .mockResolvedValue({ ...TOKEN, ended: "revoked", revoked_at: "2026-12-21T10:00:00Z" });
    const page = await mount(profile("api"));

    act(() => button(i18n.t("profile.api.revoke")).click());
    expect(revoke).not.toHaveBeenCalled();
    expect(document.body.textContent).toContain(
      i18n.t("profile.api.revokeDialog.title", { name: "CI" }),
    );
    act(() =>
      button(i18n.t("common.back"), document.querySelector(".modal") as HTMLElement).click(),
    );
    expect(revoke).not.toHaveBeenCalled();
    expect(document.querySelector(".modal")).toBeNull();

    act(() => button(i18n.t("profile.api.revoke")).click());
    const dialog = document.querySelector(".modal") as HTMLElement;
    act(() => button(i18n.t("profile.api.revokeDialog.confirm"), dialog).click());
    await settle();
    expect(revoke).toHaveBeenCalledWith(7);
    expect(page.textContent).toContain(i18n.t("profile.api.ended.revoked"));
    expect(page.textContent).not.toContain(i18n.t("profile.api.revoke"));
  });
  it("copies the connection command with this deployment's address and no token", async () => {
    vi.spyOn(api, "account").mockResolvedValue(ORGANIZER);
    vi.spyOn(api, "apiTokens").mockResolvedValue([TOKEN]);
    const writeText = vi.fn().mockResolvedValue(undefined);
    Object.defineProperty(navigator, "clipboard", { value: { writeText }, configurable: true });
    const page = await mount(profile("api"));

    const copy = page.querySelector(
      `button[aria-label="${i18n.t("profile.api.connect.copyCommand")}"]`,
    ) as HTMLButtonElement;
    await act(async () => copy.click());

    const origin = window.location.origin;
    expect(writeText).toHaveBeenCalledWith(
      `claude mcp add --transport http hsq ${origin}/api/mcp --header 'Authorization: Bearer \${HSQ_TOKEN}'`,
    );
    const snippets = [...page.querySelectorAll(".api-snippet")].map((node) => node.textContent);
    expect(snippets).toHaveLength(3);
    for (const snippet of snippets) expect(snippet).not.toContain("hsq_pat_");
    expect(page.querySelector(".api-snippet a")?.getAttribute("href")).toBe(
      `${origin}/api/v1/docs`,
    );
  });
});

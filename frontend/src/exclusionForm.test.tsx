// @vitest-environment jsdom
import { act } from "react";
import { createRoot } from "react-dom/client";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import {
  ApiError,
  type Availability,
  api,
  type ExclusivePair,
  type FencerTournament,
  type PricePreview,
  type RegistrationDetail,
} from "./api";
import i18n from "./i18n";
import { AVAILABILITY, DETAIL, detailApi, mount, mounted, settle } from "./publicDetailFixture";
import { type FormMode, RegistrationForm } from "./TournamentFace";

// The registration form greys a discipline that cannot join the selection, and
// says with which; a pair the amended registration already holds stays
// selectable; a refusal from the server is stated inline (spec
// discipline-exclusivity).

(globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true;

const t = i18n.getFixedT("cs");
let host: HTMLElement | null = null;

beforeEach(async () => {
  await i18n.changeLanguage("cs");
  vi.spyOn(api, "pricePreview").mockResolvedValue(priced());
  vi.spyOn(api, "amendmentPricePreview").mockResolvedValue(priced());
  vi.spyOn(api, "previewAmendment").mockResolvedValue({ entries: [] } as never);
});

afterEach(() => {
  host?.remove();
  host = null;
  vi.restoreAllMocks();
});

function priced(): PricePreview {
  return { total: 0, currency: "CZK", eur_total: null, discounts: [], applied_code: null };
}

const base = DETAIL.disciplines[0]!;
const DISCIPLINES = [
  { ...base, slug: "LSM", name: "Dlouhý meč muži", gender: "M" },
  { ...base, slug: "LSW", name: "Dlouhý meč ženy", gender: "W" },
  { ...base, slug: "RA", name: "Rapír", weapon: "RA" },
  { ...base, slug: "SA", name: "Šavle", weapon: "SA" },
] as FencerTournament["disciplines"];

const PAIRS: ExclusivePair[] = [
  ["LSM", "LSW"],
  ["RA", "SA"],
];

function availability(full: string[] = []): Availability[] {
  return DISCIPLINES.map((d) => ({
    ...AVAILABILITY[0],
    slug: d.slug,
    taken: full.includes(d.slug) ? 20 : 0,
    entered: full.includes(d.slug) ? 20 : 0,
    free: full.includes(d.slug) ? 0 : 20,
  })) as Availability[];
}

async function form(mode: FormMode, full: string[] = []): Promise<HTMLElement> {
  const page = document.createElement("div");
  document.body.append(page);
  host = page;
  await act(async () => {
    createRoot(page).render(
      <MemoryRouter>
        <RegistrationForm
          detail={{ ...DETAIL, disciplines: DISCIPLINES, exclusive_pairs: PAIRS }}
          availability={availability(full)}
          itemPlaces={[]}
          mode={mode}
        />
      </MemoryRouter>,
    );
  });
  return page;
}

const REGISTER: FormMode = { kind: "register", onRegistered: () => {}, onNotYetOpen: () => {} };

function amending(slugs: string[]): FormMode {
  const initial = {
    entries: slugs.map((slug) => ({
      slug,
      is_substitute: false,
      queue_position: null,
      conditional: false,
    })),
    teams: [],
    extras: [],
    weapon_rentals: [],
    afterparty: false,
    notes: null,
    total_amount: 0,
    total_eur: null,
    applied_code: null,
  } as unknown as RegistrationDetail;
  return { kind: "amend", initial, onRegistered: () => {} };
}

function row(page: HTMLElement, name: string): HTMLLabelElement {
  const found = [...page.querySelectorAll<HTMLLabelElement>("label.checklist-row")].find(
    (label) => label.querySelector(".checklist-name")?.textContent === name,
  );
  expect(found, name).toBeTruthy();
  return found!;
}

function box(page: HTMLElement, name: string): HTMLInputElement {
  return row(page, name).querySelector("input")!;
}

function tick(page: HTMLElement, name: string) {
  act(() => box(page, name).click());
}

function statement(names: string): string {
  return t("form.exclusion", { names });
}

describe("greying a row", () => {
  it("greys the other side of a ticked discipline, says with which, and restores it on untick", async () => {
    const page = await form(REGISTER);
    expect(box(page, "Dlouhý meč ženy").disabled).toBe(false);

    tick(page, "Dlouhý meč muži");

    expect(box(page, "Dlouhý meč ženy").disabled).toBe(true);
    expect(row(page, "Dlouhý meč ženy").textContent).toContain(statement("Dlouhý meč muži"));
    // a row of no pair with the selection stays as it was
    expect(box(page, "Rapír").disabled).toBe(false);

    tick(page, "Dlouhý meč muži");

    expect(box(page, "Dlouhý meč ženy").disabled).toBe(false);
    expect(row(page, "Dlouhý meč ženy").textContent).not.toContain(statement("Dlouhý meč muži"));
  });

  it("greys all the same when the ticked discipline is full", async () => {
    const page = await form(REGISTER, ["LSM"]);
    tick(page, "Dlouhý meč muži");
    expect(box(page, "Dlouhý meč ženy").disabled).toBe(true);
  });

  it("names nothing but the disciplines", async () => {
    const page = await form(REGISTER);
    tick(page, "Rapír");
    const text = row(page, "Šavle").querySelector(".exclusion-line")?.textContent;
    expect(text).toBe(statement("Rapír"));
    expect(text).not.toMatch(/organiz|výjimk|exception/i);
  });
});

describe("an amendment holding a pair", () => {
  it("can untick and tick again a pair the registration holds", async () => {
    const page = await form(amending(["RA", "SA"]));
    expect(box(page, "Rapír").checked).toBe(true);
    expect(box(page, "Šavle").checked).toBe(true);

    tick(page, "Šavle");
    expect(box(page, "Šavle").disabled).toBe(false);
    tick(page, "Šavle");

    expect(box(page, "Šavle").checked).toBe(true);
  });

  it("still greys a pair it does not hold", async () => {
    const page = await form(amending(["RA", "SA"]));
    tick(page, "Dlouhý meč muži");
    expect(box(page, "Dlouhý meč ženy").disabled).toBe(true);
  });
});

describe("the refusal", () => {
  it("is stated inline, naming each pair by the disciplines' names", async () => {
    vi.spyOn(api, "registerForTournament").mockRejectedValue(
      new ApiError(422, { exclusive_disciplines: [["RA", "SA"]] }),
    );
    // the pairs changed while the form was open: it greys nothing
    const page = document.createElement("div");
    document.body.append(page);
    host = page;
    await act(async () => {
      createRoot(page).render(
        <MemoryRouter>
          <RegistrationForm
            detail={{ ...DETAIL, disciplines: DISCIPLINES, exclusive_pairs: [] }}
            availability={availability()}
            itemPlaces={[]}
            mode={REGISTER}
          />
        </MemoryRouter>,
      );
    });
    tick(page, "Rapír");
    tick(page, "Šavle");

    const submit = [...page.querySelectorAll<HTMLButtonElement>("button")].find(
      (button) => button.textContent === t("form.submit"),
    );
    await act(async () => {
      submit?.click();
    });

    expect(page.querySelector(".login-error")?.textContent).toContain(
      t("form.exclusiveRefused", { a: "Rapír", b: "Šavle" }),
    );
  });
});

describe("the public detail", () => {
  it("states nothing about which disciplines combine", async () => {
    detailApi({ disciplines: DISCIPLINES, exclusive_pairs: PAIRS });
    vi.spyOn(api, "availability").mockResolvedValue(availability());
    const page = mount("/t/spring-open");
    await settle();

    expect(page.textContent).toContain("Dlouhý meč ženy");
    expect(page.querySelector(".exclusion-line, .exclusivity-line")).toBeNull();
    expect(page.textContent).not.toContain(statement("Dlouhý meč muži"));
    mounted.host?.remove();
    mounted.host = null;
  });
});

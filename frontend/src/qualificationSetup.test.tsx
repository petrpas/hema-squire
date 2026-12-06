// @vitest-environment jsdom
import { act } from "react";
import { createRoot, type Root } from "react-dom/client";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { api, type Criterion, type Discipline, type TournamentDetail } from "./api";
import i18n from "./i18n";
import { DisciplinesSection } from "./setup/DisciplinesSection";
import { SaverRegistry } from "./setup/shared";

// The organizer sets a discipline's conditions in a dialog of its own, opened
// from the discipline's Setup row while the feature is on; confirming stages
// them into the tab's draft and the tab's save sends them (spec
// qualification-criteria, design add-qualification-criteria D7).

(globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true;

const t = i18n.getFixedT("cs");
const CATEGORY = "Longsword (Mixed & Men)";
const BELOW_1400: Criterion = { kind: "hr_rating", bound: "short_of", threshold: 1400, text: null };

let host: HTMLElement | null = null;
let root: Root | null = null;

beforeEach(() => {
  void i18n.changeLanguage("cs");
});

afterEach(() => {
  act(() => root?.unmount());
  host?.remove();
  host = null;
  root = null;
  vi.restoreAllMocks();
});

function discipline(over: Partial<Discipline> = {}): Discipline {
  return {
    slug: "LS-Basic",
    name: "Longsword Basic",
    ordinal: 0,
    weapon: "LS",
    gender: "",
    material: "",
    kind: "individual",
    team_min: null,
    team_max: null,
    capacity: 20,
    fee: 800,
    fee_eur: null,
    schedule_when: null,
    schedule_where: null,
    ruleset: null,
    identity_frozen: false,
    qualification: [],
    hr_category: CATEGORY,
    ...over,
  } as unknown as Discipline;
}

function setupDetail(disciplines: Discipline[], featureOn = true): TournamentDetail {
  return {
    slug: "cup",
    local_currency: "CZK",
    currency_mode: "local",
    eur_payments_enabled: false,
    feature_schedule: false,
    feature_payments: false,
    feature_teams: true,
    feature_extras: false,
    feature_qualification: featureOn,
    registrations_kept_by: "squire",
    extra_items: [],
    disciplines,
    exclusive_pairs: [],
    pairs_held: [],
  } as unknown as TournamentDetail;
}

function render(detail: TournamentDetail, registry: SaverRegistry) {
  act(() =>
    root?.render(
      <DisciplinesSection
        detail={detail}
        slug="cup"
        pricingWarning={false}
        registry={registry}
        onTeamKindChange={() => {}}
      />,
    ),
  );
}

function mount(detail: TournamentDetail, registry = new SaverRegistry()) {
  host = document.createElement("div");
  document.body.append(host);
  root = createRoot(host);
  render(detail, registry);
  return registry;
}

function pending(registry: SaverRegistry): number {
  return registry.all().find((entry) => entry.id === "disciplines")?.saver.pendingCount ?? -1;
}

function buttonNamed(text: string, within: ParentNode = document) {
  return [...within.querySelectorAll<HTMLButtonElement>("button")].find(
    (button) => button.textContent?.trim() === text,
  );
}

function openDialog() {
  const add = buttonNamed(`+ ${t("setup.disciplines.qualificationAdd")}`);
  const edit = document.querySelector<HTMLButtonElement>(
    `button[title="${t("setup.disciplines.qualificationEdit")}"]`,
  );
  const control = add ?? edit;
  expect(control).toBeTruthy();
  act(() => control!.click());
  const dialog = document.querySelector("dialog");
  expect(dialog).toBeTruthy();
  return dialog!;
}

function choose(select: HTMLSelectElement, value: string) {
  act(() => {
    select.value = value;
    select.dispatchEvent(new Event("change", { bubbles: true }));
  });
}

function type(input: HTMLInputElement, value: string) {
  const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value")!.set!;
  act(() => {
    setter.call(input, value);
    input.dispatchEvent(new Event("input", { bubbles: true }));
  });
}

function labelled<T extends Element>(dialog: Element, label: string): T[] {
  return [...dialog.querySelectorAll<T>(`[aria-label="${label}"]`)];
}

function kindOptions(dialog: Element): string[] {
  const select = labelled<HTMLSelectElement>(dialog, t("setup.qualification.kindLabel"))[0]!;
  return [...select.options].map((option) => option.value);
}

function preview(dialog: Element): string {
  return dialog.querySelector(".qualification-preview .qualification-line")?.textContent ?? "";
}

function rowLine(): string | null {
  return document.querySelector(".qualification-block .qualification-line")?.textContent ?? null;
}

function addCondition(dialog: Element) {
  act(() => buttonNamed(`+ ${t("setup.qualification.add")}`, dialog)!.click());
}

describe("what the dialog offers", () => {
  it("offers both HEMA Ratings kinds and free text, naming the category, on a rated discipline", () => {
    mount(setupDetail([discipline()]));
    const dialog = openDialog();
    addCondition(dialog);
    expect(kindOptions(dialog)).toEqual(["hr_rating", "hr_rank", "text"]);
    expect(dialog.textContent).toContain(t("setup.qualification.category", { category: CATEGORY }));
  });

  it("says wherever HEMA Rank is offered that it reaches only the active", () => {
    mount(setupDetail([discipline()]));
    const dialog = openDialog();
    addCondition(dialog);
    expect(kindOptions(dialog)).toContain("hr_rank");
    expect(dialog.textContent).toContain(t("setup.qualification.rankActive"));
  });

  it("offers only free text on a team discipline, and says why", () => {
    mount(
      setupDetail([
        discipline({
          slug: "T-LS",
          name: "Týmy LS",
          kind: "team",
          team_min: 3,
          team_max: 5,
          hr_category: null,
        }),
      ]),
    );
    const dialog = openDialog();
    addCondition(dialog);
    expect(kindOptions(dialog)).toEqual(["text"]);
    expect(dialog.textContent).toContain(t("setup.qualification.textOnly.team"));
    expect(dialog.textContent).not.toContain(t("setup.qualification.rankActive"));
  });

  it("offers only free text on a knife discipline, and says why", () => {
    mount(setupDetail([discipline({ slug: "KN", name: "Nůž", weapon: "KN", hr_category: null })]));
    const dialog = openDialog();
    addCondition(dialog);
    expect(kindOptions(dialog)).toEqual(["text"]);
    expect(dialog.textContent).toContain(t("setup.qualification.textOnly.unrated"));
    expect(dialog.textContent).not.toContain(t("setup.qualification.rankActive"));
  });
});

describe("editing the conditions", () => {
  it("shows the sentence beneath the list and follows a change of bound at once", () => {
    mount(setupDetail([discipline({ qualification: [BELOW_1400] })]));
    const dialog = openDialog();
    expect(preview(dialog)).toBe("Kvalifikace: HEMA Rating pod 1400");

    choose(labelled<HTMLSelectElement>(dialog, t("setup.qualification.boundLabel"))[0]!, "reaches");
    expect(preview(dialog)).toBe("Kvalifikace: HEMA Rating alespoň 1400");
  });

  it("stages a confirmed list on the row, and the tab's save sends it", async () => {
    const update = vi
      .spyOn(api, "updateDiscipline")
      .mockImplementation(async (_slug, _discipline, input) =>
        discipline({ qualification: input.qualification ?? [] }),
      );
    const registry = mount(setupDetail([discipline()]));
    expect(rowLine()).toBeNull();

    const dialog = openDialog();
    addCondition(dialog);
    choose(
      labelled<HTMLSelectElement>(dialog, t("setup.qualification.boundLabel"))[0]!,
      "short_of",
    );
    type(labelled<HTMLInputElement>(dialog, t("setup.qualification.thresholdLabel"))[0]!, "1400");
    act(() => buttonNamed(t("setup.qualification.confirm"), dialog)!.click());

    expect(document.querySelector("dialog")).toBeNull();
    expect(rowLine()).toBe("Kvalifikace: HEMA Rating pod 1400");
    expect(update).not.toHaveBeenCalled();

    const saver = registry.all().find((entry) => entry.id === "disciplines")!.saver;
    expect(saver.pendingCount).toBe(1);
    await act(async () => {
      await saver.flush();
    });
    expect(update).toHaveBeenCalledTimes(1);
    expect(update.mock.calls[0]![2].qualification).toEqual([BELOW_1400]);
  });

  it("changes nothing when cancelled", () => {
    const registry = mount(setupDetail([discipline({ qualification: [BELOW_1400] })]));
    const dialog = openDialog();
    choose(labelled<HTMLSelectElement>(dialog, t("setup.qualification.boundLabel"))[0]!, "reaches");
    addCondition(dialog);
    act(() => buttonNamed(t("common.cancel"), dialog)!.click());

    expect(document.querySelector("dialog")).toBeNull();
    expect(rowLine()).toBe("Kvalifikace: HEMA Rating pod 1400");
    const saver = registry.all().find((entry) => entry.id === "disciplines")!.saver;
    expect(saver.pendingCount).toBe(0);
    // reopened, it holds what the row holds
    expect(preview(openDialog())).toBe("Kvalifikace: HEMA Rating pod 1400");
  });

  it("tells an appended condition it is empty only once its field is left", () => {
    mount(setupDetail([discipline()]));
    const dialog = openDialog();
    addCondition(dialog);
    const required = t("validation.required");
    const confirm = buttonNamed(t("setup.qualification.confirm"), dialog)!;
    expect(dialog.querySelector(".qualification-condition")?.textContent).not.toContain(required);
    // still not confirmable while it says nothing
    expect(confirm.disabled).toBe(true);

    const threshold = labelled<HTMLInputElement>(
      dialog,
      t("setup.qualification.thresholdLabel"),
    )[0]!;
    act(() => {
      threshold.focus();
      threshold.blur();
    });
    expect(dialog.querySelector(".qualification-condition")?.textContent).toContain(required);
  });

  it("states an empty range at both conditions and cannot be confirmed", () => {
    mount(setupDetail([discipline()]));
    const dialog = openDialog();
    addCondition(dialog);
    addCondition(dialog);
    const bounds = labelled<HTMLSelectElement>(dialog, t("setup.qualification.boundLabel"));
    const thresholds = labelled<HTMLInputElement>(dialog, t("setup.qualification.thresholdLabel"));
    choose(bounds[0]!, "reaches");
    type(thresholds[0]!, "1400");
    choose(bounds[1]!, "short_of");
    type(thresholds[1]!, "1200");

    const message = t("validation.qualification_empty_range");
    const stated = [...dialog.querySelectorAll(".qualification-condition")].filter((condition) =>
      condition.textContent?.includes(message),
    );
    expect(stated).toHaveLength(2);
    expect(buttonNamed(t("setup.qualification.confirm"), dialog)!.disabled).toBe(true);
  });

  it("keeps the conditions editable on a frozen discipline", () => {
    mount(setupDetail([discipline({ identity_frozen: true, qualification: [BELOW_1400] })]));
    expect(openDialog()).toBeTruthy();
  });

  it("sends no conditions with a row saved for another reason", async () => {
    const update = vi
      .spyOn(api, "updateDiscipline")
      .mockImplementation(async () => discipline({ qualification: [BELOW_1400], capacity: 30 }));
    const registry = mount(setupDetail([discipline({ qualification: [BELOW_1400] })]));
    const capacity = [...document.querySelectorAll<HTMLInputElement>("input")].find(
      (input) => input.value === "20",
    )!;
    type(capacity, "30");

    const saver = registry.all().find((entry) => entry.id === "disciplines")!.saver;
    await act(async () => {
      await saver.flush();
    });
    expect(update).toHaveBeenCalledTimes(1);
    expect(update.mock.calls[0]![2]).not.toHaveProperty("qualification");
  });
});

describe("with the feature off", () => {
  it("leaves the tab with nothing to save once the refetch carries no conditions", () => {
    // the console answer carries the conditions in force, so turning the
    // feature off empties every row's list without anyone editing a row
    const registry = mount(setupDetail([discipline({ qualification: [BELOW_1400] })]));
    expect(rowLine()).toBe("Kvalifikace: HEMA Rating pod 1400");

    render(setupDetail([discipline()], false), registry);
    expect(pending(registry)).toBe(0);

    render(setupDetail([discipline({ qualification: [BELOW_1400] })]), registry);
    expect(pending(registry)).toBe(0);
    expect(rowLine()).toBe("Kvalifikace: HEMA Rating pod 1400");
  });

  it("offers no control on any row", () => {
    mount(setupDetail([discipline(), discipline({ slug: "LS-Elite", name: "Elite" })], false));
    expect(document.querySelector(".qualification-block")).toBeNull();
    expect(buttonNamed(`+ ${t("setup.disciplines.qualificationAdd")}`)).toBeUndefined();
  });
});

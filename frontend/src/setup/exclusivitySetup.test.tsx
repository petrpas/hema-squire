// @vitest-environment jsdom
import { act } from "react";
import { createRoot, type Root } from "react-dom/client";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { api, type Discipline, type PairHeld, type TournamentDetail } from "../api";
import i18n from "../i18n";
import { DisciplinesSection } from "./DisciplinesSection";
import { SaverRegistry } from "./shared";

// Setup states the exclusive pairs on a line beneath the discipline table and
// edits them in a matrix dialog; confirming stages them in the tab's draft and
// the tab's save sends the whole set after the discipline calls (spec
// discipline-exclusivity, The organizer edits the pairs in a dialog; design
// add-discipline-exclusivity D5).

(globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true;

const t = i18n.getFixedT("cs");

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
  document.body.innerHTML = "";
  vi.restoreAllMocks();
});

function discipline(slug: string, name: string, over: Partial<Discipline> = {}): Discipline {
  return {
    slug,
    name,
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
    hr_category: null,
    ...over,
  } as unknown as Discipline;
}

const LSM = discipline("LSM", "Longsword Men", { gender: "M" });
const LSW = discipline("LSW", "Longsword Women", { gender: "W", ordinal: 1 });
const SA = discipline("SA", "Sabre", { weapon: "SA", ordinal: 2 });
const BASIC = discipline("Basic", "Longsword Basic");
const ELITE = discipline("Elite", "Longsword Elite", { ordinal: 1 });

function setupDetail(
  disciplines: Discipline[],
  {
    pairs = [],
    held = [],
    keptBy = "squire",
  }: { pairs?: [string, string][]; held?: PairHeld[]; keptBy?: string } = {},
): TournamentDetail {
  return {
    slug: "cup",
    local_currency: "CZK",
    currency_mode: "local",
    eur_payments_enabled: false,
    feature_schedule: false,
    feature_payments: false,
    feature_teams: true,
    feature_extras: false,
    feature_qualification: false,
    registrations_kept_by: keptBy,
    extra_items: [],
    disciplines,
    exclusive_pairs: pairs,
    pairs_held: held,
  } as unknown as TournamentDetail;
}

function mount(detail: TournamentDetail) {
  const registry = new SaverRegistry();
  host = document.createElement("div");
  document.body.append(host);
  root = createRoot(host);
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
  // re-registered on every render: read it when it is needed, never kept
  return () => registry.all().find((entry) => entry.id === "disciplines")!.saver;
}

/** The line as read: its lead, then each bulleted pair. */
function line(): string | null {
  const shown = document.querySelector(".exclusivity-line");
  if (shown === null) return null;
  const lead = shown.querySelector("span")?.textContent ?? "";
  return [lead, ...[...shown.querySelectorAll("li")].map((li) => li.textContent)].join(" | ");
}

function pairsLine(...pairs: [string, string][]): string {
  return [
    t("setup.exclusivity.pairsLead"),
    ...pairs.map(([a, b]) => t("setup.exclusivity.pair", { a, b })),
  ].join(" | ");
}

function buttonNamed(text: string, within: ParentNode = document) {
  return [...within.querySelectorAll<HTMLButtonElement>("button")].find(
    (button) => button.textContent?.trim() === text,
  );
}

function openMatrix(): HTMLDialogElement {
  act(() => buttonNamed(t("setup.exclusivity.edit"))!.click());
  const dialog = document.querySelector("dialog");
  expect(dialog).toBeTruthy();
  return dialog!;
}

/** The checkbox of one pair: a cell of the matrix, or the dialog's one
 *  checkbox where there are two disciplines. */
function cell(dialog: Element, a: string, b: string): HTMLInputElement {
  const label = t("setup.exclusivity.pair", { a, b });
  // found by filter: jsdom's selector engine reads the "+" in the label as a
  // combinator even inside a quoted attribute value
  const found =
    [...dialog.querySelectorAll<HTMLInputElement>("input")].find(
      (input) => input.getAttribute("aria-label") === label,
    ) ??
    [...dialog.querySelectorAll<HTMLLabelElement>("label.exclusivity-single")]
      .find((single) => single.textContent === t("setup.exclusivity.single", { a, b }))
      ?.querySelector("input");
  expect(found, label).toBeTruthy();
  return found!;
}

function choose(select: HTMLSelectElement, value: string) {
  act(() => {
    select.value = value;
    select.dispatchEvent(new Event("change", { bubbles: true }));
  });
}

function selectHolding(dialog: Element, value: string): HTMLSelectElement {
  const select = [...dialog.querySelectorAll("select")].find((s) =>
    s.querySelector(`option[value="${value}"]`),
  );
  expect(select).toBeTruthy();
  return select!;
}

/** Drives the identity dialog that is open: weapon, then gender, confirmed. */
function identity(weapon: string | null, gender: "" | "M" | "W") {
  const dialog = document.querySelector("dialog")!;
  if (weapon !== null) choose(selectHolding(dialog, "ME"), weapon);
  choose(selectHolding(dialog, "W"), gender);
  act(() => buttonNamed(t("setup.disciplineDialog.confirm"), dialog)!.click());
  expect(document.querySelector("dialog")).toBeNull();
}

function addRow(weapon: string, gender: "" | "M" | "W") {
  act(() => buttonNamed(`+ ${t("setup.disciplines.add")}`)!.click());
  identity(weapon, gender);
}

function reopenLastRow(gender: "" | "M" | "W") {
  const edits = document.querySelectorAll<HTMLButtonElement>(
    `button[title="${t("setup.disciplines.reopen")}"]`,
  );
  act(() => edits[edits.length - 1]!.click());
  identity(null, gender);
}

describe("where the line is offered", () => {
  it("is hidden with one individual discipline beside a team one", () => {
    mount(
      setupDetail([
        LSM,
        discipline("T-LS", "Týmy LS", { kind: "team", team_min: 3, team_max: 5, ordinal: 1 }),
      ]),
    );
    expect(document.querySelector(".exclusivity-line")).toBeNull();
  });

  it("is hidden where the organizer keeps registrations", () => {
    mount(setupDetail([LSM, LSW], { pairs: [["LSM", "LSW"]], keptBy: "organizer" }));
    expect(document.querySelector(".exclusivity-line")).toBeNull();
  });

  it("counts a row added in the draft", () => {
    mount(setupDetail([LSM]));
    expect(document.querySelector(".exclusivity-line")).toBeNull();
    addRow("SA", "");
    expect(line()).toBe(t("setup.exclusivity.none"));
  });
});

describe("the line", () => {
  function editControl(): HTMLButtonElement {
    const edit = buttonNamed(t("setup.exclusivity.edit"));
    expect(edit).toBeTruthy();
    return edit!;
  }

  it("puts the edit control on a line of its own after the list", () => {
    mount(setupDetail([LSM, LSW, SA], { pairs: [["LSM", "LSW"]] }));
    const list = document.querySelector(".exclusivity-pairs")!;
    const control = editControl();
    expect(list.compareDocumentPosition(control) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    expect(control.parentElement?.textContent).toBe(t("setup.exclusivity.edit"));
  });

  it("keeps the edit control beside the sentence when no pair is held", () => {
    mount(setupDetail([BASIC, ELITE]));
    expect(editControl().parentElement?.querySelector("span")?.textContent).toBe(
      t("setup.exclusivity.none"),
    );
  });

  it("states the seeded pair by the disciplines' names", () => {
    mount(setupDetail([LSM, LSW, SA], { pairs: [["LSM", "LSW"]] }));
    expect(line()).toBe(pairsLine(["Longsword Men", "Longsword Women"]));
  });

  it("states that everything combines where no pair is held", () => {
    mount(setupDetail([BASIC, ELITE]));
    expect(line()).toBe(t("setup.exclusivity.none"));
  });
});

describe("the dialog", () => {
  it("makes tiers exclusive, and the tab's save sends the whole set after the disciplines", async () => {
    const put = vi
      .spyOn(api, "putDisciplineExclusions")
      .mockResolvedValue(setupDetail([BASIC, ELITE], { pairs: [["Basic", "Elite"]] }));
    const saver = mount(setupDetail([BASIC, ELITE]));

    const dialog = openMatrix();
    const tiers = cell(dialog, "Longsword Basic", "Longsword Elite");
    expect(tiers.checked).toBe(true);
    act(() => tiers.click());
    act(() => buttonNamed(t("setup.exclusivity.confirm"), dialog)!.click());

    expect(document.querySelector("dialog")).toBeNull();
    expect(line()).toBe(pairsLine(["Longsword Basic", "Longsword Elite"]));
    expect(put).not.toHaveBeenCalled();
    expect(saver().pendingCount).toBe(1);

    await act(async () => {
      await saver().flush();
    });
    expect(put).toHaveBeenCalledTimes(1);
    const [, sent] = put.mock.calls[0]!;
    expect(sent.map((pair) => [...pair].sort())).toEqual([["Basic", "Elite"]]);
  });

  it("changes nothing when cancelled", () => {
    const saver = mount(setupDetail([LSM, LSW, SA], { pairs: [["LSM", "LSW"]] }));
    const before = saver().pendingCount;

    const dialog = openMatrix();
    act(() => cell(dialog, "Longsword Men", "Longsword Women").click());
    act(() => cell(dialog, "Longsword Men", "Sabre").click());
    act(() => buttonNamed(t("common.cancel"), dialog)!.click());

    expect(document.querySelector("dialog")).toBeNull();
    expect(line()).toBe(pairsLine(["Longsword Men", "Longsword Women"]));
    expect(saver().pendingCount).toBe(before);
  });

  it("states how many live registrations hold a pair it makes exclusive", () => {
    mount(
      setupDetail([discipline("RA", "Rapír", { weapon: "RA" }), SA], {
        held: [{ a: "RA", b: "SA", count: 2 }],
      }),
    );
    const dialog = openMatrix();
    expect(dialog.textContent).not.toContain(
      t("setup.exclusivity.held", { a: "Rapír", b: "Sabre", count: 2 }),
    );

    act(() => cell(dialog, "Rapír", "Sabre").click());

    expect(dialog.textContent).toContain(
      t("setup.exclusivity.held", { a: "Rapír", b: "Sabre", count: 2 }),
    );
  });

  it("holds a discipline added in the draft, with its seed", () => {
    mount(setupDetail([LSM]));
    addRow("LS", "W");

    const dialog = openMatrix();
    const pair = cell(dialog, "Longsword Men", "Longsword Women");
    expect(pair.checked).toBe(false);
  });
});

describe("the seed in the draft", () => {
  it("reseeds an unsaved row when its identity is confirmed again", () => {
    mount(setupDetail([LSW]));
    addRow("LS", "M");
    expect(line()).toBe(pairsLine(["Longsword Women", "Longsword Men"]));

    reopenLastRow("");
    expect(line()).toBe(t("setup.exclusivity.none"));

    reopenLastRow("M");
    expect(line()).toBe(pairsLine(["Longsword Women", "Longsword Men"]));
  });

  it("seeds nothing on a saved row's correction", () => {
    mount(setupDetail([LSM, discipline("LSM-2", "Longsword Men", { gender: "M", ordinal: 1 })]));
    reopenLastRow("W");
    expect(line()).toBe(t("setup.exclusivity.none"));
  });

  it("sends a new row's seed with the save, once the row has its slug", async () => {
    vi.spyOn(api, "addDiscipline").mockResolvedValue(
      discipline("LSW", "Longsword Women", { gender: "W", ordinal: 1 }),
    );
    const put = vi
      .spyOn(api, "putDisciplineExclusions")
      .mockResolvedValue(setupDetail([LSM, LSW], { pairs: [["LSM", "LSW"]] }));
    const saver = mount(setupDetail([LSM]));
    addRow("LS", "W");
    // the new row is the one change: its seed is not counted apart from it
    expect(saver().pendingCount).toBe(1);

    await act(async () => {
      await saver().flush();
    });

    expect(put).toHaveBeenCalledTimes(1);
    const [, sent] = put.mock.calls[0]!;
    expect(sent.map((pair) => [...pair].sort())).toEqual([["LSM", "LSW"]]);
  });
});

describe("the dialog's shape", () => {
  const RA = discipline("RA", "Rapír", { weapon: "RA", ordinal: 3 });

  it("is one checkbox for two disciplines", () => {
    mount(setupDetail([BASIC, ELITE]));
    const dialog = openMatrix();
    expect(dialog.querySelector("table")).toBeNull();
    expect(dialog.querySelectorAll("input[type=checkbox]")).toHaveLength(1);
    expect(cell(dialog, "Longsword Basic", "Longsword Elite").checked).toBe(true);
  });

  it("heads the columns by name up to three, with the diagonal ticked for good", () => {
    mount(setupDetail([LSM, LSW, SA], { pairs: [["LSM", "LSW"]] }));
    const dialog = openMatrix();
    const headings = [...dialog.querySelectorAll("thead th")].map((th) => th.textContent);
    expect(headings).toEqual([
      t("setup.exclusivity.discipline"),
      "Longsword Men",
      "Longsword Women",
      "Sabre",
    ]);
    expect(dialog.querySelector(".exclusivity-number")).toBeNull();
    const diagonal = [...dialog.querySelectorAll<HTMLInputElement>("input:disabled")];
    expect(diagonal).toHaveLength(3);
    expect(diagonal.every((input) => input.checked)).toBe(true);
    expect(cell(dialog, "Longsword Men", "Longsword Women").checked).toBe(false);
  });

  it("numbers the columns beyond three", () => {
    mount(setupDetail([LSM, LSW, SA, RA]));
    const dialog = openMatrix();
    const headings = [...dialog.querySelectorAll("thead th.col-num")].map((th) => th.textContent);
    expect(headings).toEqual(["1", "2", "3", "4"]);
    expect(dialog.querySelectorAll("input:disabled")).toHaveLength(4);
  });

  it("names each pair in a popup over its checkbox, and none on the diagonal", () => {
    mount(setupDetail([LSM, LSW, SA, RA]));
    const dialog = openMatrix();
    const popups = [...dialog.querySelectorAll(".exclusivity-cell-pair")];
    // four disciplines, six pairs below the diagonal
    expect(popups).toHaveLength(6);
    expect(popups[0]?.textContent).toBe(
      t("setup.exclusivity.pair", { a: "Longsword Men", b: "Longsword Women" }),
    );
    for (const diagonal of dialog.querySelectorAll("input:disabled")) {
      expect(diagonal.parentElement?.querySelector(".exclusivity-cell-pair")).toBeNull();
    }
  });
});

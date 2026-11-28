// @vitest-environment jsdom
import { act } from "react";
import { createRoot } from "react-dom/client";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { api, type Discipline, type ExtraItem, type TournamentDetail } from "../api";
import i18n from "../i18n";
import TeamEntryDialog from "./TeamEntryDialog";

// A team entered by hand from the Teams tab (spec team-disciplines, A team
// entered by hand): a dialog shaped as a team — discipline, name, members,
// items, and who registered it as a contact — posting the console's hand entry
// and then saving the members as the organizer's roster edit.

(globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true;

const t = i18n.getFixedT(i18n.language);

function teamDiscipline(slug: string, name: string): Discipline {
  return {
    slug,
    name,
    kind: "team",
    ordinal: 0,
    weapon: "SA",
    gender: "",
    material: "",
    fee: 2850,
    fee_eur: 115,
    team_min: 3,
    team_max: 4,
  } as Discipline;
}

const SABRE = {
  id: 7,
  name: "Sabre",
  category: "rental",
  price: 100,
  max_qty: 4,
  option_label: null,
  option_choices: [],
} as unknown as ExtraItem;

function detail(disciplines: Discipline[] = [teamDiscipline("TSO", "Team Sabre Open")]) {
  const tournament: Partial<TournamentDetail> = {
    slug: "cup",
    timezone: "Europe/Prague",
    registrations_kept_by: "squire",
    local_currency: "CZK",
    disciplines,
    extra_items: [SABRE],
  };
  return tournament as TournamentDetail;
}

let host: HTMLElement | null = null;

function mount(element: React.ReactElement) {
  host = document.createElement("div");
  document.body.append(host);
  const root = createRoot(host);
  act(() => root.render(element));
  return host;
}

function labelled(label: string): HTMLInputElement {
  const found = [...document.querySelectorAll("label.form-field")].find(
    (element) => element.querySelector("span")?.textContent === label,
  );
  return found?.querySelector("input, select, textarea") as HTMLInputElement;
}

function type(control: HTMLInputElement, value: string) {
  act(() => {
    Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value")?.set?.call(control, value);
    control.dispatchEvent(new Event("input", { bubbles: true }));
  });
}

function press(text: string) {
  const button = [...document.querySelectorAll<HTMLButtonElement>("button")]
    .reverse()
    .find((candidate) => candidate.textContent === text);
  if (button === undefined) throw new Error(`no button labelled ${text}`);
  act(() => void button.dispatchEvent(new MouseEvent("click", { bubbles: true })));
}

async function settle() {
  await act(async () => {
    await Promise.resolve();
    await Promise.resolve();
    await Promise.resolve();
  });
}

/** A member named as typed, through the roster's own add-member dialog. */
function addMember(name: string) {
  press(t("roster.add"));
  const dialogs = [...document.querySelectorAll<HTMLElement>(".modal")];
  const input = dialogs[dialogs.length - 1]?.querySelector("input");
  if (!input) throw new Error("no member dialog");
  type(input, name);
  press(t("roster.confirmPlain"));
}

function fillIn() {
  type(labelled(t("teamEntry.name")), "Brno B");
  type(labelled(t("column.name")), "Jana Nováková");
  type(labelled(t("manualEntry.email")), "jana@example.org");
}

beforeEach(() => {
  vi.restoreAllMocks();
  vi.spyOn(api, "itemAvailability").mockResolvedValue([]);
});

afterEach(() => {
  host?.remove();
  host = null;
});

describe("the team dialog", () => {
  it("asks who registered the team as a contact, not as a fencer", () => {
    mount(
      <TeamEntryDialog
        detail={detail()}
        slug="cup"
        initialDiscipline="TSO"
        onEntered={() => {}}
        onClose={() => {}}
      />,
    );

    const labels = [...document.querySelectorAll("label.form-field > span")].map(
      (span) => span.textContent,
    );
    expect(labels).toContain(t("teamEntry.name"));
    expect(labels).toContain(t("column.name"));
    expect(labels).toContain(t("manualEntry.email"));
    expect(labels).not.toContain(t("column.nationality"));
    expect(labels).not.toContain(t("column.club"));
    expect(labels).not.toContain(t("column.hr_id"));
    // the items are the team's, offered as the form offers them
    expect(document.body.textContent).toContain("Sabre");
  });

  it("offers a choice of discipline only where there are two", () => {
    mount(
      <TeamEntryDialog
        detail={detail()}
        slug="cup"
        initialDiscipline="TSO"
        onEntered={() => {}}
        onClose={() => {}}
      />,
    );
    expect(labelled(t("teamEntry.discipline"))).toBeUndefined();
    host?.remove();

    mount(
      <TeamEntryDialog
        detail={detail([
          teamDiscipline("TSO", "Team Sabre Open"),
          teamDiscipline("TLS", "Team LS"),
        ])}
        slug="cup"
        initialDiscipline="TLS"
        onEntered={() => {}}
        onClose={() => {}}
      />,
    );
    expect((labelled(t("teamEntry.discipline")) as unknown as HTMLSelectElement).value).toBe("TLS");
  });

  it("enters the team, then saves its members as the organizer's roster edit", async () => {
    const create = vi
      .spyOn(api, "createManualRow")
      .mockResolvedValue({ row_id: null, registration_id: 3, team_ids: [41] });
    const roster = vi.spyOn(api, "consoleUpdateRoster").mockResolvedValue({} as never);
    const onEntered = vi.fn();
    const onClose = vi.fn();
    mount(
      <TeamEntryDialog
        detail={detail()}
        slug="cup"
        initialDiscipline="TSO"
        onEntered={onEntered}
        onClose={onClose}
      />,
    );

    fillIn();
    addMember("Adam Procházka");
    addMember("Pavel Grussmann");
    press(t("teamEntry.submit"));
    await settle();

    expect(create).toHaveBeenCalledWith(
      "cup",
      expect.objectContaining({
        name: "Jana Nováková",
        email: "jana@example.org",
        disciplines: [],
        teams: [{ slug: "TSO", name: "Brno B" }],
      }),
    );
    expect(roster).toHaveBeenCalledWith("cup", 41, [
      expect.objectContaining({ id: null, name: "Adam Procházka" }),
      expect.objectContaining({ id: null, name: "Pavel Grussmann" }),
    ]);
    expect(onEntered).toHaveBeenCalled();
    expect(onClose).toHaveBeenCalled();
  });

  it("holds the registration under the team's name where nobody is named", async () => {
    const create = vi
      .spyOn(api, "createManualRow")
      .mockResolvedValue({ row_id: null, registration_id: 3, team_ids: [41] });
    mount(
      <TeamEntryDialog
        detail={detail()}
        slug="cup"
        initialDiscipline="TSO"
        onEntered={() => {}}
        onClose={() => {}}
      />,
    );

    type(labelled(t("teamEntry.name")), "Brno B");
    press(t("teamEntry.submit"));
    await settle();

    expect(create).toHaveBeenCalledWith(
      "cup",
      expect.objectContaining({ name: "Brno B", email: null }),
    );
  });

  it("says so where the team is entered and its roster is not saved", async () => {
    vi.spyOn(api, "createManualRow").mockResolvedValue({
      row_id: null,
      registration_id: 3,
      team_ids: [41],
    });
    vi.spyOn(api, "consoleUpdateRoster").mockRejectedValue(new Error("network"));
    const onEntered = vi.fn();
    const onClose = vi.fn();
    mount(
      <TeamEntryDialog
        detail={detail()}
        slug="cup"
        initialDiscipline="TSO"
        onEntered={onEntered}
        onClose={onClose}
      />,
    );

    fillIn();
    addMember("Adam Procházka");
    press(t("teamEntry.submit"));
    await settle();

    // the team stands, so the view is read again; the dialog stays to say why
    // its roster is empty
    expect(onEntered).toHaveBeenCalled();
    expect(onClose).not.toHaveBeenCalled();
    expect(document.body.textContent).toContain(t("teamEntry.rosterNotSaved"));
  });
});

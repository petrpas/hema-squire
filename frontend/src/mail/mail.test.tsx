// @vitest-environment jsdom
import { act } from "react";
import { createRoot, type Root } from "react-dom/client";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { api, type MailMessage, type MailRow } from "../api";
import i18n from "../i18n";
import MailPhase from "./MailPhase";

// The Mail phase (spec mail-console): who is listed, which messages are shown
// and how, and what is copied.

(globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true;

function row(id: number, name: string, fields: Partial<MailRow> = {}): MailRow {
  return {
    id: `reg:${id}`,
    registration_id: id,
    name,
    fights: true,
    teams: [],
    disciplines: ["LS"],
    email: `${id}@example.com`,
    live: true,
    ...fields,
  };
}

function message(id: number, registration: number | null, fields: Partial<MailMessage> = {}) {
  return {
    id,
    registration_id: registration,
    recipient: `${registration}@example.com`,
    subject: `Subject ${id}`,
    created_at: "2026-12-01T10:00:00+00:00",
    sent_at: "2026-12-01T10:00:05+00:00",
    failed_at: null,
    state: "sent",
    last_error: null,
    ...fields,
  } satisfies MailMessage;
}

const ROWS = [
  row(1, "Václav Pekárek", {
    email: "Klub@example.com",
    teams: [{ name: "Vlci", discipline: "TEAM" }],
  }),
  row(2, "Eva Malá", {
    fights: false,
    disciplines: [],
    teams: [{ name: "Lišky", discipline: "TEAM" }],
    email: "klub@example.com",
  }),
  row(3, "Bez Adresy", { email: null }),
  row(4, "Zrušený Šermíř", { live: false }),
];

const MESSAGES = [
  message(14, 4),
  message(13, 1, { recipient: "departed@example.com" }),
  message(12, 2, {
    state: "waiting",
    sent_at: null,
    last_error: "mailbox full",
    recipient: "klub@example.com",
  }),
  message(11, 1, {
    state: "failed",
    sent_at: null,
    failed_at: "2026-12-03T10:00:00+00:00",
    last_error: "no such user",
    recipient: "klub@example.com",
  }),
];

let root: Root | null = null;
let host: HTMLElement;
const writeText = vi.fn(async (_text: string) => {});

beforeEach(async () => {
  vi.restoreAllMocks();
  writeText.mockClear();
  Object.defineProperty(navigator, "clipboard", { value: { writeText }, configurable: true });
  await i18n.changeLanguage("en");
});

afterEach(() => {
  act(() => root?.unmount());
  vi.unstubAllGlobals();
  Reflect.deleteProperty(navigator, "clipboard");
  document.body.innerHTML = "";
});

async function settle() {
  await act(async () => {
    for (let i = 0; i < 6; i++) await Promise.resolve();
  });
}

const DISCIPLINES = [
  { slug: "LS", name: "Longsword" },
  { slug: "TEAM", name: "Team longsword" },
];

async function open(
  rows = ROWS,
  messages: MailMessage[] = MESSAGES,
  disciplines: typeof DISCIPLINES = DISCIPLINES,
) {
  vi.spyOn(api, "mail").mockResolvedValue({ rows, messages });
  host = document.createElement("div");
  document.body.append(host);
  root = createRoot(host);
  act(() =>
    root?.render(
      <MailPhase
        slug="cup"
        timezone="Europe/Prague"
        disciplines={disciplines}
        revision={0}
        renderRail={(panel) => <aside className="rail">{panel}</aside>}
      />,
    ),
  );
  await settle();
}

const recipients = () => [...host.querySelectorAll(".mail-recipients .mail-row")];
const messages = () => [...host.querySelectorAll(".mail-message-list .mail-row")];
const names = () => recipients().map((r) => r.querySelector(".mail-pick > span")?.textContent);
const subjects = () => messages().map((m) => m.querySelector(".mail-pick > span")?.textContent);

async function click(element: Element | null | undefined) {
  if (!element) throw new Error("nothing to click");
  await act(async () => {
    element.dispatchEvent(new MouseEvent("click", { bubbles: true }));
  });
  await settle();
}

const pick = (index: number) => click(recipients()[index]?.querySelector(".mail-pick"));

function type(selector: string, value: string) {
  const field = host.querySelector<HTMLInputElement | HTMLSelectElement>(selector);
  if (!field) throw new Error(`no ${selector}`);
  const setter = Object.getOwnPropertyDescriptor(Object.getPrototypeOf(field), "value")?.set;
  act(() => {
    setter?.call(field, value);
    field.dispatchEvent(new Event(selector === "select" ? "change" : "input", { bubbles: true }));
  });
}

function buttonNamed(key: string) {
  return [...host.querySelectorAll("button")].find((b) => b.textContent === i18n.t(key));
}

async function copyAll(): Promise<string | undefined> {
  await click(buttonNamed("mail.copyAll"));
  await click(buttonNamed("common.copy"));
  await click(buttonNamed("common.close"));
  return writeText.mock.lastCall?.[0];
}

describe("the recipient list", () => {
  it("names the fencer first, the team first where its holder fights nothing", async () => {
    await open();
    expect(names()).toEqual([
      "Václav Pekárek · Vlci",
      "Lišky · Eva Malá",
      "Bez Adresy",
      `Zrušený Šermíř · ${i18n.t("mail.notLive")}`,
    ]);
  });

  it("copies the address on the row, and offers nothing where there is none", async () => {
    await open();
    await click(recipients()[0]?.querySelector(".slip-copy"));
    expect(writeText).toHaveBeenCalledWith("Klub@example.com");
    expect(recipients()[2]?.textContent).toContain(i18n.t("mail.noAddress"));
    expect(recipients()[2]?.querySelector(".slip-copy")).toBeNull();
  });

  it.each([
    ["pekarek", ["Václav Pekárek · Vlci"]],
    ["lisky", ["Lišky · Eva Malá"]],
    ["KLUB@", ["Václav Pekárek · Vlci", "Lišky · Eva Malá"]],
    ["nobody", []],
  ])("finds %s by name, team or address", async (needle, expected) => {
    await open();
    type("input", needle);
    expect(names()).toEqual(expected);
  });

  it("narrows to a discipline, a team's included", async () => {
    await open();
    type("select", "TEAM");
    expect(names()).toEqual(["Václav Pekárek · Vlci", "Lišky · Eva Malá"]);
  });
});

describe("the messages", () => {
  it("lists every message in the order given while nobody is selected", async () => {
    await open();
    expect(subjects()).toEqual(["Subject 14", "Subject 13", "Subject 12", "Subject 11"]);
  });

  it("lists the selected registration's, and names a recipient who is not its own", async () => {
    await open();
    await pick(0);
    expect(subjects()).toEqual(["Subject 13", "Subject 11"]);
    // the address differs from the row's in one, and in letter case alone in the other
    expect(messages()[0]?.querySelector(".mail-to")?.textContent).toBe("departed@example.com");
    expect(messages()[1]?.querySelector(".mail-to")).toBeNull();

    await click(buttonNamed("mail.allMessages"));
    expect(subjects()).toHaveLength(4);
  });

  it("does not give a row without a registration the messages that lost theirs", async () => {
    await open([row(9, "Ruka", { id: "man:9", registration_id: null })], [message(1, null)]);
    expect(subjects()).toHaveLength(1);
    await pick(0);
    expect(subjects()).toHaveLength(0);
  });

  it("states each delivery state, and the error of what has not gone out", async () => {
    await open();
    const stated = messages().map((m) => m.querySelector(".mail-facts")?.textContent ?? "");
    expect(stated[0]).toContain(i18n.t("mail.state.sent"));
    expect(stated[0]).not.toContain(i18n.t("mail.lastError", { error: "" }));
    expect(stated[2]).toContain(i18n.t("mail.state.waiting"));
    expect(stated[2]).toContain("mailbox full");
    expect(stated[3]).toContain(i18n.t("mail.state.failed"));
    expect(stated[3]).toContain("no such user");
  });

  it("previews a message as plain text, its withheld link and attachments named", async () => {
    await open();
    const note = "[A personal link for managing the registration was here. It is not shown.]";
    const read = vi.spyOn(api, "mailMessage").mockResolvedValue({
      ...message(14, 4),
      text: `Hello <b>there</b>\n\n${note}`,
      attachments: ["platba-celkem.png", "platba-celkem-eur.png"],
    });
    await click(messages()[0]?.querySelector(".mail-pick"));

    expect(read).toHaveBeenCalledWith("cup", 14);
    const text = host.querySelector(".mail-text");
    expect(text?.textContent).toBe(`Hello <b>there</b>\n\n${note}`);
    expect(text?.children).toHaveLength(0);
    expect(host.querySelector(".mail-attachments")?.textContent).toContain(
      "platba-celkem.png, platba-celkem-eur.png",
    );
    expect(host.querySelector("article img, article a")).toBeNull();
  });
});

describe("the operations panel", () => {
  it("copies each live address once, and counts those without one", async () => {
    await open([...ROWS, row(5, "Jan")]);
    const rail = host.querySelector(".rail")?.textContent ?? "";
    expect(rail).toContain(i18n.t("mail.addressCount", { count: 2 }));
    expect(rail).toContain(i18n.t("mail.missingCount", { count: 1 }));
    expect(rail).toContain(i18n.t("mail.blindCopy"));
    expect(await copyAll()).toBe("Klub@example.com, 5@example.com");
  });

  it("follows the search and the discipline", async () => {
    await open([...ROWS, row(5, "Jan", { disciplines: ["SA"] })]);
    type("select", "TEAM");
    expect(await copyAll()).toBe("Klub@example.com");
    type("select", "");
    type("input", "jan");
    expect(await copyAll()).toBe("5@example.com");
  });

  it("copies one discipline chosen in the dialog, whatever the list shows", async () => {
    await open([...ROWS, row(5, "Jan")]);
    type("select", "TEAM");
    await click(buttonNamed("mail.copyAll"));
    const options = [...host.querySelectorAll(".mail-copy-option")];
    expect(options.map((option) => option.textContent)).toEqual([
      `${i18n.t("mail.everyDiscipline")}2`,
      "Longsword2",
      "Team longsword1",
    ]);
    // it opens on the discipline the list is narrowed to
    expect(options[2]?.querySelector("input")?.checked).toBe(true);

    await click(options[1]?.querySelector("input"));
    await click(buttonNamed("common.copy"));
    expect(writeText.mock.lastCall?.[0]).toBe("Klub@example.com, 5@example.com");
  });

  it.each([
    ["no discipline", []],
    ["a single discipline", DISCIPLINES.slice(0, 1)],
  ])("offers no choice and copies at once with %s", async (_, disciplines) => {
    await open(ROWS, MESSAGES, disciplines);
    expect(host.querySelector("select")).toBeNull();
    await click(buttonNamed("mail.copyAll"));
    expect(writeText.mock.lastCall?.[0]).toBe("Klub@example.com");
  });

  it("offers no copy where the browser has no clipboard", async () => {
    Reflect.deleteProperty(navigator, "clipboard");
    await open();
    expect(buttonNamed("mail.copyAll")).toBeUndefined();
    expect(host.querySelector(".slip-copy")).toBeNull();
  });
});

describe("a narrow screen", () => {
  it("puts the messages in the list's place, with a way back", async () => {
    vi.stubGlobal("matchMedia", () => ({
      matches: true,
      addEventListener: () => {},
      removeEventListener: () => {},
    }));
    await open();
    expect(messages()).toHaveLength(0);

    await pick(0);
    expect(recipients()).toHaveLength(0);
    expect(subjects()).toEqual(["Subject 13", "Subject 11"]);

    await click(buttonNamed("mail.back"));
    expect(recipients()).toHaveLength(4);
    expect(messages()).toHaveLength(0);

    await click(buttonNamed("mail.allMessages"));
    expect(subjects()).toHaveLength(4);
  });
});

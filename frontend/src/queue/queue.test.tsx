// @vitest-environment jsdom
import { act } from "react";
import { createRoot } from "react-dom/client";
import { renderToStaticMarkup } from "react-dom/server";
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from "vitest";

import {
  ApiError,
  api,
  type ExportBandTab,
  type LapsedTeam,
  type Queue,
  type QueueTeam,
  type SheetRow,
} from "../api";
import RosterTable from "../export/RosterTable";
import i18n from "../i18n";
import QueuePhase from "./QueuePhase";
import QueueRoster from "./QueueRoster";
import SeatingCard from "./SeatingCard";
import TeamRoster from "./TeamRoster";

// The Queue phase (spec `seating-queue`, Queue view for the organizer): the
// Export roster's rows, order and line, two arrows offered only where the
// server would act, refusals in words, and the settle action in the rail.

(globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true;

function row(id: string, name: string, fields: Partial<SheetRow> = {}): SheetRow {
  return {
    id,
    number: null,
    name,
    nationality: "CZ",
    club: null,
    hr_id: null,
    hr_name: null,
    hr_nationality: null,
    hr_club: null,
    disciplines: ["LS"],
    substitute_for: [],
    queued_since: {},
    conditional: [],
    state: "reserved",
    registration_id: Number(id.split(":")[1]),
    vs: null,
    paid: false,
    registered_at: "2026-03-01T08:00:00+00:00",
    total_amount: 1750,
    outstanding_amount: "1750.00",
    outstanding_currency: "CZK",
    problems: null,
    expires_at: "2026-03-12T10:00:00+00:00",
    paid_at: null,
    weapon_rentals: [],
    afterparty: false,
    aftersparring: false,
    notes: null,
    ...fields,
  } as SheetRow;
}

const queued = (id: string, name: string, moment: string, registeredAt = moment) =>
  row(id, name, {
    disciplines: [],
    substitute_for: ["LS"],
    queued_since: { LS: moment },
    registered_at: registeredAt,
    outstanding_amount: "0",
    expires_at: null,
  });

const paid = row("reg:1", "Paid One", { paid: true, outstanding_amount: "0" });
const owing = row("reg:2", "Owing Two");
const waiting = queued("reg:3", "Waiting Three", "2026-03-05T09:00:00+00:00");
const demoted = queued(
  "reg:4",
  "Demoted Four",
  "2026-04-01T22:00:00+00:00",
  "2026-02-01T08:00:00+00:00",
);
const ROWS = [demoted, paid, waiting, owing];

function roster(rows: SheetRow[], free: number, sabreFree = 0): string {
  return renderToStaticMarkup(
    <QueueRoster
      rows={rows}
      slug="LS"
      capacity={2}
      freeBySlug={{ LS: free, SA: sabreFree }}
      timezone="Europe/Prague"
      busy={false}
      onPromote={() => {}}
      onReturn={() => {}}
    />,
  );
}

function names(html: string): string[] {
  const doc = new DOMParser().parseFromString(`<table>${html}</table>`, "text/html");
  return [...doc.querySelectorAll("tbody tr")].map((tr) =>
    tr.classList.contains("export-line") ? "—line—" : (tr.children[1]?.textContent ?? ""),
  );
}

beforeAll(async () => {
  await i18n.changeLanguage("cs");
});

describe("the Queue roster", () => {
  it("lists the rows, order and line the Export roster lists", () => {
    const exported = renderToStaticMarkup(
      <RosterTable
        rows={ROWS}
        slug="LS"
        capacity={2}
        lineKind="queue"
        seeded={false}
        edited={() => false}
        onRate={() => {}}
      />,
    );
    expect(names(roster(ROWS, 0))).toEqual(names(exported));
    expect(names(roster(ROWS, 0))).toEqual([
      "Paid One",
      "Owing Two",
      "—line—",
      "Waiting Three",
      "Demoted Four",
    ]);
  });

  it("states the money above the line and the queue moment below it", () => {
    const html = roster(ROWS, 0);
    expect(html).toContain("zaplaceno");
    expect(html).toContain("dluží 1");
    expect(html).toContain("do 12. 3. 2026");
    expect(html).toContain("1. registrace 5. 3. 2026 10:00");
    expect(html).toContain("2. ve frontě od 2. 4. 2026 00:00, přesun pro nezaplacení");
  });

  it("offers no promotion into a full discipline and no return of a paid seat", () => {
    const full = roster(ROWS, 0);
    expect(full).not.toContain("posunout na místo");
    // the one return offered is the unpaid seat's
    expect(full.match(/vrátit do fronty/g)).toHaveLength(1);

    const open = roster(ROWS, 1);
    expect(open.match(/posunout na místo/g)).toHaveLength(2);
  });

  it("withholds the arrow from a registration waiting on a full discipline of its condition", () => {
    // waits for Longsword and Sabre together: Longsword has a place, Sabre none
    const conditional = {
      ...queued("reg:5", "Both Five", "2026-03-06T09:00:00+00:00"),
      conditional: ["LS", "SA"],
    };
    const blocked = roster([paid, conditional], 1, 0);
    expect(blocked).toContain("čeká i na: SA");
    expect(blocked).not.toContain("posunout na místo");
    // a later fencer in the same queue may be promoted past it
    const later = queued("reg:6", "Later Six", "2026-03-07T09:00:00+00:00");
    expect(roster([paid, conditional, later], 1, 0).match(/posunout na místo/g)).toHaveLength(1);
    // with Sabre free as well, it carries the arrow
    expect(roster([paid, conditional], 1, 1)).toContain("posunout na místo");
  });

  it("states a payment held from the queue", () => {
    const held = { ...waiting, payment_held: true };
    expect(roster([paid, held], 0)).toContain("platba držena");
    expect(roster([paid, waiting], 0)).not.toContain("platba držena");
  });

  it("gives a row with no registration no arrow, and says it holds no seat", () => {
    const imported = row("imp:9", "Imported Nine", { registration_id: null });
    const html = roster([imported], 1);
    expect(html).not.toContain("row-action");
    expect(html).toContain("zatím nedrží místo");
  });
});

describe("the Export roster", () => {
  it("offers no arrow on any row", () => {
    const html = renderToStaticMarkup(
      <RosterTable
        rows={ROWS}
        slug="LS"
        capacity={2}
        lineKind="queue"
        seeded={false}
        edited={() => false}
        onRate={() => {}}
      />,
    );
    expect(html).not.toContain("posunout na místo");
    expect(html).not.toContain("vrátit do fronty");
  });
});

const SUMMARY: Queue = {
  seating_deadline: "2026-10-01",
  seating_settled_at: null,
  pending_demotions: 11,
  pending_team_waitlistings: 4,
  team_disciplines: [],
  disciplines: [{ slug: "LS", name: "LS", capacity: 2, taken: 2, free: 0, queued: 1 }],
};

let host: HTMLElement | null = null;

function mount(node: React.ReactNode) {
  host = document.createElement("div");
  document.body.append(host);
  const root = createRoot(host);
  act(() => root.render(node));
  return host;
}

async function flush() {
  await act(async () => {
    for (let i = 0; i < 6; i++) await Promise.resolve();
  });
}

afterEach(() => {
  host?.remove();
  host = null;
  vi.restoreAllMocks();
});

describe("the seating rail card", () => {
  it("confirms settlement stating the registrations and the teams it will move", () => {
    const view = mount(
      <SeatingCard
        summary={SUMMARY}
        discipline={SUMMARY.disciplines[0] ?? null}
        timezone="Europe/Prague"
        busy={false}
        outcome={null}
        onSettle={() => {}}
      />,
    );
    const button = [...view.querySelectorAll("button")].find(
      (candidate) => candidate.textContent === "Uzavřít místa",
    );
    act(() => button?.click());
    const text = document.body.textContent ?? "";
    expect(text).toContain("11 registrací stále dluží peníze");
    expect(text).toContain("4 týmy přesunou na čekací listinu");
    expect(text).toContain("nelze vzít zpět");
  });

  it("states when seating settled and offers no action afterwards", () => {
    const view = mount(
      <SeatingCard
        summary={{ ...SUMMARY, seating_settled_at: "2026-09-20T08:00:00+00:00" }}
        discipline={null}
        timezone="Europe/Prague"
        busy={false}
        outcome={null}
        onSettle={() => {}}
      />,
    );
    expect(view.textContent).toContain("Místa uzavřena 20. 9. 2026");
    expect(view.querySelector("button")).toBeNull();
  });
});

describe("a refused arrow", () => {
  const TABS: ExportBandTab[] = [
    {
      kind: "fencers",
      key: "",
      label: "",
      capacity: null,
      line: null,
      teams: false,
      free: false,
      lists: [],
      count: 3,
      queued: 0,
    },
    {
      kind: "discipline",
      key: "LS",
      label: "LS",
      capacity: 2,
      line: "queue",
      teams: false,
      free: false,
      lists: [],
      count: 2,
      queued: 1,
    },
  ];

  beforeEach(() => {
    vi.spyOn(api, "exportTabs").mockResolvedValue(TABS);
    vi.spyOn(api, "queue").mockResolvedValue({
      ...SUMMARY,
      disciplines: [{ slug: "LS", name: "LS", capacity: 2, taken: 1, free: 1, queued: 1 }],
    });
    vi.spyOn(api, "exportTable").mockResolvedValue({
      ...TABS[1],
      rows: [paid, waiting],
    } as never);
  });

  it("is stated in words, not as the server's code", async () => {
    vi.spyOn(api, "admitSubstitute").mockRejectedValue(new ApiError(409, "discipline_full"));
    const onChanged = vi.fn();
    const view = mount(
      <QueuePhase
        slug="cup"
        timezone="Europe/Prague"
        teams={false}
        revision={0}
        onChanged={onChanged}
        renderRail={(panel) => <aside>{panel}</aside>}
      />,
    );
    await flush();
    const promote = view.querySelector<HTMLButtonElement>("button[title^='Posunout']");
    expect(promote).not.toBeNull();
    act(() => promote?.click());
    await flush();
    expect(view.textContent).toContain("Disciplína je mezitím plná");
    expect(view.textContent).not.toContain("discipline_full");
    expect(onChanged).toHaveBeenCalled();
  });
});

describe("the band", () => {
  it("lists a team discipline once, as its team waitlist", async () => {
    const tab = (key: string, teams: boolean): ExportBandTab => ({
      kind: "discipline",
      key,
      label: key,
      capacity: 2,
      line: "queue",
      teams,
      free: false,
      lists: [],
      count: 2,
      queued: 0,
    });
    // Export gives a team discipline a discipline tab of its own; its seats
    // are the team waitlist's, not a roster of fencers
    vi.spyOn(api, "exportTabs").mockResolvedValue([tab("LS", false), tab("TM", true)]);
    vi.spyOn(api, "queue").mockResolvedValue({
      ...SUMMARY,
      team_disciplines: [{ slug: "TM", name: "TM", capacity: 2, taken: 2, free: 0, queued: 0 }],
    });
    vi.spyOn(api, "exportTable").mockResolvedValue({ ...tab("LS", false), rows: [] } as never);
    vi.spyOn(api, "queueTeams").mockResolvedValue([]);
    const view = mount(
      <QueuePhase
        slug="cup"
        timezone="Europe/Prague"
        teams={true}
        revision={0}
        onChanged={() => {}}
        renderRail={(panel) => <aside>{panel}</aside>}
      />,
    );
    await flush();
    expect(view.querySelectorAll(".stage-control-band button")).toHaveLength(2);
  });
});

describe("the team roster", () => {
  function team(id: number, name: string, fields: Partial<QueueTeam> = {}): QueueTeam {
    return {
      team_id: id,
      registration_id: id,
      name,
      entering_fencer: `Entrant ${id}`,
      members: 2,
      team_min: 1,
      team_max: 3,
      waitlisted: false,
      waitlist_position: null,
      waitlisted_since: "2026-03-01T08:00:00+00:00",
      demoted: false,
      paid: false,
      settled_by_hand: false,
      outstanding_amount: "3000.00",
      outstanding_currency: "CZK",
      expires_at: null,
      ...fields,
    };
  }

  function teams(rows: QueueTeam[], free: number, lapsed: LapsedTeam[] = []): string {
    return renderToStaticMarkup(
      <TeamRoster
        rows={rows}
        lapsed={lapsed}
        free={free}
        timezone="Europe/Prague"
        busy={false}
        onAdmit={() => {}}
        onReturn={() => {}}
      />,
    );
  }

  const paidTeam = team(1, "Paid Wolves", { paid: true, outstanding_amount: "0" });
  const owingTeam = team(2, "Owing Bears");
  const waitingTeam = team(3, "Waiting Owls", {
    waitlisted: true,
    waitlist_position: 1,
    waitlisted_since: "2026-04-01T22:00:00+00:00",
    demoted: true,
  });

  it("draws the line at the seated teams and states each waiting team's moment", () => {
    const html = teams([paidTeam, owingTeam, waitingTeam], 0);
    expect(html.indexOf("Owing Bears")).toBeLessThan(html.indexOf("kapacita týmů"));
    expect(html.indexOf("kapacita týmů")).toBeLessThan(html.indexOf("Waiting Owls"));
    expect(html).toContain("1. ve frontě od 2. 4. 2026 00:00, přesun pro nezaplacení");
    expect(html).toContain("dluží 3");
  });

  it("offers admission only into a free slot and return only of an unpaid team", () => {
    const full = teams([paidTeam, owingTeam, waitingTeam], 0);
    expect(full).not.toContain("přijmout tým");
    expect(full.match(/vrátit na čekací listinu/g)).toHaveLength(1);
    expect(teams([paidTeam, owingTeam, waitingTeam], 1)).toContain("přijmout tým");
  });

  it("lists a lapsed team below the waitlist with neither arrow nor position", () => {
    const gone: LapsedTeam = {
      id: 9,
      name: "Gone Foxes",
      entering_fencer: "F9",
      entering_email: null,
      members: [],
      reason: "expired",
      lapsed_at: "2026-11-12T09:00:00Z",
      held_amount: null,
      held_currency: null,
    };
    const html = teams([paidTeam, waitingTeam], 1, [gone]);
    expect(html.indexOf("Waiting Owls")).toBeLessThan(html.indexOf("propadlé a zrušené"));
    expect(html.indexOf("propadlé a zrušené")).toBeLessThan(html.indexOf("Gone Foxes"));
    expect(html).toContain("propadla 12. 11. 2026");
    // one admit arrow, the waiting team's: none on the lapsed row
    expect(html.match(/přijmout tým/g)).toHaveLength(1);
    expect(teams([], 1, [gone])).toContain("Gone Foxes");
  });
});

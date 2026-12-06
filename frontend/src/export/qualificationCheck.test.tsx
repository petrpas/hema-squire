// @vitest-environment jsdom
import { act } from "react";
import { createRoot, type Root } from "react-dom/client";
import { renderToStaticMarkup } from "react-dom/server";
import { afterEach, beforeEach, describe, expect, it } from "vitest";

import type { Criterion, RowQualification, SheetRow } from "../api";
import i18n from "../i18n";
import QueueRoster from "../queue/QueueRoster";
import { ROSTER_COLUMNS, toTsv } from "./columns";
import QualificationBlock from "./QualificationBlock";
import RosterTable from "./RosterTable";
import { ratingsState } from "./ratingsState";

// A row judged against its discipline's HEMA Ratings conditions, as the
// console marks it: the failing figure in the alert ink with its hint and the
// accept control, the accepted one faded with the edit mark, "inactive" in the
// rank cell, and the rail card's counts — none of it in the copy (spec
// qualification-check, export-tables).

(globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true;

const t = i18n.getFixedT("cs");

const BELOW_1400: Criterion = { kind: "hr_rating", bound: "short_of", threshold: 1400, text: null };
const TOP_300: Criterion = { kind: "hr_rank", bound: "reaches", threshold: 300, text: null };
const NO_MEDAL: Criterion = { kind: "text", bound: null, threshold: null, text: "bez medaile" };
const CONDITIONS = [BELOW_1400, TOP_300];

function row(
  id: string,
  name: string,
  rating: number | null,
  rank: number | null,
  qualification?: RowQualification,
  fields: Partial<SheetRow> = {},
): SheetRow {
  return {
    id,
    number: null,
    name,
    nationality: "CZ",
    club: null,
    hr_id: 1,
    disciplines: ["B"],
    substitute_for: [],
    queued_since: {},
    state: "reserved",
    registration_id: 1,
    paid: true,
    registered_at: null,
    ratings: { B: rating },
    ranks: { B: rank },
    inactive: [],
    qualification,
    ...fields,
  } as unknown as SheetRow;
}

const fails = (...failed: number[]): RowQualification => ({
  state: "fails",
  failed,
  accepted: false,
});

function roster(rows: SheetRow[], onAccept?: (row: SheetRow) => void): string {
  return renderToStaticMarkup(
    <RosterTable
      rows={rows}
      slug="B"
      capacity={null}
      lineKind="capacity"
      seeded={false}
      edited={() => false}
      onRate={() => {}}
      conditions={CONDITIONS}
      onAccept={onAccept}
    />,
  );
}

/** The cells of the one row a static roster draws, by column. */
function cells(html: string): HTMLTableCellElement[] {
  const holder = document.createElement("div");
  holder.innerHTML = html;
  return [...holder.querySelectorAll("tbody tr:not(.export-line) td")] as HTMLTableCellElement[];
}

const RATING_AT = 5;
const RANK_AT = 6;

beforeEach(() => {
  void i18n.changeLanguage("cs");
});

describe("a failing row on the discipline tab", () => {
  it("puts the rating cell in the alert ink, its hint naming the condition", () => {
    const rating = cells(roster([row("reg:1", "Jan", 1452.7, 80, fails(0))], () => {}))[RATING_AT];
    const alert = rating?.querySelector(".cell-alert");
    expect(alert?.textContent).toBe("1452.7");
    expect(alert?.getAttribute("title")).toBe("HEMA Rating pod 1400");
    expect(rating?.querySelector(".cell-accept")?.getAttribute("title")).toBe(
      t("export.qualification.accept"),
    );
  });

  it("marks the rank cell for a rank failure and leaves the rating alone", () => {
    const drawn = cells(roster([row("reg:1", "Jan", 1200, 412, fails(1))], () => {}));
    expect(drawn[RANK_AT]?.querySelector(".cell-alert")?.textContent).toBe("412");
    expect(drawn[RANK_AT]?.querySelector(".cell-alert")?.getAttribute("title")).toBe(
      "HEMA Rank v top 300",
    );
    expect(drawn[RATING_AT]?.querySelector(".cell-alert")).toBeNull();
  });

  it("reads accepted in faded ink with the edit mark, and offers nothing more to accept", () => {
    const accepted = { ...fails(0), accepted: true };
    const rating = cells(roster([row("reg:1", "Jan", 1452.7, 80, accepted)], () => {}))[RATING_AT];
    const mark = rating?.querySelector(".cell-accepted");
    expect(mark?.classList.contains("cell-edited")).toBe(true);
    expect(mark?.getAttribute("title")).toBe(
      t("export.qualification.accepted", { conditions: "HEMA Rating pod 1400" }),
    );
    expect(rating?.querySelector(".cell-alert")).toBeNull();
    expect(rating?.querySelector(".cell-accept")).toBeNull();
  });

  it("leaves a waiting row and a row that meets unmarked", () => {
    const html = roster([
      row("reg:1", "Waits", 1500, 10, { state: "waiting", failed: [], accepted: false }),
      row("reg:2", "Meets", 900, 4000, { state: "meets", failed: [], accepted: false }),
    ]);
    expect(html).not.toContain("cell-alert");
    expect(html).not.toContain("cell-accept");
  });
});

describe("the accept control", () => {
  let host: HTMLElement | null = null;
  let root: Root | null = null;

  afterEach(() => {
    act(() => root?.unmount());
    host?.remove();
    host = null;
    root = null;
  });

  it("accepts the row without opening the rating editor", () => {
    const accepted: string[] = [];
    host = document.createElement("div");
    document.body.append(host);
    root = createRoot(host);
    act(() =>
      root?.render(
        <RosterTable
          rows={[row("reg:1", "Jan", 1452.7, 80, fails(0))]}
          slug="B"
          capacity={null}
          lineKind="capacity"
          seeded={false}
          edited={() => false}
          onRate={() => {}}
          conditions={CONDITIONS}
          onAccept={(accepting) => accepted.push(accepting.id)}
        />,
      ),
    );

    act(() => host!.querySelector<HTMLButtonElement>(".cell-accept")!.click());

    expect(accepted).toEqual(["reg:1"]);
    expect(host.querySelector("input.cell-input")).toBeNull();
  });
});

describe("an inactive fencer's rank", () => {
  const inactive = row("reg:1", "Ota", 1471.9, null, undefined, { inactive: ["B"] });

  it("reads inactive on screen", () => {
    expect(cells(roster([inactive]))[RANK_AT]?.textContent).toBe(t("export.inactive"));
  });

  it("leaves empty in the copy", () => {
    const tsv = toTsv(ROSTER_COLUMNS(t, "B"), [inactive], (id) => id);
    const copied = tsv.split("\n")[1]?.split("\t");
    expect(copied?.[RATING_AT]).toBe("1471.9");
    expect(copied?.[RANK_AT]).toBe("");
  });

  it("stays empty where the rating was typed over nothing fetched", () => {
    const typed = row("reg:1", "Typed", 1300, null, undefined, { inactive: [] });
    expect(cells(roster([typed]))[RANK_AT]?.textContent).toBe("");
  });

  it("is marked where it fails a rank condition", () => {
    const failing = { ...inactive, qualification: fails(1) } as SheetRow;
    const rank = cells(roster([failing], () => {}))[RANK_AT];
    expect(rank?.querySelector(".cell-alert")?.textContent).toBe(t("export.inactive"));
  });
});

describe("the copy", () => {
  it("is the same with and without a judgement", () => {
    const columns = ROSTER_COLUMNS(t, "B");
    const judged = [row("reg:1", "Jan", 1452.7, 80, { ...fails(0, 1), accepted: true })];
    const plain = [row("reg:1", "Jan", 1452.7, 80)];
    expect(toTsv(columns, judged, (id) => id)).toBe(toTsv(columns, plain, (id) => id));
  });
});

describe("Fronta", () => {
  function queue(rows: SheetRow[]): HTMLTableCellElement[] {
    return cells(
      renderToStaticMarkup(
        <QueueRoster
          rows={rows}
          slug="B"
          capacity={null}
          freeBySlug={{ B: 0 }}
          timezone={null}
          busy={false}
          onPromote={() => {}}
          onReturn={() => {}}
          conditions={CONDITIONS}
          onAccept={() => {}}
        />,
      ),
    );
  }

  it("marks the name cell on a rank failure, there being no rank column", () => {
    const [, name, , rating] = queue([row("reg:1", "Jan", 1200, 412, fails(1))]);
    expect(name?.querySelector(".cell-alert")?.textContent).toBe("Jan");
    expect(name?.querySelector(".cell-alert")?.getAttribute("title")).toBe("HEMA Rank v top 300");
    expect(name?.querySelector(".cell-accept")).not.toBeNull();
    expect(rating?.querySelector(".cell-alert")).toBeNull();
  });

  it("marks the rating cell on a rating failure", () => {
    const [, name, , rating] = queue([row("reg:1", "Jan", 1452.7, 80, fails(0))]);
    expect(rating?.querySelector(".cell-alert")?.textContent).toBe("1452.7");
    expect(name?.querySelector(".cell-alert")).toBeNull();
  });
});

describe("the rail card", () => {
  function block(conditions: Criterion[], failing: number, accepted: number): string {
    const holder = document.createElement("div");
    holder.innerHTML = renderToStaticMarkup(
      <QualificationBlock conditions={conditions} failing={failing} accepted={accepted} />,
    );
    return holder.textContent ?? "";
  }

  it("states the sentence and the counts", () => {
    const text = block([BELOW_1400], 2, 1);
    expect(text).toContain("Kvalifikace: HEMA Rating pod 1400");
    expect(text).toContain("2 mimo kritéria");
    expect(text).toContain("1 přijato");
    expect(text).not.toContain(t("export.qualification.freeText"));
  });

  it("states no count that is zero", () => {
    const text = block([BELOW_1400], 0, 0);
    expect(text).not.toContain("mimo kritéria");
    expect(text).not.toContain("přijato");
  });

  it("says free text is not checked where the discipline states any", () => {
    expect(block([BELOW_1400, NO_MEDAL], 0, 0)).toContain(t("export.qualification.freeText"));
  });

  it("says the conditions are not checked for the waiting, where they are measured", () => {
    const judged = ratingsState(t, "cs", "2026-11-10T10:00:00Z", 3, true);
    const plain = ratingsState(t, "cs", "2026-11-10T10:00:00Z", 3, false);
    expect(judged).toContain(t("export.ratingsState.unchecked"));
    expect(plain).not.toContain(t("export.ratingsState.unchecked"));
  });
});

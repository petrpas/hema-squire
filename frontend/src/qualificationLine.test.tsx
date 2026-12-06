// @vitest-environment jsdom
import { renderToStaticMarkup } from "react-dom/server";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it } from "vitest";

import type { Criterion, Discipline, FencerTournament, TournamentDetail } from "./api";
import DetailFacts from "./DetailFacts";
import i18n from "./i18n";
import QualificationLine from "./QualificationLine";
import { qualificationSentence } from "./qualification";
import TeamEntries from "./TeamEntries";
import { DisciplinesInfo, RegistrationForm } from "./TournamentFace";

// A discipline's qualification conditions read as one sentence, built once and
// rendered by one component wherever a fencer meets the discipline (spec
// qualification-criteria, design add-qualification-criteria D6, D8).

const BELOW_1400: Criterion = { kind: "hr_rating", bound: "short_of", threshold: 1400, text: null };
const OUTSIDE_300: Criterion = { kind: "hr_rank", bound: "short_of", threshold: 300, text: null };
const NO_MEDAL: Criterion = {
  kind: "text",
  bound: null,
  threshold: null,
  text: "bez medaile na turnaji o 30 a více lidech",
};

afterEach(() => {
  void i18n.changeLanguage("cs");
});

function sentence(criteria: Criterion[], language: "cs" | "en"): string {
  return qualificationSentence(criteria, i18n.getFixedT(language), language);
}

describe("the qualification sentence", () => {
  it("reads one, two and three conditions as a Czech list", () => {
    // Czech binds the one-letter conjunction to the word after it with a
    // no-break space, so "a" never ends a line
    expect(sentence([BELOW_1400], "cs")).toBe("Kvalifikace: HEMA Rating pod 1400");
    expect(sentence([BELOW_1400, OUTSIDE_300], "cs")).toBe(
      "Kvalifikace: HEMA Rating pod 1400 a\u00a0HEMA Rank mimo top 300",
    );
    expect(sentence([BELOW_1400, OUTSIDE_300, NO_MEDAL], "cs")).toBe(
      "Kvalifikace: HEMA Rating pod 1400, HEMA Rank mimo top 300 a\u00a0bez medaile na turnaji o 30 a více lidech",
    );
  });

  it("reads the same conditions in English, free text in the tournament's words", () => {
    expect(sentence([BELOW_1400], "en")).toBe("Qualification: HEMA Rating below 1400");
    expect(sentence([BELOW_1400, OUTSIDE_300], "en")).toBe(
      "Qualification: HEMA Rating below 1400 and HEMA Rank outside the top 300",
    );
    // no serial comma: "A, B and C"
    expect(sentence([BELOW_1400, OUTSIDE_300, NO_MEDAL], "en")).toBe(
      "Qualification: HEMA Rating below 1400, HEMA Rank outside the top 300 and bez medaile na turnaji o 30 a více lidech",
    );
  });

  it("words both bounds of both metrics, thresholds in plain digits", () => {
    const at = (criterion: Criterion) => sentence([criterion], "cs");
    expect(at({ kind: "hr_rating", bound: "reaches", threshold: 1500, text: null })).toBe(
      "Kvalifikace: HEMA Rating alespoň 1500",
    );
    expect(at({ kind: "hr_rank", bound: "reaches", threshold: 12000, text: null })).toBe(
      "Kvalifikace: HEMA Rank v top 12000",
    );
  });

  it("presents free text as typed, rendering no emphasis and no link", () => {
    void i18n.changeLanguage("cs");
    const typed = "**jen** [členové](https://example.com)";
    const html = renderToStaticMarkup(
      <QualificationLine
        criteria={[{ kind: "text", bound: null, threshold: null, text: typed }]}
      />,
    );
    expect(html).toContain(typed);
    expect(html).not.toMatch(/<strong|<em|<a /);
  });

  it("renders nothing for a discipline without conditions", () => {
    expect(renderToStaticMarkup(<QualificationLine criteria={[]} />)).toBe("");
  });
});

// --------------------------------------------------------- where it is read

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
    schedule_when: "sobota 9:00",
    schedule_where: "hala A",
    ruleset: null,
    identity_frozen: false,
    qualification: [],
    ...over,
  } as unknown as Discipline;
}

function tournament(disciplines: Discipline[], over: Partial<FencerTournament> = {}) {
  return {
    slug: "cup",
    display_name: "Cup",
    subtitle: null,
    language: "cs",
    date: "2099-05-01",
    city: null,
    address: null,
    description: null,
    qualification_open: true,
    qualification_criteria: null,
    registration_instructions: null,
    registration_opens: null,
    registration_opens_time: null,
    registration_closes: null,
    team_composition_deadline: null,
    organizers: [],
    local_currency: "CZK",
    currency_mode: "local",
    eur_payments_enabled: false,
    feature_schedule: true,
    feature_payments: false,
    feature_teams: true,
    feature_extras: false,
    feature_qualification: true,
    discounts: [],
    extra_items: [],
    disciplines,
    exclusive_pairs: [],
    ...over,
  } as unknown as FencerTournament;
}

const BASIC = discipline("LS-Basic", "Longsword Basic", { qualification: [BELOW_1400] });
const ELITE = discipline("LS-Elite", "Longsword Elite");

function lines(html: string): string[] {
  return [...html.matchAll(/class="qualification-line">([^<]*)</g)].map((match) => match[1]!);
}

describe("the line on the fencer's screens", () => {
  it("stands under the Basic discipline on the detail, and under no other", () => {
    void i18n.changeLanguage("cs");
    const html = renderToStaticMarkup(
      <MemoryRouter>
        <DisciplinesInfo detail={tournament([BASIC, ELITE])} availability={[]} />
      </MemoryRouter>,
    );
    expect(lines(html)).toEqual(["Kvalifikace: HEMA Rating pod 1400"]);
    // beneath the when and where line, not inside it
    expect(html.indexOf("hala A")).toBeLessThan(html.indexOf("Kvalifikace:"));
  });

  it("carries the same sentence on the form, after the schedule", () => {
    void i18n.changeLanguage("cs");
    const html = renderToStaticMarkup(
      <RegistrationForm
        detail={tournament([BASIC, ELITE]) as unknown as TournamentDetail}
        availability={[]}
        itemPlaces={[]}
        mode={{ kind: "preview" }}
      />,
    );
    expect(lines(html)).toEqual(["Kvalifikace: HEMA Rating pod 1400"]);
    expect(html.indexOf("hala A")).toBeLessThan(html.indexOf("Kvalifikace:"));
  });

  it("carries a team discipline's free text beneath its roster bounds", () => {
    void i18n.changeLanguage("cs");
    const teams = discipline("T-LS", "Týmy LS", {
      kind: "team",
      team_min: 3,
      team_max: 5,
      qualification: [{ kind: "text", bound: null, threshold: null, text: "jen kluby z ČR" }],
    });
    const html = renderToStaticMarkup(
      <TeamEntries
        disciplines={[teams]}
        teams={[]}
        onChange={() => {}}
        money={{ local_currency: "CZK", eur_payments_enabled: false }}
      />,
    );
    expect(lines(html)).toEqual(["Kvalifikace: jen kluby z ČR"]);
  });

  it("is absent everywhere while the answer carries no conditions, as it does with the feature off", () => {
    void i18n.changeLanguage("cs");
    // the server withholds the conditions while the feature is off, so the
    // fencer's screens meet the same disciplines a tournament without them has
    const off = tournament([{ ...BASIC, qualification: [] }, ELITE], {
      feature_qualification: false,
    });
    const detail = renderToStaticMarkup(
      <MemoryRouter>
        <DisciplinesInfo detail={off} availability={[]} />
      </MemoryRouter>,
    );
    const form = renderToStaticMarkup(
      <RegistrationForm
        detail={off as unknown as TournamentDetail}
        availability={[]}
        itemPlaces={[]}
        mode={{ kind: "preview" }}
      />,
    );
    expect(detail).not.toContain("qualification-line");
    expect(form).not.toContain("qualification-line");
  });
});

// ---------------------------------------------------------- the entry fact

describe("the entry fact", () => {
  function entry(detail: FencerTournament): string {
    void i18n.changeLanguage("cs");
    return renderToStaticMarkup(<DetailFacts detail={detail} />);
  }

  it("reads qualification by discipline where an open tournament has tiers", () => {
    const html = entry(tournament([BASIC, ELITE]));
    expect(html).toContain("Kvalifikace podle disciplín");
    expect(html).not.toContain("Otevřeno pro všechny");
  });

  it("reads open to everyone where no discipline carries conditions", () => {
    const html = entry(tournament([{ ...BASIC, qualification: [] }, ELITE]));
    expect(html).toContain("Otevřeno pro všechny");
    expect(html).not.toContain("Kvalifikace podle disciplín");
  });

  it("keeps a written statement whatever the disciplines carry", () => {
    const html = entry(
      tournament([BASIC], {
        qualification_open: false,
        qualification_criteria: "jen členové ČŠS",
      }),
    );
    expect(html).toContain("jen členové ČŠS");
    expect(html).not.toContain("Kvalifikace podle disciplín");
  });
});

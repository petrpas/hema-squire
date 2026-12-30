import { describe, expect, it } from "vitest";

import { entryOf, personOf, teamDesk } from "./deskFixture";
import {
  absentKeys,
  type Order,
  ordered,
  personMatches,
  splitName,
  stillMissing,
  teamMatches,
  teamsOf,
  unpaidDisciplines,
} from "./deskModel";

function by(order: Order, ...names: string[]): string[] {
  return ordered(
    names.map((name) => personOf(name)),
    order,
  ).map((person) => person.name);
}

describe("the order of names", () => {
  it("goes by surname, then by first name", () => {
    const names = ["Ágnes Nagy", "Adam Gibson", "Zdeněk Brýdl"];
    expect(by("surname", ...names)).toEqual(["Zdeněk Brýdl", "Adam Gibson", "Ágnes Nagy"]);
    expect(by("first", ...names)).toEqual(["Adam Gibson", "Ágnes Nagy", "Zdeněk Brýdl"]);
    expect(by("surname", "Petr Novák", "Adam Novák")).toEqual(["Adam Novák", "Petr Novák"]);
    expect(by("first", "Petr Zeman", "Petr Adam")).toEqual(["Petr Adam", "Petr Zeman"]);
  });

  it("is the Czech alphabet's", () => {
    expect(by("surname", "Petr Dvořák", "Martin Černý", "Jan Cibulka")).toEqual([
      "Jan Cibulka",
      "Martin Černý",
      "Petr Dvořák",
    ]);
  });

  it("keeps the particles with the surname, and takes a one-word name whole", () => {
    expect(splitName("Jan von Muster")).toEqual({ first: "Jan", surname: "von Muster" });
    expect(splitName("Boris")).toEqual({ first: "", surname: "Boris" });
    expect(by("first", "Cyril Adam", "Boris", "Adam Zeman")).toEqual([
      "Adam Zeman",
      "Boris",
      "Cyril Adam",
    ]);
  });
});

describe("the search", () => {
  it("disregards accents and the order of words, and reads the club", () => {
    const person = personOf("Václav Pekárek", { club: "Duelanti od sv. Rocha" });
    expect(personMatches(person, "pek vac")).toBe(true);
    expect(personMatches(person, "duel")).toBe(true);
    expect(personMatches(person, "karek")).toBe(false);
  });

  it("finds a whole team by one of its fencers", () => {
    const desk = teamDesk([
      { name: "UbitaTeam", fencers: ["Adam Gibson", "Eva Malá"], arrived: [] },
      { name: "KebuTeam", fencers: ["Jan Cibulka"], arrived: [] },
    ]);
    const [discipline] = desk.disciplines;
    if (discipline === undefined) throw new Error("the fixture has a discipline");
    const found = teamsOf(desk, discipline, "surname").filter((g) => teamMatches(g, "gibson"));
    expect(found.map((g) => g.team.name)).toEqual(["UbitaTeam"]);
    expect(found[0]?.fencers).toHaveLength(2);
  });
});

describe("a team once check-in is closed", () => {
  it("is in only with the fencers the snapshot froze", () => {
    const desk = teamDesk([{ name: "Late", fencers: ["A B", "C D", "E F"], arrived: ["A B"] }]);
    const [discipline] = desk.disciplines;
    const [team] = desk.teams;
    if (discipline === undefined || team === undefined) throw new Error("the fixture has both");
    // everyone came after the close: present by arrivals, not in the snapshot
    const late = {
      ...desk,
      teams: [{ ...team, present: true }],
      persons: desk.persons.map((person) => ({
        ...person,
        arrived: true,
        entries: person.entries.map((entry) => ({ ...entry, enters: false })),
      })),
    };
    expect(teamsOf(late, { ...discipline, closed: true }, "surname")[0]?.enters).toBe(false);
  });
});

describe("paid in part", () => {
  it("names each unpaid discipline once", () => {
    const person = personOf("Eva Malá", {
      entries: [entryOf(1), entryOf(2, { paid: false }), entryOf(2, { paid: false, team: "X" })],
    });
    expect(unpaidDisciplines(person)).toEqual([2]);
  });
});

describe("only the absent", () => {
  it("keeps a row ticked since the filter was turned on", () => {
    const eva = personOf("Eva Malá");
    const here = personOf("Jan Cibulka", { arrived: true });
    const before = absentKeys([eva, here]);
    const now = [{ ...eva, arrived: true }, here];
    expect(stillMissing(now, before).map((person) => person.name)).toEqual(["Eva Malá"]);
    // turned off and on again, it goes
    expect(stillMissing(now, absentKeys(now))).toEqual([]);
  });
});

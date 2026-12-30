import { nameMatches } from "../../nameSearch";
import type { Desk, DeskDiscipline, DeskEntry, DeskPerson, DeskTeam } from "../floorApi";

/** What the desk's lists derive from its one answer: the order of names, the
 *  teams with their fencers, the search and the filter (spec floor-checkin;
 *  design rework-floor-checkin D4, D5). Pure, so each rule is tested by
 *  itself. */

export type Order = "surname" | "first";

const czech = new Intl.Collator("cs");

/** A name is one string, given name first: the surname is its last word with
 *  the lower-case particles before it, as in "Jan von Muster". */
export function splitName(name: string): { first: string; surname: string } {
  const words = name.split(/\s+/).filter(Boolean);
  let start = Math.max(words.length - 1, 0);
  while (start > 1 && isParticle(words[start - 1] ?? "")) start -= 1;
  return { first: words.slice(0, start).join(" "), surname: words.slice(start).join(" ") };
}

function isParticle(word: string): boolean {
  return word === word.toLocaleLowerCase("cs") && word !== word.toLocaleUpperCase("cs");
}

export function compareNames(a: string, b: string, order: Order): number {
  const left = splitName(a);
  const right = splitName(b);
  const bySurname = czech.compare(left.surname, right.surname);
  // a one-word name has no first name and goes by that word
  const byFirst = czech.compare(left.first || left.surname, right.first || right.surname);
  return order === "surname" ? bySurname || byFirst : byFirst || bySurname;
}

export function ordered(persons: DeskPerson[], order: Order): DeskPerson[] {
  return [...persons].sort((a, b) => compareNames(a.name, b.name, order));
}

export function personMatches(person: DeskPerson, needle: string): boolean {
  return nameMatches(`${person.name} ${person.club ?? ""}`, needle);
}

/** One person at one discipline: who they are and the entry they hold there. */
export interface Entrant {
  person: DeskPerson;
  entry: DeskEntry;
}

export function entrantsOf(desk: Desk, discipline: DeskDiscipline, order: Order): Entrant[] {
  return ordered(desk.persons, order).flatMap((person) => {
    const entry = person.entries.find(
      (held) => held.discipline_id === discipline.id && held.team === null,
    );
    return entry === undefined ? [] : [{ person, entry }];
  });
}

/** A team with the fencers of its lineup. */
export interface TeamGroup {
  team: DeskTeam;
  fencers: Entrant[];
  arrived: number;
  /** Whether the team is in: present while check-in is open, in the snapshot
   *  once it is closed. */
  enters: boolean;
}

/** Every team of the discipline by its own name; the order the desk chose is
 *  the fencers' within each team. */
export function teamsOf(desk: Desk, discipline: DeskDiscipline, order: Order): TeamGroup[] {
  const persons = ordered(desk.persons, order);
  return desk.teams
    .filter((team) => team.discipline_id === discipline.id)
    .sort((a, b) => czech.compare(a.name, b.name))
    .map((team) => {
      const fencers = persons.flatMap((person) => {
        const entry = person.entries.find((held) => held.entry_key === team.key && held.fielded);
        return entry === undefined ? [] : [{ person, entry }];
      });
      return {
        team,
        fencers,
        arrived: fencers.filter(({ person }) => person.arrived).length,
        enters: discipline.closed ? fencers.some(({ entry }) => entry.enters) : team.present,
      };
    });
}

/** A team is found by its name or by any of its fencers, and found whole. */
export function teamMatches({ team, fencers }: TeamGroup, needle: string): boolean {
  return (
    nameMatches(team.name, needle) ||
    fencers.some(({ person }) =>
      nameMatches(`${team.name} ${person.name} ${person.club ?? ""}`, needle),
    )
  );
}

/** The ids of the disciplines a person has not paid for, each once. */
export function unpaidDisciplines(person: DeskPerson): number[] {
  return [...new Set(person.entries.filter((e) => !e.paid).map((e) => e.discipline_id))];
}

export function absentKeys(persons: DeskPerson[]): Set<string> {
  return new Set(persons.filter((person) => !person.arrived).map((person) => person.key));
}

/** "Jen nepřítomní": who is absent now, and who was when the filter was
 *  turned on, so a row just ticked stays where a mistake can be undone. */
export function stillMissing(persons: DeskPerson[], absentBefore: Set<string>): DeskPerson[] {
  return persons.filter((person) => !person.arrived || absentBefore.has(person.key));
}

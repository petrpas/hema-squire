import type { Desk, DeskDiscipline, DeskEntry, DeskPerson, DeskTeam } from "../floorApi";

/** Desks for the tests: each builder states a plain open row and takes what
 *  the test is about. */

export function entryOf(discipline: number, over: Partial<DeskEntry> = {}): DeskEntry {
  return {
    entry_key: `reg:0@${discipline}`,
    discipline_id: discipline,
    team: null,
    paid: true,
    withdrawn: false,
    fielded: true,
    enters: false,
    ...over,
  };
}

export function personOf(name: string, over: Partial<DeskPerson> = {}): DeskPerson {
  return {
    key: `reg:${name}`,
    name,
    club: null,
    nationality: null,
    local: false,
    arrived: false,
    entries: [entryOf(1)],
    ...over,
  };
}

export function disciplineOf(id: number, name: string, over: Partial<DeskDiscipline> = {}) {
  return {
    id,
    slug: name,
    name,
    kind: "individual",
    team_min: null,
    team_max: null,
    closed: false,
    closed_at: null,
    entered: 0,
    present: 0,
    persons_entered: 0,
    persons_arrived: 0,
    n: null,
    ...over,
  } satisfies DeskDiscipline;
}

/** A team discipline of 3 to 4, each team's fencers by name and those of them
 *  who have arrived. */
export function teamDesk(teams: { name: string; fencers: string[]; arrived: string[] }[]): Desk {
  const rows: DeskTeam[] = teams.map(({ name, fencers, arrived }) => ({
    key: `team:${name}`,
    discipline_id: 1,
    name,
    members: fencers.map((fencer) => `reg:${fencer}`),
    lineup: fencers.map((fencer) => `reg:${fencer}`),
    paid: true,
    present: arrived.length >= 3,
    short_by: Math.max(3 - arrived.length, 0),
    withdrawn: false,
  }));
  const persons = teams.flatMap(({ name, fencers, arrived }) =>
    fencers.map((fencer) => {
      const here = arrived.includes(fencer);
      return personOf(fencer, {
        arrived: here,
        entries: [entryOf(1, { entry_key: `team:${name}`, team: name, enters: here })],
      });
    }),
  );
  return {
    persons,
    teams: rows,
    disciplines: [
      disciplineOf(1, "TS", {
        kind: "team",
        team_min: 3,
        team_max: 4,
        entered: teams.length,
        present: rows.filter((row) => row.present).length,
        persons_entered: persons.length,
        persons_arrived: persons.filter((person) => person.arrived).length,
      }),
    ],
  };
}

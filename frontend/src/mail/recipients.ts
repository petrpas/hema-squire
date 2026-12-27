import type { MailRow, MailTeam } from "../api";
import { foldName, nameMatches } from "../nameSearch";

/** What the Mail phase works out about its rows, apart from any component
 *  (spec mail-console). */

/** The two names of a row, the one that leads first: the fencer, then the
 *  teams the registration entered — or the teams first where its holder fights
 *  nothing, since there the team is the entry. */
export function rowNames(row: MailRow): { first: string; second: string } {
  const name = row.name ?? "—";
  const teams = row.teams.map((team: MailTeam) => team.name).join(", ");
  return row.fights || teams === ""
    ? { first: name, second: teams }
    : { first: teams, second: name };
}

/** A name or a team by the start of its words, as every roster search here
 *  works; an address by any part of it, since a club's is known by its domain. */
function matchesSearch(row: MailRow, needle: string): boolean {
  const names = [row.name ?? "", ...row.teams.map((team) => team.name)].join(" ");
  return nameMatches(names, needle) || foldName(row.email ?? "").includes(foldName(needle.trim()));
}

/** Whether a registration is in the discipline, seated, queued or by a team. */
function inDiscipline(row: MailRow, slug: string): boolean {
  return row.disciplines.includes(slug) || row.teams.some((team) => team.discipline === slug);
}

export function filterRows(rows: MailRow[], needle: string, discipline: string): MailRow[] {
  return rows.filter(
    (row) => matchesSearch(row, needle) && (discipline === "" || inDiscipline(row, discipline)),
  );
}

export function sameAddress(a: string | null, b: string | null): boolean {
  return a !== null && b !== null && a.trim().toLowerCase() === b.trim().toLowerCase();
}

/** The addresses of the listed registrations that are live, each once whatever
 *  its letter case, and how many of those registrations have none. */
export function addressesOf(rows: MailRow[]): { addresses: string[]; missing: number } {
  const live = rows.filter((row) => row.live);
  const byKey = new Map<string, string>();
  let missing = 0;
  for (const row of live) {
    if (row.email === null) {
      missing += 1;
      continue;
    }
    const key = row.email.trim().toLowerCase();
    if (!byKey.has(key)) byKey.set(key, row.email.trim());
  }
  return { addresses: [...byKey.values()], missing };
}

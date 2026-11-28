/** The "Přihlásil/a" cell of a team's row: who registered it, or a dash where
 *  that is the team's own name — a team entered by hand without naming who
 *  registered it carries its own name there, and saying it twice on one row
 *  says nothing (spec team-disciplines, A team entered by hand). */
export function enteredBy(team: { name: string; entering_fencer: string }): string {
  return team.entering_fencer === team.name ? "—" : team.entering_fencer;
}

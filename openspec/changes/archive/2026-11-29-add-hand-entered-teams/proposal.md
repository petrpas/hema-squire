## Why

The console cannot enter a team by hand. The Fencers tab's manual entry offers only
individual disciplines and refers teams to "the tournament's team handling", and the
Teams tab has no entry at all: a team that registered on paper or by e-mail cannot be
entered before the day. On a tournament whose only discipline is a team discipline
(`ttt-test-2027` locally), "Přidat šermíře…" opens a dialog with nothing to choose, and every
submission is refused for want of a discipline.

The hand entry also takes items the old way: rentals ticked by name, at one piece each,
and the afterparty as a yes. A team that registers through the form borrows "Sabre x4"; the
same team entered by hand could hold one sabre, and no merch or other item at all.

This is an office change. The floor already reads every office team through
`floor-roster`, and a team entered by hand reaches it the way any other team does.

## What Changes

- **A team is entered from the Teams tab, in a dialog shaped as a team.** The Teams phase
  gains an operations rail whose card, "Přidat tým…", opens a dialog with these fields:
  - the discipline, as a choice only where the tournament offers two or more;
  - the team name;
  - the members, through the roster editor's own rows and HEMA Ratings search;
  - the team's items;
  - who registered the team, as a name and an e-mail address only;
  - the moment and a note.

  The members are saved as an organizer's roster edit right after the team is created.
- **The same procedure as a fencer's registration.** The dialog posts the console's
  existing hand entry. On an automatic tournament that makes a registration, and the team
  is created and placed by the same code the registration form's submission runs. The data
  model does not change. Nobody is recorded as the team's captain: the person who
  registered it is a contact, listed as its entering fencer, and is not on its roster.
- **Teams only from Teams.** The Fencers tab's dialog does not offer teams. On a tournament
  that offers a team discipline and no individual one, the Fencers tab no longer offers
  "Přidat šermíře…". On an automatic tournament it says instead that a team tournament's
  fencers are its teams' members, added through the rosters on the Teams tab, where a team
  is entered.
- **Items in the form's shape on an automatic tournament.** Both hand-entry dialogs offer
  the items as the registration form does: every item under the form's sections, with
  quantity up to the maximum and its option. A full item is stated and not refused, since
  the organizer's own entry may exceed capacity. The server takes the form's `extras` and
  holds them as a submission's. A manual tournament keeps rentals by name and the
  afterparty tick, because a row states nothing more.
- Cancelling a hand-entered team no longer claims in its confirmation that the entering
  fencer is written to. Squire writes nothing to a hand entry, and the confirmation says
  what actually happens.
- The hand entry's refusal for an empty entry becomes the registration form's own: a
  discipline or a team is required.
- **Manual tournaments are out of scope for teams.** A manual row carries no teams, so the
  endpoint refuses a team posted there and the Teams tab offers no entry. Entering teams
  on a manual tournament is left to a later change.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `etl-console`:
  - Manual entry is not offered on the Fencers tab of a team-only tournament.
  - Its items follow the registration form on an automatic tournament.
  - Its validation accepts a team in place of a discipline and checks items in either shape.
  - The Teams tab carries the entry of a team.
- `registration`: a registration entered by hand may hold teams, placed and charged as a
  submitted registration's teams are, and holds its items as a submission does.
- `team-disciplines`:
  - The organizer's teams view offers entering a team by hand, in a dialog of its own.
  - Cancelling a team states mail only where Squire writes to the registration.

## Impact

- **Backend**:
  - `app/routers/manual_api.py`: `ManualEntryIn` gains `teams` and `extras`, and the
    validation reuses the registration's checks for teams, items, options and the empty
    entry. Legacy item names are refused on an automatic tournament, and `extras` on a
    manual one.
  - `ManualEntryOut` gains `team_ids`.
  - `app/handentry.py`: creates the teams and items.
  - `app/routers/registrations.py`: the team-creation and item-selection steps are
    extracted so both roads call them.
  - `app/availability.py`: the team counterpart of `queued_on_entry`.
  - `ConsoleTeamOut` gains whether Squire writes to the entering registration.
  - No migration.
- **Frontend**:
  - The form's team block and item sections are extracted from `TournamentFace.tsx` into
    their own components.
  - `manual/ManualEntryDialog.tsx`: split along its sections; it loses teams and uses the
    form's items on an automatic tournament.
  - New `teams/TeamEntryDialog.tsx`, with the roster rows extracted from
    `teams/ConsoleRosterEditor.tsx` so both share them.
  - `TeamsPanel.tsx`: gains a rail.
  - `manual/ManualEntryPanel.tsx`: the team-tournament sentence.
  - `teams/CancelTeamDialog.tsx`: reads the new field.
  - cs/en strings.
- **Floor**: none. A hand-entered team is an office team like any other.

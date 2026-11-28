## Context

A team reaches the office only one way today: a fencer submits the registration form
naming it. `registrations.register` validates the entry (`_resolve_teams`,
`_require_something`), decides each team's waitlist flag (`team_waitlist_flags`, or all
waitlisted once seating has settled), and appends a `Team` with an empty roster. The roster
is filled afterwards, by the fencer on the detail page or by the organizer in
`teams/ConsoleRosterEditor.tsx`.

The console's hand entry (`manual_api.create_manual_row` → `handentry.register` on an
automatic tournament) mirrors the form for individual disciplines, rentals and the
afterparty, and refuses a team discipline with `team_discipline_not_individual`. The Teams
phase (`TeamsPanel.tsx`) draws no rail. On `ttt-test-2027`, whose one discipline is a team
discipline, the Fencers dialog therefore has nothing to choose.

The owner decided the following (memory: hand-entered-teams-owner-decisions):

- The hand entry follows the fencer's own procedure as closely as it can.
- The model changes as little as possible, preferably not at all.
- There is no captain.
- The Teams tab gets "Přidat tým…", which opens the same dialog.
- A team-only tournament's Fencers tab carries a sentence instead of the button.
- Manual tournaments are deferred.

The machinery that keeps a hand entry silent already covers teams:

- `scheduler.process_composition_reminders` skips `emails.dormant_by_origin`.
- `emails.send_team_cancelled` returns early on `_organizer_writes_instead`, which is true
  for a hand entry.
- Settlement demotes only registrations that are not dormant.

The design was revised once after the owner tried the first build. In that build, one
shared fencer dialog with a team section opened from both tabs, and it read as a
fencer form with teams bolted on. The revised decisions are:

- Teams get their own dialog on Teams. Its members are in the dialog, and who registered
  the team is a contact (name and e-mail only).
- Teams are entered only from Teams.
- Automatic hand entry takes items in the registration form's shape. Rentals and the
  afterparty belong to the team on a team tournament.

D4, D5, D7 and D8 below state the revised design.

## Goals / Non-Goals

**Goals:**

- Entering a team by hand on an automatic tournament, from the Teams tab, in a dialog
  shaped as a team.
- Items in a hand entry on an automatic tournament held exactly as a submission holds
  them.
- Teams created and placed by one piece of code that both roads call.
- The cancellation dialog says only what the cancellation does.
- A team tournament's Fencers tab says where its fencers are added.

**Non-Goals:**

- Teams on a manual tournament, which need manual rows to carry teams (a model change),
  issuing to create them, and possibly import to read them.
- Taking the roster in the entry dialog.
- Amending an existing registration from the console. A registered fencer adds a team
  through their own amendment, as before.
- Any floor change. The floor reads every office team through `floor-roster`.

## Decisions

### D1. One creation step for a registration's new teams, called by both roads

The waitlist decision and the `Team` construction move out of `register()`:

- `availability.teams_waitlisted_on_entry(session, tournament, team_entries, now) -> list[bool]`
  sits beside `queued_on_entry`. It marks every team once seating has settled, and
  otherwise returns `team_waitlist_flags` (sequential, so two teams never take one last
  place).
- `placement.enter_teams(registration, team_entries, waitlisted, at)` appends the `Team`
  rows, with `created_at` and `waitlisted_since` both set to `at`. `placement` already
  states the individual placement for every road, and this is its team half.

`register()` and `handentry.register()` both call the pair. `amendment` keeps its own call,
because an amendment excludes the registration's own teams from the count and keeps
existing ones by `id`.

*Alternative:* have `handentry` call `register()` itself. Rejected: `register()` is the
endpoint and carries an account, discount codes, item claims and mail, none of which a
hand entry has. Sharing the step keeps "same procedure" true where the procedure is the
same.

### D2. The hand entry validates with the registration's own checks

`ManualEntryIn` gains `teams: list[TeamEntryIn] = []`. On an initial entry the `id` is
ignored, as it is on a submission. Two checks change from private to public names in
`app.routers.registrations`, which `handentry` already imports from for `next_vs`:

- `_resolve_teams` becomes `resolve_teams`. It refuses `unknown_disciplines` and
  `discipline_not_team_kind`.
- `_require_something` becomes `require_something`. It refuses `nothing_selected`.

`_resolve_manual_entry` calls both, so the hand entry's empty-entry refusal becomes the
form's `nothing_selected` in both modes, replacing `no_disciplines`. On a manual tournament,
non-empty `teams` is refused with `teams_not_offered` before anything is written, because a
manual row has nowhere to keep a team.

Items go the same way. `ManualEntryIn.extras` is the form's `ExtraSelectionIn` list, and
it is checked by the registration's own `_resolve_selection` item checks (unknown,
over the maximum) and `_validate_options`, which become public. It is not checked by
`sold_out_items` or `claim_items`, because a full item never refuses the organizer's own
entry (`item-capacity`), and the taken count is a sum over held selections that includes
the entry by itself. On an automatic tournament the legacy `weapon_rentals`/`afterparty`
are refused (`items_by_name_not_offered`). On a manual one `extras` are refused
(`items_by_quantity_not_offered`). Each mode therefore has one shape, and nothing posted is
silently dropped. The mode test is `enters_registration`, as for teams.

*Alternative:* keep `no_disciplines` and add a team-aware twin. Rejected: it would be a
second statement of one rule.

### D3. No model change; the person typed holds the registration

The registration is the hand entry's ordinary registration: the `Fencer` record
`handentry._fencer` makes for the person typed, `clocks_dormant`, and a variable symbol.
Nothing records that person as the team's captain, and the console roster editor of the new
team opens empty. The fencer-side prefill (`team-disciplines`, The roster is an ordered
list without roles) belongs to the entering fencer's own editor, which a hand entry never
opens.

Pricing needs nothing new: `pricing.reprice` already charges seated teams and leaves out
waitlisted ones. The registration's sheet row has `fights: false` when it holds teams
alone, so it shows on Payments and not on Fencers, exactly like a submitted team-only
registration.

*Alternatives considered and rejected with the owner:*

- A registration without a fencer (`fencer_id` nullable). This touches about 120 reads in
  28 files.
- A stand-in fencer record named after the team. This is a record that is not a person.

### D4. Two dialogs, one request

**The fencer dialog** (`manual/ManualEntryDialog.tsx`, opened from Fencers) takes these
fields:

- identity: name, nationality, club, HR ID, e-mail and moment;
- individual disciplines and the condition;
- items;
- a note.

It offers no teams. It stood at 299 lines, so it is a thin orchestrator holding the state
and the submit, with its sections in `manual/`.

**The team dialog** (`teams/TeamEntryDialog.tsx`, opened from Teams) takes these fields:

- the discipline, as a `select` only where there are two or more;
- the name;
- the members;
- the items;
- "Přihlásil/a" as a name and an e-mail;
- the moment and a note.

It posts the same `createManualRow` with `disciplines: []`, one team, and the registrant's
name and e-mail, so the server path is the one D1–D3 describe. Both are optional (owner
decision). With no name, the dialog sends the team's name, because a registration is held
under a name (`Fencer.display_name` is NOT NULL) and the Payments row and name matching
read it. The Teams table states a dash where the entering fencer's name equals the team's
(`teams/enteredBy.ts`). The team export still states the name as held. Nationality, club and HR ID
are not asked: the registrant is a contact. The team's members are where its fencers are.

The members are edited with the roster editor's own rows, a name input plus the HR
search dialog `RosterMemberDialog`, with move-up and remove. These rows are extracted from
`teams/ConsoleRosterEditor.tsx` into `teams/RosterRows.tsx`, which both use. The console
editor keeps its restore list and its save.

The registration form's team block (`TeamEntries.tsx`) stays extracted, and only the form
renders it.

### D5. Entry points

- **Teams tab.** `TeamsPanel` is drawn with the console's rail, as `QueuePhase` is, by
  `renderRail(panel)`, on an automatic tournament only. The panel is a `rail-card` titled
  "Ruční zadání", whose button "Přidat tým…" opens the team dialog. The dialog's discipline
  starts at the tab the view is showing. `onEntered` reloads the teams list and refreshes
  the console. On the Teams phase `renderRail` leaves out the manual-edits log: no sheet
  edit is ever filed against Teams, and the roster has its own log beside it.
- **Fencers tab.** `ManualEntryPanel` keeps its card. Where the tournament offers a team
  discipline and no individual one:
  - On an automatic tournament the card holds the sentence, whose "na kartě Týmy" is a
    `<Link to={consolePath(slug, "teams")}>`, and no button.
  - On a manual tournament no card is drawn.

  A tournament with no discipline at all keeps the button. A published one always has a
  discipline, and an event has no Fencers entry.

The draft gate is unchanged. On an unpublished tournament every phase but Setup draws
`AwaitsPublication` and no rail, and the endpoint's `require_published` refuses a post.

### D6. The cancellation states mail by the same predicate that sends it

`emails` gains a public `team_cancellation_writes(tournament, registration) -> bool`: not
`_organizer_writes_instead`, and a recipient exists. `send_team_cancelled` returns early on
its negation. `ConsoleTeamOut` gains `entrant_written_to: bool`, computed by the same
function. `CancelTeamDialog` shows `teams.cancel.mail` on that field instead of on the
`automatic` prop. The dialog and the send cannot disagree, and the rule also covers a seat
with no address, which today's dialog misstates too.

### D7. The form's item sections, shared, with an organizer's overrun

The form's item rendering moves out of `TournamentFace.tsx` (1 060 lines) into components
of its own:

- `ChecklistRow`, `ItemControls` and `ScheduleLines`, one file each.
- `ItemSections`, which draws the programme section and one section per goods category,
  each row with price, schedule lines, places and, once taken, quantity and option.

It takes the item quantities and options as controlled state and the item availability
(`api.itemAvailability`, the endpoint the public form reads).

The form passes the fencer's rule: a sold-out item is closed and the quantity is capped by
what is free. The organizer's dialogs pass `overrun`: the row still states "vyprodáno" or
the free places, but is never disabled, and the quantity is capped only by the item's
maximum (`item-capacity`, The organizer's own entry is not refused). An option declared
and left unanswered stops the submit with the form's own message, and the server refuses
it too.

On a manual tournament the fencer dialog keeps the name-ticked rentals and the afterparty
tick (`manual/EntryChoices.tsx`). Those are what a source row holds.

### D8. The team's members are saved right after the team

`ManualEntryOut` gains `team_ids`, the ids of the teams the entry created, in entry order.
The team dialog then saves the members with `api.consoleUpdateRoster(slug, teamId,
members)`, the route the view's roster editor already uses. The roster log therefore
records them as an organizer's edit, and the roster rules (maximum, identity, HR binding)
are the ones already enforced there.

If that second call fails, the team exists with an empty roster. The dialog stays open,
says the team was entered without its roster and that the roster can be filled from the
team's row, and offers only closing. The teams list has already been reloaded.

*Alternative:* members inside `ManualEntryIn.teams`. Rejected: it is a second writer of
rosters that would need its own log entries and its own copy of the roster checks. The
registration form does not take members at registration either.

## Risks / Trade-offs

- **A backdated hand entry ranks by the moment it states.** A team whose entry gives a
  registration moment three days ago waits behind teams entered before that moment and
  ahead of those entered after it. → This matches how a hand entry's individual queue
  places are dated (`queued_since = registered_at`) and how a submitted team is dated. It
  is intended, and the organizer sees it in the Queue.
- **Two dialogs.** The fencer and team dialogs share the server request, the item
  sections and the identity checks, not one component. → They are different things to
  enter, which is what the owner found wrong with one dialog. What can drift (validation,
  items, placement) lives in the shared server path and shared components.
- **A partial entry.** The team can stand without its members if the second call fails.
  → The dialog says so, and the row's editor fills it. Nothing is lost that the
  organizer did not see.
- **`nothing_selected` replaces `no_disciplines`.** The refusal key changes on the manual
  entry endpoint. → The only client is the console dialog, changed in the same commit, and
  `test_manual_entry.py` is updated with it.
- **Empty roster below minimum after the deadline.** A hand-entered team is distinguished
  as below minimum as soon as a deadline has passed. → This is what the distinction is for.
  No reminder is sent, since the registration is dormant by origin.
- **The person typed is listed as entering fencer**, in the Teams table, the team export
  and Payments, even if they never fence. → This is the same as a submitted team, whose
  registrant need not be on the roster either.

## Migration Plan

None. No schema or data change. The feature ships with the code, and rollback is a revert.

## Floor boundary

No import crosses it. The change touches no file under `app/floor/`, and no office file
imports from `app.floor`. A hand-entered team reaches the floor through the existing
`app/floor/adapters/office.py`, as every team does.

## Open Questions

None outstanding. Manual-tournament teams are deferred by the owner.

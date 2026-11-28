## 1. Shared team creation (backend)

- [x] 1.1 Add `availability.teams_waitlisted_on_entry(session, tournament, team_entries, now)` beside `queued_on_entry`: all waitlisted once seating has settled, otherwise `team_waitlist_flags` (design D1)
- [x] 1.2 Add `placement.enter_teams(registration, team_entries, waitlisted, at)` appending the `Team` rows with `created_at` and `waitlisted_since` at `at` (design D1)
- [x] 1.3 Make `register()` call the pair in place of its inline flags and loop; `tests/test_team_disciplines.py` and `tests/test_team_queue.py` stay green unchanged
- [x] 1.4 Rename `_resolve_teams` → `resolve_teams` and `_require_something` → `require_something` in `app/routers/registrations.py`, updating every caller (design D2)

## 2. Hand entry takes teams (backend)

- [x] 2.1 `ManualEntryIn.teams: list[TeamEntryIn] = []`; `_resolve_manual_entry` validates the teams with `resolve_teams` and the entry with `require_something`, refusing `nothing_selected` in place of `no_disciplines`
- [x] 2.2 Refuse a non-empty `teams` on a manual tournament with `teams_not_offered`, before anything is written
- [x] 2.3 `handentry.register` takes the resolved team entries and creates them through `teams_waitlisted_on_entry` + `enter_teams` inside its VS retry loop, before `pricing.reprice`
- [x] 2.4 Tests in `tests/test_hand_entry.py`, one per spec scenario of `registration` › A registration entered by hand: a team seated with an empty roster, priced at the fee, with a VS and no mail; waitlisted and uncharged in a full discipline; two teams for one place, the first seated; waitlisted after settlement
- [x] 2.5 Tests: `tests/test_manual_entry.py` asserts `nothing_selected` in place of `no_disciplines`; in `tests/test_hand_entry.py` (whose tournaments run in their real mode, unlike `test_manual_entry.py`'s module fixture): nothing entered refused as `nothing_selected`; a team posted to a manual tournament refused as `teams_not_offered` with no row added; a team naming an individual discipline refused as `discipline_not_team_kind`
- [x] 2.6 Composition reminder: already covered by `test_team_disciplines.py::test_composition_reminder_skips_a_registration_squire_does_not_write_to`, which sets the hand entry's state; the new hand-entry test asserts a hand-entered team's registration has exactly that state (dormant, no source row)

## 3. Cancellation states mail by the sending predicate (backend)

- [x] 3.1 Add public `emails.team_cancellation_writes(tournament, registration)` (not `_organizer_writes_instead`, and a recipient exists); `send_team_cancelled` returns early on its negation (design D6)
- [x] 3.2 `ConsoleTeamOut.entrant_written_to: bool` computed by the same function in the teams view endpoint
- [x] 3.3 Test that cancelling a hand-entered team sends no mail and its console row reads `entrant_written_to: false`, while a submitted team with an address reads `true`
- [x] 3.4 `uv run ruff check .` and `uv run basedpyright` clean; `pytest tests/test_hand_entry.py tests/test_manual_entry.py tests/test_team_disciplines.py tests/test_team_queue.py tests/test_team_lifecycle.py -q`

## 4. Shared team section and dialog split (frontend)

- [x] 4.1 Extract the registration form's team block from `TournamentFace.tsx` into `TeamEntries.tsx` (per discipline: name, fee per team, bounds, named teams with remove, name input with "Přidat tým"); the form renders it unchanged in behaviour
- [x] 4.2 Split `manual/ManualEntryDialog.tsx` into a thin orchestrator and section files under `manual/` (identity fields, choices); no behaviour change yet
- [x] 4.3 Render `TeamEntries` in the dialog on an automatic tournament offering a team discipline; send `teams` in `ManualEntryIn` (`api.ts`); the client pre-check and the refusal text follow `nothing_selected` ("vyberte alespoň jednu disciplínu nebo přidejte tým." where teams are offered, the discipline-only wording otherwise), plus `teams_not_offered` and `discipline_not_team_kind`
- [x] 4.4 A prop naming a team discipline puts the focus in that discipline's team-name input (design D4)

## 5. Entry points (frontend)

- [x] 5.1 Teams phase: `Console.tsx` passes `renderRail` to `TeamsPanel`, which draws it with a "Ruční zadání" card and "Přidat tým…" on an automatic tournament only; `onEntered` reloads the teams list and refreshes the console; `renderRail` omits `ManualEditsRail` on the Teams phase (design D5)
- [x] 5.2 Fencers phase: `ManualEntryPanel` draws its button only where an individual discipline is offered; with none, on an automatic tournament the card says that a team tournament's fencers are the teams' members, added through the rosters on the Teams tab, with "na kartě Týmy" as a `Link` built by `consolePath(slug, "teams")`; on a manual tournament no card
- [x] 5.3 `CancelTeamDialog` shows `teams.cancel.mail` on `team.entrant_written_to` instead of the `automatic` prop; drop the prop where nothing else reads it
- [x] 5.4 cs and en strings for the Teams card, the Fencers sentence, and the new refusals; `locale-parity.test.ts` passes

## 6. Frontend tests and checks

- [x] 6.1 `manual/manualEntry.test.tsx`: the team section appears on an automatic tournament with a team discipline and not on a manual one; a team alone submits `teams` with no disciplines; the roster is not asked for
- [x] 6.2 `consoleTeamsPanel.test.tsx`: the Teams rail offers "Přidat tým…" on an automatic tournament and nothing on a manual one; a cancellation confirmation of a hand-entered team states no mail
- [x] 6.3 Fencers rail test: a team-only automatic tournament shows the sentence with a link to Teams and no button; a team-only manual tournament shows no card
- [x] 6.4 `npm run typecheck`, `npm run check`, `npm test` from `frontend/`

## 7. By hand

- [x] 7.1 On `ttt-test-2027`, without writing anything: the Fencers tab shows the sentence and its link lands on Teams; Teams has a rail with "Přidat tým…" and no edits log; the dialog opens with the focus in the team-name field, the team section reads as on the form (a `.form-field` uppercase cascade found here and fixed in `index.css`), and no console errors

## 8. Revision: a team dialog of its own, items in the form's shape (design D4, D5, D7, D8)

- [x] 8.1 Backend: `ManualEntryIn.extras` (the form's `ExtraSelectionIn`); `_validate_options` and the item checks of `_resolve_selection` made public and reused; refuse `weapon_rentals`/`afterparty` where `enters_registration` (`items_by_name_not_offered`) and `extras` where not (`items_by_quantity_not_offered`); no sold-out refusal
- [x] 8.2 Backend: extract the item-selection step from `register()` and call it from `handentry.register` in place of `issuing.select_extras` on an automatic tournament; `ManualEntryOut.team_ids`
- [x] 8.3 Backend tests: items by quantity held and priced as a submission's (`test_hand_entry.py`); an unanswered option refused; legacy names refused on an automatic tournament and `extras` on a manual one; a full item counted and exceeded, not refused (`test_item_capacity.py`, moved to `extras`); `team_ids` returned
- [x] 8.4 Frontend: move `ChecklistRow`, `ItemControls`, `ScheduleLines` out of `TournamentFace.tsx` into their own files and extract `ItemSections` (programme + goods sections), with an `overrun` mode for the organizer; the form renders it unchanged
- [x] 8.5 Frontend: the fencer dialog drops its team section; on an automatic tournament it takes items through `ItemSections` (fetching `api.itemAvailability`) and sends `extras`, on a manual one it keeps the name-ticked rentals and afterparty
- [x] 8.6 Frontend: extract `teams/RosterRows.tsx` from `ConsoleRosterEditor` (rows, move up, rebind/HR search, remove, add member up to the maximum); the console editor uses it unchanged
- [x] 8.7 Frontend: `teams/TeamEntryDialog.tsx` — discipline (choice at 2+), name, members, items, "Přihlásil/a" name + e-mail, moment, note; posts the hand entry, then saves the members via `consoleUpdateRoster` on the returned team id; a failed roster save keeps the dialog open saying so; `TeamEntryPanel` opens it
- [x] 8.8 cs/en strings; remove what the shared-dialog build left unused (`focusTeamSlug`, the team section's CSS reset if nothing uses it)
- [x] 8.9 Frontend tests: the team dialog's fields (no nationality/club/HR for the registrant, no discipline choice with one discipline), its submit sending the entry then the roster, a failed roster save stated; the fencer dialog offers no team and sends `extras` with quantities and options on an automatic tournament; a sold-out item stays selectable in the dialog
- [x] 8.10 `npm run typecheck`, `npm run check`, `npm test`, `npm run build`; `uv run ruff check .`, `uv run basedpyright`, backend tests in scope
- [x] 8.11 The team dialog's dialog is the wide one (`.modal-wide`), so the members fit
- [x] 8.12 Who registered the team is optional: with no name the dialog sends the team's name; the Teams table (live and lapsed rows) states a dash where the entering fencer is the team's name (`teams/enteredBy.ts`); tests in `teams/teamEntry.test.tsx` and `consoleTeamsPanel.test.tsx`

## 9. By hand

- [x] 9.1 By the owner, since it writes to the local data: on `ttt-test-2027` enter a team from Teams with members and four sabres, see it listed with its roster and items, its registration on Payments with the fee and a VS, and cancel it with no mail promised

## 1. Storage and seed

- [x] 1.1 Add the `DisciplineExclusion` model (`discipline_exclusions`: ordered id pair, CHECK a < b, UNIQUE, FKs ON DELETE CASCADE) per design D1
- [x] 1.2 Alembic revision: create the table and backfill every tournament with `INSERT … SELECT` over the M/W self-join (design Migration Plan); downgrade drops the table
- [x] 1.3 New `backend/app/exclusivity.py`:
  - `opposed(a, b)`
  - `seed(session, tournament, discipline)`
  - `seed_all(session, tournament)`
  - `pairs(tournament)` returning slug pairs in discipline order
  - `replace(session, tournament, slug_pairs)` with D4's validation and error keys
- [x] 1.4 `add_discipline` calls `exclusivity.seed` after the flush.
  - `update_discipline` deletes the discipline's pairs when its kind becomes team, and seeds nothing on any classification edit.
  - `delete_discipline` and `tournament_delete` delete pairs explicitly.
- [x] 1.5 Tests (`tests/test_discipline_exclusivity.py`):
  - the seed table: M/W, M/O, W/O, same classification, steel/plastic, custom weapon, team
  - a post-save gender correction writes and clears nothing
  - kind → team drops pairs
  - deleting a discipline drops its pairs and no other
  - the migration's backfill matches `seed_all` on a fixture tournament

## 2. API and payloads

- [x] 2.1 `PUT /api/tournaments/{slug}/discipline-exclusions` (console access, whole-set replace, returns `TournamentOut`)
  - refuses unknown, team and same-slug pairs with 422
  - collapses duplicates
  - accepted on a manual tournament
- [x] 2.2 `TournamentOut` gains `exclusive_pairs` and `pairs_held` (one grouped self-join over live registrations); `FencerTournamentOut` gains `exclusive_pairs`. Fill them at every construction site.
- [x] 2.3 Extend `test_tenant_isolation` for the new endpoint. Test that:
  - a stored pair reads from either side
  - `pairs_held` counts live registrations only (a cancelled one does not count)
  - changing pairs leaves entries, seats and totals of existing registrations unchanged and sends no mail

## 3. Submission check

- [x] 3.1 `exclusivity.refuse_new_pairs(tournament, selected, held)` raising 422 `{"exclusive_disciplines": [[a, b], ...]}` for each exclusive pair in the selection not wholly held
- [x] 3.2 Call it in `create_registration` with `held = ∅` and in `amend_registration` with the registration's individual discipline ids before the amendment, both before anything is written; not in `_resolve_selection`
- [x] 3.3 Tests:
  - an in-app and a guest submission of an exclusive pair are refused, and nothing is written (no registration, VS or mail)
  - a re-registration after cancellation is checked as new
  - an amendment of a registration holding a pair (granted at the console, or made exclusive after registering) is accepted
  - dropping one side and adding it back in a later amendment is refused
  - the price preview and the amendment placement preview price an exclusive pair
- [x] 3.4 Tests that organizer paths are unbound: console discipline amendment, then a fencer amendment adding an item; hand entry with both sides; issuing an imported row naming both

## 4. Export v26

- [x] 4.1 `SCHEMA_VERSION` 26; export writes `exclusive_pairs` as slug pairs
- [x] 4.2 Restore validates and inserts the pairs after the disciplines (a failure refuses the whole document); a pre-26 document runs `seed_all`
- [x] 4.3 Tests:
  - a round-trip with a removed seeded pair and an added tier pair
  - a v25 document seeds Sabre M/W only
  - a pair naming a team discipline refuses the document

## 5. Setup: line and dialog

- [x] 5.1 `frontend/src/exclusivity.ts`: the `opposed` mirror, `seedFor(row, others)`, `blockers(slug, selected, pairs, held)`; unit tests over the same classification table as 1.5
- [x] 5.2 `api.ts`: the new fields and `putDisciplineExclusions`
- [x] 5.3 `setup/exclusionDraft.ts`: the draft as rowId pairs (design D5)
  - load mapping through `originalSlug`
  - seed on adding a row and on confirming an unsaved row's identity dialog
  - drop pairs on row delete
  - dirty comparison
  - reseed from a refetch only while the section holds no pending change
- [x] 5.4 `DisciplinesSection`: wire the draft hook, render `<ExclusivityLine>` beneath the table, and after the discipline calls send the whole set mapped to saved slugs when the draft is dirty. Keep additions to wiring only.
- [x] 5.5 `setup/ExclusivityLine.tsx`:
  - the pairs, one per bullet, or "every discipline may be entered together", with an edit control
  - shown only on an automatic tournament with ≥ 2 individual disciplines, counting draft rows
- [x] 5.6 `setup/ExclusivityDialog.tsx` (`Modal`):
  - lead text: binds the fencer only, the organizer may enter anything
  - the triangular matrix, ticked meaning "may be entered at the same time", with `aria-label` per cell; diagonal ticked and disabled; columns named up to three disciplines, numbered beyond; each off-diagonal checkbox names its pair in a popup; centred
  - one checkbox instead of the matrix for exactly two disciplines
  - the held-count lines for exclusive pairs with `pairs_held` > 0
  - horizontal scroll on a narrow viewport
  - confirm writes to the draft; cancel changes nothing
- [x] 5.7 `cs`/`en` strings (no Title Case, no exclamation marks)
- [x] 5.8 Tests:
  - the line is hidden with one individual discipline and on a manual tournament
  - the seeded pair is stated
  - unticking a tier pair, confirming and saving sends it
  - cancel leaves the draft and the unsaved count unchanged
  - a draft row appears in the matrix with its seed
  - correcting an unsaved row's gender reseeds it
  - held counts are shown

## 6. Registration form

- [x] 6.1 `ExclusionLine` component ("Nelze současně s: …") and the greyed row styling from existing faded-ink tokens (no new hex, no new colour)
- [x] 6.2 `TournamentFace`: compute `blockers` per individual discipline with `held` from `initial`, pass `disabled` and render `ExclusionLine`; keep the logic in `exclusivity.ts`
- [x] 6.3 Map the `exclusive_disciplines` refusal to the inline message naming each pair by discipline names
- [x] 6.4 Tests:
  - ticking one side greys the other with its statement, and unticking restores it
  - a full discipline still greys
  - an amendment holding a pair can untick and re-tick
  - the refusal is stated inline
  - the public detail renders nothing about pairs
  - the row says nothing about the organizer

## 7. Checks

- [x] 7.1 Backend from `backend/`: `uv run ruff check .`, `uv run basedpyright`, `uv run pytest tests/test_discipline_exclusivity.py tests/test_tenant_isolation.py tests/test_export_json*.py -q --maxfail=3 --tb=short --show-capture=no` (the scoped set plus any suite the change touched)
- [x] 7.2 Frontend from `frontend/`: `npm run typecheck`, `npm run check`, `npm test`
- [x] 7.3 By hand in the browser:
  - Setup › Disciplíny shows the seeded line and the dialog round-trips a change
  - the Setup preview and the real form grey the excluded row
  - the narrow viewport scrolls the matrix instead of wrapping it

  Checked 2026-12-06 on the local draft tournament: line, dialog, popup and save round trip (DB confirmed), preview greying, horizontal scroll at a 300 px dialog (simulated; the window would not resize). The matrix checkboxes wore the browser's blue and now take `accent-color: var(--stamp)`. Not checked: the real public form, since the tournament is an unpublished draft; it renders the same `TournamentFace` as the preview.

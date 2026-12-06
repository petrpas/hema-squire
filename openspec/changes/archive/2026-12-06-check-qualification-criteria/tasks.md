## 0. Precondition

- [x] 0.1 Confirm that `add-qualification-criteria` is implemented and archived, so that `openspec/specs/qualification-criteria/spec.md` exists and `qualification.py` / `qualification.ts` hold `validate`, `in_force` and the sentence helper. Rebase this change's Alembic revision onto that change's head.

## 1. Coverage per category

- [x] 1.1 Alembic revision: add `hr_rating_snapshots.codes` (JSON, nullable), with a downgrade. Add `HRRatingSnapshot.codes` to the model, and classify it in `account_deletion.COLUMN_HANDLING` if the column test requires it.
- [x] 1.2 `hr_sync.take_snapshot`: record `{code: keyword}` for every code read with a non-null keyword.
- [x] 1.3 `SnapshotCoverage`:
  - add `codes` and the legacy rated-code set
  - add `asked(hr_id, code, keyword)`, and turn `missing(hr_ids)` into `missing(hr_ids, code, keyword)` (design D2)
  - update `export_api.export_table` to pass the tab discipline's code and keyword

## 2. Inactive rank

- [x] 2.1 `sheet._rating_maps` also returns the slugs where the snapshot holds a rating and no rank. Widen `RatingLookup` to three maps and seed `row["inactive"]` in `base_rows` and `rules._reseed` (design D3).

## 3. Judgement and acceptance

- [x] 3.1 In `app/qualification.py`, add `qualify(row, slug, conditions, asked)` returning `Meets | Fails(ids) | Waiting` (design D1).
- [x] 3.2 Add the rule kind `qualification_accept` (design D4):
  - the handler sets `row["qualification_accepted"]` and audits `qualification:<slug>`
  - `create_rule` validation checks that the discipline exists and is individual
  - `_reseed` rebuilds acceptances from the audit since the last `_substituted`
- [x] 3.3 `export_api.export_table`, for a discipline tab whose discipline has `hr_*` conditions in force:
  - attach `row["qualification"]` with state, failed ids and accepted to every row
  - attach `qualification_failing` and `qualification_accepted` to `ExportTableOut`
  - leave every other tab, and the Sheets, clipboard and print paths, untouched

## 4. Frontend

- [x] 4.1 Types: `row.qualification`, `row.inactive`, and the two counts on the export table.
- [x] 4.2 Add the `cs`/`en` strings:
  - "Beru na vědomí"
  - the accepted hint
  - "N mimo kritéria" / "M přijato" with plurals
  - "Volný text se nekontroluje."
  - the waiting suffix on the ratings statement
  - "neakt." / "inactive"
  - the manual-edits log label "Kvalifikace přijata"
- [x] 4.3 Add a `cell-alert` style (`color: var(--stamp)` only) and a shared `QualificationMark` piece, which renders a value with alert or accepted ink, the hint of the failed conditions (change 1's per-condition phrase), and the accept control (design D5).
- [x] 4.4 `RosterTable`:
  - mark the rating cell (beside `EditableCell`, outside its click target) and the rank cell
  - render "neakt." in the rank cell from `row.inactive` through the cell override, never through `rankColumn.value`
  - accepting creates the `qualification_accept` rule in phase `export` and refreshes the table
- [x] 4.5 `QueueRoster`: mark the rating cell, and the name cell for a rank failure, with the same accept control (rule in phase `export`).
- [x] 4.6 Rail card (`TableOperations` / `ExportTables`): the qualification block (sentence, counts, free-text note), and the waiting suffix on `ratingsState` when the discipline holds `hr_*` conditions.
- [x] 4.7 Manual-edits log: render the `qualification:<slug>` audit field with the discipline's name.
- [x] 4.8 `QualificationDialog` (from change 1): wherever HEMA Rank is offered, add the note that only fencers active within the last 24 months hold a rank and that a rating condition reaches the inactive (the `qualification-criteria` delta of this change). Cover it with a test that the note shows wherever Rank is offered.

## 5. Tests and checks

- [x] 5.1 Backend `tests/test_qualification_check.py`, built on real models, one per spec invariant:
  - fails above a "below" threshold
  - no profile meets Basic and fails Elite
  - inactive (rating 1471.9, no rank) meets "outside top 300" and fails "below 1400"
  - a typed rating is judged
  - waiting after registration, and for a discipline added after the snapshot
  - waiting on a changed keyword, and on a legacy snapshot without `codes`
  - free text and team disciplines are never judged
  - counts are unfiltered and exclude accepted rows
  - acceptance survives a refresh, is removed through the log, and is ended by a substitution
  - the Sheets export grid, and the clipboard value of the rank, are byte-identical with and without conditions
- [x] 5.2 Backend: `SnapshotCoverage.missing` per category in `test_export_tables` (or wherever "Members bound after the snapshot" is tested), plus the new "discipline added after the snapshot" scenario.
- [x] 5.3 Frontend tests:
  - the rating and rank cells carry `cell-alert` and the hint
  - accepted reads faded with the edit mark
  - the accept control does not open the rating editor
  - "neakt." on screen and empty in the copy
  - Fronta marks the name on a rank failure
  - the rail card's counts and notes
- [x] 5.4 Run the checks:
  - from `backend/`: `uv run ruff check .`, `uv run basedpyright`, and scoped pytest (`tests/test_qualification_check.py`, the export-table and hr tests) with `-q --maxfail=3 --tb=short --show-capture=no`
  - from `frontend/`: `npm run typecheck`, `npm run check` and `npm test`
- [x] 5.5 Browser check on a tournament with a real snapshot:
  - add Basic "HEMA Rating pod 1400" and Elite "HEMA Rank v top 300"
  - refresh
  - check the reds, "neakt.", accept and un-accept through the log, and Fronta
  - add a discipline after the snapshot and see its fighters waiting
- [x] 5.6 Once accepted, delete `openspec/tiers.md`, which the two changes now cover.

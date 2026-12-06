## 1. Storage and validation

- [x] 1.1 Add an Alembic revision on `c4d8e2a6f1b3`. It creates `discipline_criteria` with the kind/column CHECK and an index on `discipline_id`, and adds `tournaments.feature_qualification` (not null, server default false). Write the downgrade too (design D1, Migration Plan).
- [x] 1.2 In `models.py`:
  - add `DisciplineCriterion`, with `CriterionKind` (`hr_rating | hr_rank | text`) and `CriterionBound` (`reaches | short_of`) as enums
  - add `Discipline.criteria`, ordered by `ordinal`, with `cascade="all, delete-orphan"`
  - add `Tournament.feature_qualification`
- [x] 1.3 Classify the new text columns in `account_deletion.COLUMN_HANDLING` as `("none", "configuration")`, so that `test_account_deletion_columns` passes.
- [x] 1.4 Add `QUALIFICATION_RATING_MAX`, `QUALIFICATION_RANK_MAX`, `QUALIFICATION_MAX_CONDITIONS` and the text length bound to `constraints.py`. Mirror them in `frontend/src/constraints.ts`, so that `test_constraints_mirror` passes.
- [x] 1.5 Create `app/qualification.py` (design D3, D4):
  - `validate(tournament, kind, taxonomy_code, criteria)`, raising field errors that carry the condition's index and the codes `qualification_needs_rating_category`, `qualification_repeated_bound`, `qualification_empty_range` and `qualification_too_many`
  - `in_force(tournament, discipline)`

## 2. API

- [x] 2.1 In `schemas.py`:
  - add `CriterionIn` / `CriterionOut`
  - add `DisciplineIn.qualification: list[CriterionIn] | None = None`
  - add `DisciplineOut.qualification: list[CriterionOut]` and `DisciplineOut.hr_category: str | None = None`
  - add `feature_qualification` to `TournamentFeaturesIn` and to the tournament outputs that carry the flags
  - update the `TournamentFeaturesIn` docstring to name the exception (design D5)
- [x] 2.2 In the discipline create and patch routes:
  - run `qualification.validate` on every save, on the resulting kind and code together with the stored or given conditions
  - replace the rows when a list is given, and leave them untouched on `None` (design D4)
  - a refusal stores nothing
- [x] 2.3 Fill `qualification` with `in_force(...)` at every `DisciplineOut` construction site, public and console. Fill `hr_category` at console sites only. To find the sites, grep `DisciplineOut` and the routes returning `TournamentOut` and the public detail.
- [x] 2.4 Make `set_tournament_features` write `feature_qualification` and nothing else.
- [x] 2.5 Raise `SCHEMA_VERSION` in `export_json.py` to 25:
  - export each discipline's conditions in order, and add `feature_qualification` to the features list
  - on restore, build the rows through `qualification.validate` and refuse the document on any refusal
  - a document below v25 restores with none and the feature off (design D9)

## 3. Frontend

- [x] 3.1 In the API types, add the `Criterion` type, `qualification` and `hr_category` on disciplines, and `feature_qualification`.
- [x] 3.2 Add the `cs`/`en` strings:
  - the feature's label, hint and off-warning line, which says fencers will stop seeing the conditions
  - the dialog: title, kinds, bounds, add, remove, the category note, the free-text-only reason, the preview label
  - the sentence words (design D6 table)
  - `detail.qualificationByDiscipline`
  - the statement hint addition
  - the error codes

  Keep `locale-parity.test.ts` passing.
- [x] 3.3 Add `src/qualification.ts` with `qualificationSentence(criteria, t, lang)` (built on `Intl.ListFormat`), and a `QualificationLine` component (design D6).
- [x] 3.4 In `TournamentSettingsDialog`, add the fourth feature with its hint. Add the off-warning, which counts disciplines carrying conditions and says they are withdrawn from fencers (design D5).
- [x] 3.5 Create `setup/QualificationDialog.tsx` as a `Modal` (design D7):
  - condition rows with kind, bound/threshold or text, and remove
  - append
  - HEMA kinds only where `kind === "individual"` and `hr_category` is set, with the category note, and otherwise the free-text-only reason
  - the live preview
  - inline errors that mirror `validate`
  - confirm stages the list, cancel discards it
- [x] 3.6 Split the discipline subrow out of `DisciplinesSection.tsx` into `setup/DisciplineSubrow.tsx` without changing its behaviour. Then add the qualification block to it, shown only while the feature is on: the sentence with an edit control, or "+ kvalifikace". Track the staged list in the row's dirty state, and send `qualification` only when it changed. Show a save refusal on the row, naming the condition.
- [x] 3.7 Render `QualificationLine` in these places (design D8):
  - `DisciplinesInfo`: its own `detail-extra` line under the when/where/ruleset line
  - the individual rows of `RegistrationForm`: after `ScheduleLines`, before the free places
  - `TeamEntries`: beneath the roster bounds
- [x] 3.8 `DetailFacts`: when the tournament is open and any discipline carries conditions, the entry fact reads "Kvalifikace podle disciplín". `IdentitySection`: while the feature is on, the hint points to the disciplines.

## 4. Tests and checks

- [x] 4.1 Backend tests in `tests/test_qualification.py`, one per spec invariant, built on real models:
  - each `validate` refusal: a rating condition on a team discipline, an `hr_*` condition on a knife or plastic discipline, a repeated bound, an empty range for rating and for rank, too many conditions, empty text
  - free text accepted on a team discipline and on a knife discipline
  - a patch changing the weapon under a stored rating condition is refused and changes nothing
  - `qualification: None` leaves the stored conditions alone, and a list replaces them in order
  - `in_force` returns nothing with the feature off, and drops `hr_*` once the category map no longer maps the code
  - the public detail carries no conditions with the feature off, and carries no `hr_category` at all
  - the features endpoint writes no condition
  - changing conditions on a discipline with registrations changes no entry, seat or total, and queues no mail
  - an export round-trips at v25, a v24 document restores with none and the feature off, and a document with a rating condition on a team discipline is refused
- [x] 4.2 Frontend tests:
  - the sentence in cs and en, with one, two and three conditions, and free text not read as markdown
  - the dialog offers only free text on a team discipline and on a knife discipline, and names the category otherwise
  - the preview follows edits, and cancel discards them
  - the line appears on the detail, the form and the team row, and with the feature off it is absent and Setup offers no control
  - the entry fact says "Kvalifikace podle disciplín" when open with conditions, and "Otevřeno pro všechny" without them
  - the off-warning counts and words the withdrawal
- [x] 4.3 Rewrite the `tournament-features` Purpose paragraph for four features with the named exception when this change is archived. The delta cannot carry Purpose text.
- [x] 4.4 From `backend/`, run `uv run ruff check .`, `uv run basedpyright`, and `pytest tests/test_qualification.py tests/test_account_deletion_columns.py tests/test_constraints_mirror.py <export tests> -q --maxfail=3 --tb=short --show-capture=no`. From `frontend/`, run `npm run typecheck`, `npm run check` and `npm test`.
- [x] 4.5 Check by hand in the browser, in Czech and English and at a narrow width:
  - turn the feature on, add tiers in the dialog, save
  - compare the Setup preview, the public detail and the form word for word
  - turn the feature off and see the conditions disappear for the fencer, then turn it on and see them return

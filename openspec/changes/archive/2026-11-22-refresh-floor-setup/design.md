## Context

Floor Setup (`frontend/src/floor/setup/`) was reworked in rework-floor-setup. Referee
planning (add-referee-planning) and the finals pistes and referees
(add-finals-pistes-referees) were added after it, on top of a Setup that did not
expect them. Here is what stands today:

- **Officials.** `FloorOfficial.main` is one bool per person. `FloorOfficialDiscipline`
  carries `reserve` and `finals` per discipline. The dialog offers ne / běžně /
  finálový / rezerva.
- **Scope.** `FloorSettings` has `plan_schedule`, `multi_day` and `plan_officials`.
  Every official is asked "Šermuje jako". The planner (`planning.py`, via
  `fencing.of`) and the assignment (`officiating.py`) read any stored `person_key` for
  two things: when the person fences, and their club.
- **Formats.** `referees_pool` and `referees_elim` are totals. The engine's first
  place is the main place (`engine/officials.py`, `engine/schedule.py`).
- **Layout.** Hints are `<p className="muted">` in the page. Labels in `.floor-format-fields`
  use `--label-size`. The point inputs are 5rem.

The owner's decisions of 2026-11-22 are in the proposal and in the delta specs.

## Goals / Non-Goals

**Goals:**
- Make Setup match what the planner reads: main per discipline, 1 main + n side, and
  fencing referees as an explicit choice.
- Move explanations into `[i]` markers, or into one line under each parameter.
- Fix the font sizes, the field widths and the row actions the owner named.

**Non-Goals:**
- Any change to how many main places a block has. It stays exactly one.
- A per-discipline main count in the format.
- A new point target. The team field is only relabelled.
- Making the "Přidat den" button react to an unsaved Rozsah draft. Each tab keeps its
  own draft. The `[i]` explains it instead.
- Anything in the office, or on the Plan tab beyond the main-per-discipline reading.

## Decisions

### D1. Main referee is per discipline, on `FloorOfficialDiscipline`

Add `main: bool` to `FloorOfficialDiscipline` and drop `FloorOfficial.main`. The
dialog's role maps to the columns as follows:

| Role | main | finals |
|---|---|---|
| vedlejší | false | false |
| hlavní | true | false |
| finálový | true | true |

The separate "rezerva" tick sets `reserve`. It is allowed with vedlejší and hlavní
only.

**What is refused on save:**
- `finals` with `reserve` (`finals_reserve`, the code that exists today);
- `finals` without `main` (new code `finals_main`).

The UI cannot produce either; the refusals guard the API.

**The engine.** `engine.Official.main` changes from `bool` to `frozenset[int]`, the
disciplines where the official may hold the main place. Every engine test of
`r.main` becomes `discipline in r.main`:
- `officials.py`: the slot-0 rule and the `MAIN_ON_SIDE` penalty;
- `schedule.py`: the seat search and the shortage check;
- `model.py`: the per-day "main" count, which counts officials who are main in at
  least one discipline they serve that day;
- `sensitivity.py`: the "all main" probe becomes `main = disciplines`.

*Alternative considered:* keep the person-wide bool and add a per-discipline override.
It was rejected, because two sources for one fact invite disagreement.

### D2. Migration `floor_0015`

1. Add `floor_official_disciplines.main`. Fill it from `floor_officials.main` of the
   row's official, for every discipline row, reserve rows included. A `finals` row is
   set `main = true` whatever the person's value was: today's "finálový" leads the
   final in practice.
2. Drop `floor_officials.main`.
3. Add `floor_settings.fencing_referees`, default false. Then set it true for every
   tournament with at least one `floor_officials.person_key` not null.

**Downgrade** restores `floor_officials.main` as "main in any discipline" and drops
both new columns.

### D3. "Šermující rozhodčí" is read in one place: `setup.effective`

- `ScopeIO` gains `fencing_referees: bool = False`.
- `save_scope` refuses `fencing_referees` without `plan_officials` (`needs_officials`).
  This follows `needs_schedule`.
- The frontend clears the tick when "Plánovat rozhodčí" is turned off, as `schedule()`
  already clears its dependants.

**Inside `effective`.** With the tick off, each official is carried with its
`person_key` treated as `None`. `Effective.officials` already holds the rows. A small
frozen view `(id, name, person_key, ordinal)` replaces the ORM row in that tuple, so
`planning.py`, `officiating.py` and `pools.py` read the masked key and need no flag of
their own.

**The stored link is untouched.** `read_officials` still returns it, so the Rozhodčí
tab shows it again when the tick comes back on.

*Alternative considered:* pass the flag to each reader. It was rejected, because three
call sites each have to remember it.

### D4. Referees per bout stay a total; the UI shows 1 + n

`referees_pool` and `referees_elim` keep their meaning and their validation
(at least 1). The fields show "1 hlavní +", followed by a number field for the side
count n (0–8) and "vedlejší". On change, the field stores `1 + n`. No API change.

### D5. Hints use `HelpHint`

- `HelpHint` (`src/HelpHint.tsx`, design D3 of the office) is the existing `[i]`. It
  is reused, with no new component.
- `SectionCard` gains an optional `hint` prop, drawn after the title. Rozvrh uses it
  for "how to add a day".
- In Rozsah, the marker trails the tick's label, inside its `<label>`. HelpHint is a
  span, made for exactly this.
- In Planše, the marker trails the "Finálová" header, with `align="center"`.

**Nesting** in Rozsah uses the existing `.floor-nested` indent. A second level,
`.floor-nested-2`, is added for "Šermující rozhodčí". "Plánovat rozhodčí" moves under
"Plánovat rozvrh" at the first level.

### D6. Parameter explanations are a row, not a tooltip

The owner asked for a line under each parameter. `ParamsTab` keeps its table. After
each parameter row comes a row holding one cell spanning the columns, with the
explanation in muted body text. The kind column stays.

### D7. Layout fixes are CSS only

- `.floor-pools-hint` and the elimination's `.floor-advance` drop `--label-size` and
  take the body size.
- The points fieldset's labels take the body size. `.floor-points-row` columns become
  `auto 3.5rem auto`, and its inputs are 3.5rem.
- The referees fieldset and the lengths fieldset share one grid row. The lengths
  fieldset loses `floor-wide` when the referees are shown, and keeps it otherwise.

### D8. Setup shows no plan-derived data (waterfall)

Setup states facts, and the Plan tab builds on them. Nothing flows back.

**What goes.** The Planše tab drops the "Použití" column and the free-piste note.
`PisteOut.uses`, `PisteUseOut` and the `skeleton.piste_uses` call in `read_pistes` are
removed.

**What stays.** `skeleton.piste_uses` stays for one guard. Removing a piste that a
segment lists is refused, naming the segments. The refusal is a save-time integrity
check, not a display of the plan.

*Alternative considered:* keep the column with an `[i]`. The owner rejected it on
2026-11-22: it is the Plan tab's data shown upstream.

### D9. Official row actions

"Upravit" (disciplines) and "Odebrat" become `row-action` icon buttons, `IconPencil`
and `IconTrash` from `@tabler/icons-react`. These are outline icons, as allowed. Each
keeps a visually hidden label and a `title`, as `PistesTab`'s `RowIcon` does.
`RowIcon` moves to `shared.tsx` so that both tabs use one component.

### Floor boundary

No import crosses it. Every file touched is in `app/floor/` or `frontend/src/floor/`.
The migration touches only `floor_*` tables.

## Risks / Trade-offs

- **The engine's `main` type changes.** Every fixture constructing `Official(main=…)`
  breaks loudly → `engine_fixtures.py` gains a helper, `main=ALL`, defaulting to every
  served discipline, so existing tests keep their meaning.
- **A tournament whose links were made, but whose owner meant no one to fence,** gets
  the tick on by migration → this keeps today's behaviour. Turning it off is one
  click.
- **Stored plan seats name officials as main.** They stay valid, because the migration
  keeps main wherever it held before. A re-run judges them by the per-discipline main.
- **`finals` rows forced to main.** A person-wide side referee marked finálový becomes
  main for that discipline → this matches what finálový means after this change, and
  it is stated in the migration.

## Migration Plan

1. Deploy `floor_0015` with the code. Only floor tables are touched. The office keeps
   running throughout.
2. Rollback: the downgrade restores the person-wide bool as "main anywhere". Nothing
   else is lost.

## Open Questions

None. The five owner decisions were taken on 2026-11-22.

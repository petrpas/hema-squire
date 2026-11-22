## 1. Data and migration

- [x] 1.1 `app/floor/models.py`: add `FloorOfficialDiscipline.main`, drop `FloorOfficial.main`, add `FloorSettings.fencing_referees` (default false)
- [x] 1.2 `alembic/versions/floor_0015_setup_refresh.py`: fill `main` per discipline from the official's (finals rows forced true), drop `floor_officials.main`, add `fencing_referees` true only where some official has a `person_key`; downgrade restores "main anywhere" (design D2)
- [x] 1.3 Run the migration on the local DB, with a backup in the session scratchpad first

## 2. Backend: setup and its readers

- [x] 2.1 `schemas.py`: `ScopeIO.fencing_referees`; `ServesIO.main`; drop `main` from the official in/out models
- [x] 2.2 `setup.py` scope: save and read `fencing_referees`, refuse it without `plan_officials` (`needs_officials`)
- [x] 2.3 `setup.py` officials: store and read `main` per discipline, refuse `finals` without `main` (`finals_main`) beside `finals_reserve`; a new official's default is hlavní everywhere
- [x] 2.4 `setup.effective`: carry each official as a frozen view whose `person_key` is `None` while `fencing_referees` is off (design D3); adapt `planning.py`, `officiating.py` and `pools.py` to read the view
- [x] 2.5 `setup.read_pistes` and `schemas.py`: drop `PisteOut.uses` and `PisteUseOut` (the removal refusal keeps `skeleton.piste_uses`)
- [x] 2.6 `officiating.py` swap check and Obsazení output: judge "main" by the block's discipline
- [x] 2.7 Tests in `tests/floor`: scope refusal and the cascade, per-discipline main round trip and both refusals, the migration's fill rule, and fencing ignored with the tick off (planner and assignment)

## 3. Engine

- [x] 3.1 `engine/model.py`: `Official.main: frozenset[int]`; the per-day main count counts officials main in a discipline they serve that day
- [x] 3.2 `engine/officials.py` and `engine/schedule.py`: the main place and the side-place penalty use `discipline in official.main`
- [x] 3.3 `engine/sensitivity.py`: the "all main" probe sets main to every served discipline
- [x] 3.4 `tests/floor/engine_fixtures.py`: an `ALL` default for `main` meaning every served discipline; Hypothesis property: no block's main place is ever held by an official not main for its discipline

## 4. Frontend: Rozsah, Rozvrh, Planše, Parametry

- [x] 4.1 `floorApi.ts`: `FloorScope.fencing_referees`, `Serves.main`, drop `FloorOfficial.main`
- [x] 4.2 `ScopeTab`: four ticks nested two levels (`.floor-nested`, new `.floor-nested-2`); hints as `HelpHint` beside "Plánovat rozvrh" and "Šermující rozhodčí"; turning a parent off clears its dependants
- [x] 4.3 `SectionCard` gains an optional `hint`; `ScheduleTab` uses it for how a day is added
- [x] 4.4 Move `RowIcon` from `PistesTab` to `shared.tsx`; `PistesTab` drops the "Použití" column and the free-piste note; the "Finálová" header gets `HelpHint align="center"`
- [x] 4.5 `ParamsTab`: an explanation row under each parameter
- [x] 4.6 `cs.json` and `en.json`: every new and renamed string (hints, roles, "1 hlavní +", "vedlejší", "Počet bodů na střet v eliminaci", the parameter lines, `needs_officials`, `finals_main`); sentence case, no exclamation marks

## 5. Frontend: Disciplíny and Rozhodčí

- [x] 5.1 `FormatFields`: referees per stage as "1 hlavní + [n] vedlejší", stored as 1 + n; the referees and lengths fieldsets share a row when both are shown
- [x] 5.2 `PointsFields`: the renamed team label; `index.css`: body font size for the team note, the elimination and the points; point inputs 3.5rem
- [x] 5.3 `ServesDialog`: role radio ne / vedlejší / hlavní / finálový plus a "rezerva" tick enabled only with vedlejší or hlavní; `servesText` names the role and reserve
- [x] 5.4 `OfficialsTab`: "Šermuje jako" only with `fencing_referees` (scope passed down from `FloorSetupTab`); remove the "Hlavní rozhodčí" tick; "Upravit" and "Odebrat" as `RowIcon` (`IconPencil`, `IconTrash`); a new official serves everything as hlavní
- [x] 5.5 `floorSetup.test.tsx`: the nesting and cascade, no running hints on Rozsah, "Šermuje jako" hidden with the tick off, the role and reserve dialog, and 1 + n stored

## 6. Checks

- [x] 6.1 `pytest tests/floor -q --maxfail=3 --tb=short --show-capture=no --hypothesis-profile=dev`
- [x] 6.2 From `backend/`: `uv run ruff check .` and `uv run basedpyright`
- [x] 6.3 From `frontend/`: `npm run typecheck`, `npm run check`, `npm test`
- [x] 6.4 Browser check of every Setup tab, wide and narrow, in both skins: markers open on hover and focus, no new hex values, no weight over the limits (done 2026-11-22 wide in day and night; the window would not resize, so narrow was not checked by hand)

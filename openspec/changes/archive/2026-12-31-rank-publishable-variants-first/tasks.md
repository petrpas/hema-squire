## 1. The planner

- [x] 1.1 In `app/floor/engine/variants.py`, add `shortages(exclusions)` and sum it into `Metrics.shortage` (design D3, D4); verify by engine tests: both sides short gives the smaller deficit, one side with room gives none, and a discipline whose pools run beside the other's elimination alone is short by its own deficit
- [x] 1.2 Let whether there is a shortage enter `_criteria` and lead `_order` (design D1, D2); verify by an engine test shaped like Na Duel (42 and 28 entrants in 5–7, 24 shared, three pistes) that 7 / 5 comes first, then 6 / 5, then 8 / 5, and by a Hypothesis test that no variant with a shortage precedes one without, and that a variant without one is returned wherever a feasible one exists

## 2. The gate

- [x] 2.1 Let `planning.obstacles` name the pairs `shortages` answers for the stored exclusions (design D3); verify that `test_an_obstacle_blocks_publication` passes, and by a test that a stored one-sided exclusion is refused and the engine counts the same shortage for it

## 3. The console

- [x] 3.1 Add the text "nejde publikovat" to `cs.json` and `en.json`; verify the locale parity test passes
- [x] 3.2 In `PlanTab` and `PlanTabs`, state it on every tab whose variant has a shortage, beside "chybí rozhodčí" where both hold, and mark the first variant "výchozí" only without a shortage (design D5, D6); verify in `planTab.test.tsx`: the note on a short variant, both notes together, and no default where the first variant is short

## 4. Finish

- [x] 4.1 Run `uv run ruff check .`, `uv run basedpyright` and `pytest tests/floor` with the flags of CLAUDE.md; from `frontend/`, `npm run typecheck`, `npm run check` and the tests of `src/floor`; verify all pass
- [x] 4.2 In the running app, on a copy of the database, ask for Na Duel's variants; verify that the default ends at 19:23 and publishes, that the variant ending at 18:48 is last with its note, and that the tabs read well at 390px and in both skins

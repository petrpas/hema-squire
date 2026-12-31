## 1. The planner

- [x] 1.1 In `app/floor/engine/schedule.py`, let the placement choose among the pistes free at the earliest start by design D2, behind a parameter of `schedule` that is off by default, leaving out rotating pools (D4); verify by engine tests: a referee keeps their piste where it is free at the same start, no start is put off to keep one, a reserve piste is never taken over a regular one, and the finals referee opens the elimination on the finals piste
- [x] 1.2 In `variants.py`, let `scheduled` count the piste changes and choose between the two plans by design D3; verify by a Hypothesis test over referees, finals pistes, shared persons and rotation that no plan is worse on any axis than the one made without the preference, that none has more changes, and that feasibility is the same
- [x] 1.3 Verify by an engine test shaped like Na Duel (42 and 28 entrants, seven and five pools, three pistes, the first for finals, three Sabre and two Sword & Buckler referees) that one Sword & Buckler referee never changes pistes, the other changes once, and the day ends as before

## 2. Sensitivity

- [x] 2.1 Let `sensitivity` schedule its hypothetical pistes through the same choice (design D5); verify by a test that its figures compare plans made alike, and that the existing sensitivity tests pass

## 3. Re-planning and fencing referees

- [x] 3.1 Give a re-plan the published pistes (`Problem.standing`, `planning.build`) and prefer them by design D6; verify by an engine test that a started day which neither rule finds again alone is planned as published, and by a test that the re-plan's problem holds the pistes of what has not started and a first plan's holds none
- [x] 3.2 Keep the second plan only where no referee who fences loses their wave (D7); verify by an engine test and in the Hypothesis test of 1.2

## 4. Finish

- [x] 4.1 Run `uv run ruff check .`, `uv run basedpyright` and `pytest tests/floor` with the flags of CLAUDE.md, the test files split into parallel runs; verify all pass, `test_floor_referee_rotation.py` unchanged
- [x] 4.2 On a copy of the database, ask for Na Duel's variants before and after; verify that the default still ends at 19:23, that Blažek stays on piste 2 and Záruba goes 3 to 1 once, and that the time to answer stays acceptable

## 1. The engine names the cause

- [x] 1.1 Add `"fixed"` to `Bound` and use it in the scheduler for a fixed segment's overrun, shortfall and surplus (design D2); verify by tests that a fixed segment too short, one with its slack cut and one with a surplus each state `fixed`, and that the existing `max` and `min` tests pass unchanged
- [x] 1.2 Attach the missing referee in `_explain` only where a variant exists with officials lifted, from the same choices (design D4); verify by tests for a segment that overruns either way (none named), one that fits only without referees (named), and rest and referees each sufficient (rest, with the referee named), and a discipline with no main referee (the officials rule alone), and by a Hypothesis test that whenever one is named, the problem without officials has a variant

## 2. The answer

- [x] 2.1 Add `fixed` to `infeasible_json` and `InfeasibleOut` (design D3); verify by an API test that a fencing segment fixed at 30 minutes answers `detail` `fixed`, `fixed` 30 and the overrun, and that a segment with a maximum answers `fixed` null

## 3. The Plan tab

- [x] 3.1 Settle a segment's length when it starts or stops being a ceremony (design D1); verify by unit tests of the function for the first piste, the first item, an entered 120 minutes, the last item removed and a range left alone, and by a component test that a new segment given a discipline reads "určí plánovač"
- [x] 3.2 State the fixed length and the minutes needed in `InfeasibleText`, and add the `fixed` bound to `floorApi.ts` and both locales (design D2, D3); verify by component tests that a fixed segment reads its length and need, that one held by a maximum reads as before, and that no referee sentence stands without `short`

## 4. Finish

- [x] 4.1 Ask for variants of Na Duel! 2026 in the running app with "Meč a štitek eliminace" fixed at 30 minutes; verify that the explanation states the fixed length and the minutes needed and names no referee, and that with the length left to the planner a variant is offered
- [x] 4.2 Run `uv run ruff check .`, `uv run basedpyright` and `pytest tests/floor` from `backend/`, and `npm run typecheck`, `npm run check` and the floor tests from `frontend/`; verify all pass

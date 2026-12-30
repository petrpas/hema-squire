## 1. Members' figures

- [x] 1.1 Add `lineup` to `floor_snapshot_entrants` in migration `floor_0017` and fill it when check-in closes; verify by a test that a corrected member rating is in the snapshot and an office change after the close is not
- [x] 1.2 Seed team members from the snapshot's ratings in `pools.participants`; verify by a test that a rated member precedes an unrated one and that a stored draw is reproduced from its seed

## 2. The draw

- [x] 2.1 Add the team to `PoolFencer` and the even spread to construction and improvement (design D2, D4); verify `test_floor_draw_port.py` passes unchanged
- [x] 2.2 Repair by alternating paths; verify by a Hypothesis test that without wave bars every draw is even for any teams and any k, teams larger than k included, and pool sizes differ by at most one
- [x] 2.3 Decide feasibility under wave bars by the flow (design D3); verify by a Hypothesis test on small cases that it refuses exactly where a brute-force search finds no assignment
- [x] 2.4 Refuse an infeasible draw naming the teams, and refuse a swap that breaks the spread; verify by API tests of both refusals

## 3. The planner

- [x] 3.1 Carry `largest_team` in the problem and filter the pool counts through one function (design D6); verify by engine tests of the spec's three pool-count scenarios
- [x] 3.2 Keep a pinned k that only the format has to allow; verify by a test that re-planning after an announced draw with a grown lineup still finds variants
- [x] 3.3 Offer the same counts in "Počet skupin"; verify in `planTab.test.tsx`

## 4. The warning

- [x] 4.1 Return `spread` with the pools and the variant's metrics; verify by an API test with 4 teams of 3 in 2 pools stating at most 2
- [x] 4.2 Show the warning on the `pools` tab until the pools close, and in the variant's figures, in Czech and English; verify by component tests that it stands before and after the announcement and offers no dismissal

## 5. Finish

- [x] 5.1 Run `uv run ruff check .`, `uv run basedpyright` and `pytest tests/floor`; from `frontend/`, `npm run typecheck`, `npm run check` and the floor tests; verify all pass

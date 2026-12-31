## 1. The server lists only the settled

- [x] 1.1 In `floor/ranking.py`, keep in the ranking only fencers no bout is waited for of, sharing `poolbouts._waits`, and derive the teams from those places (design D1, D2); verify by tests that an unfinished fencer who leads has no place, that a team with fewer than k listed members is left out, and that a team's places equal its members' places in the ranking
- [x] 1.2 Compute `advance` from everyone who continues and add `waiting` to the `floor_pools` answer (design D3); verify by tests that `advance` does not change as results arrive, that a marked fencer with bouts missing leaves `waiting` and is ranked last, and that complete and closed pools have nobody waiting
- [x] 1.3 Adjust the tests in `test_floor_stopped.py` that read an unfinished fencer from the ranking; verify that `test_floor_pools.py`, `test_floor_pool_ranking.py`, `test_floor_bracket.py` and `test_floor_ranking_print.py` pass unchanged

## 2. The tab

- [x] 2.1 Add `waiting` to `PoolsView` and its fixture, and count listed + waiting as the total in the close gate and in the line of who advances; verify by a component test that running pools with few listed still state the whole discipline in the panel
- [x] 2.2 Put the count opposite the heading of each table, with its words for assistive technology in both locales (design D4); verify by component tests for an individual discipline, and for teams and members separately
- [x] 2.3 Add the closed list of who is still fencing, in a file of its own, under each table (design D5); verify by component tests that the names are hidden until opened, that "Nepokračuje" can be set there and taken back for a team, and that nothing is offered with nobody waiting
- [x] 2.4 State that nobody has finished in place of an empty table (design D7); verify by a component test with the count 0/6
- [x] 2.5 Delete `finishedFencers`, `finishedTeams`, the `finished` prop and `.floor-finished` with their tests (design D6); verify that a search for the four names finds nothing
- [x] 2.6 Point the comments that name the requirement "The ranking has a tab of its own" to "The ranking tab lists who has finished"; verify that a search for the old name in `backend` and `frontend/src` finds nothing

## 3. Finish

- [x] 3.1 Open `ranking` in the running app at an individual and a team discipline with some pools recorded, in both skins and at a narrow width; verify by eye that the count stands at the right edge, that the teams' places match the members' table, and that an injured fencer can be marked and the pools then closed
- [x] 3.2 Run `uv run ruff check .`, `uv run basedpyright` and `pytest tests/floor` from `backend/`, and `npm run typecheck`, `npm run check` and the floor tests from `frontend/`; verify all pass

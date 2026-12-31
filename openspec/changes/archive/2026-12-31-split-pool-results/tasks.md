## 1. The ranking

- [x] 1.1 Rank by the four criteria with the marked last, and leave out bouts not fenced (design D2, D3); verify by engine tests, with Hypothesis, that the order does not depend on the order of input, that a bout not fenced changes no figure, and by examples for each criterion
- [x] 1.2 Pass the seeds through `poolbouts.standings` and correct the expected bouts in `check`; verify by a test that a fencer with one bout not fenced raises no warning

## 2. Nepokračuje

- [x] 2.1 Add `floor_stopped_entrants` with its migration and its line in `account_deletion.py` (design D4); verify by the migration test, `test_tenant_isolation.py` and `test_tournament_delete.py`
- [x] 2.2 Add the two routes and let the pools' state skip bouts that wait for nobody (design D4, D5); verify by API tests that marking completes a pool, that taking the mark back reopens it, that closed pools refuse both, and that reopening the draw discards the marks
- [x] 2.3 Leave the marked out of the bracket, for persons, teams and a discipline that takes over (design D6); verify by tests that the next in order advances in each of the three

## 3. The view

- [x] 3.1 Add the advancing count, the marked and the teams' table to the pools view, and remove the close preview (design D1, D6, D7); verify by an API test that the teams' order before closing equals the bracket's proposal after it
- [x] 3.2 Badge complete pools and put them on the waiting list (design D10); verify by an API test

## 4. The tabs

- [x] 4.1 Add both tabs to `tabs.ts`, the rail, the console and the backend's list, and take `usePoolsView` out of `PoolsTab` (design D1, D9); verify by component tests of the rail's order and of the Skupiny cell's link in each state
- [x] 4.2 Let `pools` show the announced pools, and move entry and ranking out of it; verify by a component test that a running discipline shows its pools without swaps and with their prints
- [x] 4.3 Build `pool-results`: the list, the bouts with the mark for not fenced and the note, the table of scores (design D8); verify by component tests that drafts survive opening another pool and a refresh, that the table follows typed scores, and that a bout not fenced saves without scores
- [x] 4.4 Build `ranking`: provisional and complete, the line of who advances, the teams' table, the mark, the close gate and reopening; verify by component tests of each state
- [x] 4.5 Add the texts in Czech and English, and lead the bracket's links to `ranking`; verify the locale parity test passes

## 5. Finish

- [x] 5.1 Take an individual and a team discipline from the draw to the bracket in the running app, with a fencer who stops in the middle; verify by eye, on a wide screen and at 390px, in both skins
- [x] 5.2 Run `uv run ruff check .`, `uv run basedpyright`, `uv run vulture` and `pytest tests/floor`; from `frontend/`, `npm run typecheck`, `npm run check` and the floor tests; verify all pass

## 1. One ranking for the tab and the print

- [x] 1.1 Move the ranking's rows, the marks, the teams and the advancing count out of `floor_pools` into `floor/ranking.py` (design D1); verify that `test_floor_pools.py`, `test_floor_pool_ranking.py` and `test_floor_stopped.py` pass unchanged
- [x] 1.2 Give `bracket.seeded` the source's places as an argument (design D1); verify that `test_floor_bracket.py` passes unchanged, and by a test that a target's order from complete pools equals the one its bracket proposes after closing

## 2. The print

- [x] 2.1 Rewrite `typst/pool_results.typ` to take JSON and lay out the ranking (design D3, D4, D5), with its function in `sheets.py`; verify by tests with long names and clubs that 29 and 39 fencers give one page and 40 and 65 two, and that a name with Typst syntax stays text
- [x] 2.2 Add the teams' table with the counted members before the members' ranking (design D6); verify by tests that a team discipline prints at least two pages and that each team is handed over with the members its figure was computed from
- [x] 2.3 Add a section for each discipline that takes the pools over (design D7); verify by tests for a team target, an individual target with a fencer the source does not place, and two targets of one source
- [x] 2.4 Add the endpoint and its entry in `api_v1/registry.py` (design D7); verify by API tests that the rows handed to the template equal the ranking `floor_pools` answers, before closing and after, that a marked fencer and the advancing count are among them, and that it is refused while a bout waits and for a discipline that takes over

## 3. The button

- [x] 3.1 Add "Vytisknout pořadí" to the panel of `ranking` with its texts in both locales (design D8); verify by component tests that complete and closed pools offer it and open the PDF, and that running pools do not

## 4. Finish

- [x] 4.1 Print an individual discipline, a team discipline and one whose pools a team discipline takes over from the running app; verify by eye that the order, the line of who advances and the marks match the tab and nothing is cut
- [x] 4.2 Run `uv run ruff check .`, `uv run basedpyright` and `pytest tests/floor` from `backend/`, and `npm run typecheck`, `npm run check` and the floor tests from `frontend/`; verify all pass
- [x] 4.3 If `reopen-announced-draw` was archived first, bring its text into this change's `floor-console` delta; verify that the delta differs from the main spec only by the ranking's print

## 1. Reading the file

- [x] 1.1 Add `defusedxml` to `backend/pyproject.toml` and verify `uv run deptry .` reports nothing new
- [x] 1.2 Commit the test file with invented names (`tmp/fencing-time-test/ftx4-01-kontrola.ftx4`) under `backend/tests/fixtures/` and verify that no name, club or guid of the original sample occurs in it
- [x] 1.3 Add the sporting country codes to `country_code` and verify by test that GER, SUI and NED are read and that every ISO code still reads as before
- [x] 1.4 Write `app/board/fencingtime.py` (design D1–D3, D6) and verify by tests on the fixture: 42 rows, the places of the first four, a fencer without a club, a tie, an unplaced result, a team event and an unfinished event listed with their reasons, a foreign XML and an entity declaration refused

## 2. The API

- [x] 2.1 Add the preview and load routes (design D4, D7), list both among Board's operations withheld from v1, and verify by API tests: loading replaces the source and drops the hand order, an unknown event is refused, a team discipline is refused, and someone outside the console team is refused
- [x] 2.2 Verify by test that a tournament with a Fencing Time source survives JSON export and restore

## 3. The console

- [x] 3.1 Add the upload to the Zdroje panel and the preview dialog in a file of its own under `frontend/src/board/`, with Czech and English texts for the source's kind and each refusal; verify by a component test that an event that cannot be loaded shows its reason and cannot be chosen
- [x] 3.2 Load the real sample in the running console, compare its first eight places with the bracket in the file, and publish and print the standing

## 4. Finishing

- [x] 4.1 Pass `uv run ruff check .`, `uv run basedpyright` and `pytest` over the Board, country and export tests from `backend/`, and `npm run typecheck`, `npm run check` and `npm test` from `frontend/`

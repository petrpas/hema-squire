## 1. Backend: the data

- [x] 1.1 Make the nationality rule in `app/board/printout.py` and the weapon, gender and material mapping in `app/board/resultscsv.py` shared functions with one definition each; verify `tests/test_results_print.py` and the results CSV tests still pass unchanged
- [x] 1.2 Add the document's models to `app/board/schemas.py` and the gathering function to a new `app/board/resultsfile.py` (design D1, D3, D5); verify with tests: an unpublished discipline is in, an empty one is out, shared places read 1, 2, 3, 3, 5, unplaced rows are absent, a team has members and no `hr_id`, missing values are null
- [x] 1.3 Add the workbook writer to `app/board/resultsfile.py` (design D6 to D9); verify by reading the bytes back with `openpyxl`: sheets in discipline order, header rows, numeric No. and HR ID, a fencers' sheet right after its team sheet with place and team on every member's row, none where no team has members, a club of `=HYPERLINK("x")` stored as a string, a control character not failing the file
- [x] 1.4 Cover sheet naming (design D7) with a property test: any list of discipline names gives distinct names, case aside, each 1 to 31 characters long with none of the forbidden characters, and a fencers' sheet's name always ends with its word; verify it passes under `--hypothesis-profile=dev`

## 2. Backend: the routes

- [x] 2.1 Add the header words Team, Members and HR ID, and the word for the fencers' sheet, to `app/locales/cs.json` and `en.json`; verify the locale parity tests pass
- [x] 2.2 Add `POST /board/results.xlsx` and `GET /board/results.json` to `app/routers/board_api.py` with their download names, and list both as withheld Board routes in `app/api_v1/registry.py`; verify with tests: a stranger is refused, nothing placed anywhere answers 409 `nothing_placed`, the English tick changes the headers, the JSON is equal from a Czech and an English account, and the registry tests pass

## 3. Frontend

- [x] 3.1 Add the two calls to `src/board/boardApi.ts` and the label, action names, hints and the "nothing placed" wording to `src/i18n/cs.json` and `en.json`; verify `npm run typecheck` and the i18n tests pass
- [x] 3.2 Add the "all disciplines" pair to `src/board/ResultsPrintCard.tsx` and pass whether anything is placed from `BoardConsole.tsx` through `StandingTab.tsx` (design D10); verify in `resultsPrint.test.tsx`: four actions, XLSX and JSON enabled while only another discipline has placed rows, all four disabled while nothing is placed, and each file downloaded under its name

## 4. Finish

- [x] 4.1 Run `uv run ruff check .`, `uv run basedpyright` and the board tests from `backend/`, then `npm run typecheck`, `npm run check` and `npm test` from `frontend/`; verify all pass
- [x] 4.2 In the running app, download both files from a tournament with an individual and a team discipline, in both skins; verify the workbook opens in LibreOffice without a repair prompt and the card keeps to the design prohibitions

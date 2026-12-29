## 1. Free tables

- [x] 1.1 Add `free` to `exporttables.Tab` and compute it in `tabs()` (design D1). Verify in `tests/test_export_tables.py`: zero fee, zero ordinary fee with a priced early or EUR fee, undecided fee, a category mixing free and priced items, and the Fencers table of a wholly free event.
- [x] 1.2 Carry `free` on `ExportTabOut` and on v1's `ExportTab` and `ExportTable`, and update the OpenAPI snapshot. Verify `pytest tests/api_v1 -q` passes, the compatibility check included.
- [x] 1.3 Write a free table's Paid cells empty in `sheets_export.py`, the team worksheet included, and empty an earlier "no" (design D9). Verify in `tests/test_sheets_export.py`: a new worksheet, a Czech "Ne" and an English "No" emptied, a staff note kept, and the cells filled once the table is priced.
- [x] 1.4 Add `lists` to the seminars tab (design D1), on the console's and v1's models. Verify the order, two seminars of one name, one free seminar beside a priced one, and the answer heading.
- [x] 1.5 Leave the paid column out of a free tab on screen and in the copy (`columns.ts`, `teamFlat.ts` and the four table components). Verify in `exportTables.test.tsx` for a discipline, a team discipline, a category and Fencers.

- [x] 1.6 Do not narrow a free table by the active-only switch and do not offer it there (design D10), a team discipline included. Verify in `exportTables.test.tsx` that everyone is listed and the switch is still on when returning to a priced tab.
- [x] 1.7 Skip a free discipline when `fencingtime_export` narrows to the active. Verify in `tests/test_fencing_time_export.py` with a free and a priced discipline.

## 2. Printing an item category

- [x] 2.1 Render reference PNGs of an individual and a team roster from the current templates into the scratchpad, for comparison in 2.2.
- [x] 2.2 Move the table code into `export_tables.typ` (design D5). Verify that both reference rosters render identically and `tests/test_roster_print.py` passes.
- [x] 2.3 Add the item category layout and the layouts without Paid to the template. Verify by rendering a category, a free discipline and a free team discipline and looking at the PNGs: the frame spans the page and a long items cell wraps.
- [x] 2.4 Let the roster route take `category`, drop the paid cell of a free table, and apply the new cell limits (design D2, D3). Add the category headers to both locales. Verify in `tests/test_roster_print.py`: the file name, an unknown category, both or neither of discipline and category, a wrong width, a 7-cell row accepted for a free discipline, and a seminar without `item` refused.
- [x] 2.5 Add `category` and `item` to v1's `RosterIn` and to the MCP tool's file name, and update the snapshots. Verify `pytest tests/api_v1 tests/mcp_server -q` passes.
- [x] 2.6 Offer PDF and PNG on item category tabs (`roster.ts`, `ExportTables.tsx`, `api.ts`), with hints that do not speak of a discipline. Verify in `roster.test.tsx`: the rows sent, and no print actions on Fencers, Summary and Revenue.

## 3. The PDF of every table

- [x] 3.1 Split `summary_grid` and `revenue_grid` into blocks and grid (design D6). Verify the existing summary, revenue and sheets tests pass unchanged.
- [x] 3.2 Let the template take several tables, with the Fencers layout and the figures table. Verify by rendering a document with every kind of table, one of them empty, and looking at the pages.
- [x] 3.3 Add `POST /{slug}/export/tables.pdf` (design D4) and register it as withheld from v1 (design D7). Verify in tests: band order whatever order was sent, Summary only with `summary`, Revenue only with `finances`, an unknown and a repeated table refused, a draft refused, and no console access refused.
- [x] 3.4 Compose every table in the console through the same function that prints one tab, following the active-only switch, the seeding order and the English tick. Verify in a frontend test that a discipline's rows equal those its own PDF sends, whichever tab is open.
- [x] 3.5 Add the PDF action to the Export all card after the JSON download: hinted, disabled while running, failure stated in the card. Reword the Include finances hint to cover the PDF, in both languages. Verify in a frontend test.

- [x] 3.6 Split the seminars into one table each when printing, and give the Seminars tab its PDF and its sequence of PNGs (design D8). Verify in frontend tests: a fencer on two seminars is on both lists, numbering restarts, a free seminar lists everyone with the switch on, a single seminar's image has no number, the card states the count, and a failed call saves nothing.

## 4. Finish

- [x] 4.1 Run `uv run ruff check .` and `uv run basedpyright` in `backend/`, and `npm run typecheck`, `npm run check`, `npm test` and `npm run build` in `frontend/`. Verify all pass.
- [x] 4.2 In the running app, on a tournament with a paid discipline, a free and a priced seminar and rentals, download the seminar and rental lists as PDF and PNG and the PDF of everything with and without finances. Verify the files against the tabs in Czech and in English.

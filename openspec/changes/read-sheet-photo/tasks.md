## 1. The code

- [x] 1.1 Derive and resolve the key (design D1); verify by tests that it is the same at every print, dies with reopening the draw, and that a wrong key and a missing pool are refused alike
- [x] 1.2 Print the code in the corner (design D2, D10); verify by a test that the rendered page's code decodes to the pool's link, and that without a model the sheet has none

## 2. The reading

- [x] 2.1 Hand the shared model to the floor through `adapters/office.py`; verify `test_floor_boundary.py` passes unchanged
- [x] 2.2 Prepare the photo and read its code (design D3, D4); verify by tests of a turned photo, of an oversized one, of a file that is no image, of one without a code and of another pool's code
- [x] 2.3 Read the sheet and judge the reading (design D6); verify with a stand-in model that each of the four doubts is marked and that a reading with missing rows fails
- [ ] 2.4 With the owner, photograph at least ten sheets filled in by hand by several people, among them pools of 7 and 8; report how many scores were wrong, how many of those were not marked as doubtful, and the cost and time of a reading. Decide with the owner whether the configured model is enough, before going on

## 3. Sending

- [x] 3.1 Add `floor_sheet_readings` with its migration and its lines in `account_deletion.py`, and discard its rows with the draw (design D7); verify by the migration test, `test_tenant_isolation.py` and `test_tournament_delete.py`
- [x] 3.2 Add the two public routes and the reading behind the request (design D5, D9); verify by API tests that the answers hold no name and no score, that closed pools refuse, that the limits hold, that a newer photo wins over an older one still being read, and that an abandoned reading shows as failed
- [x] 3.3 Build the volunteer's page: the pool, the photo, sent, and each refusal; verify by component tests

## 4. Checking

- [x] 4.1 Carry the reading in the pools view, confirm it with the sheet's save and discard it (design D8); verify by API tests that nothing is recorded before confirming, that a stale bout or a stale reading records nothing, and that an unconfirmed reading changes no standing
- [x] 4.2 Badge `pool-results` and put the pools to check on the waiting list; verify by an API test
- [x] 4.3 Fill the form in from the reading, with the doubts, the recorded result beside a different one, confirming and discarding; verify by component tests, among them that scores typed by hand survive a reading that arrives
- [x] 4.4 Add the texts in Czech and English; verify the locale parity test passes

## 5. Personal data

- [x] 5.1 Say on the privacy page, in the organizer data terms and in `docs/privacy/records-of-processing.md` that a photo of a sheet with names is sent to Anthropic and not kept by Squire, and that a volunteer's photo starts it, not only an organizer; give the terms a new version; verify that an owner is asked to accept them again

## 6. Finish

- [ ] 6.1 Print a sheet, fill it in, and take it from the code through the check to the ranking with a phone against the running app; verify by eye, the volunteer's page on a phone width
- [ ] 6.2 Run `uv run ruff check .`, `uv run basedpyright`, `uv run deptry .` and `pytest tests/floor`; from `frontend/`, `npm run typecheck`, `npm run check` and the floor tests; verify all pass

## 1. The planned place

- [x] 1.1 Add the pure function from a place in the bracket to the planned round and number (design D1, D2, D3); verify by engine tests, with Hypothesis, that no two places share a planned activity, and by examples for byes, for one round fewer and one round more than planned, and for the third place
- [x] 1.2 Read pistes and starts through it in the bracket's answer and in the itinerary, and report started bouts by it (design D4); verify by API tests that quarterfinal 4 completed first has its own piste, that the itinerary states the bout's planned start, and that a started bout is reported under the same id before and after the rest of its round exists
- [x] 1.3 Drop `floor_bouts.piste_id` with its migration (design D4); verify by a migration test up and down

## 2. The standing

- [x] 2.1 Take the order below the bracket from the seeding (design D5); verify by API tests that an individual discipline that takes over lists its entrants who did not advance, that nobody who is only in the source is listed, and that `test_floor_results.py` and `test_floor_standing.py` pass unchanged

## 3. Finish

- [x] 3.1 Run `uv run ruff check .`, `uv run basedpyright` and `pytest tests/floor` from `backend/`; verify all pass

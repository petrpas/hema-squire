## 1. The tree

- [x] 1.1 Build the list of matches from the size, the seeds and the slots in `engine/bracket.py` (design D1); verify by engine tests, with Hypothesis, that A who advance give A − 1 matches besides the third place, that every match but the final feeds exactly one side, and that no match has a bye
- [x] 1.2 Answer it for a proposal and for a confirmed bracket, with the planned piste and start (design D1); verify by API tests that the proposal and the bracket just confirmed answer the same matches
- [x] 1.3 Cap the advancing count at 128 in the engine and in the format (design D10); verify by tests that 140 with "všichni" plan and confirm a bracket of 128, that the 129th is listed below it in the standing, and that 129 is refused in the format and in the field on `ranking`

## 2. Results

- [x] 2.1 Accept a winner without scores, a score against the winner and scores up to 999, and answer the tree (design D5, D6); verify by API tests of each, that one score alone is refused, that adding a score passes while the next round is recorded, and that the CSV leaves the missing score empty
- [x] 2.2 Give a bout whose fencers change a new version (design D9); verify by an API test that a result sent for the replaced fencer is refused
- [x] 2.3 Add deleting a result with its route in `api_v1/registry.py` (design D8); verify by API tests that the winner leaves the next round, that a semifinal takes the third-place bout with it, that a closed bracket opens, that it is refused once the next bout is recorded, that the advancement can be reopened afterwards, and that an official who lost is again kept off the elimination

## 3. The screen

- [x] 3.1 Draw the tree and the cards in their states (design D2, D3, D12); verify by component tests of a proposal, a running and a closed bracket, of byes left out and of a side that names the bout it waits for
- [x] 3.2 Add the entry: fields, the arrow, not turned up with its note, deleting, the unusual mark and drafts (design D4, D5, D11); verify by component tests of 7:4 with Enter, the arrow without a score, 5:5 with Enter, one score alone, a refusal that names the next bout, and a draft that survives a refresh
- [x] 3.3 Move the focus after saving, and order Tab (design D7); verify by component tests in a bracket of 32 that Enter stays in its part of sixteen and leaves it only when nothing there can be recorded
- [x] 3.4 Build the panel: the confirmation with who has no place, the recorded and missing bouts, printing, reopening, refusals; verify by component tests of each state and of a refused confirmation
- [x] 3.5 Add the texts in Czech and English and remove the unused ones; verify the locale parity test passes

## 4. Finish

- [x] 4.1 Fill in an individual bracket of 128 and a team bracket of 4 in the running app up to the final standing, with a correction, a deletion and a fencer who does not turn up; verify by eye on a laptop's width, on a wide screen and at 390px
- [x] 4.2 Run `uv run ruff check .`, `uv run basedpyright`, `uv run vulture` and `pytest tests/floor`; from `frontend/`, `npm run typecheck`, `npm run check` and the floor tests; verify all pass

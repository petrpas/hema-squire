## 1. The server

- [ ] 1.1 In `app/floor/pools.py`, let the preview list `itineraries`, and `stopped` where a mark exists (design D4); verify by an API test of the preview with and without a mark
- [ ] 1.2 Refuse reopening with `bouts_recorded` over a result and with `pools_closed` over closed pools (design D5); verify by API tests that each refusal leaves the draw announced with its bouts, the second with every bout waiting for nobody and the pools closed
- [ ] 1.3 Cover the way there and back by an API test: announce, publish a new plan, reopen, swap two fencers, announce; verify that the pools differ by that swap alone, that their bouts name the new fencers, and that check-in stayed closed

## 2. The panel

- [ ] 2.1 Add the texts to `cs.json` and `en.json`: the action, the confirmation, the line over results, the refusal `bouts_recorded`, and the four items, two of them moved from `floor.checkin.invalidated` (design D1, D4); verify the locale parity test passes
- [ ] 2.2 Add `pools/DrawGate.tsx` and place it under `PrintSheets` in `PoolsTab` (design D2, D3); verify in `pools.test.tsx`: the confirmation lists what the preview answers and nothing is reopened before it is given; confirming shows the draw with its swaps; with one result the line stands in place of the button; a refusal on confirming is stated and the view read again

## 3. Finish

- [ ] 3.1 Run `uv run ruff check .`, `uv run basedpyright` and `pytest tests/floor` with the flags of CLAUDE.md; from `frontend/`, `npm run typecheck`, `npm run check` and the tests of `src/floor`; verify all pass
- [ ] 3.2 In the running app, on a copy of the database, announce a draw, reopen it, swap two fencers and announce it again, then record a bout; verify by eye that the offer turns into the line, on a wide screen and at 390px, in both skins

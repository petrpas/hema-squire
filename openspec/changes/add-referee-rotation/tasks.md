## 1. Parameter

- [x] 1.1 `ParamsIO.rotate_referees: bool = False`, stored with the other parameters in `FloorSettings.params`; no column, no migration (design D6)
- [x] 1.2 Setup params API tests: a tournament with no stored key reads off; a saved on reads back on; it still reads on after "Plánovat rozhodčí" is turned off and on again

## 2. Engine

- [x] 2.1 `Params.rotate` (beside the pool-size preference, where the engine keeps preferences); freshness is read from the seats the floor state holds, which `snapshot` / `restore` already keep (design D1)
- [x] 2.2 `officials.order` takes the free-for time for a pool place under rotation: `(reserve, elsewhere, side, -free_for, minutes × weight, ordinal)` (design D2)
- [x] 2.3 `staff` does not join a pool to a block under rotation; every pool fills its places anew (design D3)
- [x] 2.4 `_relieve` under rotation re-seats each pool overlapping the fence wave in any discipline; an elimination or finals seat overlapping it still rules the wave out (design D4)
- [x] 2.5 `officials.blocks` cuts pool runs at every activity under rotation; elimination unchanged (design D5)
- [x] 2.6 Engine tests, no database, one per spec scenario: A–F over three waves; four referees on four pistes rotating nobody and delaying nothing; a changeover starting at end + pause; the freshest taken over the least loaded; the elimination one block; a fencing referee relieved pool by pool
- [x] 2.7 Hypothesis property (`--hypothesis-profile=dev`): the referee planning property now draws rotation on or off; every hard rule holds (day, qualification, no overlap, main place, fencing, the fence wave), the result is deterministic, and with rotation every pool block is one pool with no handover
- [x] 2.8 `keep_pistes`: after placement, a referee who sits again in a pool starting at the same minute keeps the piste of their last seat, by a swap that keeps every hard rule and calls no reserve (design D9, owner 2026-11-28)
- [x] 2.9 Engine tests: two pistes and three referees, the one who sits again keeps piste 1; A–F over three waves, A and B keep their pistes in wave 2 and E and F in wave 3; both fail without `keep_pistes`

## 3. Planning and assignment

- [x] 3.1 `planning.py` sets `Problem.rotate` from the parameter, false with "Plánovat rozhodčí" off whatever is stored
- [x] 3.2 `officiating.py` passes the parameter to `blocks`; an assignment test shows two back-to-back pools as two blocks, each keeping its planned referees, and `_improve` not swapping the rotation away

## 4. Frontend

- [x] 4.1 A row in the Parametry tab: "Střídat rozhodčí ve skupinách" as an on/off control, kind "preference", the line of design D7 under it (cs/en); shown only with "Plánovat rozhodčí" on
- [x] 4.2 Parametry tab test: the row is absent without "Plánovat rozhodčí", present and off with it, and its line says what it does

## 5. Checks

- [x] 5.1 Backend from `backend/`: `uv run ruff check .`, `uv run basedpyright`, `pytest tests/floor -q --maxfail=3 --tb=short --show-capture=no --hypothesis-profile=dev`
- [x] 5.2 Frontend from `frontend/`: `npm run typecheck`, `npm run check`, setup tests
- [x] 5.3 On ttt-test-2027 in the browser: rotation on in Parametry, "Navrhnout varianty", and the per-name load box spreads the pool minutes over more referees than with rotation off; turn it off again afterwards. Do not publish
  - Checked 2026-11-28. The owner's local DB already had rotation on (not set by Claude), so nothing was written to it: Parametry shows the row ticked, kind "preference", its line under it, no console errors; the tick was the browser's blue and now takes `--stamp` (`.floor-params input[type="checkbox"]`). The comparison ran on a copy of the DB through `planning.build` + `planning.run`: off, 4 of 5 referees sit and two hold a piste three waves running (140 and 120 min); on, all 5 sit, nobody holds two pools running on one piste, 80–100 min each; the day ends 16:46 either way

## 6. Order

- [x] 6.1 Archive only after `tune-floor-timing` is archived (design D8): it was archived 2026-11-28 (b6206be)

## 1. Parameter

- [ ] 1.1 `ParamsIO.rotate_referees: bool = False`, stored with the other parameters in `FloorSettings.params`; no column, no migration (design D6)
- [ ] 1.2 Setup params API tests: a tournament with no stored key reads off; a saved on reads back on; it still reads on after "Plánovat rozhodčí" is turned off and on again

## 2. Engine

- [ ] 2.1 `Problem.rotate`; the floor state keeps each official's last seat end per day, kept through `snapshot` / `restore` (design D1)
- [ ] 2.2 `officials.order` takes the free-for time for a pool place under rotation: `(reserve, elsewhere, side, -free_for, minutes × weight, ordinal)` (design D2)
- [ ] 2.3 `staff` does not join a pool to a block under rotation; every pool fills its places anew (design D3)
- [ ] 2.4 `_relieve` under rotation re-seats each pool overlapping the fence wave in any discipline; an elimination or finals seat overlapping it still rules the wave out (design D4)
- [ ] 2.5 `officials.blocks` cuts pool runs at every activity under rotation; elimination unchanged (design D5)
- [ ] 2.6 Engine tests, no database, one per spec scenario: A–F over three waves; four referees on four pistes rotating nobody and delaying nothing; a changeover starting at end + pause; the freshest taken over the least loaded; the elimination one block; a fencing referee relieved pool by pool
- [ ] 2.7 Hypothesis property (`--hypothesis-profile=dev`) with rotation on: every hard rule holds (day, qualification, no overlap, main place, fencing), the result is deterministic, and no pool starts later than the earliest moment its piste and a qualified free official allow

## 3. Planning and assignment

- [ ] 3.1 `planning.py` sets `Problem.rotate` from the parameter, false with "Plánovat rozhodčí" off whatever is stored
- [ ] 3.2 `officiating.py` passes the parameter to `blocks`; an assignment test shows two back-to-back pools as two blocks, each keeping its planned referees, and `_improve` not swapping the rotation away

## 4. Frontend

- [ ] 4.1 A row in the Parametry tab: "Střídat rozhodčí ve skupinách" as an on/off control, kind "preference", the line of design D7 under it (cs/en); shown only with "Plánovat rozhodčí" on
- [ ] 4.2 Parametry tab test: the row is absent without "Plánovat rozhodčí", present and off with it, and its line says what it does

## 5. Checks

- [ ] 5.1 Backend from `backend/`: `uv run ruff check .`, `uv run basedpyright`, `pytest tests/floor -q --maxfail=3 --tb=short --show-capture=no --hypothesis-profile=dev`
- [ ] 5.2 Frontend from `frontend/`: `npm run typecheck`, `npm run check`, setup tests
- [ ] 5.3 On ttt-test-2027 in the browser: rotation on in Parametry, "Navrhnout varianty", and the per-name load box spreads the pool minutes over more referees than with rotation off; turn it off again afterwards. Do not publish

## 6. Order

- [ ] 6.1 Archive only after `tune-floor-timing` is archived (design D8)

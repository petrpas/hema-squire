## 1. Storage and Setup

- [x] 1.1 Alembic migration: `floor_pistes.finals`, `floor_official_disciplines.finals` (bool, default false); models
- [x] 1.2 `schemas.py` and `setup.py`: piste `finals`, `ServesIO.finals`; refuse finals + reserve on one row (`finals_reserve`); effective view carries both

## 2. Engine

- [x] 2.1 `Piste.finals`, `Referee.finals`; `Official.finals`, `Block.final`
- [x] 2.2 Finals pistes filter in `pistes_for` (D3); `Metrics.finals_off` where a lane holds none (D5)
- [x] 2.3 Block split at finals in `_neighbours` and `officials.blocks()` (D6)
- [x] 2.4 `order()` with finals preference and sparing (`FINALS_SPARE`); `_rank` `NOT_FINALS`; spared load in `_penalty` and `_total` (D4)
- [x] 2.5 `Metrics.finals_rest` (D7)
- [x] 2.6 Engine tests: finals only on finals pistes and waiting for them; a lane without one places them elsewhere and warns; nothing changes without finals pistes; finals referee leads the final; sparing scenario (40 → 80 vs 60); semifinal and final are two blocks; Hypothesis property: every `final` activity on a finals piste when the lane has one

## 3. Application

- [x] 3.1 `planning.py`: pistes and referees carry finals; `metrics_json` emits `finals_rest` and `finals_off`
- [x] 3.2 `officiating.py`: `Official.finals`, `Block.final`
- [x] 3.3 Service tests in `tests/floor`: Setup round-trips both ticks and refuses finals + reserve; a published plan's final sits on the finals piste with the finals referee

## 4. Frontend

- [x] 4.1 Planše tab: "Finálová" tick per piste
- [x] 4.2 Officials discipline dialog: "finálový" option
- [x] 4.3 Variant figures: finals rest line and finals-off warning; i18n cs/en
- [x] 4.4 `npm run typecheck`, `npm run check`, tests; backend `ruff`, `basedpyright`, `pytest tests/floor`
- [x] 4.5 Browser check on the local tournament: mark a finals piste and a finals referee, ask for variants

## 1. Engine model

- [x] 1.1 Add `model.Referee` (D1) and replace `Problem.officials: tuple[Referees, ...]` with it; derive the per-day regular/reserve/main counts in one helper used by metrics and the Plan tab
- [x] 1.2 Add to `Variant`/metrics: planned seats by activity and slot, handovers, reserve places called (official, discipline, day, times), seated minutes per segment and official, highest load, fence waves
- [x] 1.3 Add the reserve-referee-places count to the dominance axes in `engine/variants.py`

## 2. One ranking

- [x] 2.1 In `engine/officials.py`: `hard_ok` takes the slot and refuses a non-main in slot 0; remove `NOT_MAIN` and `without_main`
- [x] 2.2 Extract `rank()` (reserve, main on a side place, continuity, cumulative seated minutes over all days, ordinal) and use it in `_penalty` above club, load and piste change
- [x] 2.3 `assign()` takes the starting seats: keeps every one that passes `hard_ok` after pins, adds `PLANNED_LOST` above `CLUB`, and states each lost planned seat with the rule that broke it
- [x] 2.4 Engine tests: main place never held by a side referee; a planned seat is not swapped for a club conflict; a side place goes to a side referee before a main one

## 3. Seating in placement

- [x] 3.1 Add the bench to `_Floor` with snapshot/restore (D2)
- [x] 3.2 In `place`: extend the open block only if its officials are free over the extension, else refuse the start; open a block by filling every place with `rank`, else refuse
- [x] 3.3 Fencing blocks: the drawn pool after the draw, every elimination activity unless out; count a fencing referee in `shared` for two fenced disciplines
- [x] 3.4 Fence wave by handover (D4): when a discipline's last pool is placed, choose each fencing referee's wave last-to-first, seat the relief from that wave to the block's end, record the split; shortage where none fits
- [x] 3.5 Delete `officials_fit`, `open_refs`, `main_warnings`; name the discipline, moment and place in the overrun when referees stopped the content
- [x] 3.6 Sensitivity: probe the main-place rule separately and name "hlavní rozhodčí" as the limit (D8)
- [x] 3.7 Hypothesis properties: every offered variant's seats keep every hard rule; planned blocks equal `officials.blocks()` of the variant's activities; no moment runs more pistes than main referees available; a fencing referee holds no seat over their fence wave; a block splits only at a handover; determinism including seats
- [x] 3.8 Scenario tests from the delta specs: qualification caps a discipline, nine pistes with five mains run five, a reserve is called for one block, load is spread (Adam Alda / Zdeněk Zelený), referee first then fence (three waves, Eva takes the third), fallback to the second wave, one-wave discipline hands over the whole block

## 4. Floor application

- [x] 4.1 Alembic migration: `floor_plan_seats` (plan_id, activity_id, slot, official_id, reserve), cascading with the plan
- [x] 4.2 `planning.py`: build `Referee`s from Setup and the roster (fences, drawn pool, out); store the chosen variant's seats and fence waves with the version
- [x] 4.3 `officiating.py`: `_blocked` by fence wave / own pool / elimination until out; `run` starts from the published version's seats; `blocks()` splits where planned seats change; re-run when a fencing official is out of an elimination
- [x] 4.4 `pools.py`: the draw places each fencing official in their fence wave (floor-draw)
- [x] 4.5 `schemas.py`: seats, reserves called, highest load, fence waves, per-segment seated minutes; drop the main-referee warning fields
- [x] 4.6 Tests in `tests/floor`: planned seats survive publication and a clean draw; a seat lost to availability is refilled and stated; an eliminated fencing referee can be seated on the rest of the elimination; a side referee cannot be swapped into the main place

## 5. Plan tab

- [x] 5.1 Segment detail: drop the aggregate Rozh./Hl. rows; add the load box, officials by name and share of span, most loaded first, reserve marked
- [x] 5.2 Variant figures: reserve referees called, highest load, fence waves, "hlavní rozhodčí" as the limit; remove the main-referee shortfall stretches from the tab, timeline and figures
- [x] 5.3 Obsazení: drop the "bez hlavního rozhodčího" mark; state lost planned seats
- [x] 5.4 `npm run typecheck` and `npm run check` from `frontend/`; `uv run ruff check .` and `uv run basedpyright` from `backend/`; `pytest tests/floor -q --maxfail=3 --tb=short --show-capture=no --hypothesis-profile=dev`
- [x] 5.5 Browser check: plan a tournament with five main referees on nine pistes, read the load box and the reserves called

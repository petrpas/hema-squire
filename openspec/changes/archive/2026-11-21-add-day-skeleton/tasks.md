## 1. Equivalence fixtures before anything moves

- [x] 1.1 Build `tests/floor` fixture problems on the current engine: one day; a day with breaks; multi-day; finals `day`; finals `tournament`; a sequence pin; reserve pistes. Record their placed activities as golden files (design D9)
- [x] 1.2 Write the translation old `Problem` → skeleton `Problem` as a pure test helper, mirroring the migration rules of `floor-setup` (Days stored before the skeleton)

## 2. Engine model

- [x] 2.1 Add `Item`, `Lane`, `Segment` to `engine/model.py`; give `Day` its `segments`; add `Params.slack`; remove `Break`, `Day.breaks`, `Piste.regular/reserve`, `DisciplineFacts.day`, `Choice.day`, `SequencePin`, `Params.finals` (design D1)
- [x] 2.2 Add `SegmentPlan` and `Metrics.segments`/`deviation`; extend `Infeasible` so an `overrun` names a segment (subject `"{day}:{segment id}"`) and a window miss is told apart from a max overrun
- [x] 2.3 Map activity templates to items (`pools`/`elim`/`finals`) per design D7

## 3. Engine scheduler

- [x] 3.1 Backward pass: `latest_end` and lower bounds per segment; report a skeleton that cannot fit before enumeration (design D2)
- [x] 3.2 Rewrite `schedule()` segment by segment: mandatory pass, horizon, optional pass, content, planned length with slack clamped to bounds (design D3)
- [x] 3.3 Reserve retry per segment with a `_Floor` snapshot; record `(piste, segment)` (design D4)
- [x] 3.4 Keep frozen activities and place pins: freeze a segment's start where it has a frozen activity; a place pin outside every segment listing its item breaks
- [x] 3.5 Hypothesis properties (`--hypothesis-profile=dev`): no activity crosses a segment end; every activity lies on a regular or reserve piste of a lane listing its item; mandatory items never end after their deadline segment; segment order holds; a window holds; slack equals planned length − content and stays within bounds
- [x] 3.6 Scenario tests from `floor-planner` and `floor-day-skeleton`: window idle time, segment too short named, window missed named, optional pools not lengthening, finals on another day, ten percent added, max cuts slack, min makes surplus
- [x] 3.7 Run the 1.x golden fixtures through translation + new engine; assert equal activities (or the stated difference) — then delete the old scheduler paths

## 4. Variants and sensitivity

- [x] 4.1 `variants.py`: deviation as a dominance axis after day ends; ordering (day ends, deviation, pool preference, key); explanation of an empty result names a segment overrun
- [x] 4.2 Scenario test: a sprawling variant does not win
- [x] 4.3 `sensitivity.py`: one regular piste more/fewer per lane with fencing; critical lanes with their slack and bound

## 5. Storage and migration

- [x] 5.1 Models `FloorSegment`, `FloorSegmentLane`, `FloorLanePiste`, `FloorLaneItem`, `FloorPlanSegment` in `app/floor/models.py` (design D1, D6)
- [x] 5.2 Alembic revision: create tables; migrate days/breaks/piste disciplines/discipline days/finals/sequence pins per design D9; drop the old columns and tables; downgrade recreates them empty
- [x] 5.3 Migration test on a seeded database: the 1.x fixture tournaments migrate to the expected skeletons (`floor-setup` scenario: a stored day becomes a skeleton)
- [x] 5.4 `uv run ruff check .` and `uv run basedpyright` clean

## 6. Setup service and API

- [x] 6.1 `setup.py`: read/save the skeleton per day with the validations of `floor-day-skeleton`; the default skeleton for an unstated day; removing a listed piste refused
- [x] 6.2 `setup_missing`: drop `day:`/`piste:` codes, add `item:` and `order:` (design D8)
- [x] 6.3 Parametry: drop `finals`, add `slack` (0–100, default 10)
- [x] 6.4 `planning.py`: build the new `Problem` from skeletons; store and serve `floor_plan_segments`; drop sequence pins from read, write and the pin API
- [x] 6.5 `schemas.py`/`api.py`: skeleton IO, segment plans on variants and plan state, critical lanes, public program segments
- [x] 6.6 Tests in `tests/floor`: save refusals (overlapping lanes, window outside day, item-less segment without length), incompleteness codes, publish gate naming an unlisted item, re-plan freezing a started segment

## 7. Frontend: Setup

- [x] 7.1 `floorApi.ts` types for skeleton, segment plans, slack parameter
- [x] 7.2 `src/floor/setup/schedule/`: `SkeletonDialog`, `SegmentRow`, `LaneEditor`, `ItemTicks`, `PisteChoice` (design D10); day row states the skeleton as text
- [x] 7.3 Planše tab: remove the disciplines dialog; state each piste's use by segment; free piste wording
- [x] 7.4 Parametry tab: remove finals, add "Rezerva úseku" with its kind "preference"
- [x] 7.5 Tests: a dialog draft does not save; overlapping lanes refused at the field; incomplete marker names "Rapier — finále"

## 8. Frontend: Plan, Rozvrh, public

- [x] 8.1 `VariantsSection`: per-segment start/length/slack/shortfall-or-surplus, deviation, idle time, reserve pistes with segment
- [x] 8.2 `SensitivitySection`: critical lanes; `PinForm`/`PinList`: no sequence pin
- [x] 8.3 `ScheduleGrid`: segment band row, lane names, ceremony spans across piste rows, slack ("rezerva") and idle ("volno") spans, within the design prohibitions
- [x] 8.4 Public Program: segments per day with planned starts, published version only
- [x] 8.5 Tests: a ceremony spans the piste rows; slack is labelled; the public program lists Zahájení
- [x] 8.6 `npm run typecheck`, `npm run check`, `npm test` clean

## 9. Finish

- [x] 9.1 Browser check on the local `ttt-test-2027`: migrate, edit a skeleton like the owner's example (Zahájení, Skupiny 2–3 h, Oběd 1 h in 11–16, Eliminace SA ≤ 4 h, Vyhlášení, Eliminace LS ≤ 2 h, Vyhlášení, Závěr), ask for variants, publish, read Rozvrh and the public Program
- [x] 9.2 Raise the design's open questions with the owner (idle time in deviation, ceremonies on the public Program, default names, `floor-checkin` day wording) — all defaults confirmed 2026-11-21

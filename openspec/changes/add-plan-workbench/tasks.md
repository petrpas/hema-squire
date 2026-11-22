## 1. Order of changes

- [x] 1.1 Archive `add-day-skeleton` so its specs are the base this change's deltas modify (`openspec archive add-day-skeleton`)

## 2. Backend: days, skeletons, default

- [x] 2.1 `schemas.py`: `DayIO` without `segments` for Setup; `SkeletonDayIO {date, segments}`; `SkeletonOut {stored, days}`; variants body `{skeleton?}`
- [x] 2.2 `setup.py`: days save keeps a kept day's segments and refuses a new frame that leaves a stored window outside, naming the segment; read days without segments; drop skeleton errors from the days save (design D1)
- [x] 2.3 `skeleton.py`: `default_day` with the seven segments, `with_items` rule; `write` keeps lanes with pistes and no items; `errors` asks a length only with neither items nor pistes (design D3)
- [x] 2.4 `api.py`: `GET/PUT /floor/plan/skeleton`; `POST /floor/plan/variants` saving a given skeleton first in one transaction, 422 on refusal (design D2)
- [x] 2.5 `planning.build` refuses on Setup codes only; skeleton codes answer 409 `skeleton_incomplete`; summary splits badges: skeleton codes badge `plan`, not `setup` (design D4)
- [x] 2.6 Tests (`tests/floor`): default day of one and two days, stored day kept; days save keeps segments; asking with a skeleton stores it then plans; a refused skeleton stores and plans nothing; an empty fencing segment saves and takes no time; badge moves to `plan`
- [x] 2.7 `uv run ruff check .`, `uv run basedpyright`, `pytest tests/floor`

## 3. Frontend: Setup reduced to the frame

- [x] 3.1 `floorApi.ts`: Setup day without segments; `planApi.skeleton`, `planApi.saveSkeleton`, `planApi.variants(slug, skeleton?)`
- [x] 3.2 Setup `ScheduleTab` and `DayRow`: date, od, do only; remove `SkeletonDialog`; move `setup/schedule/*` to `plan/skeleton/*` (design D8)
- [x] 3.3 Update `floorSetup.test.tsx`: no skeleton on Setup; a changed day marks Rozvrh unsaved

## 4. Frontend: the workbench

- [x] 4.1 `plan/workbench/Workbench.tsx`: loads the skeleton, holds the draft with the leave guard, exposes `ask()`; day tabs marking a day with errors (design D5)
- [x] 4.2 `SkeletonForm` inline on the Plan tab from the moved editor; incomplete codes named beside their rows and under the form
- [x] 4.3 `VariantPane` with variant tabs ("výchozí" on the first), stale mark against `askedFrom`, the choice in each tab
- [x] 4.4 `VariantRows`: one grid row per segment level with the form, bars to one scale, idle, lanes stacked; figures under the rows (design D6)
- [x] 4.5 `SegmentDetail`: click to expand one row, the `ScheduleGrid` slice and the segment's figures (design D7)
- [x] 4.6 `PlanTab` rearranged; `VariantsAsk` calls the workbench, with "uloží kostru a navrhne varianty"; narrow screen stacks the pane under the form
- [x] 4.7 CSS within the design prohibitions; i18n `cs`/`en` keys, old dialog keys removed
- [x] 4.8 Tests: asking sends the draft; a refused save shows the field and keeps the variants; an edit marks variants stale; rows stand in the form's grid rows; clicking a row opens its detail and closes another
- [x] 4.9 `npm run typecheck`, `npm run check`, `npm test`, `npm run build`

## 5. Finish

- [ ] 5.1 (superseded by 7.16) Browser check on the local `ttt-test-2027`: Setup shows the frame only; Plan shows the skeleton and default for a new day; ask, read rows beside the form, open a detail, edit and see the stale mark, choose and publish; narrow width stacks

## 6. Owner review (2026-11-21)

- [x] 6.1 Skeleton form ordered: name on the head line, length and window as label/value rows, pistes and items under the same columns; a segment without lanes shows "Přidat planše a položky" in place of the piste and item fields
- [x] 6.2 Variant rows always show their detail; the bar under each heading is gone; slack stated once
- [x] 6.3 A clicked block of the slice is stated in words under the grid: piste, time, discipline, pool or bout
- [x] 6.4 Referees that are not there, shown unasked (owner: "jde o to, abych zjistil, že rozhodčí k dispozici není"): metrics carry each day's referees; a main-referee shortfall marks the variant tab, the segment row and its figures with its stretches; "Plánovat rozhodčí" off says availability is unchecked


## 7. Redesign from `plan-ui/` (owner, 2026-11-22)

Supersedes the layout of 4.2–4.5 and 6.1–6.3; their backend and draft logic stay.

- [x] 7.1 Engine `Activity` and `PlanActivityOut` carry `segment` and `lane`; `schedule` sets them; engine test that every activity lies in its segment's span and on its lane's pistes (design D7)
- [x] 7.2 `PlanTab` rebuilt: tab row Kostra + Varianta 1…N (+ Pracovní), head actions Preference / Navrhnout / variant button, no operations panel for `plan`; selection (day, segment, block) kept across tabs (design D5)
- [x] 7.3 `DaySwitch` without adding days; marks a day holding errors
- [x] 7.4 `DayTimeline`: scale fitted to width with sideways scroll, segment columns, lane rows, full-height blocks for ceremonies with vertical names, window brackets, legend from the four pastel pairs (design D6, D9)
- [x] 7.5 Kostra column: estimate with "≈" and the lighter min–max range (design D8); drag to reorder, insert between segments, add at end, "+ dráha"
- [x] 7.6 `SegmentDetail` on Kostra: name, length pevná / od–do / určí plánovač, window, earlier/later/remove; `LaneCard` with piste buttons cycling ne → běžně → rezerva and discipline item toggles, "+ disciplína", "Přidat dráhu"; field errors in place
- [x] 7.7 `SkeletonCheck` context box: item × day·segment table with "chybí", refusals and incomplete points naming their segment
- [x] 7.8 Variant column: item blocks per lane with N ze M, split marks pointing to the other segment and marking each other, slack, idle, day end; "chybí rozhodčí" on the column
- [x] 7.9 `SegmentDetail` read only on a variant: "upravit v kostře", entered → planned, lane card results with k pin toggle, split link, `PisteLoad`
- [x] 7.10 Variant context box: segment across variants with pin marks; figures, referees, sensitivity, pins with add/remove, `WorkingDiff` on the working tab; `AssignmentSection` under, with its re-run and prints
- [x] 7.11 `VariantAction`: Zvolit jako pracovní → Publikovat plán (gate with obstacles) → Publikováno; "Pracovní" tab when the working version matches no variant (design D10)
- [x] 7.12 Preferences in a `Modal` behind "Preference"
- [x] 7.13 Remove the first layout: `workbench/` rows, `SegmentRow`, `LaneEditor`, `PisteChoice`, `ItemTicks`, the slice detail; CSS and i18n keys that only they used
- [x] 7.14 Tests: piste cycles three states; asking sends the draft; refused save marks the segment and field; stale mark; split item labels "N ze M" and marks its other part; selection kept across tabs; button faces follow working/published; "upravit v kostře" opens Kostra at the segment
- [x] 7.15 `uv run ruff check .`, `uv run basedpyright`, `pytest tests/floor`; `npm run typecheck`, `npm run check`, `npm test`, `npm run build`
- [x] 7.17 Owner review 2026-11-22: window label under its bracket; an edited length drawn at once (planned length clamped to current bounds); "Uložit kostru" and "uložit a odejít" in the leave dialog; detail at most three lane cards wide
- [x] 7.18 Kostra draws the skeleton, not a simulated day: windows anchor their segments, the rest fill the gaps, a planner-sized segment at least 30 min (design D8 rewritten)
- [x] 7.19 Kostra centres a segment in a window wider than its length; the segment detail adds the referees' and main referees' load beside the pistes'
- [ ] 7.16 Browser check on `ttt-test-2027` at 1440×900 and at the narrow breakpoint, both skins

## 1. Backend

- [x] 1.1 Skeleton save body `{days, k}` in `app/floor/schemas.py`, used by `PUT /floor/plan/skeleton` and `AskIn.skeleton`; `GET /floor/plan/skeleton` returns `k` from the hand-set k pins (design D1)
- [x] 1.2 Validate `k` (errors at `k.<discipline_id>`) and replace the hand-set k pins in the skeleton's transaction, gate pins untouched, nothing written on any error (design D2)
- [x] 1.3 Tests in `tests/floor`: a saved `k` pins the discipline and is read back; an entry left out unpins it; a gate pin survives a save; a refused day or a bad `k` stores neither skeleton nor pin
- [x] 1.4 `uv run ruff check .`, `uv run basedpyright`, `pytest tests/floor -q --maxfail=3 --tb=short --show-capture=no` pass

## 2. Frontend

- [x] 2.1 `floorApi.ts` and `useWorkbench.ts`: the draft carries `k`; `dirty`, "Uložit kostru", "Navrhnout varianty" and the leave dialog's save include it
- [x] 2.2 `SkeletonCheck.tsx`: cells in words, "úsek 3" / "úseky 3, 5", "den 1, …" only with more than one day, through cs and en strings (plural forms); then the "Počet skupin" column with "plánovač" and 1…N (design D4), writing the draft; cs and en strings
- [x] 2.3 Remove the pin toggle from `LaneResult.tsx`, its props from `VariantDetail.tsx` and the handlers from `PlanDay.tsx` (design D5)
- [x] 2.4 `PinsSection.tsx` → one "Pevná omezení plánovače" box (design D5): with a schedule gate pins only, not drawn when empty; without one a row per discipline with the shared select, stored at once (D3), then gate pins; `PinForm` removed
- [x] 2.5 Wording (design D6): cs and en strings for the box, the ● note, the detail label and the infeasible messages
- [x] 2.6 Tests in `frontend/src/floor/plan`: the column changes the draft and saves with it; no pin toggle in a variant's detail; gate pin listed on the variant without removal; without a schedule a row per discipline and no discipline select
- [x] 2.7 `npm run typecheck`, `npm run check`, `npx vitest run src/floor` pass

## 3. Check

- [x] 3.1 In the browser on `ttt-test-2027`: set Team Sabre Open to 3 in Kostra, the tab reads unsaved, "Navrhnout varianty" gives every variant three pools, and a variant's detail offers no pin

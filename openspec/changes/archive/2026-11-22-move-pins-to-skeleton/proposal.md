## Why

A discipline's pinned pool count (k) is a constraint the planner starts from, like the
skeleton, yet it is set on the variants, which are the planner's result: from a
segment's detail and from a form in the variant's context box. The organizer sets up
the day on Kostra and has to leave it to fix a pool count. Floor context only.

## What Changes

- Kostra's "Kde se co šermuje" cells read in words, "úsek 3" or "den 1, úsek 3",
  instead of "D1 · 3".
- Kostra's "Kde se co šermuje" table gains a last column, "Počet skupin": "plánovač" or
  the pinned k, per discipline.
- A k pin set there is part of Kostra's draft. "Uložit kostru" and "Navrhnout varianty"
  store it with the skeleton, a refused save stores neither, and leaving with it unsaved
  is confirmed.
- With a schedule planned, a variant's segment detail loses its pin toggle, and its
  context box loses the pin form and the hand-set pins. Gate pins (N from check-in,
  place from a draw) stay listed there, read-only.
- Without a schedule (no Kostra tab), the variant's context box keeps pinning a k, but
  compactly: a row per discipline with the "Počet skupin" choice, stored at once,
  replacing today's form with its full-width choice of discipline.
- The UI says "pevná omezení plánovače" instead of "piny"/"připnout": the box title,
  the mark in the across-variants table, and the infeasible-variant messages.
- **BREAKING (internal API):** `PUT /floor/plan/skeleton` and the skeleton in
  `POST /floor/plan/variants` carry the k pins next to the days. The frontend is the
  only client.

## Capabilities

### New Capabilities

(none)

### Modified Capabilities

- `floor-plan`: Decisions are pinned and unpinned (where a k is pinned, and that it is
  part of the draft); Kostra's context box checks the skeleton (the column); A
  segment's detail (no pin toggle); The variant's context box (gate pins only, with a
  schedule).

## Impact

- Backend: `app/floor/schemas.py` (the skeleton save body), `app/floor/api.py` (both
  save routes), `app/floor/planning.py` or `setup.py` (replacing hand-set k pins in the
  skeleton's transaction). No migration; `floor_pins` is unchanged.
- Frontend: `useWorkbench.ts` (draft holds k pins), `context/SkeletonCheck.tsx` (the
  column), `detail/LaneResult.tsx`, `detail/VariantDetail.tsx`, `PlanDay.tsx` (toggle
  removed), `context/VariantContext.tsx` and `PinsSection.tsx` (gate pins only with a
  schedule), `floorApi.ts`, i18n.
- Tests: `tests/floor` for the save, `frontend/src/floor/plan` for the tab.

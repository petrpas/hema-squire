## 1. Park

- [x] 1.1 Add `PARKED` in `frontend/src/floor/plan/PlanTab.tsx` (design D1) and skip rendering the "Přeplánovat" button and the `floor-plan-assignment` section while it is on
- [x] 1.2 Drop the imports and the `useAssignments` call that become unused only if Biome or tsc flag them; keep `AssignmentSection.tsx` and its test (design D2)

## 2. Check

- [x] 2.1 `npm run typecheck`, `npm run check` and `npx vitest run src/floor/plan` from `frontend/` pass
- [x] 2.2 In the browser: a published plan with officials shows no "Obsazení" and no "Přeplánovat" on `plan`, and `schedule` still names the officials

## Why

The floor measures how late a discipline runs by the moment its pool's first bout was recorded.
Pools are now entered from paper after they were fenced, so a pool that started on time would
read as late by at least its own length, on `today` and on the public program. The call list has the same
fault: it would keep calling fencers who are already on the piste. The plan serves planning and
does not change during the day, so nothing needs either figure (owner, 2026-12-31).

The change belongs to the floor.

## What Changes

- "Skluz" goes from the matrix of `today`.
- The slip goes from the public program.
- The call list goes from the `pools` tab. The wave, piste and planned start stay at each pool
  and in the fencer's own itinerary.
- What a re-plan freezes is unchanged.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `floor-today`: the matrix states no slip.
- `floor-public`: the program states no slip.
- `floor-pools`: the call list goes, and progress is reported to the planner alone.
- `floor-bracket`: progress is reported to the planner alone.
- `floor-plan`: `schedule` shows no slip. It was specified and never built.
- `floor-draw`: reopening the draw no longer names the call list among what it invalidates.
- `floor-console`: the `pools` operations panel holds no call list.

## Impact

- `backend/app/floor`: `progress.py`, `poolbouts.py`, `pools_api.py`, `pools.py`, `api.py`,
  `public.py`, `schemas.py`. No table and no migration.
- `frontend/src/floor`: `today/TodayTab.tsx`, `public/PublicProgram.tsx`,
  `pools/RunningView.tsx`, `floorApi.ts`; both locales.
- `rework-floor-draw-screen` and `print-pool-sheets` have to be archived first: the same
  requirements of `floor-draw` and `floor-console` change in them.

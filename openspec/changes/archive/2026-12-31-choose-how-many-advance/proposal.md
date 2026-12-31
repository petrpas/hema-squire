## Why

A team discipline's format asks how many teams advance, stores the number, and nothing reads it. With
18 teams and "prvních 16 týmů" the plan still has a round of two matches before the round of 16, the
line in the ranking stands under the 18th, and all 18 are seeded.

Organizers also change how many advance during the day, in any discipline, by how much time is left.
They decide it over the ranking, before the pools are closed and the list with its line goes on the
wall. Today they have to go to Setup for it (owner, 2026-12-31).

The change belongs to the floor.

## What Changes

- The advancing count holds for teams as it does for individuals: in the plan, in the ranking and its
  print, and in the bracket.
- "všichni" stays the default. Leaving teams out of the elimination is poor practice, since their
  members then fence no team match at all, but it is the organizer's to decide (owner, 2026-12-31).
- Until the pools are closed, the panel of `ranking` has the count as a field, "Postupuje [16] z 24",
  filled in from the format.
- Where other disciplines take over the pools, the panel has a field for each of them too. Their
  lines hang on the same paper (owner, 2026-12-31).
- Changing it there changes the format, so Setup, the line, the print, the bracket and the next
  re-plan all follow one number.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `floor-planner`: a team discipline's bracket holds the format's count, not every team.
- `floor-bracket`: which teams the bracket takes.
- `floor-pools`: how many advance can be changed on `ranking` before the pools are closed.

`floor-setup` and `floor-console` keep their requirements. Both already have the count where this
change puts it.

## Impact

- `backend/app/floor`: `engine/schedule.py`, `bracket.py`, `poolbouts.py`, `ranking.py`,
  `pools_api.py`, `schemas.py`; one new route with its entry in `api_v1/registry.py`. No migration.
- `frontend/src/floor/ranking/`, `floorApi.ts`, both locales.
- A plan already published and a bracket already confirmed stay as they are until the organizer plans
  again or reopens the advancement.
- Comes after `fix-bracket-pistes-and-standing`, which gives the bouts their planned places when the
  count differs from the plan, and before `rework-floor-bracket-screen`, which caps the count at 128.

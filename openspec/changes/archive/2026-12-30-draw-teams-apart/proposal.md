## Why

A team discipline's draw knows nothing about teams. Its members are seeded by lot, because
their ratings are lost when check-in closes, and two teammates in one pool cost nothing. In
400 simulated draws of ten tournament sizes, teammates met in every one, in 5 to 19 pairs per
draw.

This is a floor change.

## What Changes

- The members of a team discipline are seeded by their own ratings, as individuals are.
- Check-in's snapshot keeps each fielded member's figures, not only the member's key.
- A team is spread evenly over the pools, as a condition and not a penalty: its numbers in
  any two pools differ by at most one. With at least as many pools as members, no two
  teammates meet.
- The planner offers fewer pools than the largest team has members only where the format
  allows no other count (owner, 2026-12-30: never at a larger tournament, a virtue of
  necessity at a small club one).
- Where that happens, a standing warning says teammates cannot be kept apart, and how many of
  one team at most share a pool. The draw is still made.
- A swap that would break the even spread is refused.
- A draw that cannot meet both the even spread and the wave constraint is refused, naming the
  teams.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `floor-draw`: the even spread of teams, its warning and its refusals; members' seeds.
- `floor-planner`: the problem carries the largest lineup; which pool counts are considered.
- `floor-plan`: a variant that cannot keep teammates apart says so.
- `floor-checkin`: the snapshot keeps each fielded member's figures.

## Impact

- `backend/app/floor/engine`: `draw.py`, `structure.py`, `variants.py`, `sensitivity.py`,
  `model.py`.
- `backend/app/floor`: `pools.py`, `pools_api.py`, `people.py`, `checkin.py`, `planning.py`,
  `models.py`, and one migration on `floor_snapshot_entrants`.
- `frontend/src/floor`: the draw and the variant's figures state the warning.
- Individual disciplines draw exactly as before.

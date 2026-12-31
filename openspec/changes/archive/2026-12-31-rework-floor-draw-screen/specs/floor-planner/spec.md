## ADDED Requirements

### Requirement: Pools are numbered by wave
The planner SHALL number a discipline's pools once they are placed: by wave, then by planned
start, then by the pistes' order in Setup. The first wave's k pools are therefore pools 1 to k,
and the draw heads them with seeds 1 to k in that order (`floor-draw`).

A pool that has started, or that a pin places, SHALL keep its number, and the others share the
numbers left in the same order. Where an official is already drawn in a pool, no renumbering
SHALL make them referee while that pool runs.

Without a schedule there are no waves, and pools are numbered by size, the larger first.

#### Scenario: Thirteen pools on five pistes
- **WHEN** a discipline of thirteen pools is planned on five pistes
- **THEN** pools 1 to 5 run in the first wave on pistes 1 to 5, pools 6 to 10 in the second, and pools 11 to 13 in the third

#### Scenario: A started day is re-planned
- **WHEN** pools 1 to 5 have started and the day is re-planned with nothing else changed
- **THEN** every pool keeps its number, its piste and its start

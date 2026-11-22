## Why

The planner counts referees per day and knows nobody by name, so it offers plans no one
can staff: six referees on Saturday, three of them qualified only for longsword, and a
variant running sabre on four pistes at once. The names arrive only after publication,
when the assignment finds the gap. Fencers, pistes and referees are three resources that
meet in one plan bounded by the skeleton, and the planner should place all three
(owner, 2026-11-22: "Zkusme rovnou 2").

This change belongs to the floor context only. It reads the officials Setup already
records and touches no office module.

## What Changes

- The planner seats named referees while it places activities. A placement that no
  available, qualified, non-fencing referee can staff is refused, as a placement with no
  free piste is.
- **BREAKING** (behaviour): only a main referee may take a block's main place. Main
  referees therefore cap the pistes running at once — nine pistes and five main referees
  run five. The "too few main referees" warning and the tolerated "bez hlavního
  rozhodčího" block are removed; a main place no main referee can take is unfilled.
- Side places prefer side referees; a main referee sits on a side place only where no
  side referee can.
- A reserve referee is taken per block, only where no regular referee of that
  discipline can fill the place. The variant names each reserve with times, and reserve
  places are a dominance axis, as reserve pistes are. Reserve referees are no longer
  opened per day.
- Load is spread: among equally ranked referees the least loaded is seated, so no one
  referee takes every block. Each variant states its highest individual load; this is
  not a new dominance axis.
- A referee who fences referees first, then fences. They referee the early pool waves of
  their discipline, and at the last wave another referee takes over their piste. This
  is the one way a block changes referees midway. Where no one can take over, an
  earlier wave is tried. The draw honours the wave as it honours exclusion sets. They
  are kept off for their discipline's whole elimination, and on the day they are freed
  once eliminated.
- A segment's detail replaces the aggregate "Rozh./Hl." load rows with a box per
  referee by name, with the share of the segment's span they referee.
- Publishing makes the planned names the starting assignment. Later re-runs (the draw,
  a new version) change a seat only where a hard constraint now breaks it; club
  conflicts are avoided only where a free choice remains, and listed otherwise.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `floor-planner`: the problem carries named officials; placement seats them; main
  referees become a hard cap; reserve referees per block and a dominance axis; load
  spread and highest load stated; fencing referees' waves handed to the draw.
- `floor-officials`: the main place is hard; side places spare main referees; the
  assignment starts from the planned seats; a fencing official is blocked by their
  wave before the draw and freed once eliminated.
- `floor-plan`: the per-referee load box replaces the aggregate referee rows in a
  segment's detail; the referee figures of a
  variant (reserves called, highest load) replace the main-referee warning.
- `floor-draw`: the wave constraint also binds a referee who fences.

## Impact

- `backend/app/floor/engine/model.py` (`Problem.officials` becomes named officials;
  variant metrics and seats), `engine/schedule.py` (placement seats referees, replaces
  `officials_fit` and `main_warnings`), `engine/officials.py` (shared ranking, main place
  hard, starting seats), `engine/variants.py` (dominance axis, fence waves into
  exclusions).
- `backend/app/floor/planning.py` and `officiating.py` (building the problem, storing
  planned seats, `_blocked` by wave and elimination outcome), `pools.py` (draw reads the
  referees' waves), `schemas.py`.
- `frontend/src/` Plan tab: segment detail load box, variant figures; Obsazení drops the
  "bez hlavního" mark.
- No migration of office tables. Stored plan versions gain planned seats in their JSON;
  floor tables only.

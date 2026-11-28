## Why

Organizers rotate referees so they stay fresh. One of them swaps after every two pools.
Another keeps 1.5–2 times as many referees as places so that a swap needs no waiting
(organizer survey, owner 2026-11-28). Our planner cannot do this. It seats a block, which is
every consecutive pool of one discipline on one piste, and keeps the same referees on it to
the end. Three waves of sevens on one piste are therefore 270 minutes for the same people,
while the referees to spare only wait. The owner wants rotation as an option: after each
pool, the next is staffed from the free referees, and the fresh one is someone else each time.

This is a floor change. It touches floor Setup's parameters, the planner and the
officials' assignment. Nothing in the office changes.

## What Changes

- **A new parameter, "Střídat rozhodčí ve skupinách"**, in Parametry. It is a preference
  and starts off (owner decision 2026-11-28: a typical parameter, not a scope choice). The
  line under it reads "Po každé skupině nastoupí na planš volný rozhodčí, který nejdéle
  odpočívá." It is shown only with "Plánovat rozhodčí" on. Otherwise it is hidden, kept
  and not read. Rozsah keeps its four ticks.
- **With rotation on, every pool is a block of its own.** The planner staffs each pool anew.
  After the role rules that hold today (regular before reserve, main place to a main
  referee only, side places to side referees first), it takes the official who has been
  free the longest that day. One not yet seated that day counts as free the longest. Ties
  go to the least loaded and then to the order in Setup.
- **Rotation happens only where someone is free.** Where nobody else is free, the referee who
  just finished takes the next pool. Nothing waits for a fresh referee.
- **No minutes.** The changeover lies in the format's pause between pools. The plan adds no
  time for it, and no variant metric changes (owner decision 2026-11-28).
- **The elimination does not rotate** (owner decision 2026-11-28). Elimination and finals
  blocks are as today.
- **Fencing referees.** With every pool its own block, no handover is needed. The official
  is relieved of the pools overlapping their fence wave, each re-seated by the same order.
- **The published assignment** keeps the planned seats, as it does today, so the rotation the
  plan made is what is assigned.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `floor-setup`: "Parameters have a default and one editor" gains the rotation parameter,
  shown with "Plánovat rozhodčí". The delta is written over that requirement as
  `tune-floor-timing` leaves it, with the new minimum rest line. This change is therefore
  archived after `tune-floor-timing`.
- `floor-planner`: "The planner reads a problem and has no other input" carries the
  parameter among the preferences.
  "Referees are seated while activities are placed" states the rotation order for pools and
  the fencing referee's relief under it.
- `floor-officials`: "Officials are assigned to blocks, not bouts" makes each pool a block of
  its own with rotation on.

## Impact

- `backend/app/floor/schemas.py` `ParamsIO`: a key `rotate_referees`, default false, kept in
  the stored params JSON. No column and no migration: an absent key reads as its default.
- `backend/app/floor/planning.py`: passes the parameter into the `Problem` with "Plánovat
  rozhodčí" on, and false otherwise.
- `backend/app/floor/engine/model.py`, `engine/schedule.py` (`staff`, `_neighbours`,
  `_relieve`), `engine/officials.py` (`order`, `blocks`): single-pool blocks and the
  "free the longest" key.
- `backend/app/floor/officiating.py`: blocks for the published assignment with the parameter on.
- Frontend: a row in the Parametry tab with its kind and its line (cs/en), shown with
  "Plánovat rozhodčí".
- Tests in `tests/floor`: engine (no database, Hypothesis for the hard rules with rotation
  on), setup params API, assignment. Frontend Parametry tab test.
- No data change for existing tournaments: the parameter starts off, and plans already made
  are not re-planned.
- Depends on `tune-floor-timing` for the text of the parameters requirement. Implement and
  archive that change first.

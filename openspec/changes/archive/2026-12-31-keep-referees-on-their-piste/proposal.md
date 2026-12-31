## Why

Referees change pistes for no reason. In Na Duel! 2026's plan, Jan Blažek leaves piste 2 for
piste 1 at 13:15, though piste 2 is free at the same minute. Jakub Záruba goes from 3 to 2 and
then crosses to 1 for the final. Where several pistes are free at once, the planner takes the
first in order and does not ask who stands where.

This change belongs to the floor context.

## What Changes

- **A referee stays where they are.** Of the pistes free at an activity's start, the planner
  takes the one that makes its referees change pistes least.
- **The finals referee goes to the finals piste early.** They take it when the elimination
  opens, where that costs no more changes than going there for the final.
- **It costs nothing.** Starts are not put off for it. Where it would make a variant worse in
  anything variants are judged on, or leave a referee who fences without a wave to fence in, the
  variant is planned as today.
- **A re-plan keeps the published pistes.** What has not started stays on its piste where that
  piste is free at its start.

On Na Duel the three changes become one, and the day still ends at 19:23:

| | 12:10 | 13:15 | 13:55 | elimination 16:53 | finals 18:11 |
|---|---|---|---|---|---|
| Blažek, today | 2 | 1 | 1 | 1 | – |
| Blažek, then | 2 | 2 | 2 | 2 | – |
| Záruba, today | 3 | 3 | 2 | 2 | 1 |
| Záruba, then | 3 | 3 | 1 | 1 | 1 |

Not included:
- Waiting out the pause between pools to stay on a piste. Záruba's move at 13:55 saves five
  minutes and stays.
- Pools with "Střídat rozhodčí ve skupinách" on. They keep their own rule (owner, 2026-11-28).

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `floor-planner`: a new requirement on which of the pistes free at the same moment an activity
  takes.

## Impact

- **Backend:** `app/floor/engine/schedule.py` (the choice of a piste), `variants.py` (the
  comparison with the plan made without it) and `sensitivity.py`; `model.py` and
  `planning.py`, which give a re-plan the published pistes. No migration, no change to the API
  or the console.
- **Stored plans:** untouched. A plan published before keeps its pistes until variants are
  asked for, chosen and published again. Publishing discards the draws not announced yet, as
  always.

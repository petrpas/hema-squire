## Why

The scheduler asks the bank for payments up to today in UTC and then expires the
reservations whose window has lapsed. Between midnight where the tournament is
held and midnight in UTC, the bank already dates a new payment by the local day,
so the pass does not see it and may expire a fencer who paid in time.

## What Changes

- The range the scheduler fetches a bank feed over ends on the later of two days:
  today in UTC and today in the tournament's timezone. Its start is unchanged.
- The organizer's own poll from the console is unchanged. It expires nothing, and
  the scheduler's next pass reads the day it leaves out.

## Capabilities

### Modified Capabilities

- `day-boundaries`: the end of the scheduled bank feed range is no longer the UTC
  day alone.

## Impact

- Backend: `run_tournament_tick` in `app/scheduler.py`. No model change, no
  migration.

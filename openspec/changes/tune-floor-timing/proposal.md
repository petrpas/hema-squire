## Why

Three experienced organizers answered how they time a tournament (owner, 2026-11-28). Our pool
estimate matches them almost to the minute: a pool of seven plans at about 90 minutes, and three
waves of sevens on one piste at 272 minutes against their 270. The elimination does not. A
bracket of 64 on four pistes takes 180 minutes in their plan, while ours gives 113, slack
included. One of them names an elimination that runs longer than the pools suggested as a common
cause of delay. The model has two gaps. Round r+1 starts the minute round r ends, so a
quarter-finalist may fence the semi-final with no rest at all. And an elimination bout of
6 minutes has no time for calling the fencers or updating the bracket. Separately, weapon check
is the notorious slow start of the day, and the default skeleton gives it the same 60 minutes
for 15 fencers as for 120.

This is a floor change only. It touches the planner, floor Setup's format defaults and the
default day skeleton. Nothing in the office changes.

## What Changes

- **Gaps in the elimination.** Two consecutive elimination rounds of a discipline are separated
  by half the minimum rest, rounded up to a whole minute (10 → 5). The finals (the final and
  the third-place bout) follow the last round before them by the full minimum rest. The gap
  from the pools to the elimination keeps the full minimum rest, as today. No new parameter is
  added: the gaps follow the minimum rest, and lifting the rest rule to explain an empty result
  lifts them too.
- **Elimination bout default 6 → 7 minutes.** This applies to a format that was never saved.
  A saved format keeps its value. With both changes, the 64-on-4 case plans at
  119 + 30 = 149 minutes, or 164 with 10 % slack.
- **The minimum rest's explanation** in Parametry says where it applies: between a fencer's
  pools and elimination, between two disciplines, before the finals, and half of it between
  elimination rounds.
- **Weapon check by headcount.** The default skeleton's first segment, "Kontrola zbraní a
  registrace", is fixed at 45 minutes where at most 40 persons fence that day and at 60 minutes
  above 40. "Zahájení turnaje" follows at 30 minutes as today, and it is when late checks are
  finished. The count is taken when the default is offered, each person once. A stored skeleton
  never changes with it.

Not in this change (owner, 2026-11-28):
- Aligning times to a 5-, 10- or 15-minute grid is dropped. The schedule stays one
  minute-precise version everywhere: piste, Rozvrh, public program and itinerary.
- Club conflicts of referees are not handled any further.
- Rotating referees within segments is a change of its own, later.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `floor-planner`: the precedence and rest rules of "Activities are scheduled within days,
  pistes, precedence and referees" gain the half rest between elimination rounds and the full
  rest before the finals.
- `floor-setup`: the elimination bout length default in "Every discipline has a format" becomes
  7. The minimum rest's line in "Parameters have a default and one editor" states where it
  applies.
- `floor-day-skeleton`: "A day's default skeleton follows its frame" sizes "Kontrola zbraní a
  registrace" by the day's headcount.

## Impact

- `backend/app/floor/engine/schedule.py`: round readiness (`ready_of`) adds the gaps. The
  template tail estimate counts them, so priorities stay honest.
- `backend/app/floor/setup.py`: `_default_format` changes 6 → 7. The default skeleton offer
  passes the day's headcount.
- `backend/app/floor/skeleton.py`: `default_day` takes the headcount and sizes the first
  segment.
- Frontend: the minimum rest's hint text in Parametry (i18n cs/en). Test fixtures that assume 6.
- Tests: engine tests in `tests/floor` (Hypothesis where an invariant holds: no round starts
  before half the rest after the previous round, no final before the full rest), setup and
  skeleton API tests.
- No migration. Saved formats and stored skeletons are left as they are. Plans already made
  are not re-planned. The next "Navrhnout varianty" uses the new rules.

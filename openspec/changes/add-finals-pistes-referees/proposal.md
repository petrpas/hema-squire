## Why

Some pistes and some referees are more equal than others. A piste with the better view
or the cameras is where an organizer wants the finals, and each discipline has the
referees it wants on its finals. Today the planner puts a final on whichever piste can
start it first, usually piste A, and seats whoever has refereed least, so neither choice
reaches the plan (owner, 2026-11-22).

This change belongs to the floor context only.

## What Changes

- A piste can be marked **finálová**, whatever the discipline. A final and a third-place
  bout SHALL be placed only on a finals piste of its lane, and they wait for it where it is
  busy (owner F2b: "org má k tomu důvod").
- A lane that lists finals without a finals piste places them on its other pistes as
  before, and the variant warns of it. Leaving the finals piste out of a lane is how an
  organizer exempts a discipline's finals (owner, 2026-11-22).
- Per discipline, an official is **ne / běžně / finálový / rezerva**. A finals referee is a
  regular referee of the discipline whom the planner and the assignment take first for
  that discipline's final and third-place bout. The main place still goes only to a main
  referee.
- A finals referee is spared during the day: in the least-loaded choice, their minutes
  count twice. They tend to referee early and then get a pause, rather than being used
  until the finals.
- A block splits between finals and the bouts before them, so the finals have their own
  referees.
- The variant states, for each finals referee, how many minutes they refereed before
  their discipline's final and how long their last pause before it is.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `floor-setup`: a piste's finals mark; an official's discipline gains "finálový".
- `floor-planner`: finals only on finals pistes where the lane has one, a warning where
  it has none; finals referees first on their finals;
  finals referees' minutes count twice; their minutes and pause before the final stated.
- `floor-officials`: a block splits at the finals; finals referees first on their finals;
  finals referees' load counts twice.
- `floor-plan`: the variant's figures state the finals referees' minutes and pause.

## Impact

- `backend/app/floor/models.py` (`FloorPiste.finals`,
  `FloorOfficialDiscipline.finals`), one Alembic migration on floor tables.
- `app/floor/setup.py`, `schemas.py` (pistes and officials editors), `planning.py`,
  `officiating.py`.
- Engine: `model.py` (`Piste.finals`, `Referee.finals`), `schedule.py` (finals pistes,
  block split, ranking, figures), `officials.py` (block split, ranking, load weight).
- Frontend: Planše tab finals tick, officials discipline dialog option, variant figures
  (finals rest, finals off a finals piste).

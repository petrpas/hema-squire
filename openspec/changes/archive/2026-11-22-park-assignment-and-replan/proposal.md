## Why

The Plan tab offers two things whose process is not finished: the "Obsazení" section
(seating referees by hand, re-running the assignment, printing rozpisy) and
"Přeplánovat" (re-planning during the tournament). Neither can be designed properly
until the plan is worked through end to end, and until then both stand in the way on
the tab the organizer uses most. Removing them would mean rewriting their
requirements; this change parks them instead: hidden, requirements kept, brought back
by undoing one line. Floor context only.

## What Changes

- The `plan` tab no longer shows the "Obsazení" section: the block table with its seat
  selects, the re-run of the assignment and the rozpisy and piste-sheet prints.
- The `plan` tab no longer offers "Přeplánovat".
- `floor-console` gains a requirement naming what is parked. The requirements of
  `floor-officials` and `floor-plan` that describe the parked parts stay as written and
  apply again when the parking is lifted.
- The backend is unchanged: the assignment is still run on publication and on a draw,
  the `schedule` tab still names the officials, and the endpoints stay.

## Capabilities

### New Capabilities

(none)

### Modified Capabilities

- `floor-console`: a new requirement, "Parked features are not shown", listing
  "Obsazení" and "Přeplánovat" as parked.

## Impact

- `frontend/src/floor/plan/PlanTab.tsx`: one parked switch; the assignment section and
  the re-plan button are not rendered while it is on.
- No backend, API, migration or i18n change. `AssignmentSection.tsx`, its test and
  `planApi.replan` stay.
- Known gaps in "Přeplánovat", left for when it is unparked: it plans from the stored
  skeleton and ignores an unsaved draft, it overwrites the working version with the
  first variant, and "Navrhnout znovu" after the start plans without freezing what has
  started.

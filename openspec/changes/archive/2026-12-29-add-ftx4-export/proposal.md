## Why

An organizer who runs the day in Fencing Time retypes the whole field into it. Squire
already holds the fencers, their clubs, countries, HEMA Ratings IDs and ratings, and Board
already reads a finished Fencing Time file back. The way there is missing.

## What Changes

- The Export phase's "export everything" card gains **Fencing Time**: it downloads one
  `.ftx4` file holding the tournament with every individual discipline as an event, its
  fencers, their clubs and their seeding.
- A dialog before the download offers a Fencing Time weapon for each discipline, which the
  organizer may change.
- The file follows the active-only switch, so an organizer can hand over the paid alone.
- Fencers below the capacity line are left out.
- Every discipline is seeded from a point list of its own, so a fencer entered in two
  disciplines keeps two seedings.

Not included: team disciplines, a file of one discipline, FIE XML, updating a tournament
already opened in Fencing Time, a place in the v1 API or the organizer MCP.

## Capabilities

### New Capabilities
- `fencing-time-export`: the tournament as a Fencing Time file: whom it lists, what it
  states about them, how disciplines become events and who may download it.

### Modified Capabilities

None.

## Impact

- Backend: a new module `app/fencingtime_export.py`, two routes in
  `app/routers/export_api.py`, its entry in `app/api_v1/registry.py` (withheld), the
  reverse of the sporting codes in `app/hr_index.py`.
- Frontend: `src/ExportPanel.tsx`, a new `src/export/FencingTimeAction.tsx` and
  `FencingTimeDialog.tsx`,
  `src/export/ExportTables.tsx`, `src/i18n/`.
- Database and dependencies: no change.

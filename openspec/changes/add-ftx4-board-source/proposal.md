## Why

Tournaments run in Fencing Time end with their results in its own `.ftx4` file. To publish them on Board, the organizer today has to export a table and confirm its columns, although the file already states every place, name, club and country unambiguously.

## What Changes

- Zdroje takes a third kind of source: a Fencing Time file (`.ftx4`), uploaded beside the office roster and the table.
- The organizer chooses which of the file's events is the discipline, since Fencing Time knows no HEMA weapon and the file cannot say it.
- The event's final places become the standing, shared places included. No column roles are asked for.
- A preview comes before loading, as with a table.
- A team event, an unfinished event and a file that is not a Fencing Time tournament are refused with the reason.
- Three-letter sporting country codes (GER, SUI, NED) are read as countries, wherever Squire reads one.

Not in this change: pools, bouts and scores; team events; FIE XML results; matching to HEMA Ratings; any export towards Fencing Time.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `board-sources`: a Fencing Time file joins the kinds of source; what is read from it, its preview and its refusals.
- `board-console`: the `sources` tab's operations include the Fencing Time file.

## Impact

- Backend: a new reader in `backend/app/board/`, two routes in `routers/board_api.py`, their entries among the operations withheld from v1, sporting codes in `hr_index.country_code`.
- Frontend: `frontend/src/board/` (the sources tab, a new preview dialog, `boardApi.ts`), locales.
- Dependency: `defusedxml`, for reading an uploaded XML file.
- Database: no migration. `BoardSource.kind` gains a value, which the JSON export carries as it does the others.

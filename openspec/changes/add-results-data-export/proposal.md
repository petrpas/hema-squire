## Why

Board gives a standing away only as a picture of itself: a PDF to print and a PNG to post,
one discipline at a time. An organizer who wants to work with the results, or hand them to
someone else's program, has to retype them. The one data file there is, the public CSV,
holds published disciplines only, names no team's members, and no screen links to it.

## What Changes

- Pořadí's export card gains two actions beside PDF and PNG: **XLSX** and **JSON**. Each
  downloads one file holding every discipline with a placed row, published or not.
- The XLSX is a workbook with a sheet per discipline, in the tournament's order, each
  sheet named for its discipline. A team discipline has a second sheet listing its
  fencers one to a row, with their team in a column. The headers follow the console's language or the card's
  English tick, as the printouts do.
- The JSON is one document: the tournament, then its disciplines, each with its standing
  and, on a team discipline, each team's members. Its field names are fixed and never
  translated.
- The card separates what covers the chosen discipline (PDF, PNG) from what covers all of
  them (XLSX, JSON), so nobody expects a workbook of Longsword alone.

Not included: importing either file back, a public address for them, a place in the v1 API
or the organizer MCP, and any change to the public CSV or to the tournament's canonical
JSON export.

## Capabilities

### New Capabilities
- `results-data-export`: the standings of all disciplines as one XLSX workbook and one JSON
  document: what they hold, how they are laid out and named, and who may download them.

### Modified Capabilities
- `results-print`: the export card holds PDF and PNG for the chosen discipline beside the
  two actions for all disciplines, instead of two actions alone.
- `board-console`: Pořadí's operations panel lists the export of all results to XLSX and
  JSON.

## Impact

- Backend: a new module in `app/board/`, two routes in `app/routers/board_api.py`, their
  entries in `app/api_v1/registry.py` (withheld, as all of Board is), response shapes in
  `app/board/schemas.py`, header words in `app/locales/`.
- Frontend: `src/board/ResultsPrintCard.tsx`, `StandingTab.tsx`, `BoardConsole.tsx`,
  `boardApi.ts`, `src/i18n/`.
- Dependencies: none new; `openpyxl` is already declared for the import.
- Database: no change.

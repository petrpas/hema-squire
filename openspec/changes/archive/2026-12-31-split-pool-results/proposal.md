## Why

The `pools` tab does everything from the draw to the closed ranking, and its content changes under
the organizer's hands. Entering results means scrolling through every pool of the discipline,
and the overall ranking is first seen in the dialog that closes the pools. Checking results read
from photos (`read-sheet-photo`) needs a place of its own.

The ranking also follows an order that is not the owner's. At an equal index it puts first the
fencer who scored more, who is also the one who received more.

The change belongs to the floor.

## What Changes

- Two new tabs stand between "Skupiny" and "Pavouk":
  - **"Výsledky skupin"** enters, checks and corrects results, one pool at a time, beside a table
    that can be compared with the paper;
  - **"Pořadí"** shows the ranking as it stands, who advances, and holds "Uzavřít skupiny".
- "Skupiny" keeps the draw, the announced pools and the printing.
- **BREAKING**: the ranking follows V/M, the index, fewer touches received, and then the higher
  seed number.
- **BREAKING**: a bout that was not fenced counts for neither fencer. Today it counts as a bout
  without a victory for both.
- "Nepokračuje" marks a fencer or a team that has to stop. Their results stay, they rank last,
  and the next one advances.
- A team discipline's ranking shows the teams first and the members below.
- The note at a pool bout, which the data holds, can be written in the console.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `floor-pools`: three tabs instead of one, how results are entered, the ranking's criteria, the
  bouts that do not count, the mark "Nepokračuje", where the pools close.
- `floor-bracket`: who is marked does not advance; the links lead to "Pořadí".
- `floor-console`: two more tabs, their order and their operations panels.
- `floor-today`: where the Skupiny cell leads.

## Impact

- `backend/app/floor`: `engine/pool_stats.py`, `poolbouts.py`, `pools.py`, `pools_api.py`,
  `bracket.py`, `api.py`, `schemas.py`, `models.py`; one new table with its migration.
- Outside the floor, only the list of its tables' personal data in `account_deletion.py`.
- `frontend/src/floor`: new `pool-results/` and `ranking/`; `pools/` loses `RunningView`,
  `ClosedView`, `PoolSheet` and `StatsTable`; `tabs.ts`, `FloorConsole.tsx`, `today/TodayTab.tsx`,
  `bracket/BracketTab.tsx`, `floorApi.ts`; both locales.
- Comes after `print-pool-sheets` and `drop-floor-slip-and-call-list`, and before
  `read-sheet-photo`.

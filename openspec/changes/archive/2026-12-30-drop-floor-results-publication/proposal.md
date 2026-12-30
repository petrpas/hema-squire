## Why

Board and Floor could both publish a discipline's final standing, so the public
page could show it twice, and differently. Board is the place for final results.
Floor's own public results will be the interim ones, such as the standing after
the pools, which Board does not show.

## What Changes

- **BREAKING** Floor no longer publishes or withdraws final results. The two
  actions, their routes, the public `/floor/public/results` and the table
  `floor_published_results` are removed.
- Floor's Výsledky tab stays for the organizer: the final standing, its CSV and
  its print.
- On Přehled the Výsledky cell reads "hotové" once the bracket is closed.
- The public page's Výsledky tab is Board's alone.

Publishing interim results from Floor is a change of its own, not part of this one.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `floor-results`: the publish gate goes; the tab states the standing is not public.
- `floor-public`: no published results, and only the Program tab.
- `floor-console`: the `results` operations panel exports and prints.

## Impact

- `backend/app/floor/results.py`, `pools_api.py`, `public.py`, `models.py` and the
  migration `floor_0016`.
- `frontend/src/floor/results`, `frontend/src/floor/public`, `TournamentDetail.tsx`.

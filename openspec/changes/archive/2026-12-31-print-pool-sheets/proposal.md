## Why

A pool is fenced from a paper sheet at the piste's table, yet the `pools` tab offers no way to
print the sheets together. What stands in its place is a list of links to a screen where a
volunteer records bouts one by one on a phone. Nobody wants that screen (owner, 2026-12-30).

The sheet itself has faults. With a long tournament name and a full heading, those for 6, 7
and 8 fencers run over to a second page. Long names are cut off. Sizes 3, 9 and 10, which a
format allows, have no sheet at all.

The change belongs to the floor.

## What Changes

- "Vytisknout skupiny" in the `pools` operations panel prints every pool of the discipline into
  one PDF, in the order of the pools' numbers. Its first page lists the pools with their
  fencers, to hang on the wall.
- The columns of a sheet's score table are headed by the fencers' initials, not by numbers.
- The sheet follows the owner's new templates, as one template for 3 to 10 fencers. Its heading
  keeps to the left, so the right corner is free for the code `read-sheet-photo` adds. Rows
  take the height that is left, so up to 8 fencers always fit one page. 9 and 10 take two.
- A name too long for its cell is set smaller, never cut.
- The sheet is in English throughout. Today its heading is half Czech.
- The bouts of pools of 5, 6 and 7 follow the order of the new templates, on paper and in the
  console alike.
- **BREAKING**: the piste screen goes, with its links, its keys and its API. Elimination bouts
  are recorded in the console only.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `floor-pools`: what a sheet looks like, what sizes it covers and how the sheets print.
- `floor-console`: what the `pools` operations panel holds.
- `floor-ring`: retired as a whole.

## Impact

- `backend/app/floor`: `sheets.py`, `pools_api.py`, `poolbouts.py`, `bracket.py`, `models.py`,
  `engine/pool_order.py`, one template in `typst/`; `ring.py` goes; one migration drops
  `floor_ring_keys`.
- Outside the floor, only the places that list its routes and tables: `main.py`,
  `api_v1/registry.py`, `account_deletion.py`.
- `frontend/src/floor`: `ring/` and `pools/RingKeys.tsx` go; `PoolsTab.tsx`, `RunningView.tsx`,
  `floorApi.ts`; the route in `App.tsx` and `routes.ts`; both locales.
- `rework-floor-draw-screen` has to be archived first: both change the same requirement of
  `floor-console`.

## Why

Once the pools are fenced, the fencers want to see where they finished and who goes on. The
`ranking` tab shows it to the organizer only, and nothing prints it for the wall. The template
for such a print was adopted from `hema-agent`, and no button leads to it.

The change belongs to the floor.

## What Changes

- "Vytisknout pořadí" in the `ranking` operations panel prints the discipline's ranking after
  the pools as a PDF. It is offered once no bout waits for its result, before the pools are
  closed and after.
- The print follows the owner's template: place, fencer, club, wins of bouts fenced, and the
  index with the touches it comes from.
- A rule stands under the last who advances, with how many advance. Whoever does not continue
  is marked.
- A team discipline prints its teams first, then their members. Under each team stand the
  members its figure was computed from, with their places.
- Disciplines that share the pools print together: after the ranking of the discipline that
  fenced them, the same PDF gives the order of each discipline that takes them over, such as the
  teams seeded from the individual pools.
- Up to 39 fencers fit one page. Every further page repeats the heading.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `floor-pools`: a new requirement on what the printed ranking states and when it is offered.
- `floor-console`: what the `ranking` operations panel holds.

## Impact

- `backend/app/floor`: `sheets.py`, `pools_api.py`, `bracket.py`, a new `ranking.py` that the
  tab, the bracket's seeding and the print share, and `typst/pool_results.typ`, rewritten in place.
- Outside the floor, only the route list in `api_v1/registry.py`.
- `frontend/src/floor`: `ranking/PoolsGate.tsx`, `ranking/RankingTab.tsx`, `floorApi.ts`; both
  locales.
- No migration and no change to stored data.

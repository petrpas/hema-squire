## Why

While the pools are being fenced, `ranking` lists everyone from the first bout on. Whoever has won
their only bout stands above those who have finished, and a place says little until its holder has
fenced everything. The organizer wants to read only the results that are already settled, and to
see how many are still to come.

The change belongs to the floor.

## What Changes

- The fencers' ranking lists only those who have fenced all their bouts. In a team discipline the
  same holds for the members.
- The teams' ranking lists only teams with at least as many finished members as a team has to
  have.
- Places and team averages count only who is listed, so the two tables agree with each other.
- Opposite each table's heading, at the right edge, stands how many are listed of how many, such
  as "3/12".
- Whoever is still fencing is reachable under the table in a list that is closed until the
  organizer opens it. From there an injured fencer can still be marked "Nepokračuje".
- A fencer marked "Nepokračuje" is listed at once, below everyone who continues, because nothing
  of theirs is waited for.
- Finished names no longer stand out by weight, since every listed name has finished.

Once the pools are complete, everyone is listed. The close gate, the frozen ranking, the bracket's
seeding and the print stay as they are.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `floor-pools`: who `ranking` lists while results are missing, the count beside each heading,
  and where an entrant who is still fencing is marked as not continuing.

## Impact

- `backend/app/floor`: `ranking.py` and the `floor_pools` answer in `pools_api.py`.
- `frontend/src/floor`: `ranking/`, `pools/progress.ts`, `floorApi.ts`; a style in `index.css`;
  both locales.
- No migration and no change to stored data.

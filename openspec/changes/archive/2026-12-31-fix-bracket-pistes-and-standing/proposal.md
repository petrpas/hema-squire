## Why

From the second round on, an elimination bout takes the piste of whichever bout of its round was
created first, not of its own place in the bracket. When quarterfinal 4 is the first to know both
its fencers, it gets quarterfinal 1's piste, and quarterfinal 1 then gets the same one. The fencer
reads that piste in their itinerary.

The final standing of an individual discipline that takes over another's pools leaves out everybody
who did not reach the bracket.

The change belongs to the floor.

## What Changes

- An elimination bout has the piste and the planned start of its own place in the bracket, in
  whatever order the results come.
- That also holds where fewer or more fencers advance than the plan expected: the quarterfinals
  take the quarterfinals' places, though the plan has a round more or a round less.
- A bout's piste follows the published plan. It is no longer copied into the bout when the bout is
  created.
- The fencer's itinerary states the planned start of an elimination bout, which `floor-public`
  already requires and the code leaves empty.
- The final standing of a discipline that takes over lists all of its own entrants.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `floor-bracket`: which planned place an elimination bout has.
- `floor-results`: who is listed below the bracket in a discipline that takes over.

`floor-public` keeps its requirement as it stands.

## Impact

- `backend/app/floor`: `bracket.py`, `engine/bracket.py`, `results.py`, `public.py`, `pools_api.py`,
  `models.py`.
- One migration drops `floor_bouts.piste_id`.
- No change in the frontend. The bracket's answer keeps `piste_id`.
- Comes before `rework-floor-bracket-screen`, which shows the pistes and the starts.

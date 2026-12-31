## Why

With nothing highlighted, the draw still writes the club, the nationality and the team on every
tile. That is too much to take in when the organizer wants to see who stands in which pool, and
it makes the grid taller than a screen.

The change belongs to the floor.

## What Changes

- "Zvýraznit" offers "nic" and "detail" as two choices, ahead of the club, the nationality and
  the team.
- "nic" shows a fencer's name and seed alone, one line a tile. The draw opens this way.
- "detail" is what "nic" shows today: the team, the nationality and the club too, with no marks.
- Highlighting the club, the nationality or the team shows the full tile, as today.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `floor-draw`: what a tile states depends on what is chosen in "Zvýraznit", which gains
  "detail".

## Impact

- `frontend/src/floor/pools/draw`: the choices, the panel, the grid's context and the tile.
- `index.css`: the height of a one-line tile on a phone.
- Both locales.
- No backend change: the view already carries everything a tile shows.
- `rework-floor-draw-screen` has to be archived first: the requirements changed here come
  from it.

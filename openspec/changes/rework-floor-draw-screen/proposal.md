## Why

The draw's screen lists seeds and names in wrapped boxes. It shows neither the club nor the
nationality `floor-draw` already requires, nor the team, so an organizer cannot judge the draw
they are about to announce. Nor can they move a whole pool to another wave or piste, or take
swaps back.

The change belongs to the floor. It touches the office's `design-system` for one reason:
highlighting clubs by color needs named mark colors, and a color is allowed only through that
capability.

## What Changes

- The draw is a grid: waves in columns, pistes in rows. Without a schedule it is a plain list
  of pools.
- A fencer is a tile: name and seed, the team in a team discipline, then nationality and club.
- One category at a time, team, club or nationality, can be highlighted: everyone sharing a
  value has their tile framed alike.
- Swaps are off until "Aktivovat režim výměn" is ticked. A picked tile or pool stands out in the
  stamp's color. Any fencer can be swapped, first-row seeds included.
- The planner numbers pools by wave: the first wave's k pools are 1 to k, headed by seeds 1 to k.
- Two whole pools can swap their fencers, between waves and between pistes. The numbers, waves,
  pistes and times stay where they are.
- "Vrátit výměny" returns the draw to what was drawn.
- The score stands beside the score as drawn, not beside the one before the last swap, and
  moves to the operations panel.
- "Rozlosovat znovu" asks first where swaps would be lost.
- A pool carries the number the plan gave it. Today the draw orders pools by text, so "10"
  comes before "7" and the number may differ from Rozvrh's.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `floor-draw`: the grid, the tile, the highlight, the switch, whole-pool swaps, taking swaps
  back, the score's comparison and the pool's number.
- `floor-console`: what the `pools` operations panel holds, and what stays in the work.
- `design-system`: the draw's mark colors.
- `floor-planner`: pools are numbered by wave once placed.

## Impact

- `frontend/src/floor/pools`: `DrawView.tsx` splits into a directory of its own; `tokens.css`,
  `index.css` and both locales.
- `backend/app/floor`: `pools.py`, `pools_api.py`, `models.py`, `engine/draw.py` and one
  migration on `floor_draws` and `floor_pools`.
- `CLAUDE.md`: the prohibition list names the mark colors.
- Builds on `draw-teams-apart`, which has to land first: the tile's seed means nothing in a
  team discipline until members are seeded by rating.

## Why

The `bracket` tab is a flat list of rows with fields. It shows no tree, and a bout appears only once
both its fencers are known, so nobody can see where a winner goes or what is still missing. The
person at the laptop needs to fill the tree in as the bouts end, on several pistes at once and in no
particular order, because the final standing is computed from it.

The change belongs to the floor.

## What Changes

- The tab draws the whole bracket as a tree, in the same layout as a proposal, while it runs and
  when it is closed.
- Results are typed straight into the tree. The winner stands in the next round at once.
- **The winner is what counts, and the score is optional.** A small arrow at a fencer's row sends
  them on, with or without a score.
- A recorded result can be deleted. Today it can only be overwritten, and one slip of the hand
  keeps the advancement from being reopened.
- The operations panel states how many bouts are recorded in each round and which are missing.
- "Potvrdit postup" asks for a confirmation, as closing the pools does, and a refusal is shown.
  Today a refused confirmation says nothing.
- **At most 128 advance.** With "všichni", the first 128 do.
- Scores up to 999 can be recorded in the elimination. A 5-on-5 team match at 5 points goes to 125.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `floor-bracket`: the tree, how results are entered, optional scores, deleting a result, what the
  panel states, the largest bracket.
- `floor-setup`: the largest advancing count.
- `floor-planner`: the largest bracket.
- `floor-console`: what the bracket's operations panel holds, and what stays in the tree.

## Impact

- `backend/app/floor`: `bracket.py`, `engine/bracket.py`, `engine/structure.py`, `pools_api.py`,
  `schemas.py`, `officiating.py`; one new route for deleting a result, with its entry in
  `api_v1/registry.py`. No migration: the score columns already allow an empty value.
- `frontend/src/floor/bracket/` is rewritten; `floorApi.ts`, `index.css`, both locales.
- Comes after `fix-bracket-pistes-and-standing` and `choose-how-many-advance`, and before
  `print-bracket-by-sixteen`.

## Why

The office prints in two faces: GFS Neohellenic for the tournaments of the owners listed in
`house_font_owners`, Crimson Pro for everyone else's. The floor's prints name GFS Neohellenic in
every template, so another organizer's pool sheets come out in the house face, beside rosters in
Crimson Pro.

The change belongs to the floor.

## What Changes

- Every PDF the floor prints is set in the tournament's print face, by the office's rule: the
  pool sheets with the list for the wall, a single pool's sheet, the bracket, an official's
  rozpis, a piste's sheet and the final standing.
- Digits are equally wide in either face, as on the office's prints, so numbers under one another
  line up. GFS Neohellenic has them so by itself, Crimson Pro only when asked.
- The bracket's heading keeps to one line, set smaller where it is long. Today a long heading
  wraps and pushes a bracket of 8, 16 or 32 onto a second page. Crimson Pro is wider in bold and
  would do so more often.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `floor-console`: a new requirement that every floor print is set in the tournament's print face,
  with digits of equal width.
- `floor-bracket`: how the printed bracket's heading and pages behave.

## Impact

- `backend/app/floor`: `sheets.py`, `pools_api.py`, `adapters/office.py` and the templates in
  `typst/`.
- Two comments that say what the setting covers, in `backend/app/config.py` and
  `deploy/.env.example`.
- No new setting, font, migration or frontend change. A deployment that already lists its house
  owners needs nothing.
- `print-pool-ranking` adds one more floor print. Whichever change lands second gives that print
  its face.

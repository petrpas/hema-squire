## Why

At a tournament each piste gets a piece of the paper bracket and fences it as far as it goes, with
four pistes usually to the semifinals. The rest is fenced on the finals pistes (owner, 2026-12-31).
The print does not serve that:
- a bracket of 64 never shows who has advanced, though the specification asks for it;
- brackets of 2, 4 and 128 cannot be printed at all, and small team disciplines have them;
- in a bracket of 16 the winner's name runs off the page;
- no size has room for the score or for the third-place bout.

The change belongs to the floor.

## What Changes

- A bracket of up to 16 prints on one A4 page, with the final and the third-place bout.
- A larger bracket prints as pieces of sixteen, one a page: two for 32, four for 64, eight for 128.
  A page for the rounds after them follows. The organizer hands the pieces out, or cuts them.
- **BREAKING**: a bracket of 32 no longer fits one page.
- Every size from 2 to 128 prints, from one template.
- Every bout has room for its score, and a recorded score is printed.
- The sheet's own words are English, as on the pool sheets. The point targets are in Czech today.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `floor-bracket`: how a bracket is divided into pages and what a page states. The specification
  also asks for PNG, which was never built and nobody uses, so it goes.

## Impact

- `backend/app/floor`: one new template in `typst/` in place of the four `elimination_*.typ`,
  `sheets.py`, `pools_api.py`.
- Tests that read the seed order from the old templates.
- `docs` and the frontend stay as they are: "Tisk pavouka" opens the same address.
- Comes after `rework-floor-bracket-screen`, whose list of matches, optional scores and limit of 128
  it uses.

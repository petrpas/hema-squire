## Why

Once the draw is announced, the console offers no way back to it. To move one fencer, the
organizer has to reopen check-in, which throws away the frozen list of entrants and the whole
draw, so everything is drawn anew. The spec already allows the draw alone to be reopened and
the server can do it, but no screen offers it.

This change belongs to the floor context.

## What Changes

- **"Znovu otevřít los" on Skupiny.** After "Vyhlásit los", the panel offers to reopen the
  draw. The pools stay as they were announced and can be adjusted, redrawn and announced again.
  Check-in stays closed.
- **It says what it cancels first.** A confirmation lists the printed sheets, the pools' pin
  in the planner, the pools that fencers see in their itinerary and, where there are any, the
  marks "Nepokračuje".
- **Not once a bout has a result.** The panel then says so in place of the button, as the rule
  is today.
- **A refusal in the right words.** A result recorded in the meantime is refused by a sentence
  about pool bouts. Today's sentence speaks of the bracket.

Not included: erasing a recorded result. A draw with even one result entered by mistake stays
announced, and check-in cannot be reopened then either.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `floor-draw`: the gate's reopening says where it is offered, what it keeps, everything it
  cancels, and what stands in its place once a bout has a result.
- `floor-console`: the `pools` panel holds reopening the draw.

## Impact

- **Backend:** `app/floor/pools.py`: the preview lists two more things, and the refusals of
  reopening get their own reasons. The routes stay, and there is no migration.
- **Frontend:** the panel of the announced pools in `src/floor/pools/`, with a new component
  for the gate, and the texts in `cs.json` and `en.json`.
- **Other changes:** `read-sheet-photo` counts on reopening the draw to end the sheets' codes.
  It needs nothing from this change, and this one needs nothing from it.

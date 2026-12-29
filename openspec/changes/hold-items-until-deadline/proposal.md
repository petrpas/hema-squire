## Why

An event without disciplines offers "reservation without deposit" in Setup and promises the place is held free until the deadline. The stored mode was ignored for items: every registration owed at once and expired after the ordinary payment window. On a live seminar four registrations expired more than two weeks before the promised date.

## What Changes

- Items registered on their own are held until the seating deadline where the event reserves without a deposit. No payment window opens before it.
- Unpaid at the deadline, such a registration expires and releases its items, because items have no queue.
- Mail and Setup say so instead of mentioning a queue. The public roster does not mark such a row unpaid before the deadline.
- A deposit is still never asked of items; that mode goes on meaning payment in full at once.
- A one-shot script repairs registrations already given a window or expired by it.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `discipline-less-events`: when an items-only registration owes follows the payment mode.
- `public-entrants`: an items-only row is due when its mode says.
- `tournament-admin`: the payment mode options state what they mean on an event.

## Impact

- Backend: `setup.py`, `scheduler.py`, `emails.py`, `routers/registrations.py`, MCP instructions.
- Frontend: wording only.
- `scripts/restore_lapsed_items.py`, run by hand after deploying. No migration, no API change.

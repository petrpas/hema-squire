## Why

A payment that reached the bank within the grace after an expiry was held as
late whenever Squire read the bank feed only after the grace had ended. The
fencer paid in time and lost the reservation to a delay that was not theirs. The
spec says only that the transaction "arrives", which does not name the clock.

## What Changes

- Whether a payment after an expiry is in time is decided by the bank's date. It
  is in time while its day is no later than the day on which the grace ends
  where the tournament is held. The bank states no hour, so the whole of that
  last day counts.
- A place must still be free, as before.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `payments`: **Payments arriving after expiry** names the bank's date as what
  the grace is measured by.

## Impact

- `backend/app/matching.py`, `within_expiry_grace`, which automatic matching and
  the confirmation of a proposed payment both ask.
- A payment already flagged as outside the grace is re-evaluated by the next
  pass, and reinstates if its date was in time and a place is still free.
- No migration and no frontend change.

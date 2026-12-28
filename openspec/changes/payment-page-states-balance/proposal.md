## Why

A fencer whose registration already holds a payment, but not the whole of it, is
asked by mail for what is left and by the in-app payment instructions for the
whole stored total again. Whoever pays by the page overpays, and the organizer
has to return the difference. Whoever is asked for money should be asked for what
they still owe.

## What Changes

- The in-app payment instructions state, and their QR codes encode, the
  remaining total: the stored total of each currency less what has been credited
  in it. For a first payment that is the stored total, as before.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `registration`: **In-app payment instructions retrieval** has every amount be
  the remaining total of its own currency instead of its stored total.

## Impact

- `backend/app/routers/registrations.py`, `GET /my-registration/payment`. The
  shape of the response does not change; an amount may now carry cents, as a
  claim's already could.
- No migration and no frontend change.
- The instructions still state no separate deposit while a deposit window runs;
  this change does not add one.

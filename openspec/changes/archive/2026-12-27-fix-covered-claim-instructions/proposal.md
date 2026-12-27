## Why

A registration waiting in the queue may already hold as much as its claim, or
more, for instance when the organizer records a payment on it by hand. Its
payment page then stated the claim less the credit as an amount to send: zero,
or a negative sum, in the text and in the QR code alike.

Whoever is asked for money is asked for what they still owe, and an overpayment
is not a sum to send.

## What Changes

- A waiting registration whose credit covers its claim, in either currency, is
  given no payment instructions. The fencer is told that the reservation is no
  longer awaiting payment, the reason that already exists for this.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `registration`: In-app payment instructions retrieval says what a waiting
  registration is told once its claim is covered.

## Impact

- `backend/app/pricing.py`, `backend/app/routers/registrations.py`
- No change to the database, the response's shape or the frontend.

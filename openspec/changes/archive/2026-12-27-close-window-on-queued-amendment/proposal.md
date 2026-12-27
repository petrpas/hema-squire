# Close the payment window of an amendment that ends in the queue

## Why

An amendment, the fencer's own or the organizer's correction, can move an unpaid
registration wholly into the substitute queue. The queue owes nothing, yet the
registration kept the payment window it had been seated under, because the spec
has an amended registration's expiry instant always stay unchanged.

## What Changes

- An amendment that leaves a registration wholly in the queue closes its
  payment window. Every other amendment of a registration owing money keeps the
  VS and the expiry instant, as before.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `registration`: Registration amendment names the one case in which the expiry
  instant does not stay as it was.

## Impact

- `backend/app/amendment.py`. No migration, no change to the API's shape.

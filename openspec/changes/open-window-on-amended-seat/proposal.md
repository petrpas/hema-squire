## Why

A registration waiting wholly in the queue owes nothing and carries no payment window. When its holder amended it to a discipline with a free place, it took the seat and owed for it, but no window opened: the seat was held unpaid with no deadline, where one taken at registration is released when its window passes.

## What Changes

- An amendment that takes a registration from wholly in the queue to a free seat opens a payment window of the ordinary length from the moment of the amendment, where the registration then owes money and its clocks run. How it came to be in the queue makes no difference.
- An amendment of a registration that already held a seat and owed for it still leaves its window as it was.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `registration`: Registration amendment opens a window for a seat won from the queue.

## Impact

- `backend/app/amendment.py`: the amendment asks the shared window rule for this case too.
- No migration, no API change, no frontend change.

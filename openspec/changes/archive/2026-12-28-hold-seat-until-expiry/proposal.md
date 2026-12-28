## Why

A reservation whose payment window has passed stays reserved until the expiry pass acts on it. In between, it was already counted as gone: the fencer vanished from the public entrants, their seat, queue place and items read as free, and somebody else could be given them, while nothing had expired the registration and a payment could still settle it.

## What Changes

- A registration is live while it is reserved, whatever its payment window says. The seat, the queue place and the items are released when the expiry pass expires the registration or moves it to the queue, or when it is cancelled, and not before.
- Everything that counts or lists live registrations follows, since all of it asks one definition: seats and team slots taken, queue lengths and positions, items taken, the public entrants and the counts beside them.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `registration`: capacity is consumed by every reserved registration until it stops being reserved.
- `seating-queue`: live means reserved, in the queue counts and in the Queue phase's team tabs.
- `team-disciplines`: team capacity is consumed on the same terms.

## Impact

- `backend/app/availability.py`: `live_registration` reads the state alone.
- No migration, no API change, no frontend change.

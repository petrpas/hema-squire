## Why

An organizer corrects a registration's disciplines, the fencer later amends them
again, and the organizer then corrects only what the fencer borrows. The rentals
correction brought the earlier disciplines correction back, so the fencer lost
the seat they had chosen since, over an edit that did not mention disciplines.
The last change of a registration should hold, whoever made it.

## What Changes

- An organizer's correction of one field leaves every other field as the
  registration holds it at that moment, a fencer's own later amendment included.
- Withdrawing a correction likewise restates only the field it corrected.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `discipline-amendment`: **Amendments of different fields stand side by side**
  says what a correction, and its withdrawal, leaves alone.

## Impact

- `backend/app/rules.py`, `backend/app/amendment.py`: the state a correction
  puts on the registration names the corrected field alone.
- No migration, no API change and no frontend change.

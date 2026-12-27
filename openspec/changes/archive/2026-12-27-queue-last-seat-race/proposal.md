## Why

Submissions arriving together at a discipline's last free place each counted it
as free and were all seated, over capacity. The spec also contradicts itself on
a discipline that fills before the fencer submits: **Capacity and substitutes**
queues the submission, while **Substitute registration chosen in place** has it
rejected inline.

## What Changes

- Free places are counted under a lock held until the registration is stored, so
  of several simultaneous submissions only as many are seated as there are free
  places. The rest are queued, and their teams waitlisted.
- A discipline that fills between form load and submission queues the
  submission, as one already full does. The inline rejection is dropped from the
  spec; the application already queues such a submission.

## Capabilities

### Modified Capabilities

- `registration`: Substitute registration chosen in place

## Impact

- `backend/app/routers/registrations.py`, `create_registration`
- No API, database or frontend change

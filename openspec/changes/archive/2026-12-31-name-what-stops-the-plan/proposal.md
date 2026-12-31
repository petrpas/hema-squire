## Why

A Na Duel! plan found no variant because the segment "Meč a štitek eliminace" held a whole
elimination and its finals in a fixed 30 minutes. Nobody had to choose that length: a new
segment starts as a ceremony of half an hour and keeps it when it is given fencing. The
explanation then hid the cause. It read "drží ho nejvýš" though no maximum was entered, and
added "chybí hlavní rozhodčí" though the segment overran without counting referees too.

The change belongs to the floor.

## What Changes

- A half-hour ceremony that gets its first piste or item on Kostra is sized by the planner
  from then on. A segment that loses its last one, and has no length, is a half-hour ceremony
  again. Any other entered length stays.
- Where a segment's fixed length is what no variant fits, the explanation says so, with the
  fixed length and the minutes needed: "má pevnou délku 30 min, potřebuje 130 min".
- A fixed length is named as itself wherever the plan says what holds a segment's end, no
  longer as its maximum or minimum.
- "Chybí (hlavní) rozhodčí" is added to the explanation only where a variant would exist if
  referees were not counted. The place it names comes from such a variant.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `floor-planner`: what the explanation of an empty result states about a fixed length and
  about referees; what bounds a critical lane.
- `floor-plan`: a segment's length on Kostra when it starts or stops being a ceremony; what
  the Plan tab says when there is no variant.

## Impact

- `backend/app/floor`: `engine/model.py`, `engine/schedule.py`, `engine/variants.py`,
  `planning.py`, `schemas.py`.
- `frontend/src/floor`: `plan/skeleton/skeleton.ts`, `plan/detail/SkeletonDetail.tsx`,
  `plan/InfeasibleText.tsx`, `floorApi.ts`; both locales.
- No migration. Stored skeletons and plans are not changed: a fencing segment already saved at
  30 minutes keeps them until the organizer changes it.

## Context

The planner seats named referees while it places activities (`engine/schedule.py`,
`_Floor.staff`). An activity that follows another of its discipline and stage on the same
piste within the pause joins that block, and `staff` then keeps the block's referees. If
they cannot continue, the placement is refused and the pool waits. The least-loaded choice
(`engine/officials.order`) therefore applies only when a block opens. Seats are stored per
activity (`floor_plan_seats`), and `engine/officials.blocks` already splits a run where the
planned seats change. That is how a fencing referee's handover becomes two blocks in the
published assignment.

Owner decisions 2026-11-28: rotation is a parameter, not a scope choice. When it is on,
each pool is staffed anew from the free referees, and the fresh one is someone else each
time. It rotates only where someone is free. It costs no minutes. The elimination does not
rotate.

This is a floor change. No import crosses the floor boundary. Every module touched is in
`app.floor`. Setup's parameters are stored as JSON in `FloorSettings.params`, read through
`ParamsIO`, and an absent key reads as its default. A new parameter therefore needs no
column and no migration.

## Goals / Non-Goals

**Goals:**
- A parameter in Parametry that makes each pool its own block in the planner and in the
  published assignment.
- A deterministic "free the longest" choice for a pool's places, below the role rules.
- No pool ever waits for a fresher referee, and no time is added.

**Non-Goals:**
- Rotation in the elimination or the finals.
- A limit on minutes in a row or a required rest.
- Per-referee speed. Changes to the variant metrics or the dominance axes.
- Unparking Obsazení.

## Decisions

**D1. Freshness is the time since the official's last seat ended that day.** The floor
state keeps, per official and day, the end of their latest seat. This is updated on `_seat`
and `_unseat` and included in `snapshot` / `restore`, so trial placements roll back. An
official with no seat that day is free the longest. Across days nothing carries over,
since a night is rest. *Alternative:* the least loaded alone. With pools of equal length it
rotates the same way. But an official arriving at noon, with 0 minutes, would then take
every pool until caught up, never resting, which is not "someone else each time".

**D2. The order key.** For a pool's place with rotation on, `officials.order` becomes
`(reserve, elsewhere, side, -free_for, minutes × weight, ordinal)`. The role tiers stay in
front, and the finals sparing (`FINALS_SPARE`) stays in the minutes term. *Trade-off,
Claude's choice for review:* in pools, freshness now outranks the finals referee's
sparing, which only breaks ties. The finals referees' rest before their finals is already
stated on the Plan tab (`floor-plan`, The finals referees' rest and the finals pistes are
stated), so a lost rest is visible. The elimination keeps today's key.

**D3. A pool never joins with rotation on.** In `staff`, for a pool template under
rotation, `_neighbours` is not consulted. There is no kept-referees check and no
"before and after must match" refusal. Each pool fills its places from the free
officials by D2. The incumbent is free from the end of their pool, so where nobody else
qualifies they are chosen and the pool starts after the pause as it would have. Removing
the join can only widen the set of feasible seatings for a pool. A variant may therefore
end earlier than with rotation off, never because of a wait for a fresh referee.

**D4. Fence waves under rotation.** The fence-wave choice (`_relieve`) is unchanged in what
it seeks: the last wave, else the latest earlier one. Relieving under rotation means
re-seating each pool overlapping the fence wave in any discipline by the same order. A
seat on an elimination or finals block overlapping it still rules the wave out, as a place
on another discipline's block does today. No handover is recorded, because there is no
block to split.

**D5. Published assignment.** `engine/officials.blocks` takes the parameter and, with it on,
cuts pool runs at every activity. Elimination runs are cut as today. The assignment starts
from the planned seats (`PLANNED_LOST` outranks every later penalty), so `_improve` does
not swap a rotation away to save piste changes. A test holds this.

**D6. Storage: a key in the stored parameters.** `ParamsIO.rotate_referees: bool = False`
is kept with "Rezerva úseku" and the minimum rest in `FloorSettings.params`. There is no
column, no migration and no refusal. `read_params` returns it as stored, or false where
absent. `planning.py` sets `Problem.rotate` from it only with "Plánovat rozhodčí" on, and
otherwise false. The stored value survives the scope tick going off and on. The Parametry
tab shows the row only with "Plánovat rozhodčí" on. Its kind reads "preference".
*Alternative:* a scope tick (the first draft). The owner rejected it: rotation is a
typical parameter, and Rozsah says what is planned, not how.

**D7. Copy, Claude's choice for review.** The parameter is "Střídat rozhodčí ve skupinách"
(en "Rotate referees in pools"), since the elimination does not rotate. The owner's working
name was "rotovat rozhodčí uvnitř úseků". The line under it (Parametry explains each
parameter in a line, not behind an `[i]`): "Po každé skupině nastoupí na planš volný
rozhodčí, který nejdéle odpočívá." (en "After each pool, the free referee who has rested
longest takes the piste."). It says nothing about time, because none is planned.

**D8. Order against tune-floor-timing.** Both changes modify floor-setup's "Parameters have a
default and one editor". This delta is written over the text `tune-floor-timing` leaves:
its minimum rest line, plus the rotation row and line. `tune-floor-timing` is therefore
implemented and archived first. Archiving this change first would restore the old
minimum rest line.

**D9. Who sits again keeps the piste.** After all placements, `keep_pistes` takes the
pools in order of start (owner, 2026-11-28: "prohodit PP a KH, když stejně začínají v
tentýž čas"). A pool's place may be held by an official whose last seat was elsewhere,
while the holder of that place in the pool just before it on the same piste sits in a
pool starting at the same minute. Then the two swap, if:
- `may_sit` holds for both: day, qualification, main place, free over the new span,
  not fencing, and not over a fence wave the plan gave them;
- the swap calls no reserve and puts no main referee on a side place it did not before.

Two rules make one pass enough. A referee on the piste of their last seat is never
moved. Each swap puts one referee home for good. *Alternative:* swap pools that merely
overlap. Tried on a copy of the owner's database, it moved a rest from one referee to
another: a pool starting 30 minutes later counted as the same wave. Starting at the same
minute is the owner's "tentýž čas", and it changes nobody's rest.

## Risks / Trade-offs

- [More piste changes per referee] → The point of the parameter. The assignment's
  piste-change penalty ranks below the planned seat.
- [Finals referees seated as often as anyone in pools] → D2. Sparing breaks ties, and the
  Plan tab states their rest before the finals.
- [A changeover longer than the pause in the hall] → Not planned, by owner decision. The
  pause is the format's to lengthen.
- [Plans made before rotation was turned on stay unrotated] → Nothing re-plans silently.
  The next "Navrhnout varianty" uses it.
- [Archived in the wrong order, the minimum rest line reverts] → D8. Archive
  `tune-floor-timing` first.

## Migration Plan

None. No schema change: the parameter is a key in the stored parameters JSON, absent
everywhere until saved, so every existing tournament reads it off and keeps today's
behaviour. Rollback is the code revert. `read_params` reads through `setup._known`, which
drops keys the model does not know, so a stored `rotate_referees` is then ignored.

## Open Questions

None blocking. For the owner's review: the parameter's name and line (D7), and freshness
outranking the finals sparing in pools (D2).

## Context

See proposal.md for the motivation. `_Floor.earliest` answers the earliest start any piste
allows, and of equal ones the first piste in order, regular before reserve. `_Floor.staff`
already says who would sit on an activity on a given piste.

`officials.py` weighs piste changes too (`PISTE_CHANGE`), but only when "Obsazení" is re-run
over a finished plan. There a planned seat outweighs a piste change, and the pistes are fixed.

A piste also decides a pool's wave, and waves decide the exclusion sets. So another piste can
bring a shortage that was not there, and a variant that cannot be published.

No import crosses the floor boundary.

## Goals / Non-Goals

**Goals:**
- Fewer piste changes with no variant made worse.

**Non-Goals:**
- The fewest changes possible. The choice is made as each activity is placed.
- Changing who is seated. Load, freshness and the finals order stay as they are.

## Decisions

**D1. The choice is made while placing, among the pistes free at the earliest start.** Waves,
pool numbers, the fencing referees' waves and the exclusion sets are derived after placement, so
they follow by themselves.
*Alternative:* swap pistes in a finished plan. The times would be certain, but every derived
value would have to be checked again, and blocks could join with different referees.

**D2. What is compared, in order:**
1. the referees who would come from another piste, by their last seat that day. In an
   elimination on a lane with a finals piste, a finals referee of the discipline placed off it
   counts one more, for the way to the final;
2. in such an elimination, the finals piste to the finals referee, another piste to others;
3. the order of pistes, as today.

A referee not yet seated that day changes nothing. A regular piste always comes before a
reserve one. Where officials are not planned, only the third holds, so those plans stay as they
are.

**D3. Each variant is scheduled twice at most, and never gets worse.** First as today. If a
referee changes pistes there, then once more with D2. The second is kept only where it is
feasible, has fewer changes, and is no worse on any axis of `_criteria` (D6 and D7 add to
this). The first alone decides
whether the variant is feasible, so explanations of an empty result do not change.

Greedy placement makes this necessary. Of 472 random problems a prototype planned without the
guard, 11 ended later, by up to six minutes, and three gained a shortage. With the guard none
was worse on anything measured, and the piste changes fell from 3,959 to 2,497.

**D4. Pools that rotate are left out.** `keep_pistes` settles them after placement. With D2 on
top, `test_who_sits_again_in_the_same_wave_stays_where_they_were` failed in the prototype. Their
elimination does not rotate and D2 applies to it.

**D5. Sensitivity schedules the same way.** It compares the variant's end with one more or one
fewer piste. Scheduled by the old rule alone, another piste could seem to end the day later.
Both go through the one function that makes the choice of D3.

**D6. A re-plan is given the published pistes.** `Problem.standing` holds the piste of each
published activity that has not started. In the second plan the published piste comes before
the order of D2. On a re-plan the second plan is always made, and it need not save a change.
Without this, D3 moved pools in 6 of about 850 simulated re-plans with nothing else changed,
against the scenario "A started day is re-planned", and bouts in 174 (103 by the old rule).
With it, no pool moved in 748, and bouts moved in 84, where the old rule moved them in 85.
*Alternative:* take the plan with D2 on a re-plan even where it saves no change. It fixed none
of the six and moved more bouts: the bouts that have started now count as a referee's last
seat, so D2 does not find the published piste again.

**D7. A referee who fences does not lose their wave.** The second plan is kept only where
everyone it leaves without a fence wave had none in the first plan either. A missing wave is
not on an axis of `_criteria`, so D3 alone let it through in 5 of about 850 plans. It is not
made an axis: that would change which variants are offered.

## Risks / Trade-offs

- [Asking for variants takes up to twice the scheduling: 500 random problems took 11 s instead
  of 6] → the second run is skipped where nobody changes pistes. If a large tournament is slow,
  it can be limited to the variants presented.
- [Where the guard refuses the second plan, needless changes stay] → accepted: time and
  publishing come first.
- [On a re-plan, a variant with another pool count than the published one also looks to the
  published pistes, by pool number, and may have more piste changes for it] → accepted: a
  discipline that has started keeps its count, and dominance still holds.
- [A re-plan soon after the first wave can still move a pool, by the old rule as well. A pool
  may be placed inside the pause of a pool that was placed after it, and the re-plan then
  keeps that pause] → not part of this change.
- [Pool numbers may differ from an earlier plan's, since waves follow the pistes] → numbers
  are given anew with every plan already.

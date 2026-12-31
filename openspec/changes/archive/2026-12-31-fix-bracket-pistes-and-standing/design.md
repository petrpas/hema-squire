## Context

The plan names elimination bouts by discipline, round and number, `SB:r2:3`, and the third place
`SB:third`. The first round's numbers count only the bouts that are fenced, without the byes. Later
rounds have every bout.

`bracket.activity_id` finds a bout's number by its order among the bouts of its round that exist.
Bouts are created once both fencers are known, so the number is right only when the whole round
exists. `_bout` asks for it at creation and stores the piste. `_started` asks again later, for the
planner, and may get another answer for the same bout.

The first round is right today, because confirming creates all of it in order.

`results.placed` reads the ranking of the discipline itself. A discipline that takes over has none.

## Goals / Non-Goals

**Goals:**
- One function answers which planned activity a place in the bracket is, for the piste, the start
  and the progress alike.

**Non-Goals:**
- Keeping a part of the bracket on one piste. The organizer cuts the paper and hands the parts out
  (owner, 2026-12-31).
- Re-planning when the number of those who advance differs from the plan.
- Repairing stored bouts. There is no real data before launch, and nothing stored is read any more.

## Decisions

**D1. A place answers for itself.** A pure function in `engine/bracket.py` takes the bracket's size,
how many advance, and the plan's number of bouts per round. It gives the planned round and number
for a place (round, position). It reads no stored bouts, so the order of results cannot matter.

**D2. Rounds are matched from the final back.** The final is the final in both, the semifinals are
the semifinals, and so on. A round the plan does not have gives no place.
*Alternative:* matching from the first round, as now. With 33 planned and 32 present, the round of
32 would take the place of the single bout planned before it.

**D3. The number within a round.** Where the plan holds every bout of that round, the number is the
position. Where it holds fewer, the planned round has byes, and the number is the order among the
bouts that are fenced. Bouts beyond the planned count have no place.

**D4. The place is read, not stored.** `planned_places(session, bracket, slug)` returns the piste and
the start by (round, position) from the published plan. The bracket's answer and the itinerary read
it. `floor_bouts.piste_id` has no other reader and goes, with a migration.
*Alternative:* storing it correctly. A plan published after the advancement would leave the old
pistes in the bouts.

**D5. The standing asks the seeding.** `results.placed` takes its order from
`bracket.seeded_entrants` for every discipline. For a discipline with its own pools that is the
closed ranking, as now. For one that takes over it is the source's ranking restricted to its own
entrants, with the unplaced last.

**Imports across the floor boundary:** none new.

## Risks / Trade-offs

- [The plan is published again during the elimination, and the itinerary changes at once] → That is
  what publishing is for, and the plan's own blocks keep what has started.
- [An unplanned bout has no piste] → It is shown without one, as a bout without a schedule is.

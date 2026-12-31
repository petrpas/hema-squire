## Context

One endpoint, `GET …/floor/pools/{discipline}`, answers the whole pools view: the state, the names,
the draw with its bouts, the standings and the warnings. `PoolsTab` picks one of three views by
the state. `engine/pool_stats.compute` ranks, and is pure.

What the code does today and this change relies on:
- `FloorPoolMember.seed` holds the draw's seed number, unique within a discipline, for the unrated
  too. In a team discipline the pools hold the members, each with their own seed.
- `FloorPoolRanking` freezes places when the pools close. The bracket and the final standing read
  it and no other source.
- `as_results` turns the outcome "no" into a loss for both, so such a bout adds to M.
- With no two entrants equal by the criteria, the ranking no longer depends on the order pools
  are listed in, as it does now.

No import crosses the floor boundary.

## Goals / Non-Goals

**Goals:**
- Each tab does one job in every state of the pools.
- Whoever reads the ranking can derive it from the columns shown.

**Non-Goals:**
- Reading photos. `pool-results` is built so that `read-sheet-photo` can fill its form in.
- Changing results or marks after the pools are closed. Reopening does that.
- Withdrawals before the draw, which check-in handles.
- The final standing of an individual discipline that takes over another's pools. It lists no
  one outside the bracket today, and this change does not touch that.

## Decisions

**D1. One view for three tabs.** The endpoint stays and gains `advance`, `stopped` (the marked
keys) and, for a team discipline, `teams`. `pools`, `pool-results` and `ranking` read it through
one hook, `usePoolsView`, taken out of `PoolsTab` with the discipline choice, the take-over and the
"not announced" line.
*Alternative:* an endpoint per tab. The three would have to agree on the same state, and the
answer is small.

**D2. The order lives in the engine.** `pool_stats.compute` takes each entrant's seed and whether
they stopped, and sorts by: stopped last, −V/M, −index, TR, −seed. V/M is compared as the
quotient of two small integers, which is equal exactly when the fractions are. The pools' own tables
use the same function.

**D3. A bout not fenced is left out of the count.** `pool_stats.compute` skips a bout where either
outcome is "no", and `as_results` passes the outcome on, because `check` has to see such a bout. The scores of such a bout are stored as 0:0, as the columns of a recorded bout
are never empty, and the console shows none. `check` expects from each fencer one bout per
opponent, less the bouts not fenced and those that wait for nobody (D4).

**D4. The mark is a row, not a result.** `floor_stopped_entrants` holds tournament, discipline,
entrant key, when and by whom, unique per discipline and key. A key is a person's or a team's.
Missing bouts are left unrecorded and only stop being waited for: `poolbouts.state` and the
progress of a pool skip a bout without a result that names a marked person.
*Alternative:* record the missing bouts as not fenced when marking. Taking the mark back would
have to tell those rows from the ones entered by hand.

**D5. Marking an entrant.** `PUT` and `DELETE …/floor/pools/{discipline}/stopped/{key}`. Both refuse
before the announcement, once the pools are closed, and for a key that is not in the discipline's
pools or teams. `pools.reopen` and `pools.discard` delete the rows. Rows cannot change while the
pools are closed, so the bracket reads them directly and the ranking needs no copy.

**D6. Teams are ordered by one function.** The part of `bracket.seeded` that turns member places
into team figures moves into a function that takes the places. The bracket passes the frozen ones
and `ranking` the present ones. Marked teams come last in its order. `bracket.seeded` keeps
returning everyone, because the final standing reads it, and `_shape` leaves the marked ones out
before it counts who advances. For a target that takes over, the marks are the source's.

**D7. `GET …/close` goes.** The tab shows what the preview answered. The confirmation states the
count, the marked and the warnings from the view. The advancing count is capped by those who
continue.

**D8. The entry screen.** `pool-results/` holds the orchestrator, the list of pools, the bout rows
and the table of scores, one component a file. Drafts live in the orchestrator, keyed by bout and
carrying the version they started from, so that opening another pool or a refresh does not drop
them. The table is computed in the browser from drafts over saved results. It repeats the count of
V, TS and TR, and not the order.
Below the canonical breakpoint the list becomes a select and the table goes under the bouts.

**D9. Names and addresses.** The tabs' keys are `pool-results` and `ranking`. The Skupiny column of
`today` stays one column, and the cell picks its tab by the state.

**D10. Badges.** `ranking` waits when a discipline's pools are complete and not closed. The code on
the waiting list is `pools_open`. `pool-results` gets its first waiting condition with
`read-sheet-photo`.

## Risks / Trade-offs

- [A fencer who won one bout and was injured has V/M 1.00] → Only the mark keeps them from
  advancing, and only the organizer can set it. The confirmation before closing states who is
  marked, and M stands beside V/M in the table.
- [Every unrated fencer wins a tie against every rated one] → It follows from the owner's
  criterion. Among the unrated the draw's lot decides.
- [The rail has eleven icons, 484 px at 44 px each] → It fits a phone held upright. On a lower
  screen the rail scrolls within itself.
- [Two tabs more to go through] → Each step's tab says what it waits for and links there.

## Migration Plan

One migration creates `floor_stopped_entrants`; the downgrade drops it. Rankings already frozen
keep their places. Squire is not live yet, so none is recomputed.

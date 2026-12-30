## Context

`pools.participants` turns a team discipline's teams into individual entrants with
`rating=None`, so `pools.seeded` puts every one of them among the unrated and shuffles them.
The roster does carry the members' figures (`TeamEntry.ratings`), but
`FloorSnapshotEntrant` stores only the members' keys. `engine/draw.py` has no notion of a
team. Its hard constraint is the wave constraint (`PoolConfig.barred`), priced at 1e6 in the
construction and repaired by `_repair_waves`, which ignores seed tiers.

No import crosses the floor boundary: every module touched is in `app.floor`, and the
members' figures come from the roster port already read.

## Goals / Non-Goals

**Goals:**
- An even spread that is guaranteed wherever it is possible, and a refusal only where it is
  proven impossible.
- The draw of an individual discipline unchanged, to the bit (`test_floor_draw_port.py`).

**Non-Goals:**
- Weighing teams against clubs in the plan's preferences. The spread has no weight.
- Changing how teams are seeded into the bracket, or how a team's result is computed.
- Making the solver honour the planned order of pool sizes.

## Decisions

**D1. Even spread is one rule for both cases.** A team's counts in any two pools differ by at
most one. With m members and k pools that means at most ⌈m/k⌉ in a pool: one where m ≤ k, two
for three members in two pools. One rule covers the strict case and the small-tournament one,
so there is no switch between a strict and a relaxed mode.
*Alternative:* a heavy penalty in the existing score. It failed in 1 of 400 simulated draws
that had a solution, because hill climbing stops in a local optimum.

**D2. The windows are assigned with teams as a bar, then repaired by alternating paths.** The
construction keeps its windows of k fencers and adds the team bar at the wave bar's price.
What is left uneven is repaired on a graph: seed windows on one side, teams on the other, each
fencer an edge, each pool a colour. A team larger than k is cut into chunks of k members. An
edge colouring with k colours always exists there (König), and flipping an alternating path
between two pools reaches it without breaking a window. So the seed rows survive the repair.
A prototype held the spread in 4,000 random cases, teams larger than k included.

**D3. With wave bars, feasibility is decided by a flow.** Bars can make the even spread
impossible, and the path argument no longer holds. Where a violation is left after D2, the
engine solves a flow with bounds: fencer → (team, pool) with ⌊m/k⌋ to ⌈m/k⌉ → pool with ⌊N/k⌋
to ⌈N/k⌉, over the pools the fencer is not barred from. A flow gives an assignment, seed rows
aside as `_repair_waves` already does; no flow is a proof that none exists. The flow has
costs: it moves as few fencers as it can from where D2 put them, the strongest last. The
refusal names the teams that cannot be spread even alone; where each could be, a smallest set
that cannot be spread together, found by dropping one team at a time. A cut was the first
idea, but it also holds teams that merely share a pool with the ones in the way.
*Alternative:* refuse when the heuristic gives up. It would tell the organizer that something
is impossible when it is not.

**D4. Improvement never leaves the spread.** `improve` skips a swap that would break the even
spread, as it skips one the wave constraint bars. `PoolFencer` gains `team: str | None = None`.
With no team the new code is never entered, which keeps the port exact.

**D5. The snapshot keeps the members' facts.** `floor_snapshot_entrants` gains a JSON column
`lineup`: per fielded member the key, name, club, nationality, HEMA Ratings id, rating and
rank, in lineup order. `participants` reads it, so a team draw is recomputed from its snapshot
as an individual one is. `members` stays, since the bracket and check-in read keys. Snapshots
taken before the migration have an empty `lineup` and read as they do today.

**D6. The planner's pool counts go through one function.** `DisciplineFacts` gains
`largest_team` (0 for an individual discipline). `structure.py` gets the function that filters
`pool_counts` to k ≥ `largest_team` and falls back to the unfiltered counts where nothing is
left. `variants._k_choices`, `_explain`, `sensitivity` and the "Počet skupin" options use it. A
pinned k is checked against the format alone: announcing a draw pins its count, and a lineup
that grew after the plan must not make that pin infeasible. The gate's pin (`pools`) was
stored but never read by the planner, and the plan's answer failed on it; it is now read as a
pinned k, ahead of one set by hand. Before anybody has entered, the options stay 1 to 16.

**D7. The warning is computed, not stored.** The pools answer carries `spread`: the pool count,
the largest drawn team and ⌈m/k⌉, or null where k is at least that team. A variant's metrics
carry the same per discipline. Nothing dismisses it, since it is a fact of the draw.

## Risks / Trade-offs

- [The spread pushes a fencer away from their snake position] → It is counted by the snake
  deviation as before, and rows 1 to 4 keep their windows unless wave bars force D3.
- [Fewer variants for a team discipline with a wide format range] → Intended. An organizer who
  wants fewer, larger pools narrows the format's range, and then gets them with the warning.
- [Lineups change between the plan and the close of check-in] → The draw follows the published
  plan's count and warns where it falls short. A new plan version offers more pools.

## Migration Plan

One additive migration after `floor_0016`. The downgrade drops the column.

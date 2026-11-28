## Context

An organizer survey (owner, 2026-11-28) showed the planner's pools to be right and its
elimination to be short. For a bracket of 64 on four pistes we plan 113 minutes, slack
included, and they plan 180. The engine's `ready_of` (`engine/schedule.py`) lets round r+1
start at the last end of round r, and the finals likewise. The minimum rest is applied only
before the first round and between disciplines. Its hint in Parametry ("…mezi koncem své
skupiny nebo zápasu a začátkem dalšího") already claims more than the engine does.

The default skeleton is built by `skeleton.default_day` and offered by
`setup.read_skeleton`. Its first segment is a literal `fixed=60`. Setup reads no roster
today. It gets a `setup.Tournament` of facts from the roster port.

This is a floor change. No import crosses the floor boundary: every module touched is in
`app.floor`, and the headcount is read through `app.floor.people`, as the planner's N is.

## Goals / Non-Goals

**Goals:**
- The planner leaves half the minimum rest between elimination rounds and the full rest
  before the finals, and nothing else changes in how it places activities.
- New formats start at 7 minutes per elimination bout.
- The default skeleton sizes weapon check by the day's headcount.
- The minimum rest's hint says where it applies.

**Non-Goals:**
- Aligning times to a grid. Dropped by the owner: the schedule stays one minute-precise
  version everywhere.
- Changing saved formats or stored skeletons, or re-planning plans already made.
- Rotating referees. That is a change of its own.
- A rolling bracket, where a round's bout starts as soon as its own two feeders have
  ended. Rounds stay whole.

## Decisions

**D1. The gaps hang on the round barrier.** `ready_of` already computes, for round r > 1,
the last end of round r − 1 on the same day. It adds `half = (rest + 1) // 2` there, or the
full `rest` where the template is a final (`final=True` marks the last round and the third
place bout). Round 1 keeps its full rest after the pools. A bracket of two, whose only round
is the final, therefore gets the full rest after the pools, as today. A bracket of four
gets the full rest between its semifinals and its final.
*Alternative:* per-bout readiness from the two feeders. It is more exact in early rounds
with many waves, but it changes the plan's shape (rounds would overlap), its block
boundaries and its tests, for no gain the survey asked for.

**D2. The gaps are part of the rest rule.** The engine reads `rest = 0` where `"rest"` is
lifted to explain an empty result. The half and the full gap are derived from that `rest`,
so lifting it lifts them. No new constant, no new `Params` field, no new Setup field.

**D3. Tails count the gaps.** A template's `tail` (the priority's longest-remaining-work
estimate) adds the gaps still ahead of it: the half gaps between the remaining rounds, and
the full gap before the finals where the finals are still ahead. Without that, a deep bracket
would look shorter than it plans, and its pools would lose priority to a shallow one's.
Both readiness and tails read one function, `schedule.round_gap(rest, final)`. The
skeleton equivalence test (design add-day-skeleton D9) patches it to 0, as it runs with no
slack, because its golden placements come from the gapless pre-skeleton scheduler.

**D4. Blocks are unaffected by default.** A referee block joins activities whose gap is at
most the format's pause between pools (default 10). A 5-minute gap between rounds still
joins, so an elimination on a piste remains one block. The finals are their own blocks
already (`final` differs). An organizer who sets the pause below 5 gets one block per round,
which the block rule already allows.

**D5. The format default is the only 6 that moves.** `_default_format` returns
`slot_elim_bout=7`. A stored `FloorFormat` row keeps its value. No migration rewrites it,
since it may have been typed by the organizer. Fixtures that hold 6 as data stay as they
are. Only tests that assert the default change.

**D6. Headcount is computed where the roster is, and passed in.** The skeleton endpoint
already has the tournament's roster (`datasheet.roster`). It computes the headcount and
passes it to `setup.read_skeleton`, which passes it to `skeleton.default_day`, so Setup
stays roster-free. The headcount is the union of person keys over the disciplines whose
items the offered day ticks. Those keys come from `people.entrants`, the same reading the
planner uses for N: an individual discipline's entrant keys, and a team discipline's
members. Withdrawn entries are already out, and after check-in closes it is the snapshot.
Only the one day offered with items (`with_items`) is counted, and every other offered day
gets 0 and so 45 minutes. A small helper in `app.floor.people` returns the key set, and
`planning._counts` may reuse it for its `who`.
*Alternative:* count the whole tournament for every day. Simpler, but a two-day tournament
would offer 60 minutes on a Sunday where nobody's items are listed yet.

**D7. The threshold is a module constant.** `skeleton.py` holds `CHECK_SMALL = 45`,
`CHECK_LARGE = 60` and `CHECK_HEADCOUNT = 40`: "at most 40" is small. They are not Setup
parameters. The default is a starting value, and the organizer edits the segment.

**D8. Hint text.** cs: "Nejkratší doba, kterou šermíř dostane mezi skupinami a eliminací,
mezi dvěma disciplínami a před finále. Mezi koly eliminace dostane polovinu." en: "The least
time a fencer gets between pools and elimination, between two disciplines and before the
finals. Between elimination rounds they get half of it." Both locales change together
(locale parity test).

## Risks / Trade-offs

- [The 64-on-4 case is still 16 minutes under the organizer's 180] → Accepted by the owner
  (7 minutes, not 8). The numbers are defaults and editable per discipline.
- [Plans already published look shorter than a re-plan would] → They stay as published.
  "Navrhnout varianty" or Přeplánovat (parked) use the new rule. Nothing is re-planned
  silently (`floor-plan`, Re-planning is asked for and never automatic).
- [A variant that fitted the day before may now overrun it] → It is reported as any
  overrun is, with the segment and the minutes. That is the point of the change.
- [The headcount at offer time differs from the day itself] → It is a default. The
  segment's length is the organizer's once stored.

## Migration Plan

No schema change and no data migration. Deploys with the code. Rollback is the code
revert. Saved formats and stored skeletons are not touched either way. On the local
database, ttt-test-2027's formats keep 6 minutes unless the owner changes them by hand.

## Open Questions

None. Referee rotation waits for its own change, with two owner answers outstanding: what a
changeover costs in the plan, and whether the elimination rotates per round.

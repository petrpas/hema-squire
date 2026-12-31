## Context

See proposal.md for the motivation. What shapes the approach:

- `newSegment` sets `fixed: 30`, and `withLane` keeps it. An empty lane is not stored: a
  segment without pistes and items is a ceremony, and saving refuses it without a length
  (`skeleton.py`, `_keeps_lanes`).
- The scheduler reads a segment's upper bound from `Segment.cap`, which is the fixed length or
  the maximum, and calls both `"max"`. A surplus under a fixed length is called `"min"`.
- The scheduler notes the first refused seat of a segment as `Short`. It is attached to every
  overrun of that segment, whether or not referees caused the overrun.
- `_explain` lifts the rules in order, rest and then officials, and stops at the first that
  gives a variant.

## Goals / Non-Goals

**Goals:**
- The explanation names only what would help if changed.

**Non-Goals:**
- The planner's search, the order of variants and what counts as feasible do not change.
- The shortage of places for shared fencers, which blocks publication, stays as it is.
- Skeletons already stored are not corrected.

## Decisions

### D1. The length follows the ceremony, not the lane

One pure function in `skeleton.ts` takes the segment before and after an edit of its lanes and
settles the length:
- from no piste and no item to some, with `fixed` equal to the ceremony's default: `fixed`,
  `min` and `max` become null;
- from some to none, with all three null: `fixed` becomes the default.

`SkeletonDetail` passes every lane edit and lane removal through it. `newSegment` and the
function share one constant for the 30 minutes.

*Clearing it in `withLane` was rejected.* The lane is still empty there, so the segment would be
a ceremony without a length, and saving would refuse it.

*Clearing any fixed length was rejected.* An organizer who typed 2 h before ticking the items
meant it. A typed 30 cannot be told from the default and is cleared too. The detail and the
timeline show that at once, and the skeleton is still a draft.

### D2. `"fixed"` is a bound of its own

`Bound` gains `"fixed"`. The scheduler uses it in place of `"max"` for the upper bound, and in
place of `"min"` for a surplus, where the segment has a fixed length. The column
`floor_plan_segments.bound` holds eight characters, so nothing migrates. Plans stored earlier
keep their word until they are planned again.

### D3. The answer carries the fixed length

`infeasible_json` adds `fixed`, the segment's fixed length in minutes, where the bound is
`"fixed"`, and null otherwise. It is read from the `Problem`. The minutes needed are the fixed
length plus the overrun, since the bound is then the segment's start plus that length.

*Reading the length from Kostra in the frontend was rejected.* Its draft may have changed since
the planner ran.

### D4. Referees are named by the counterfactual

`_explain` looks for a variant with officials lifted once, before it tries the rules. Where it
finds one, it schedules the same choices with officials counted and takes `Short` from that
outcome. It attaches it to the `rule` or `overrun` it returns. Where it finds none, there is no
`Short`. The `officials` rule reuses the same search.

- `Overrun.short` stays in the scheduler as the raw note. Only `_explain` decides what is told.
- The scheduler carries a refusal on to the segments after it. A segment that waited for a
  referee may still fit and only push a later one over, which itself lacks nobody.
- The least overrun's own `Short` is not used: its choices may not fit without referees either.
- Where lifting rest gives a variant and lifting officials does too, the rule named is still
  rest, with the referees' sentence after it. Either change helps.
- A discipline whose day cannot staff even one piste is refused before anything is placed
  (`Outcome.understaffed`), so there is no `Short` to take. The `officials` rule is then named
  alone, as today.
- With no officials in the problem, the lift is skipped. It would repeat the search just done.

No import crosses the floor boundary.

## Risks / Trade-offs

- [One more search where rest is the rule named] → It stops at the first variant found. Where
  no rule helps, the number of searches is as today, and with officials off it is one fewer.
- [The minutes needed count the referees there are, so more referees could lower them] → The
  figure is true for the Setup as it stands, which is what the organizer is looking at.

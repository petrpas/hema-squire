## Context

Two stages handle referees today.

- **The planner** (`engine/schedule.py`) knows per day three counts, `Referees(regular,
  reserve, main)`. `_Floor.officials_fit` checks that the referees needed by the pistes
  running at any moment stay within the day's regular count; a placement that fails
  opens the day's reserve count for the whole day (`open_refs`). Main referees only
  produce `main_warnings`.
- **The assignment** (`engine/officials.py`, inputs from `officiating.py`) runs after
  publication: `blocks()` cuts the published activities into blocks, `assign()` seats
  pins, then greedily by `_rank` + `_penalty`, then `_improve` swaps. A non-main in the
  main place is `NOT_MAIN`, a penalty, and `without_main` a warning. `_blocked` keeps a
  fencing official off every activity of a discipline they entered before its draw,
  and off their pool and every bout after it, even once they are out.

The owner's model of a referee is already what Setup stores: days, disciplines served
(regular or reserve), main or side, "Šermuje jako". What changes is who uses it and
one rule: the main place becomes hard.

Owner decisions (2026-11-22): R1a, R2a, R3a, R4 (mains cap the pistes), R4b (spare
mains), R5 (spread load simply, no alphabetical bias, no new axis), R6 (planned names
start the assignment; club is a bonus), R7 (aggregate Rozh./Hl. rows dropped).

## Goals / Non-Goals

**Goals:**
- A variant that is offered can be staffed by name.
- The planned names survive publication and the draw unless a hard rule breaks them.
- One ranking of referees, shared by planner and assignment.

**Non-Goals:**
- Club conflicts in the planner (it plans before the draw).
- Load or piste changes as a dominance axis.
- Optimal seating: the planner seats greedily within each placement; `_improve` still
  runs only in the assignment.
- Per-hour availability: a referee is available for whole days.

## Decisions

### D1. `Problem.officials` becomes named officials

`model.Referee` (frozen): `id`, `ordinal`, `days`, `serves: frozenset[int]`,
`reserve: frozenset[int]`, `main`, `fences: frozenset[int]`, `pool: tuple[tuple[int,
str], ...]` (discipline → drawn pool activity id, after its draw), `out: frozenset[int]`
(disciplines whose elimination they are out of). The day counts the variant metrics carry
("Referees that are not there") are derived from it in one helper, so `Referees`
leaves the problem.

*Alternative:* keep `Referees` and add names beside it. Rejected: two sources of the
same fact, and the counts would drift from who is actually seatable.

### D2. Seating happens inside placement, block by block

`_Floor` gains a bench: per official, their seats `(day, start, end, discipline, block
key, slot)`, and per open block on a piste its officials by slot. `snapshot`/`restore`
cover it, so the reserve-piste retry and the sensitivity runs undo seats with
placements.

When `place` tries an activity at a piste and start:
- **It extends the piste's open block** (same discipline and stage, gap ≤ the pause):
  every seated official must also be free and unblocked over the extension. If one is
  not, this start is refused. A later start, past the pause, opens a new block. So a
  planned block changes referees midway only at a handover (D4). It maps one-to-one
  onto `officials.blocks()` after publication, which splits at handovers (D6).
- **It opens a block:** every place is filled by `rank` over the officials that pass
  `hard_ok`. If any place stays empty the start is refused.

`officials_fit`, `open_refs` and `main_warnings` are deleted. "Referees cap the pistes"
and "Main referees cap the pistes" fall out of the seating.

*Alternative:* schedule first, then run `assign` and reject unstaffable variants.
Rejected: the planner would never move an activity to where it can be staffed. It
would only throw the variant away.

### D3. One ranking, in `engine/officials.py`

`rank(official, block, slot, seated_minutes, current) -> tuple` returns, in order:
reserve (R3a), main on a side place (R4b), not the block's current official, minutes
seated so far over all days (R5), ordinal. The planner uses it as is. The assignment's `_penalty`
puts it above club, load and piste change, and adds `PLANNED_LOST`, above `CLUB`, for
a place not held by its planned official. `_improve` therefore never trades a planned
seat for a club conflict (R6, "club is a bonus").

`hard_ok` gains `slot`: slot 0 requires `official.main`. `NOT_MAIN` and `without_main`
are removed.

**R5, as the owner put it (2026-11-22):** the greedy pass stays forward-only. For each
place it takes the free official with the least cumulative load so far, not the first
free one in order. The load is the minutes already seated, summed over every day. The
assignment's `_penalty` already sums load over all days, so the two agree. Ordinal is
only the last tie-break, so nobody is picked alphabetically.

### D4. Fencing referees: referee first, then fence, by handover

Owner (2026-11-22): a referee who fences referees the early waves and fences the last
one. Because a pool block spans every wave on its piste, this works only if the block
may change referees at a wave boundary (owner chose handover, option a).

- **During placement** a fencing referee R of D is not blocked by D's pools. They are
  seated like anyone else, so the incremental placement needs no knowledge of which
  wave is last.
- **When D's last pool template is placed** (D's pools may span segments), the waves
  are final (`variants.waves`). For each R, try waves from last to first. A wave w is
  chosen if every seat R holds overlapping a pool of wave w is on a D pool block, and
  some official passes `hard_ok` for the span from wave w's first pool on that piste
  to the block's end. The relief is picked by `rank`, and for slot 0 it must be a main
  referee. The handover is recorded as a split point, and the relief is seated on the
  bench. A seat on another discipline's block overlapping wave w rules w out.
- **No wave fits:** no handover, no fence wave. The variant reports a shortage and the
  draw places R without a wave constraint. After the draw R is blocked by their own
  pool, and the assignment re-run (D3) fills what that breaks.
- **This is a local repair, not backtracking.** It only adds reliefs on the bench and
  never moves an activity. It runs before the next segment's placement, so later
  placements see the reliefs as busy.
- **Two fenced disciplines with overlapping pools:** R counts in `problem.shared` for
  the pair, so the existing exclusion sets apply.
- **After the draw:** blocked by the pool they were drawn into (`Referee.pool`).
- **Elimination (R2a):** blocked over every D bout unless D ∈ `out`. `officiating`
  computes `out` from floor bracket results: a lost bout, or not seeded.

*Alternative:* fence in the first wave, with blocks never split. Rejected by the owner.
Without a handover, a fencing referee could referee almost none of their discipline's
pools, because every pool block spans every wave on its piste.

### D5. Fence waves go to the draw with the exclusion sets

`Variant` gains `fence_waves: tuple[(official, discipline, wave)]` and `handovers:
tuple[(piste, activity id, slot, from official, to official)]`. `pools.py` maps the official's `person_key` to
the roster entrant and adds a must-be-in-wave constraint beside the exclusion set's
must-not-be-in-wave one. The draw solver already treats these as hard placement
filters.

### D6. Storage: planned seats are a floor table

A new `floor_plan_seats` table: `plan_id`, `activity_id`, `slot`, `official_id`,
`reserve`, keyed by activity rather than block. `officials.blocks()` then splits a run
where the planned officials change between consecutive activities, which is exactly at
a handover, and nowhere else. Without planned seats it cuts blocks as today. It is written with the plan version and cascades with it. On publication,
`officiating.run` reads it as the starting seats (D3). Planned seats are not pins: the
organizer's pins stay in their own table and come first. Alembic migration; floor
tables only.

### D7. Plan tab

- **Segment detail:** the aggregate Rozh./Hl. rows go. A box lists officials by seated
  share of the span.
  The data comes per segment from the variant: `seated: tuple[(segment, official,
  minutes)]`.
- **Variant figures:** reserve referees called, highest load, fence waves.
- **Removed:** the "chybí hlavní rozhodčí" stretches and the Obsazení "bez hlavního"
  mark. An unfillable main place after publication is badged as any unfilled place is.

### D8. Sensitivity names main referees

The limit probe lifts the referee check in two steps: first the main-place rule, then
all seating. It names "hlavní rozhodčí" where lifting only the first rule already
helps.

### Floor boundary

No import crosses it. Everything is in `app.floor`. `officiating` gets fencing persons
through `app.floor.people` and `app.floor.roster`, as now, and elimination outcomes
from floor bracket tables. The engine stays standard library only.

## Risks / Trade-offs

- [Greedy seating can refuse a start that a different earlier seating would allow] →
  continuity and load keep seating close to what `assign` produces. A shortfall pushes
  the activity later rather than failing the variant. The sensitivity names referees
  when they are the limit.
- [Planning time grows: every placement attempt ranks officials] → officials are tens
  and activities hundreds, so this is O(officials) per attempt. Measure on the largest
  fixture; if needed, index the bench by day.
- [The relief for a handover is sought after placement and may not exist] → the
  fallback tries earlier waves, and a shortage is reported, never hidden. The pistes
  that run fewer waves than the last usually free a referee for the last wave.
- [Plans published before this change have no planned seats] → the assignment starts
  empty, as today.
- [A main referee withdrawn after publication leaves a main place unfilled] → it is
  stated and badged. Re-planning on the day reflows around it.

## Migration Plan

1. Alembic: create `floor_plan_seats`.
2. Deploy. Existing published plans keep their assignment. The next "Navrhnout" plans
   seats.
3. Rollback: drop the table. The old assignment code needs no seats.

## Open Questions

- None.

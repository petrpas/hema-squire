## Context

The planner places each activity at the earliest start any piste of its lane allows,
lowest piste first, and seats referees by one order (`officials.order`): regular before
reserve, side referee on a side place, least minutes so far, Setup order. The engine
marks a final and a third-place bout `final`; the skeleton item "finále" is the same set.
Blocks join consecutive bouts of a discipline and stage on a piste, so a semifinal and
the final on one piste form one block.

Owner decisions (2026-11-22, see proposal): F1a finals are final + third place; F2b a
final goes only on a finals piste; F3 per discipline "finálový"; F4a a finals referee's
minutes count twice. The owner is unsure ×2 is not too much; the effect wanted is a
referee used early who then gets a pause.

This change builds on `add-referee-planning` (implemented, not yet archived): its
requirements "Referees are seated while activities are placed" and "The assignment
starts from the plan" are not in the main specs yet, so this change adds requirements
rather than modifying those. Archive `add-referee-planning` first.

## Goals / Non-Goals

**Goals:** finals on the organizer's pistes; each discipline's finals referees on its
finals; those referees fresher at the finals than they would otherwise be.

**Non-Goals:** a guaranteed pause before the finals (F4b, declined for now); finals
pistes per discipline; semifinals as finals.

## Decisions

### D1. Storage: two booleans

`FloorPiste.finals` and `FloorOfficialDiscipline.finals`, both default false, in one
Alembic migration. "finálový" and "rezerva" are exclusive; Setup refuses both on one
row (`finals_reserve`). The API's `ServesIO` gains `finals: bool`; a piste's row gains
`finals: bool`.

*Alternative:* a role string on the discipline row (regular/finals/reserve). Cleaner,
but it migrates the existing `reserve` column and every reader for no behaviour gain.

### D2. Engine model

`Piste.finals: bool`; `Referee.finals: frozenset[int]` (disciplines), `serves` keeps
containing them, so a finals referee is a regular referee everywhere else. The
assignment's `Official` gains `finals` too, and `Block` gains `final: bool`.

### D3. Finals pistes: a filter in `pistes_for`

For a `final` template, `pistes_for` keeps only the finals pistes among the lane's
regular and reserve pistes when any is a finals piste. `earliest()` then waits on them as
on any busy piste. Where the lane holds none, the list is left whole, and, if the
tournament has a finals piste, `(discipline, segment)` is recorded as finals off a
finals piste.

*Alternative:* prefer finals pistes only among equal starts (F2a). Declined by the owner.

### D4. Ranking

`officials.order(reserve, main, slot, minutes, ordinal)` gains `finals_here: bool` and
`spared: bool`:

    (reserve, not finals_here, slot > 0 and main, minutes × (2 if spared else 1), ordinal)

`finals_here` is true for an official who is "finálový" for the discipline of a `final`
activity; `spared` for an official with any finals discipline. The factor is one module
constant, `FINALS_SPARE = 2`, so it can be tuned after a real tournament.

In the assignment, `_rank` adds `NOT_FINALS = 300_000` (below `RESERVE`, above
`MAIN_ON_SIDE`) for a non-finals official on a finals block, and the load term and
`_total` count a spared official's minutes twice.

### D5. Finals off a finals piste is a warning, not an error

A lane listing finals without a finals piste is how an organizer exempts a discipline's
finals (owner, 2026-11-22), so it is neither refused nor incomplete. The variant carries
`Metrics.finals_off: tuple[(discipline, segment)]`; `metrics_json` emits it with the
segment's name, and `VariantFigures` states it.

*Alternative:* an incomplete point of the skeleton. Declined by the owner: it would
forbid the exemption.

### D6. Block split at the finals

Both the planner's `_neighbours` and `officials.blocks()` join two activities only if
their `final` flags are equal. The planned blocks still map one-to-one onto published
ones.

### D7. Rest figures

After scheduling, for each finals referee and discipline: minutes of their seats ending
at or before the discipline's earliest `final` activity's start, and that start minus
the latest such seat's end (none where they have no seat before it). Carried in
`Metrics.finals_rest: tuple[(official, discipline, minutes, pause | None)]`, emitted in
`metrics_json`, shown in `VariantFigures`.

### Floor boundary

No import crosses it; all changes are in `app.floor`.

## Risks / Trade-offs

- [A hard finals piste lengthens the day where several finals queue on it] → the
  organizer chose this; the day's end and the sensitivity show the cost.
- [×2 may spare too much: a finals referee hardly used all day] → one constant; the
  rest figures show it per variant; revisit after a tournament.
- [Sparing raises everyone else's load] → the per-name load box shows it.

## Migration Plan

One Alembic migration adding two boolean columns with server default false. Existing
plans are unaffected until re-planned. Rollback drops the columns.

## Open Questions

None.

## Context

A pool's number does four jobs in `pools.py` today: it names the pool, orders it, stands for
its place in the snake (`engine.score` reads the index) and decides its wave
(`PoolConfig.wave_sizes` assumes pools sorted by wave). A whole-pool swap separates these. In a
trial draw of 40 fencers in 6 pools, exchanging pools 1 and 6 raised the snake part from 4 to
42 though no pool's composition changed.

Everything downstream reads the pool's row: the piste screen and the call list its piste, wave
and start; the sheet its number; officials and the fencer's program its `activity_id` and
members. Officials are assigned again at the announcement. So moving members between rows,
and leaving the rows alone, keeps all of it consistent.

No import crosses the floor boundary.

## Goals / Non-Goals

**Goals:**
- A pool's place (number, wave, piste, start, activity) and its fencers are separate things.
- Taking swaps back restores what was drawn, not a recomputation of it.

**Non-Goals:**
- Moving a pool into an empty cell. Places belong to the plan, so that is a re-plan.
- Changing an announced draw. Reopening it comes first, as today.
- The running and the closed views of `pools`.
- Planned lengths. The drawn sizes already differ from the planned order (39 of 60 simulated
  draws), so a swap adds no new kind of difference. The pool's head states its fencers and
  bouts instead.

## Decisions

**D1. `floor_pools.snake` holds the place in the snake, and travels with the fencers.** The
draw sets it to the solver's index. `_assignment` lists pools by `snake`, so `engine.score`
stays as it is and a whole-pool swap leaves the snake, club and nationality parts equal.
*Alternative:* derive it from the pool's first-row seed. `_repair_waves` may move a first-row
seed, and two could then meet in one pool.

**D2. `PoolConfig` takes each pool's wave.** `wave_sizes` becomes `waves`, one entry per pool,
because after D1 the solver's order no longer follows the waves. The port test builds its
config through the same field, and its expected pools do not change.

**D3. The number is the plan's ordinal.** `planned_pools` sorts by wave, start and ordinal as
numbers. The solver's order, and so the snake, comes from that sort. `FloorPool.number` is the
activity's ordinal, the one Rozvrh prints.

**D11. The planner numbers pools after placing them.** A pool is placed where a piste is free, so
its number at that moment says nothing of its wave, and sorting the ids as numbers still left the
waves out of order in 146 of 364 trial plans. `engine/numbering.py` therefore renumbers each
discipline's pools at the end by wave, start and piste, and the seats and handovers follow. Pools
that started or are pinned keep their number. A discipline keeps its numbers whole where an official
known to be drawn in a pool would end up refereeing over it.

**D4. A whole-pool swap exchanges members and `snake`.** `POST …/swap-pools {a, b}` takes two
pool numbers. Every member of both is checked with `barred` against the other's wave. The
refusal carries the names. First-row seeds move with their pool, since they stay its heads.

**D5. The draw stores itself as drawn.** `floor_draws.drawn` holds per pool its `snake` and
its members with their seeds, written by `make`. `previous_score` becomes `drawn_score`.
`POST …/reset` writes the layout and `drawn_score` back. The view carries `altered`,
true where the layout differs from `drawn`, so a swap undone by hand offers no reset.
*Alternative:* redraw from the stored seed. The plan's weights and another discipline's
check-in may have changed since, and the result would then be a different draw.

**D6. The view carries what a tile shows.** Each member gains `club`, `nationality`, `team`.
The refusals, waves and teammates, stay the server's and are stated after the try.

**D7. The marks are six hues in three line styles.** Values go to `tokens.css` as `--mark-1` to
`--mark-6`: blue, yellow, violet, green, red and teal, each less saturated than `--stamp` and at
least 3.1:1 on `--paper-raised`. A first set had an ochre beside a brown and no red (owner,
2026-12-30). Neighbours in the order also differ in style: mark i takes hue i mod 6 and style
(i mod 6 + i div 6) mod 3 of solid, dashed and double, which gives 18 distinct marks. Hues three
apart share a style, and the order puts there the pairs that stay furthest apart for red-green
color blindness. The mark is the tile's whole frame, since an underline was too faint (owner, 2026-12-30). The value
stays written in the tile, so the mark is never the only carrier.

**D8. View state is the browser's.** The switch, the highlight and the picked tile live in
`PoolsTab`, which the panel and the grid share, and start anew with each discipline. Nothing
is stored. The fifteen-second refresh keeps them.

**D9. Bold is weight 500.** The console allows nothing heavier (`design-system`).

**D10. Files.** `frontend/src/floor/pools/draw/`: the orchestrator, the grid, the pool, the
tile, the panel, and the mark assignment as a pure function with its own test.

## Risks / Trade-offs

- [Tall grid with many pistes] → A cell lays its tiles in two columns where its width allows,
  by a container query on the cell.
- [More than 18 shared values] → The largest groups get the marks and the panel says how many
  values are left unmarked.
- [Two organizers swap at once] → As today, each swap is checked against the stored draw.

## Migration Plan

One additive migration after `draw-teams-apart`'s: `floor_pools.snake`, `floor_draws.drawn`,
and `previous_score` renamed to `drawn_score`. Unannounced draws are deleted, since they have no
drawn layout to return to. Announced ones get `snake` from their number, and `drawn` and
`drawn_score` from their present pools and score.

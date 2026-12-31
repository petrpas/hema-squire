## Context

See proposal.md for the motivation. `variants.py` keeps the non-dominated plans by `_criteria`
and sorts them by `_order`. Neither reads `Metrics.shortage`. `planning.obstacles` counts the
shortage again from the stored exclusions, by a rule of its own.

Na Duel! 2026, all six feasible combinations (Sabre pools / Sword & Buckler pools):

| k | end | shortage | today | with this change |
|---|---|---|---|---|
| 8 / 5 | 18:48 | 24 | first, default | third, "nejde publikovat" |
| 8 / 4 | 19:11 | 14 | removed | removed by 8 / 5 |
| 7 / 5 | 19:23 | 0 | removed by 8 / 5 | first, default |
| 7 / 4 | 19:46 | 12 | removed | removed |
| 6 / 5 | 20:11 | 0 | second | second |
| 6 / 4 | 20:39 | 0 | removed | removed by 6 / 5 |

No import crosses the floor boundary.

## Goals / Non-Goals

**Goals:**
- What the planner puts first can be published, wherever any variant can.

**Non-Goals:**
- Changing what counts as a parallel wave, or how the draw reads it.
- Refusing to choose a variant with a shortage as the working version.

## Decisions

**D1. The dominance axis is whether there is a shortage, not how large it is.** `_criteria`
gains `int(shortage > 0)`. The gate refuses a shortage of 1 as it does one of 24, so the size
decides nothing. By size, 8 / 4 and 7 / 4 would return to the list: later than 8 / 5 and just
as unpublishable.
*Alternative:* drop every variant with a shortage. Rejected (owner, 2026-12-31): the variant
shows what the shared fencers cost.

**D2. The same yes or no leads the order.** `_order` starts with it, and the rest stays. An
order alone, without D1, would put 6 / 5 first and never show 7 / 5.

**D3. One function counts the shortage.** `variants.py` gets a public `shortages(exclusions)`
that answers each short pair with its missing places. `Metrics.shortage` is their sum, and
`planning.obstacles` calls it on the stored exclusions and names the pairs. The gate goes on
reading the stored version, so it does not depend on the roster of the moment.

**D4. A pair is judged on the sides that have a parallel wave.** The missing places are the
least among them. With both sides parallel either may keep the shared persons out, as now. With
one, its pools run beside the other's elimination alone. No draw of the other discipline moves
an elimination, so the gate's reading is the right one, and the figure's 0 is the error.

**D5. The console reads `metrics.shortage`.** The tab's note and the default mark come from it,
with no new field. The tab already has a line for "chybí rozhodčí", and a variant can have
both, so `PlanTabSpec.flag` becomes a list. The note uses the same class, `floor-missing`.

**D6. No default where none can be published.** The first variant's tab still opens. Marking it
"výchozí" would recommend what the gate refuses.

## Risks / Trade-offs

- [The default can end later than before] → the earlier variant stays in the list with its
  note, so the difference is in sight.
- [Above 2,000 combinations the planner fixes some pool counts beforehand, and a publishable
  variant may lie outside them] → unchanged here. The console already names the disciplines
  fixed.
- [With the shortage figure corrected by D4, some variants that read 0 will now read more] →
  the gate refused them already.

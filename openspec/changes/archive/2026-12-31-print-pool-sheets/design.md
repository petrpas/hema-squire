## Context

`sheets.pool_sheet` fills one of five templates by replacing `{{placeholders}}` in Typst source,
one pool per request. The bouts stand in the template as text, and `engine/pool_order.py` holds
the same order again for the bouts the announcement writes. The owner's new templates
(`backend/app/typst/templates/pools/`, untracked) change the order for 5, 6 and 7 and keep it
for 4 and 8. Taken over as they are, bout 3 on paper would not be bout 3 in the console.

Measured on the new templates with a long tournament name and a full heading: 6, 7 and 8 run
over to a second page. In a trial of the layout below, all fit one page:

| Fencers | Bouts | Bout row, templates | Bout row, trial |
|---|---|---|---|
| 6 | 15 | 9.5 mm | 10.4 mm |
| 7 | 21 | 7.4 mm | 7.7 mm |
| 8 | 28 | 6.4 mm | 5.9 mm |
| 9 | 36 | – | 4.7 mm on one page |
| 10 | 45 | – | 3.7 mm on one page |

No import crosses the floor boundary. `sheets.py` keeps reading the office's font files by path,
which it does today and which is not an import.

## Goals / Non-Goals

**Goals:**
- The paper and the console cannot disagree about a pool's bouts.
- One button gives everything the tables need.

**Non-Goals:**
- The code on the sheet and reading a photo of it (`read-sheet-photo`).
- The bracket's sheet, and the officials' prints.
- A replacement for the piste screen in the elimination.

## Decisions

**D1. One template, given data.** `floor/typst/pool_sheet.typ` takes JSON through `sys_inputs`,
as `table.typ` and the office's prints do, and draws one page or two per pool. Names stop being
Typst source, so `_escape` goes from this path. The five old floor templates go.
*Alternative:* keep five templates. Every change of the heading would be made five times, and
the code of `read-sheet-photo` is such a change.

**D2. The bouts come from the database.** The sheet prints the pool's `FloorBout` rows in
`ordinal` order, not an order of its own. `pool_order.TEMPLATES` takes the new order for 5, 6
and 7, and the announcement writes it. 3, 9 and 10 keep the circle method; at 9 and 10 it never
has a fencer in two bouts running.

**D3. Rows share the height that is left.** The heading and the score table have fixed heights,
and the bout table divides the rest, up to 11 mm a row. The page therefore cannot overflow,
however long the heading is. The heading's three lines are the tournament; the discipline with
"pool no."; the piste, start and target. Each shrinks to its width as names do.

**D4. 9 and 10 take two pages.** The scores stand on the first and the bouts on the second, both
with the heading. Under 5 mm a row cannot be written in by hand.

**D5. The heading leaves 20 × 20 mm at the top right.** Nothing is drawn there in this change.
The corner clears a clipboard's clip and the writing hand.

**D6. One endpoint for the lot.** `GET …/floor/pools/{discipline}/sheets` returns the PDF, and is
refused before the announcement. `…/sheets/{number}` and its button beside the pool stay, for a
sheet that was lost. Both use the same function. `no_template` stays for the bracket only.

**D7. The piste screen goes whole.** With no button leading to it, its keys would be live access
nobody can see or revoke. Removed: `ring.py`, `ring_router`, the three console routes,
`FloorRingKey`, the `piste` argument of `poolbouts.record` and `bracket.record` with its refusal
`not_this_piste`, `RingScreen`, `RingKeys`, their styles and texts. `floor.ring.piste`,
`floor.ring.record` and `floor.ring.correct` are used by the bracket, the plan and the public
program, so they move to keys of their own. Results already attributed to `ring:<piste>` keep
that text.

**D8. The pools for the wall go first** (owner, 2026-12-31). The list follows the owner's
`pools_roasters.typ` in three columns, two for up to four pools. The pools run along the rows,
not down the columns as in the model (owner, 2026-12-31). Its
lines are as tall as the page allows, 9 mm at most. Under 4.5 mm it goes on to another page,
which happens above 18 pools of 6 or 7. A single lost sheet prints without it.

**D9. Initials head the score columns** (owner, 2026-12-31): the first letters of the first and
the last name. Fencers who share them get up to four letters of the surname. What is still the
same gets a number, in the pool's order.

## Risks / Trade-offs

- [Sheets printed before this change list the old order] → Squire is not live yet. A draw
  already announced keeps the bouts it wrote, and its sheet prints those (D2).
- [A pool of 8 loses half a millimeter per row] → It is the price of the wider heading, and the
  template's own rows already overflowed.
- [Elimination bouts lose their phone entry] → The owner decided so. The console records them.

## Migration Plan

One migration drops `floor_ring_keys`. The downgrade creates the table empty. The change's
`.openspec.yaml` carries `retire_capabilities: true`; without it archiving refuses to remove the
last requirement of `floor-ring`.

The owner's five `pool_table_*.typ` in `backend/app/typst/templates/pools/` were the model for D1
and not under version control. They were removed with the owner's word (2026-12-31).

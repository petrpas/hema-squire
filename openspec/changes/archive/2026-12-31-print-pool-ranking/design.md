## Context

`typst/pool_results.typ` is the owner's template from `hema-agent`. It carries `{{placeholders}}`
and nothing calls it. The other pool prints take JSON through `sys.inputs` and share
`typst/layout.typ` (archived change `print-pool-sheets`, D1).

The ranking, the teams' order and the count of who advances are put together inside the
`floor_pools` endpoint, so a print cannot reach them without repeating that code.

A trial of the layout below, with long names and clubs and a line of who advances:

| Fencers | Pages | Row |
|---|---|---|
| 29 | 1 | 8 mm |
| 39 | 1 | 6.1 mm |
| 40 | 2 | 8 mm |
| 78 | 2 | 6.1 mm |
| 200 | 6 | 7 mm |

Several disciplines can seed their eliminations from one discipline's pools (`floor-setup`). The
order of each is computed in `bracket.seeded`, from the source's frozen ranking only, and is shown
nowhere before the source's pools close.

`print-floor-in-owner-face` is proposed beside this change. Whichever lands second gives this
print its face.

No import crosses the floor boundary. `sheets.py` keeps reading the office's font files by path,
as it does today.

## Goals / Non-Goals

**Goals:**
- The paper and the `ranking` tab cannot disagree about a place.
- A page taken from the wall still says what it is.
- Whoever fenced the pools finds on the wall every elimination their result counts for.

**Non-Goals:**
- Tables of the single pools. Those are on the signed paper sheets.
- A provisional ranking on paper, while bouts are still missing.
- The seed number that decides the last tie. The owner's template does not state it.
- PNG, CSV, and publishing the ranking.

## Decisions

**D1. One source for the tab and the print.** A new `floor/ranking.py` returns the ranking's
rows, who does not continue, the teams with their figures, and the count of who advances. The
`floor_pools` endpoint and the print both read it. The endpoint's answer does not change.
`bracket.seeded` takes the source's places as an argument, so the print can ask for a target's
order before the source's pools are closed, and the rules stay in one place.
*Alternative:* let the browser send its rows to be printed. The server would then print whatever
it is given.

**D2. Offered from "complete", not only from "closed"** (owner, 2026-12-31). The organizer can hang the ranking,
let fencers object, and close the pools after that. While a bout is missing the endpoint refuses
with `pools_incomplete`, the code closing already uses, and the button is not shown.
*Alternative:* only after closing. Every objection would then mean reopening the pools.

**D3. The owner's columns.** No., Fencer, Club, Wins as "4 / 5", Index as "+19 = 20 − 1". Wins of
bouts fenced state V/M without a column of its own. The words are English, as on the pool sheets.
The minus is U+2212, and a positive index carries a plus.

**D4. Rows between 6 and 8 mm.** The rows share the height of the page. Where 6 mm is not enough,
the ranking takes more pages and the pages share the rows evenly. The template splits the rows
itself, so the line of who advances always stays on the page of the fencer above it.

**D5. The heading is on every page**, with the tournament, the discipline and "pool results", and
a page number where there are more pages than one.

**D6. Teams start the print, members follow on a page of their own.** The teams' table has No.,
Team and Average. A second line under each team names the members it was computed from, each with
their place: "2 Jan Novák, 4 Eva Malá, 9 Petr Hora". Only this table carries the line of who
advances. The members' heading reads "pool results, team members".
*Alternative:* put the team in place of the club in the members' table. With shared pools the same
table lists people from no team, and people whose team is in another discipline. The club column
therefore stays everywhere, and the teams' table says who belongs where.

**D7. Shared pools print from their source.** `GET …/floor/pools/{discipline}/ranking.pdf` gives
the source's own ranking, then a section for each discipline that takes it over, in the order of
Setup, each on a page of its own:
- *a team target:* the teams' table of D6, with the places from the source's ranking. The members
  are not repeated, they stand in the source's ranking;
- *an individual target:* its own fencers, numbered anew, with their figures from the source and
  the target's own line of who advances.

Entrants the source does not place stand last, with dashes for the figures. The heading adds "from
the pools of <source>". The entrants are those the target's bracket would propose at that moment.
A target asked for directly is refused. Its tab links to the source, as it does today.
*Alternative:* a print of its own at each target. One set of pools would then need several
buttons on several tabs, and each target's tab shows no ranking that the paper could match.

**D8. The button stands in the panel beside the gate**, in a card of its own as "Vytisknout
skupiny" does. It uses `openPdf`.

## Risks / Trade-offs

- [A result corrected after printing leaves an old ranking on the wall] → The organizer prints
  again. Correcting is possible only until the pools close.
- [A target's check-in is still open when the source prints] → Its section lists the entrants
  known by then, and its order can change. The organizer prints again once check-in closes.
- [A very long club name gets small] → It is set smaller, never cut, as on the pool sheets. The
  place and the fencer's own name are what is looked for.
- [`openPdf` says nothing when the server refuses] → The button is shown only in the states the
  server accepts. A tab left open while someone reopens a result can still meet a refusal.
- [`reopen-announced-draw` modifies the same requirement of `floor-console`] → Whichever is
  archived second first takes over the other's text, or its delta would erase it.

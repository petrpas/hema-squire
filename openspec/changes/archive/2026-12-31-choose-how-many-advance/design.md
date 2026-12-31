## Context

`engine.structure.advancing(n, advance)` gives how many advance. Two callers go round it for teams:
`schedule.templates` passes no count, and `bracket.advance_count` returns every team that continues.
The ranking, its print and the proposal all read `advance_count`, so they follow it.

The format holds the count, `NULL` meaning "všichni". Closing the pools stores no count of its own:
the proposal reads the format, and only "Potvrdit postup" freezes the number.

`PoolsGate` states "Postupuje 16 z 24." as text in every state of the pools.

## Goals / Non-Goals

**Goals:**
- One number, whoever reads it.

**Non-Goals:**
- Re-planning when the count changes. Re-planning is asked for and never automatic (`floor-plan`).
- A warning that some teams will fence no team match. The panel already says how many of how many.
- A ranking on the screen for a discipline that takes over. It stays in the print and in the proposal
  of its bracket.

## Decisions

**D1. Teams go through `advancing`.** Both exceptions go. A present team that does not advance stands
below the bracket in the final standing, as an individual does.

**D2. The field writes the format.** The new route sets `FloorFormat.advance` of the discipline it
names and nothing else.
*Alternative:* a count of the draw's own, with the format as its default. The planner would have to
read it too, or a re-plan at noon would plan for the number from before the tournament. Two numbers
for one thing would then have to be explained in Setup.

**D3. What the field shows.** It shows how many will really advance, the smaller of the format's
number and of those who continue, as the text does today. Nothing is stored until the organizer
changes it, so "všichni" stays "všichni", and a number in Setup larger than the field stays too.

**D4. What is refused.** Below 2, above those who continue, and any change once the pools are closed.
The answer of the pools states how many continue, so the browser can say the bound. "z 24" keeps
counting everybody, those who do not continue included.

**D5. Disciplines that take over.** The answer of the source's pools lists each of them with its
count, its entrants and how many of them continue, computed as the print computes them, in the order
of the print. The same route sets their count, and the gate it asks about is the source's pools. A
discipline nobody is entered in is left out, as in the print.
*Alternative:* the field on the target's own `ranking`, which only links to the source. The organizer
would go through several tabs before printing one paper.

**D6. Saving.** Enter or leaving the field saves. A refresh does not touch a number being typed.
Closing the pools and printing first wait for the save, and do not go on when it is refused.
Otherwise the click that leaves the field could print the old line. That holds for every field in
the panel, since the print has all their lines.

**D7. Files.** The field is its own component in `ranking/`, one for each discipline. `RankingTab`
holds the typed numbers, because the gate and the print both need them.

**Imports across the floor boundary:** none new.

## Risks / Trade-offs

- [The count can still be changed in Setup after the pools are closed, and the printed line is then
  wrong] → It is so today. The proposal states the count before it is confirmed.
- [A Setup tab left open with the old number overwrites the new one when saved] → Setup saves the
  whole tab, as everywhere. The panel shows the number that holds.
- [The count and the published plan differ] → The rounds are matched from the final back
  (`fix-bracket-pistes-and-standing`). Bouts the plan does not have are without a piste until the
  organizer plans again.

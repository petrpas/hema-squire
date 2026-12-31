## Context

`floor_bracket_sheet` puts names together for one of four templates adopted from `hema-agent`, for
8, 16, 32 and 64. Names are pasted into the template's source. The newer prints
(`pool_results.typ`, `pool_sheet.typ`) take JSON and share `layout.typ`, whose `fit` sets a long line
smaller instead of cutting it.

`rework-floor-bracket-screen` gives the bracket as one list of matches, with numbers, sides, results
and the planned piste and start.

## Goals / Non-Goals

**Goals:**
- Paper and console draw the same bracket.
- One layout for every size.

**Non-Goals:**
- Choosing which pieces to print, or the size of a piece. The PDF viewer prints single pages.
- A code on the sheet for a photo.
- Dividing the bracket by the planned pistes.

## Decisions

**D1. Pages.** With P places, a bracket of up to 16 is one page. A larger one has P/16 pieces, each
the subtree of sixteen neighbouring first-round places, and then one page with the rounds that
follow: a bracket of 2, 4 or 8 whose first column waits for the pieces' winners.

| Bracket | Pieces | The last page |
|---|---|---|
| 2 to 16 | none | the whole bracket |
| 32 | 2, each ends with a finalist | final and third place |
| 64 | 4, each ends with a semifinalist | semifinals, final and third place |
| 128 | 8, each ends with a quarterfinalist | from the quarterfinals |

In a bracket of 32 the semifinals are the last bouts of the pieces, so the third-place bout on the
last page waits for the losers of both.
*Alternative:* leaving the last page out. The finals pistes would have no paper to write on.

**D2. One template, `bracket.typ`, taking JSON.** It draws a subtree of 2 to 16 places with a column
per round and a line for the winner. A page's rounds, headings, matches and labels are data, so the
template knows nothing of the division. `sheets.py` divides the list of matches, with the same
notion of a part as the console uses to move the focus. The four old templates and `NoTemplate` go.

**D3. The space on a page.** The winner's column is part of the width, which is what runs off the
page today. The height of a row is limited, so a bracket of 4 is not stretched over the whole page.
Names go through `fit`. A page of few places stands in the middle, with higher rows and larger names.

**D4. A bout on paper** is two lines, each with the name and, at its end, the score or room for the
pen. The seed is at the left end. The three share a baseline, also where `fit` has set the name smaller.
It has no number, no piste and no box for the score (owner, 2026-12-31, after seeing them printed): they
crowd the drawing, and a bout is found by its place and its names.

**D5. A bye** is not drawn at all, as in the console. The fencer starts in the second column, with the
seed there (owner, 2026-12-31).

**D6. Labels on a cut piece.** Each piece is headed with the tournament, "Elimination 2/4" and the
discipline, the page after them has "Finals" in the middle, and the point targets are at the foot
(owner, 2027-01-01). A piece's columns have the real rounds ("Round of 64"), and its last line says
where the winner goes ("Semifinal 1"). The slot on the last page names the piece ("Winner of 2/4") until it is known.

**D7. The seeding test** reads the order from the old templates. It keeps its lists as literals, since
they are the evidence that the order is the adopted one.

**Imports across the floor boundary:** none new.

## Risks / Trade-offs

- [A bracket of 128 takes nine pages, compiled at once] → One document with one template, as the pool
  sheets of a whole discipline are.
- [With few who advance, a piece is mostly byes] → It is printed all the same, so that every piste
  has a piece of the same shape.

## Context

`useDrawChoices` holds `highlight: Category | null`. `null` means both "no marks" and, since the
tile has one form only, "every line shown". The change needs these two apart.

No import crosses the floor boundary.

## Goals / Non-Goals

**Goals:**
- One choice, not a highlight and a separate density switch that could contradict each other.

**Non-Goals:**
- Remembering the choice. It stays the browser's and starts anew with each discipline
  (`rework-floor-draw-screen` D8).
- A denser grid: the columns, the gaps and the type sizes stay.
- The running and the closed views of `pools`.

## Decisions

**D1. The choice is one value of `"none" | "detail" | Category`.** It replaces `null`. The tile
gets the marks only for a `Category`, and leaves out its lower lines only for `"none"`.
*Alternative:* a "Zobrazit detail" checkbox beside the highlight. Highlighting a club needs the
club written out (`design-system`, The draw's marks), so the checkbox would have to be
overruled in three of its states.

**D2. "nic" is what the draw opens with.** It stays the first choice and the one preselected, so
the draw opens as an overview and details are one click away.

**D3. A compact tile is the same tile with one line.** Padding, frame and type stay, so the
picked frame and its padding need no second set of rules. The tile drops from two lines to one,
and from three in a team discipline.

**D4. A tile that can be picked is at least 44px tall below 768px.** One line comes to about
30px, under what `responsive-layout` asks of anything that can be activated. The height applies
to the tile as a button only, so a draw being read stays compact on a phone too.

## Risks / Trade-offs

- [Clubmates in one pool cannot be seen in "nic"] → The score in the panel still states the club
  and nationality penalties, and any other choice shows them on the tiles.
- [Turning swaps on makes tiles taller on a phone] → Accepted. On a wider screen nothing moves.

## Context

`GET …/floor/bracket/{discipline}` answers either a proposal, as first-round slots, or the
confirmed bracket, as slots and bouts. A bout exists only once both its fencers are known. The
browser would have to put the two together to draw a tree, and differently in each state.

`bracket.record` reads the winner from the outcomes, not from the scores, and the score columns
allow an empty value. Only `ResultIn` requires scores. Today the console tells an unrecorded bout by
its empty score, which stops working once scores are optional.

`_bout` changes the fencers of an unrecorded bout when an earlier result is corrected, and leaves
its `version` as it was.

`pool-results` already has drafts keyed by bout, the mark of an unusual score and the row's outline
icons.

## Goals / Non-Goals

**Goals:**
- One layout in every state, so confirming moves nothing on the screen.
- The keyboard alone is enough for ordinary results.

**Non-Goals:**
- A view for a projector or the public, and a bracket by pistes.
- A layout of its own for phones. The tree is worked on at a laptop, and elsewhere it scrolls.
- The bouts within a team match.
- Reading a photo of a paper bracket.
- Printing, which `print-bracket-by-sixteen` changes.

## Decisions

**D1. The backend answers one tree.** The answer holds `matches`, one for every bout of the bracket
in every state. Each has its round, position and number, whether it is the third place, its two
sides (key and seed, or the bout whose winner or loser it waits for), its planned piste and start,
and its result with the bout's id and version where there is one. A proposal answers the same list
without results. `slots` and `bouts` leave the answer.
- The number counts the bouts fenced in the round, as the plan and the paper do.
- A first-round pair with a bye is no match. Its fencer is a side of the second round.

*Alternative:* building the tree in the browser. The byes and the numbers would then be known in two
places.

**D2. Layout.** One CSS grid with a column per round. A match spans the rows of the matches that
feed it, so it stands between them with nothing measured in script. Connectors are borders of
pseudo-elements in `--hairline`. The tree scrolls sideways within itself and down with the page. The
third place stands in the final's column, under the final.

**D3. What a card shows.** A head with the number, the piste and the planned start, then two rows,
each with the seed, the name, the score and the arrow. States use weight, ink and rules, and no
further color:

| State | How it looks |
|---|---|
| waits for a fencer | hairline frame, "vítěz OF 3" in `--ink-faded` in place of the name |
| can be recorded | `--rule-strong` frame, fields and arrows |
| recorded | hairline frame, the winner at weight 500 with the arrow, the other in `--ink-faded` |

**D4. The arrow** is Tabler's outline chevron, a `RowAction` with the name "Postupuje <jméno>" and
`aria-pressed`. A filled triangle is ruled out by the design prohibitions. On a recorded match the
loser's arrow appears on hover and focus, and always where the pointer is coarse. It is out of the
Tab order (`tabIndex -1`), and Enter on equal scores moves the focus to it.
*Alternative:* clicking the name. It is too easy to do by accident (owner, 2026-12-31).

**D5. What is sent.** The elimination gets its own input: scores both present or both absent, 0 to
999, the two outcomes, the note and the version. The outcomes say who won, so a score against the
winner is accepted. A match not fenced is stored without scores.
- Enter takes the winner from the scores. Enter without a change does nothing.
- The arrow takes the winner from the row it stands on, and sends the scores typed so far, both or
  none. With only one typed, it asks for the other.

**D6. Recording answers the new tree.** `PUT` and `DELETE` return the same body as `GET`, so the
winner stands in the next round without waiting for the next poll, and the focus can move there.

**D7. Where Enter goes next.** Matches are ordered by part, then by round, then by number. A part is
a subtree of sixteen, the piece that is printed and cut, and the rounds after the parts are the last
one. After saving, the focus goes to the next match in this order, within the part and from its
beginning again, that can be recorded and is not. Only when the part has none does it go to another.
Tab follows the same order, from one score to the next.

**D8. Deleting a result.** `DELETE …/bracket/{discipline}/bouts/{bout}/result?version=` empties the
result, takes the winner out of the next round, deletes the unrecorded bout they stood in, and for a
semifinal the unrecorded third-place bout too. It is refused as a change of the winner is, while a
bout it fed has a result. The bracket is no longer closed if it was. The officials are assigned
again as after a bout, since whoever lost may fence again.

**D9. A bout whose fencers change gets a new version.** Otherwise a result typed for A and B would be
accepted after B was replaced by C.

**D10. The cap** is one constant in `engine/structure.py`, applied in `advancing`, which the planner
and the bracket share. Teams go through it too, since
`choose-how-many-advance`. `FormatIn.advance` refuses more, and so does the field on `ranking`. The ranking's line
and "Postupuje 128 z 140." follow from the count they already show.

**D11. Drafts** follow `pool-results`: kept over a refresh and dropped once stale. The parts both
need move to a shared module; the rule that turns a draft into a result stays with each, because
they differ.

**D12. Files.** `bracket/` holds the orchestrator, the tree, the card, the side's row, the gate and
the progress in the panel, one component a file.

**Imports across the floor boundary:** none new.

## Risks / Trade-offs

- [A bracket of 128 has 127 cards, each with fields] → Cards that wait for a fencer have none, so at
  most 64 have fields at a time. It is checked by eye on a full bracket.
- [In a deep bracket the later rounds stand far below the top] → The focus scrolls to the match, and
  the panel's missing bouts lead to theirs.
- [A result typed and not saved is lost on leaving the tab] → The card is marked as unsaved, as a
  bout on `pool-results` is.

## Context

`ranking.overall` puts together the ranking, the marks, the teams' order and the count of who
advances, for the `floor_pools` answer and for the print. It ranks everyone in the draw. Who has
finished is worked out only in the browser (`finishedFencers`, `finishedTeams` in
`pools/progress.ts`), and serves only to set names in a heavier weight.

A team's figure is computed on the server from the places of its best k members, k being the
smallest team size. A member who has fenced one bout and won it has a place, and can be among them.

"Nepokračuje" is set in the ranking's row and nowhere else. Its usual holder is an injured fencer
with bouts missing, who is exactly the one the new rule leaves out.

No import crosses the floor boundary.

## Goals / Non-Goals

**Goals:**
- A place in the teams' table is the same number the members' table shows.
- Nobody disappears for good: complete pools list everyone.

**Non-Goals:**
- The print, which is offered only once everyone is listed.
- The figures in `pool-results`, which follow the typed scores of one pool.
- A switch between the finished and everyone.

## Decisions

**D1. The server decides who is listed.** `ranking.overall` keeps in the ranking only those of
whom no bout is waited for, and derives the places from that shorter list. `bracket.team_order`
then needs no change: it already leaves out a team with fewer than k placed members, which is the
rule asked for. Teams' averages come out of the same places the members' table numbers.
*Alternative:* filter the rows in the browser. The averages would still count unfinished members,
and the places would either have gaps or disagree with the averages.

**D2. Listed means that nothing of theirs is waited for.** That is a fencer with every bout
recorded, a missing bout against somebody who does not continue aside, or a fencer who does not
continue themselves. This is the test that `poolbouts.state` makes for "complete", applied per
fencer, so the two share `_waits`. It follows that in complete pools everyone is listed, and that
the print, the gate and the frozen ranking see what they see today.
*Alternative:* leave out a marked fencer with bouts missing, as the heavier weight does today. The
count would then stop at 11/12 in complete pools, and the mark could not be taken back in the row.

**D3. The answer gains `waiting`.** It holds the keys of the fencers not listed, and in a team
discipline the keys of its teams not listed: `{"fencers": [...], "teams": [...]}`. A team is
counted if it would be listed with everyone finished. `standings.ranking` and `teams` keep their
shape and hold the listed rows only. The browser counts listed + waiting for the total, in the
headings and in "Postupuje 16 z 29". `advance` is still computed from everyone who continues, not
from the listed.

**D4. The count stands in the heading row.** `.rail-card-heading` already sets a heading and
something at the right edge on one line, and `.rail-count` is its muted figure. The visible text
is "3/12"; assistive technology reads "Odšermováno: 3 z 12". It stays at 12/12 when complete.

**D5. Who is still fencing stands under the table, closed.** A button "Ještě šermují (9)" with
`aria-expanded` opens the names in alphabetical order, each with the same `RowAction` for
"Nepokračuje". No place and no figures are given. The teams' table has the same list for its
teams. With nobody waiting there is no button. After marking, the fencer moves to the table.
*Alternatives:* mark in `pool-results`, but each tab does one job and marking belongs to
`ranking`; or a choice in the operations panel, but the mark acts on one row, not on the tab.

**D6. The heavier weight goes away.** Everyone listed has finished, so it would tell nothing.
`finishedFencers`, `finishedTeams` and `.floor-finished` are deleted. "nepokračuje" stays in words.

**D7. An empty table is a sentence.** Before anyone has finished, the card states "Zatím nemá
nikdo odšermováno." in place of the table, with 0/12 in its heading.

## Risks / Trade-offs

- [A listed place still moves as others finish] → The line that says the ranking is provisional
  and names the incomplete pools stays.
- [A pool's sheet is entered whole, so the list grows by whole pools and early places compare few
  pools] → The count beside the heading says how much of the discipline the order covers.
- [The organizer looks for an injured fencer and does not see them] → The list under the table
  names how many are still fencing and is one click away.

## REMOVED Requirements

### Requirement: The ranking has a tab of its own
**Reason**: The ranking no longer lists everyone, nor sets the finished apart by weight. "The ranking tab lists who has finished" replaces it and keeps the rest.
**Migration**: None. No stored data changes, and complete pools show the ranking they showed before.

## ADDED Requirements

### Requirement: The ranking tab lists who has finished
`ranking` SHALL show the discipline's overall ranking across its pools, computed from the
results recorded so far.

**While results are missing,** it SHALL say that the ranking is provisional and name the pools
that are not complete.

**Who advances.** Once the pools are complete, a line SHALL stand under the last entrant who
advances by the format's count. Everyone below it is shown too. How many advance, and of how
many, SHALL always count the whole discipline, not only the listed.

**Who is listed.** The ranking SHALL list only those whose result is settled (owner, 2026-12-31):
- **a fencer** once every bout of theirs is recorded. A missing bout against somebody who does
  not continue is not theirs to fence. Whoever does not continue themselves is listed at once,
  below everyone who continues;
- **a team** once at least as many of its members are listed as a team has to have.

Places SHALL be numbered among the listed fencers, and a team's figure SHALL be computed from
those places. Once the pools are complete, everyone is listed.

**The count.** Opposite the heading of each table, at the right edge, SHALL stand how many are
listed of how many in the discipline, as "3/12".

**Who is still fencing.** Under each table SHALL stand how many are not listed yet. Their names
are shown only when the organizer opens them, without a place or figures. With nobody listed, the
tab SHALL say so in place of the table.

**A team discipline** SHALL show two tables:
- first the teams, in the order that seeds the bracket (`floor-bracket`, Team disciplines
  eliminate teams), each with its figure and the places it was computed from. The line of
  who advances belongs to this table;
- below it the members' ranking.

#### Scenario: A provisional ranking
- **WHEN** seven of Sabre's nine pools are complete
- **THEN** `ranking` shows the order of those who have finished, says that it is provisional, and names the two pools

#### Scenario: Only the finished are listed
- **WHEN** team sizes are 3–5, three of Draci's four members have fenced all their bouts and two of Vlci's three have
- **THEN** the teams' table lists Draci alone with the count 1/2, and the members' table lists those five with the count 5/7

#### Scenario: One victory does not lead
- **WHEN** a fencer has won the only bout they have fenced and four of theirs are missing
- **THEN** they have no place in `ranking`, and the best of those who have finished is 1st

#### Scenario: A team's places are those shown
- **WHEN** Draci have three finished members, and a fourth still fencing who has won every bout so far
- **THEN** Draci's figure is the average of the places the members' table shows for the three

#### Scenario: Complete pools list everyone
- **WHEN** the last awaited bout of a discipline of 29 is recorded, and one of the 29 does not continue and has bouts missing
- **THEN** `ranking` lists all 29 with the count 29/29, and nobody is stated as still fencing

#### Scenario: Nobody has finished yet
- **WHEN** Sabre's draw of 12 is announced and no bout is recorded
- **THEN** `ranking` says that nobody has finished yet, with the count 0/12

#### Scenario: Teams come first
- **WHEN** the organizer opens `ranking` at Longsword Teams, team sizes are 3–5, and Draci's best three members are placed 2, 4 and 9
- **THEN** the first table states Draci with the figure 5.0 and the places 2, 4 and 9, and the members' ranking stands below the teams

## MODIFIED Requirements

### Requirement: An entrant may be marked as not continuing
On `ranking`, the organizer SHALL be able to mark an entrant as "Nepokračuje", and to take the
mark back, from the announcement until the pools are closed. In a team discipline both a member
and a team can be marked. Whoever is still fencing SHALL be marked among those not listed
yet (The ranking tab lists who has finished).

**What the mark does.**
- **Their results stay.** Bouts already recorded count for both fencers.
- **Their missing bouts** no longer wait for a result, count for nobody, and do not hold back
  closing. A result that arrives late can still be recorded.
- **Their place.** They are listed at once, whatever bouts they miss, and ranked below
  everyone who continues. Several marked are ordered among themselves by the criteria.
- **Advancing.** They do not advance, and the next in the ranking takes their place.

Marking a team does not mark its members, and leaves their pool bouts as they are.

**How long it lasts.** Taking the mark back restores what stood before it. Reopening the pools
keeps the marks. Reopening the draw discards them.

#### Scenario: Injured after two victories
- **WHEN** a fencer wins two bouts, is injured, and is marked as "Nepokračuje"
- **THEN** both victories count against their opponents, the fencer is ranked below everyone who continues, and their remaining bouts do not hold back closing

#### Scenario: Marked while still fencing
- **WHEN** an injured fencer with two bouts missing is not listed yet, and the organizer opens those still fencing and marks them as "Nepokračuje"
- **THEN** they move to the ranking, below everyone who continues, and the count grows by one

#### Scenario: The next one advances
- **WHEN** 16 advance and the fencer ranked 5th is marked as "Nepokračuje"
- **THEN** the fencer who was 17th is 16th and advances

#### Scenario: The mark is taken back
- **WHEN** the organizer takes the mark back before closing
- **THEN** their bouts without a result wait for one again. With none missing they return to the place their results give, otherwise to those still fencing

#### Scenario: Closed pools keep their marks
- **WHEN** the pools are closed
- **THEN** no mark can be added or taken back until they are reopened

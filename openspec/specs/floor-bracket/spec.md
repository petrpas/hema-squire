# floor-bracket Specification

## Purpose
TBD - created by archiving change add-floor-bracket. Update Purpose after archive.

## Requirements

### Requirement: The bracket is seeded from the closed pool ranking
Once a discipline's pools are closed (`floor-pools`), the `bracket` tab SHALL propose the
seeded bracket:
- **Who advances.** The top A of the closed pool ranking among those who continue
  (`floor-pools`, An entrant may be marked as not continuing), where A is the format's
  advancing count. With "all", every ranked entrant who continues advances.
- **At most 128.** No more than 128 SHALL advance, persons or teams. Where more continue and the
  format says "all", the first 128 advance.
- **Size.** The bracket's size P is the least power of two ≥ A.
- **Placement.** Seeds are placed in the standard bracket order, the order of the
  adopted `hema-agent` elimination templates. Seeds 1 and 2 can meet only in the final,
  and seeds 1–4 only from the semifinals.
- **Byes.** The top P − A seeds receive byes in the first round.

#### Scenario: Twenty advance into thirty-two
- **WHEN** 20 advance
- **THEN** the bracket has 32 places, seeds 1–12 have first-round byes, and seed 1 and seed 2 are in opposite halves

#### Scenario: A marked fencer leaves their place to the next
- **WHEN** the format advances 16, and one of the 29 ranked fencers is marked as not continuing
- **THEN** the bracket holds the first 16 of the 28 who continue

#### Scenario: More than the largest bracket
- **WHEN** the format says "všichni" and 140 ranked fencers continue
- **THEN** the first 128 advance, and closing the pools states 128 of 140 before it is confirmed

### Requirement: Confirming the advancement is a gate
"Potvrdit postup" SHALL freeze the seeded bracket.

**Requirements.** It requires the discipline's pools to be closed.

**Before confirming,** it SHALL state how many advance and into how many places.

**Reopening** is refused while any bout of the bracket has a result.

**Refusals.** A refused confirmation or reopening SHALL be stated in words where it was asked for.

#### Scenario: The bracket waits for the pools
- **WHEN** the organizer opens Sabre's bracket while Sabre's pools are complete but not closed
- **THEN** the tab states that the pools must be closed first, and links to `ranking` at Sabre

#### Scenario: A refusal is said
- **WHEN** two organizers have the proposal open, one confirms it, and then the other does
- **THEN** the other is told that the advancement is already confirmed, and sees the confirmed bracket

#### Scenario: A result recorded by mistake does not lock the bracket
- **WHEN** the only recorded result of a bracket is deleted
- **THEN** the advancement can be reopened

### Requirement: The bracket is drawn as a tree
The `bracket` tab SHALL draw the whole bracket as a tree, with a column for each round and every bout
between the two that feed it. It SHALL be laid out the same as a proposal, while it runs and once it
is closed.

**What a bout states.**
- its number within its round, the same as in the plan;
- its piste and planned start, where a schedule is planned;
- its two sides, each with the seed and the name, and the score where there is one.

**A side not known yet** SHALL name the bout it waits for, as in "vítěz OF 3".

**Byes** are not drawn. A fencer with a bye SHALL stand in the second round from the start.

**The third-place bout** stands under the final.

**Telling bouts apart.** A bout that waits for a fencer, one that can be recorded and one that is
recorded SHALL look different, and so SHALL the winner of a recorded bout and the other side. It is
never told by color alone.

**Width.** Where the tree is wider than the work, it scrolls sideways within itself and the page does
not.

#### Scenario: The tree from the start
- **WHEN** a bracket of 16 is confirmed and nothing is recorded
- **THEN** all fifteen bouts and the third-place bout are drawn, and quarterfinal 2 names round of 16 bouts 3 and 4 as those it waits for

#### Scenario: Twenty in a bracket of thirty-two
- **WHEN** 20 advance
- **THEN** the first column has 4 bouts, and seeds 1 to 12 stand in the second

#### Scenario: Confirming moves nothing
- **WHEN** the organizer confirms the advancement
- **THEN** every fencer stands where the proposal had them, and the bouts with two fencers can be recorded

### Requirement: Results are typed into the tree
A bout whose two sides are known SHALL be recorded in its place in the tree, in any order of bouts.
Its winner SHALL stand in the next round as soon as it is saved.

**By the score.** With two different scores typed, Enter SHALL save the bout with the higher score as
the winner.

**By the arrow.** Each side has a small arrow that points to the next round. It SHALL save the bout
with that side as the winner, with the scores typed or without any. The name itself does nothing when
clicked. After saving, the winner's arrow stays as the mark of who advanced, and the other side's is
offered for a correction.

**What does not save.**
- Enter with equal scores moves to the arrows, so that the winner is chosen.
- One score alone asks for the other.

**The next bout.** After saving with Enter, the entry SHALL go on to the next bout that can be
recorded in the same part of sixteen, as it is on paper, and to another part only when this one has
none.

**Tab order.** The Tab key SHALL go from score to score. The arrows, the choice of who did not turn
up, the note and deleting are not among its stops.

**Exceptions.** Each bout offers a side that did not turn up, with its note, and deleting its result.

**Unusual scores.** Where an individual discipline's format states a point target for the elimination
or the final, a bout that ended otherwise SHALL have the mark that pool bouts have (`floor-pools`,
Results are entered one pool at a time). A team match SHALL NOT be marked for its target, since it is
commonly over before the target is reached. In every discipline, a bout whose winner has no more
points than the other side SHALL have the mark. The mark never keeps a result from being saved.

**Refreshing.** A refresh SHALL NOT change a bout being typed. A bout typed and not saved is marked as
unsaved.

**Refusals.** A refused result SHALL be stated at its bout.

#### Scenario: Scores and Enter
- **WHEN** the organizer types 7 and 4 in round of 16 bout 2 and presses Enter
- **THEN** the first side stands in quarterfinal 1, and the entry goes on to round of 16 bout 3

#### Scenario: Only the winner is known
- **WHEN** the organizer chooses the arrow at a fencer with no score typed
- **THEN** the fencer advances, and the bout shows no score

#### Scenario: Equal scores
- **WHEN** the organizer types 5 and 5 and presses Enter
- **THEN** nothing is saved, the arrows are focused, and choosing one saves 5:5 with that side advancing

#### Scenario: A team match under its target
- **WHEN** a team match to 35 is recorded 28:21
- **THEN** it has no mark

#### Scenario: A click on the name
- **WHEN** the organizer clicks a fencer's name
- **THEN** nothing is recorded

#### Scenario: One piece of paper is copied
- **WHEN** a bracket of 64 runs, and the organizer has saved the last bout of the round of 64 in the second part of sixteen
- **THEN** the entry goes on to the round of 32 in the second part, not to the third part

#### Scenario: Results come in any order
- **WHEN** the first part of sixteen is recorded up to its semifinalist and the third part has no result
- **THEN** the semifinalist stands in the semifinal, and the third part can be recorded as before

### Requirement: The panel says what the final standing waits for
While a bracket is confirmed, the operations panel of `bracket` SHALL state how many of its bouts are
recorded and of how many, for the whole bracket and for each round.

**What is missing.** Where at most four bouts of the whole bracket wait for a result, the panel SHALL
name them. A name leads to its bout in the tree.

**Closed.** Once the bracket is closed, the panel SHALL say so and link to `results` at the
discipline.

#### Scenario: One quarterfinal is missing
- **WHEN** a bracket of 16 with a third-place bout has every bout recorded but quarterfinal 3, semifinal 2, the final and the third-place bout
- **THEN** the panel states 12 of 16 and names the four

#### Scenario: On to the results
- **WHEN** the last bout of Sabre's bracket is recorded
- **THEN** the panel states that the bracket is closed and links to `results` at Sabre

### Requirement: Elimination bouts advance their winner
An elimination bout SHALL be recorded with its winner. The score is optional.

- **A winner is required.** A Draw outcome is refused.
- **The score.** It is recorded for both sides or for neither, each a whole number from 0 to 999. A
  bout without a score SHALL count in the bracket and in the final standing as any other.
- **A score against the winner.** The winner may have fewer points than the other side, or the same,
  as after an injury or a disqualification. Such a bout SHALL be recorded as stated.
- **Walkovers.** A bout one side does not fence is recorded with outcome "No" for that
  side, a note and no score. The other side advances.
- **Advancing.** Recording a bout SHALL place its winner in their slot of the next
  round.
- **Corrections.** Correcting a bout that changes its winner SHALL be refused while a bout it fed
  has a result: the next round's, or the third-place bout after a semifinal. The refusal names that
  bout. A correction that keeps the winner, such as adding the score, SHALL be accepted at any time.
- **Deleting.** A recorded result can be deleted under the same condition as its winner can be
  changed. The bout then waits for its result again, and its winner leaves the next round.
- **Two organizers.** A result for a bout that someone else changed meanwhile SHALL be refused, also
  where the change was who fences in it.

#### Scenario: A winner advances
- **WHEN** seed 5 beats seed 12 in the round of 16
- **THEN** seed 5 appears in the quarterfinal slot that bout feeds

#### Scenario: A winner without a score
- **WHEN** the organizer records seed 5 as the winner over seed 12 and states no score
- **THEN** seed 5 advances, and the bout is recorded with no score

#### Scenario: The score comes later
- **WHEN** a quarterfinal was recorded without a score, its semifinal has a result, and the organizer adds 7:4 for the same winner
- **THEN** the score is recorded and the semifinal stays as it is

#### Scenario: The leader cannot go on
- **WHEN** a fencer leads 5:3, is injured, and the other is recorded as the winner
- **THEN** the bout is recorded 5:3 with the other fencer advancing

#### Scenario: A correction that would orphan a later result is refused
- **WHEN** the organizer changes the winner of a quarterfinal whose semifinal is already recorded
- **THEN** the correction is refused, naming the semifinal

#### Scenario: A result is deleted
- **WHEN** the organizer deletes the result of a quarterfinal whose semifinal has none
- **THEN** the quarterfinal waits for its result, and its slot in the semifinal waits for its winner

#### Scenario: The opponent changed meanwhile
- **WHEN** one organizer types the result of a semifinal between A and B, and another corrects the quarterfinal so that C is there instead of B
- **THEN** the typed result is refused, and the semifinal shows A and C

### Requirement: The third place and the end of the bracket
Where the format asks for a third-place bout, the two semifinal losers SHALL meet in it.

**Closing.** The bracket closes when its final, and its third-place bout where there is
one, are recorded.

**States.** The `bracket` tab and the Pavouk column of `today` SHALL state "čeká",
"nasazen", "běží" and "uzavřen".

#### Scenario: The bracket closes after the final
- **WHEN** the final and the third-place bout are recorded
- **THEN** the Pavouk cell reads "uzavřen"

### Requirement: Team disciplines eliminate teams
In a team discipline, the bracket's entrants SHALL be teams. The first A of the present teams that
continue advance, where A is the format's advancing count, or all of them where the format says
"all". Their order is the one `ranking` shows (`floor-pools`).

**Team seeding** (owner decision 2026-11-16). A team's seeding figure is the average
overall pool place of its best k members, where the discipline's team size bounds are
k–l. Members who did not fence in the pools do not count. A
member marked as not continuing counts with the place the ranking gives them, below
everyone who continues. A lower figure seeds higher.
A tie is broken by the team's best single member place.

**A team short of k** placed members cannot happen in the bracket: a team is present
only with at least k arrived lineup members (`floor-checkin`).

**Team matches.** A team match is recorded as one result with each team's final score.
A draw is refused, as in any elimination bout.

#### Scenario: Teams seeded by their best members
- **WHEN** team sizes are 3–5, team Draci's five members placed 2, 4, 9, 20 and 31 and team Vlci's three placed 3, 5 and 6
- **THEN** Draci's figure is 5.0 (2, 4, 9) and Vlci's 4.67, so Vlci are seeded above Draci

#### Scenario: A team match result
- **WHEN** team Draci beats team Vlci 45:38
- **THEN** Draci advance and the match is recorded with both scores

#### Scenario: Not every team advances
- **WHEN** 18 teams continue and the format says that the first 16 advance
- **THEN** the bracket has 16 places and no byes, and the teams ranked 17th and 18th are not in it

#### Scenario: Every team advances
- **WHEN** 18 teams continue and the format says "všichni"
- **THEN** all 18 are in the bracket, which has 32 places

### Requirement: Brackets print and report progress
The bracket SHALL print as one PDF, as recorded so far, for every size from 2 to 128.

**Pages.** Every page is one A4, whatever the length of the tournament's, the discipline's and the
entrants' names.
- **Up to 16 places:** the whole bracket is one page, with the third-place bout where there is one.
- **More than 16:** each sixteen neighbouring places of the first round are one page, up to the bout
  that leaves one of them. One more page holds the rounds that follow, with the third-place bout.

**What a page states.**
- the tournament and the discipline;
- which part it is and of how many, where there are parts;
- its rounds by their real names, so the first round of 64 is headed as such on every part;
- where the winner of the part goes on;
- on the page after the parts, which part each entrant of its first round comes from until they are
  known. The third-place bout states nothing of the kind.

**A bout** SHALL have its two sides, each on a line, with room for the score at the end of it. A
recorded winner stands in the next round, and a recorded score in its place. A bout recorded without a
score leaves the room empty. The sheet states neither the bout's number nor its piste.

**Seeds.** The seed SHALL stand at the left end of the line where its entrant first stands. The seed,
the name and the score on one line are level.

**Byes** are not drawn: neither the entrant nor the lines of the first round. The entrant starts in the
second round.

**Rounds.** Each round's name SHALL be centred over its column, and the third-place bout is headed as
such.

**Points** stand at the foot of every page.
- **An individual discipline's sheet** states the elimination bout point target, and the final's,
  where the format states one.
- **A team discipline's sheet** states the points per bout and the match total.

**Heading.** The heading SHALL be one line: the tournament at the left, "Elimination" with the part in
the middle, or "Finals" on the page after the parts, and the discipline at the right. What is too long
is set smaller, never cut off. The same holds for every name.

**Language.** The sheet's own words are English.

**Progress.** Bout start and end moments SHALL be reported to the planner, as the pools
report theirs.

#### Scenario: A printed bracket shows results so far
- **WHEN** the organizer prints Sabre's bracket after the quarterfinals
- **THEN** the PDF shows the quarterfinal winners in the semifinal slots, and the quarterfinals' scores

#### Scenario: Sixty-four on four pistes
- **WHEN** a bracket of 64 is printed
- **THEN** the PDF has five pages: four parts of sixteen, each ending with a semifinalist, and one page with the semifinals, the final and the third-place bout

#### Scenario: Thirty-two
- **WHEN** a bracket of 32 with a third-place bout is printed
- **THEN** the PDF has three pages: two parts, each ending with a finalist, and one page with the final and the third-place bout

#### Scenario: Four teams
- **WHEN** a bracket of four teams is printed
- **THEN** it is one page with two semifinals, the final and the third-place bout

#### Scenario: A part cut out
- **WHEN** the second part of a bracket of 64 lies alone on a piste
- **THEN** it states the discipline, that it is part 2 of 4, that its first round is the round of 64, and that its winner goes to semifinal 1

#### Scenario: Byes leave the first round empty
- **WHEN** a bracket of 32 with 20 entrants is printed
- **THEN** the first column of the parts has 4 bouts and nothing else, and seeds 1 to 12 stand in the second

#### Scenario: Results reach every part
- **WHEN** a bracket of 64 is printed after the first two parts have their semifinalists
- **THEN** both parts show every winner, and the last page has the two semifinalists in semifinal 1

#### Scenario: A winner without a score
- **WHEN** a bout was recorded without a score and the bracket is printed
- **THEN** its winner stands in the next round, and the room for its score is empty

#### Scenario: A team bracket states its points
- **WHEN** a team discipline with team sizes 3–5 states 5 points per bout and its bracket is printed
- **THEN** the sheet states 5 points per bout and a match total of 45

#### Scenario: A long heading stays on one line
- **WHEN** a team bracket of 16 states its points for the elimination and for the final and is printed
- **THEN** the heading is one line, and the whole bracket stands on one page

### Requirement: A discipline that takes over seeds from its source
A discipline that takes over another's pool results (`floor-setup`) SHALL be seeded from
the source's closed overall pool ranking, restricted to the target's own present
entrants. An entrant marked as not continuing in the source SHALL NOT advance in the
target's bracket either.

**Seeding an individual target from a team source.** Each fencer's figure is their place
in the team source's member pool ranking.

**Seeding a team target from an individual source.** The team seeding rule of this
capability applies, with the members' places taken from the individual source's
ranking.

**Entrants without a place** (owner decision 2026-11-17). An entrant the source's ranking
does not place SHALL be seeded below every entrant it places:
- **an individual entrant,** among such entrants, by HR rating from the check-in
  snapshot, the higher first. Those without a rating come after, by lot;
- **a team** with fewer than k placed members, below every team with k placed members.
  Such teams are ordered among themselves by the average of the places they have, and
  teams with none by lot.

The lot is drawn once, when the advancement is confirmed, and kept.

**When it can be confirmed.** "Potvrdit postup" for a target SHALL require the source's
pools to be closed. Before then the target's `bracket` tab states that the source's
pools must be closed first, and links to the source's `ranking` tab.

**Before confirming,** the confirmation SHALL name every entrant seeded without a place.

#### Scenario: A team seeded from the individual ranking
- **WHEN** Longsword Teams takes over Longsword Open, team sizes are 3–5, and Draci's members placed 2, 4 and 9 in Longsword Open
- **THEN** Draci's seeding figure is 5.0, computed as if the members had fenced team pools

#### Scenario: A fencer without a place goes below
- **WHEN** Longsword Women takes over Longsword Open, and two of its fencers did not fence Longsword Open
- **THEN** both are seeded below every placed fencer, by their HR rating, and the confirmation names them

#### Scenario: The target waits for its source
- **WHEN** the organizer opens Longsword Teams' bracket while Longsword Open's pools are not closed
- **THEN** the tab states that Longsword Open's pools must be closed first, and links to `ranking` at Longsword Open

### Requirement: An elimination bout has its own place in the plan
With a schedule planned, an elimination bout SHALL have the piste and the planned start that the
published plan gives to its place in the bracket. The order in which results are recorded SHALL NOT
change it.

**A bracket of another size than planned.** The rounds SHALL be matched from the final back: the
quarterfinals have the quarterfinals' places, however many rounds the plan holds before them. A bout
the plan holds no place for has neither a piste nor a start.

**A new plan.** Once another plan is published, the bouts have the places it gives them.

**Progress.** A started bout SHALL be reported to the planner under the same place.

#### Scenario: The last quarterfinal is known first
- **WHEN** the plan has quarterfinals 1 to 4 on pistes A to D, and quarterfinal 4 is the first whose two fencers are known
- **THEN** quarterfinal 4 is on piste D, and quarterfinal 1 is on piste A once its fencers are known

#### Scenario: Fewer advance than planned
- **WHEN** the plan was made for 33 who advance, and 32 do
- **THEN** the round of 32 has the pistes and starts planned for the round of 32, and the one bout planned before it is nobody's

#### Scenario: More advance than planned
- **WHEN** the plan was made for 16 who advance, and 20 do
- **THEN** the bouts of the round of 32 have no piste and no start, and those of the round of 16 have the planned ones

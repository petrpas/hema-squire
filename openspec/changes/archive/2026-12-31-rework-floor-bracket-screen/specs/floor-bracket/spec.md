## ADDED Requirements

### Requirement: The bracket is drawn as a tree
The `bracket` tab SHALL draw the whole bracket as a tree, with a column for each round and every bout
between the two that feed it. It SHALL be laid out the same as a proposal, while it runs and once it
is closed.

**What a bout states.**
- its number within its round, the same as in the plan and on paper;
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

## MODIFIED Requirements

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

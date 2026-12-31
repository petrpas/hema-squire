## MODIFIED Requirements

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

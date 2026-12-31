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

### Requirement: Confirming the advancement is a gate
"Potvrdit postup" SHALL freeze the seeded bracket.

**Requirements.** It requires the discipline's pools to be closed.

**Reopening** is refused once any bout of the bracket has a result.

#### Scenario: The bracket waits for the pools
- **WHEN** the organizer opens Sabre's bracket while Sabre's pools are complete but not closed
- **THEN** the tab states that the pools must be closed first, and links to `ranking` at Sabre

### Requirement: Elimination bouts advance their winner
An elimination bout SHALL be recorded by the model `floor-pools` adopts. In addition:
- **A winner is required.** A Draw outcome is refused.
- **Walkovers.** A bout one side does not fence is recorded with outcome "No" for that
  side and a note. The other side advances.
- **Advancing.** Recording a bout SHALL place its winner in their slot of the next
  round.
- **Corrections.** Correcting a bout that changes its winner SHALL be refused while the
  next round's bout involving that slot has a result. The refusal names that bout.

#### Scenario: A winner advances
- **WHEN** seed 5 beats seed 12 in the round of 16
- **THEN** seed 5 appears in the quarterfinal slot that bout feeds

#### Scenario: A correction that would orphan a later result is refused
- **WHEN** the organizer changes the winner of a quarterfinal whose semifinal is already recorded
- **THEN** the correction is refused, naming the semifinal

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
In a team discipline, the bracket's entrants SHALL be the present teams that continue.
This order of teams is the one `ranking` shows (`floor-pools`).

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

### Requirement: Brackets print and report progress
The bracket SHALL print as PDF and PNG from the adopted elimination templates, as
recorded so far.
- **An individual discipline's sheet** states the elimination bout point target, where
  the format states one.
- **A team discipline's sheet** states the points per bout and the match total.

**Heading.** The heading SHALL keep to one line, set smaller where it is too long, never cut off.

**Pages.** A bracket of 8, 16 or 32 SHALL fit one A4 page and a bracket of 64 two, whatever the
length of the tournament's and the discipline's names.

**Progress.** Bout start and end moments SHALL be reported to the planner, as the pools
report theirs.

#### Scenario: A printed bracket shows results so far
- **WHEN** the organizer prints Sabre's bracket after the quarterfinals
- **THEN** the PDF shows the quarterfinal winners in the semifinal slots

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

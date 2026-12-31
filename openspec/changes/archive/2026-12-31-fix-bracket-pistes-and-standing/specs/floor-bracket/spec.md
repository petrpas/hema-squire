## ADDED Requirements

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

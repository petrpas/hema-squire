## ADDED Requirements

### Requirement: A referee stays on their piste where it costs nothing
With "Plánovat rozhodčí" on, where an activity could start at its earliest start on more
than one regular piste, the planner SHALL take, in this order:
1. the piste that makes the fewest of its referees change pistes. A referee changes
   pistes where their last seat that day was on another one. A referee not yet seated
   that day changes none;
2. in an elimination, the finals piste where a finals referee of the discipline is
   seated, and another piste where none is;
3. the first piste in Setup's order.

**On the way to the final.** Where a discipline's elimination may use a finals piste, a
finals referee of the discipline seated off it counts as one change more, since they go
there for the final. So where the number of changes is the same, they go to the finals
piste when the elimination opens.

**It costs nothing:**
- no activity starts later to keep a referee on a piste;
- a reserve piste is not opened for it;
- who is seated is chosen as before (Referees are seated while activities are placed);
- a variant SHALL NOT be worse for it on anything dominance is judged on (Variants are
  the non-dominated plans, ordered by preference);
- no referee who fences is left without a pool wave to fence in (Referees who fence) where
  they would have one.

Where one of these would not hold, or where no change of piste is saved, the variant is
planned without it.

**A re-plan keeps the published pistes.** When a published plan is re-planned (`floor-plan`),
an activity that has not started SHALL, of the regular pistes free at its earliest start, take
the one it was published on, before the order above is asked. This holds even where it saves
no change of piste. The rest of "It costs nothing" applies as it does to a first plan.

**Rotating pools.** With "Střídat rozhodčí ve skupinách" on, this does not apply to
pools. They keep the rule for who sits again (Referees are seated while activities are
placed).

#### Scenario: The piste they stand on is free too
- **WHEN** Jan Blažek's pool on piste 2 ends at 13:10, he takes the next pool at 13:15, and pistes 1, 2 and 3 are all free then
- **THEN** the pool is placed on piste 2

#### Scenario: Nothing waits for a piste
- **WHEN** Jakub Záruba's pool on piste 3 ends at 13:55, piste 3 is kept for the pause until 14:00, and piste 1 is free
- **THEN** his next pool starts at 13:55 on piste 1

#### Scenario: The finals referee opens the elimination on the finals piste
- **WHEN** Sword & Buckler's elimination opens on pistes 1 and 2, piste 1 is the finals piste, and its finals referee Jakub Záruba was last seated on piste 1 and Jan Blažek on piste 2
- **THEN** Jakub Záruba referees on piste 1 through the final, and Jan Blažek on piste 2

#### Scenario: A variant is not made worse
- **WHEN** keeping referees on their pistes would end a variant's day six minutes later, or leave shared fencers no room outside the parallel waves where they had it
- **THEN** the variant is planned without it

#### Scenario: A fencing referee keeps their wave
- **WHEN** a referee who fences Sword & Buckler can be relieved for one of its pool waves, and keeping referees on their pistes would leave no wave they can be relieved for
- **THEN** the variant is planned without it

#### Scenario: A started day is re-planned with its referees
- **WHEN** a plan made with "Plánovat rozhodčí" on is published, its first pools have started, and the day is re-planned with nothing else changed
- **THEN** a pool placed on piste 2 stays on piste 2 where it is free at the pool's earliest start, also where piste 1 would save its referee a change

#### Scenario: Rotating pools keep their rule
- **WHEN** "Střídat rozhodčí ve skupinách" is on
- **THEN** the pools' pistes and referees are the same as without this requirement

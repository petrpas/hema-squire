## MODIFIED Requirements

### Requirement: Hard constraints are never broken
An assignment SHALL NOT place an official:
- on a day they are unavailable;
- on a discipline they serve neither as regular nor as reserve;
- in two overlapping blocks;
- on a block that overlaps an activity the official fences in;
- in a block's main place, unless they are main for the block's discipline.

The fencing check uses the official's "Šermuje jako" link (`floor-setup`), and only
with "Šermující rozhodčí" on. With it off, no official is kept off for fencing:
- **before the draw,** the pool wave the published plan gives them in each discipline
  they entered (`floor-planner`, Referees are seated while activities are placed);
- **after the draw,** their own pool;
- **in the elimination,** every activity of their discipline's elimination until they
  are out of it: beaten in a bout, or not seeded into the bracket. From then on that
  discipline's elimination no longer blocks them.

**When a place cannot be filled.** It SHALL be left unfilled and stated, never filled in
breach of a hard constraint.

#### Scenario: An official who fences is kept off during their pool
- **WHEN** the official Jan Novák fences as the roster person who is drawn into Longsword pool 3 at 10:00–10:45
- **THEN** no block overlapping 10:00–10:45 is assigned to Jan Novák

#### Scenario: An official who is out referees the rest
- **WHEN** Jan Novák loses his Longsword round-of-16 bout at 14:20
- **THEN** the Longsword elimination blocks after 14:20 may be assigned to Jan Novák

#### Scenario: An unfillable place is stated
- **WHEN** no available official serves Rapier on Sunday afternoon, as regular or as reserve
- **THEN** the block's referee place is left unfilled, and the `plan` tab carries a badge naming it

#### Scenario: No side referee leads a piste
- **WHEN** the only referees free for a Rapier pool block are "vedlejší" for Rapier, though one of them is "hlavní" for Sabre
- **THEN** the block's main place is left unfilled and stated, and no side referee takes it

### Requirement: Soft penalties order the assignment
Among assignments that keep the hard constraints, the floor SHALL prefer, in this
order:
- a regular official of the discipline before a reserve one (Reserve officials are
  used last);
- on a side place, an official side for the discipline before one main for it;
- the planned seat (The assignment starts from the plan);
- the fewest club conflicts: an official whose club is the club of a fencer in the
  block's pools, judged once the draw is announced. An official's club comes from
  their "Šermuje jako" link, so with "Šermující rozhodčí" off no official has one;
- the most even load across officials;
- the fewest piste changes for an official within a day.

Remaining club conflicts SHALL be listed by official, block and fencer.

#### Scenario: A club conflict is avoided when possible
- **WHEN** a block has no planned seat left, two equally available referees are qualified, and one shares a club with a fencer in the block's pool
- **THEN** the other referee is assigned to that block

#### Scenario: A planned seat outranks a club conflict
- **WHEN** the planned referee of a Sabre pool block shares a club with a fencer drawn into that pool, and keeping them breaks no hard constraint
- **THEN** the planned referee keeps the block, and the conflict is listed

### Requirement: The main place takes a main referee
Each block's main place SHALL be held by a main referee of the block's discipline: an
official who serves it as "hlavní" or "finálový", regular or reserve (`floor-setup`).
Its further places may be held by any referee of the discipline, those who are
"vedlejší" for it first.

**Where none can take it.** The main place SHALL be left unfilled and stated, like any
place that cannot be filled (Hard constraints are never broken). With a schedule
planned this does not arise in a published plan's future, since the planner places no
activity it cannot staff; it arises when officials change after publication.

**Order among main referees.** A regular main referee of the discipline is preferred to a reserve one.

#### Scenario: One main referee leads the piste
- **WHEN** Sabre's elimination block needs two referees, and Eva is "hlavní" and Petr "vedlejší" for Sabre
- **THEN** the block is staffed by Eva and Petr, and Eva holds the main place

#### Scenario: A main referee withdrawn after publication
- **WHEN** a published plan's Rapier pool block was planned with Karel in the main place, Karel is then marked unavailable on Sunday, and no other main referee is free then
- **THEN** the re-run leaves the block's main place unfilled, and the `plan` tab carries a badge naming it

#### Scenario: Main is judged per discipline
- **WHEN** Petr is "hlavní" for Longsword and "vedlejší" for Sabre, and he is the only free referee for a Sabre block
- **THEN** he is not placed in the Sabre block's main place, which is left unfilled and stated

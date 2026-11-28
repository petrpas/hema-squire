# floor-officials Specification

## Purpose
TBD - created by archiving change add-floor-officials. Update Purpose after archive.
## Requirements
### Requirement: Officials are assigned to blocks, not bouts
A block SHALL be one piste's run of consecutive activities of one discipline and one
stage, pools or elimination, in the published plan. Consecutive means no gap between
them longer than the format's pause between pools.

**What is assigned.** Each block SHALL be staffed with referees, as many as its
discipline's format states per bout for that stage. Assignment never splits a block,
with one exception. Where the published plan hands a fencing official's place over at
a pool-wave boundary (`floor-planner`, Referees are seated while activities are
placed), the block SHALL be two blocks at that boundary. Every official is a referee.
No other role is assigned (owner decision 2026-11-17).

**Rotation in pools.** With "Střídat rozhodčí ve skupinách" on (`floor-setup`), each pool
SHALL be a block of its own, however closely the next pool follows it on the piste.
Elimination and finals blocks are as above. The assignment starts from the planned
seats as it does with rotation off (The assignment starts from the plan), so each pool
keeps the referees the plan rotated onto it wherever no hard rule has changed.

#### Scenario: A wave is one block
- **WHEN** Longsword pools 1 and 5 run back to back on piste 2 in the same wave
- **THEN** they form one block, and the same referees are assigned to both

#### Scenario: The stage sets the count
- **WHEN** Sabre states one referee for pools and two for the elimination
- **THEN** each Sabre pool block is staffed by one referee and each elimination block by two

#### Scenario: A planned handover splits the block
- **WHEN** the published plan hands Jan Novák's place on piste 2 to Eva at Longsword's third wave
- **THEN** piste 2's Longsword pools are two blocks, the first two waves and the third, and each is assigned on its own

#### Scenario: With rotation, a pool is a block
- **WHEN** "Střídat rozhodčí ve skupinách" is on, and Longsword pools 1 and 5 run back to back on piste 2
- **THEN** they are two blocks, each assigned on its own, and each keeps the referees the published plan seated on it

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

### Requirement: The organizer can pin and swap
The "Obsazení" section of the `plan` tab SHALL show blocks with their referees, the main
place, unfilled places, reserve places, and conflicts.

**Pins.** The organizer can pin an official to a place in a block. This includes an
official who serves the block's discipline as reserve. A pinned assignment is kept by
every re-run.

**Swaps.** The organizer can swap two officials' assignments. A swap that would break a
hard constraint is refused, with the constraint named.

#### Scenario: A pin survives a re-run
- **WHEN** the organizer pins Eva to a referee place in the Sabre final block on piste 1, and then re-plans
- **THEN** Eva is still a referee of that block

#### Scenario: A side referee cannot be swapped into the main place
- **WHEN** the organizer swaps Eva, holding a block's main place, with Petr, who is not a main referee
- **THEN** the swap is refused, naming the main place

### Requirement: The assignment follows the plan
The assignment SHALL be re-run for the affected blocks when:
- a new plan version is published, or
- a draw is announced (club and fencing conflicts become known), or
- an official who fences is out of their discipline's elimination.

Blocks the change does not touch keep their officials.

**On screen.** The `schedule` tab SHALL name each block's officials.

**Asking for a re-run.** The organizer can also ask for a re-run, from the `plan` tab's
operations panel (`floor-console`, A tab's operations stand in a panel on the right).

#### Scenario: A draw reveals a conflict
- **WHEN** Sabre's draw puts a referee's clubmate in the pool of the referee's block
- **THEN** the assignment for that block is re-run, and the conflict is removed where a seat not planned can take it, or listed

#### Scenario: Officials on Rozvrh
- **WHEN** the organizer opens `schedule` after the assignment has run on a published plan
- **THEN** each block on the grid names its officials

### Requirement: The assignment prints
The floor SHALL print:
- a one-page rozpis per official, listing their blocks with day, piste, time and
  discipline, and marking the blocks where they hold the main place;
- a sheet per piste, listing its blocks and officials.

Both are PDF. They are printed from the `plan` tab's operations panel.

#### Scenario: An official's rozpis
- **WHEN** the organizer prints Eva's rozpis from the `plan` tab's operations panel
- **THEN** one page lists every block Eva is assigned to, in time order

### Requirement: Officials are planned only when asked for
The officials assignment SHALL exist only with "Plánovat rozhodčí" on (`floor-setup`).
Otherwise:
- no assignment is made or stored;
- the `plan` tab has no "Obsazení" section, and its operations panel offers no re-run
  and no officials' prints;
- the `schedule` tab names no officials;
- nothing in this capability badges a tab.

An assignment stored while the tick was on is kept, hidden, and is shown again when the
tick is turned back on and the assignment re-run.

#### Scenario: No officials, no Obsazení
- **WHEN** "Plánovat rozhodčí" is off and a plan is published
- **THEN** the `plan` tab shows no "Obsazení" section and the `schedule` tab names no officials

### Requirement: Reserve officials are used last
An official who serves a discipline as reserve SHALL be assigned to that discipline's
block only where no official who serves it as regular can fill the place without
breaking a hard constraint. Among reserve officials, the soft penalties decide. A
reserve official is taken block by block; being called for one block opens nothing
else.

**Stating it.** Every place filled by a reserve official SHALL be marked as such in
"Obsazení".

#### Scenario: A reserve fills a gap
- **WHEN** Sabre's afternoon block needs two referees, one regular Sabre referee is free, and Eva serves Sabre as reserve
- **THEN** the block is staffed by the regular referee and Eva, and Eva's place is marked reserve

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

### Requirement: The assignment starts from the plan
With a schedule planned, publishing a plan version SHALL make the variant's planned
seats (`floor-planner`, Referees are seated while activities are placed) the starting
assignment. A re-run, after publication, a draw or an elimination outcome, SHALL keep
every planned seat that still keeps the hard constraints and fill only the places
whose seat was lost or never planned. Pins still come first.

**Stating a change.** Each planned seat a re-run changes SHALL be stated in "Obsazení"
with the hard constraint that broke it, so the organizer can tell the referees who
were told the plan.

#### Scenario: The plan holds through the draw
- **WHEN** a plan is published with Eva in the main place of Longsword's piste 2 block, and Longsword's draw is announced with none of Eva's fencing affecting it
- **THEN** Eva keeps that place after the re-run

#### Scenario: A lost seat is refilled and stated
- **WHEN** Jan Novák is planned on a Sabre pool block on Sunday, and is marked unavailable on Sunday after publication
- **THEN** the re-run seats another referee on that block, and "Obsazení" states that Jan Novák's planned seat was lost to his availability

### Requirement: The finals are their own blocks
A block SHALL hold either finals, the final and the third-place bout, or none of them.
Where a final or a third-place bout follows other bouts of its discipline on a piste,
it starts a new block.

#### Scenario: A semifinal and a final on one piste
- **WHEN** Sabre's semifinal and final run back to back on piste A
- **THEN** they are two blocks, each assigned on its own

### Requirement: Finals referees are preferred on their finals
On a finals block, an official who is "finálový" for its discipline (`floor-setup`)
SHALL be preferred to any other regular official: after the regular-before-reserve
rule, before the side-place rule, the planned seat and every softer penalty. In the
even-load penalty, a finals referee's minutes count twice.

#### Scenario: The finals referee keeps the final
- **WHEN** the final's block is re-run after the draw, and Eva, "finálový" for Sabre, is free
- **THEN** Eva holds a place on Sabre's final block


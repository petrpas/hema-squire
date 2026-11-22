## MODIFIED Requirements

### Requirement: The planner reads a problem and has no other input
The planner SHALL compute plans from a `Problem` and from nothing else. Every value
that can change a plan SHALL be part of the `Problem`. The planner reads no clock,
draws no random numbers, and reads and writes no file or database.

A `Problem` has four parts, as the owner document names them:
- **Facts:**
  - whether a schedule is planned;
  - days, each with its start, its end and its skeleton (`floor-day-skeleton`):
    segments in order, each with its duration, its window, its pistes or lanes, and
    its items;
  - per discipline:
    - its kind;
    - its entrant count N, and for a team discipline its member count as well;
    - its format;
    - the discipline whose pools it takes over, if any;
  - the pistes;
  - the number of persons shared by each pair of disciplines;
  - with "Plánovat rozhodčí" on, the officials by name (Referees are seated while
    activities are placed). Otherwise officials are not counted.
- **Decisions:** each one free or pinned.
- **Preferences:** the pool-size preference.
- **Constants:**
  - the lengths;
  - the pause between pools;
  - the minimum rest;
  - "Rezerva úseku".

**An official, as the problem carries them.** Each official SHALL carry:
- the days they are available;
- the disciplines they serve, each as regular or as reserve;
- the disciplines where they are a main referee ("hlavní" or "finálový",
  `floor-setup`);
- with "Šermující rozhodčí" on, the disciplines they fence in, from their "Šermuje
  jako" link to the floor roster (`floor-setup`); after a discipline's draw is
  announced, their pool in it; and, on the day, whether they are out of its
  elimination. With the tick off, no official fences.

**Which N.** Before check-in has closed for a discipline, N SHALL be the discipline's
entry count on the floor roster. Afterwards it is the count check-in froze.

**Determinism.** The same `Problem` SHALL produce the same plans in the same order.

#### Scenario: Determinism
- **WHEN** the planner is run twice on one `Problem`
- **THEN** both runs produce identical variants in identical order, with identical seats

#### Scenario: A plan made ahead counts registrations
- **WHEN** a plan is made a week before the tournament for a discipline with 31 seated entrants
- **THEN** the planner plans that discipline for N = 31

#### Scenario: Fencing referees off
- **WHEN** "Šermující rozhodčí" is off and Jan Novák, an official, is linked to a Longsword entrant
- **THEN** the problem carries Jan Novák as fencing in no discipline, and he may be seated on Longsword's pools

### Requirement: Referees are seated while activities are placed
With "Plánovat rozhodčí" on, the planner SHALL seat named officials on the block an
activity joins or opens as it places the activity. A block is as `floor-officials`
defines it: one piste's run of one discipline's consecutive activities of one stage.
A block has as many places as its discipline's format states referees per bout for its
stage; its first place is the main place.

**Who may take a place (hard):**
- the official is available that day;
- they serve the block's discipline, as regular or as reserve;
- they hold no other place at an overlapping time;
- they do not fence then (Referees who fence);
- the main place only to an official who is main for the block's discipline.

**Whom the planner takes, in this order:**
1. a regular referee of the discipline before a reserve one; a reserve referee is
   taken for a block only where no regular one can fill the place;
2. for the main place, any official main for the discipline; for a side place, one
   who is side for it before one who is main for it, so main referees stay free to
   lead pistes;
3. the official already seated on this block, so a block keeps its referees;
4. the least loaded: the fewest minutes seated so far, summed over every block already
   seated on any day, rather than the first free official in order;
5. the official's order in Setup.

Club conflicts are not judged by the planner, which plans before the draw.

**Referees who fence.** These apply only with "Šermující rozhodčí" on (`floor-setup`).
- **Pools, before the draw: referee first, then fence** (owner, 2026-11-22). An
  official who fences in a discipline fences in one of its pool waves, and referees
  during the waves before it. Once all the discipline's pools are placed, the planner
  SHALL choose that wave:
  - the last wave, where the official can be relieved of every place they hold over
    it;
  - otherwise the latest earlier wave where they can;
  - where no wave allows it, none. The variant reports it as a shortage, and the
    draw places the official without a wave constraint.

  **Handing over.** On a block of the discipline they fence, the official is relieved
  at the wave boundary. Another official takes the place from the first pool of the
  fence wave to the block's end, chosen by the same order and hard rules. This is the
  one way a block changes referees midway (`floor-officials`). A place the official
  holds on another discipline's block overlapping the fence wave cannot be handed
  over, and rules that wave out.

  A discipline with one pool wave hands over the whole block, so the official
  referees none of its pools. Where an official fences two disciplines whose pools
  overlap, they count among the persons the two disciplines share, and the exclusion
  sets apply.
- **Pools, after the draw.** They are kept off while their own pool runs.
- **Elimination.** They are kept off for every activity of their discipline's
  elimination, until they are out of it (`floor-officials`).

**What the variant carries.** Each variant SHALL carry its seats: every block with its
officials by place and any handover with its moment, every place filled by a reserve referee with its official,
discipline, day and times, each official's seated minutes per segment, and the highest
share of a segment's span any one official is seated.

**Without officials.** With "Plánovat rozhodčí" off, or with no officials entered, no
one is seated and referees cap nothing.

#### Scenario: A reserve is called for one block
- **WHEN** Sabre's 10:00–11:30 block on piste 3 needs one referee, no regular Sabre referee is free then, and Petr Dvořák serves Sabre as reserve
- **THEN** Petr Dvořák is seated on that block only, and the variant states "Petr Dvořák, sobota 10:00–11:30, šavle"

#### Scenario: Main referees are spared
- **WHEN** an elimination block needs two referees, and Eva and Karel are free main referees and Petr is a free side referee
- **THEN** the block is staffed by one of Eva and Karel in the main place and Petr in the side place

#### Scenario: The load is spread
- **WHEN** Adam Alda and Zdeněk Zelený are both regular Longsword side referees, and both are free; so far Adam is seated for 90 minutes and Zdeněk for 30, counting Saturday and Sunday together
- **THEN** the next Longsword side place goes to Zdeněk

#### Scenario: A fencing referee referees first, then fences
- **WHEN** Longsword runs three pool waves on piste 2 as one block, Jan Novák holds its main place and fences Longsword, and Eva, a free main referee, can take piste 2 for the third wave
- **THEN** Jan Novák referees piste 2 in the first two waves, Eva takes over for the third, and the plan states that Jan Novák fences in Longsword's third wave

#### Scenario: No one to take over the last wave
- **WHEN** no official can relieve Jan Novák for Longsword's third wave, and Karel can relieve him for its second
- **THEN** Jan Novák fences in the second wave, Karel takes piste 2 from the second wave to the block's end, and Jan Novák does not return to it

#### Scenario: One wave leaves no room
- **WHEN** Rapier's pools run in a single wave, and Jan Novák fences Rapier
- **THEN** Jan Novák is seated on no block overlapping Rapier's pools

#### Scenario: Main in one discipline only
- **WHEN** Sabre's pool block needs one referee, and the only free Sabre referee is Eva, who is "hlavní" for Longsword and "vedlejší" for Sabre
- **THEN** Eva does not take the block's main place, and the variant states the main place as short

### Requirement: Finals referees are taken first and spared
With "Plánovat rozhodčí" on, a finals referee of a discipline is an official who serves
it as "finálový" (`floor-setup`). The planner SHALL seat them:

- **First on their finals.** On a block of the discipline's final or third-place bout,
  a finals referee of the discipline comes before any other regular referee, for the
  main place among main referees and for a side place before the side-place rule. A
  reserve referee is still taken only where no regular one can be.
- **Spared before them.** In the least-loaded choice, a finals referee's minutes seated
  so far count twice, on every block. They are taken less often during the day, and
  tend to referee early and then get a pause.

**A block splits at the finals.** A block SHALL NOT join a final or third-place bout
with the bouts before it, so the finals are staffed on their own (`floor-officials`).

**What the variant carries.** For each finals referee and each discipline they are
"finálový" for: the minutes they are seated before that discipline's final starts, and
the pause between their last seat before it and its start.

#### Scenario: A finals referee leads the final
- **WHEN** Eva and Karel are free Sabre referees, Eva "finálový" and Karel "hlavní" for Sabre
- **THEN** Eva takes the main place of Sabre's final

#### Scenario: A finals referee is spared
- **WHEN** Eva ("finálový" for Sabre) and Karel ("hlavní" for Sabre) are free regular Sabre referees, Eva has refereed 40 minutes and Karel 60
- **THEN** the next Sabre pool's side place goes to Karel, since Eva's 40 minutes count as 80

#### Scenario: The finals stand apart
- **WHEN** Sabre's semifinal and final follow each other on piste A within the pause
- **THEN** they are two blocks, and the final's referees are chosen for the final

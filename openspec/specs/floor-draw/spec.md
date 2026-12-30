# floor-draw Specification

## Purpose
TBD - created by archiving change add-floor-pools. Update Purpose after archive.
## Requirements

### Requirement: The draw is the adopted pool alchemy
The floor SHALL draw a discipline's pools with the pool alchemy solver adopted from
`hema-agent` (`pre_tournament/pool_alch_agent`). Its rules are kept as they stand there,
with the even spread of teams added for team disciplines (A team is spread evenly over the
pools):
- **Seed tiers.** The seed order is laid along the snake over k pools.
  - Row 1 is locked.
  - Row 2 is swapped only within row 2.
  - Rows 3 and 4 are swapped only within rows 3–4.
  - Later rows are free.
- **Snake deviation.** Displacing a fencer of tiers 1–2 costs its snake distance.
- **Club penalty.** A club with n members in one pool costs the club weight × n(n−1)/2.
- **Nationality penalty.** It is the spread of foreign fencers, and of each foreign
  nationality, across pools, normalised by the number of foreign nationalities. The most
  frequent nationality counts as domestic.
- **Wave constraint.** A fencer the planner's exclusion sets keep out of a wave SHALL
  NOT be placed in it. A fencer who is an official SHALL be placed in the wave the
  published plan gives them to fence in (`floor-planner`, The plan hands exclusion sets
  and collision lists to the draw).

**What the draw reads:**
- the number of pools from the published plan, and their waves where a schedule is
  planned;
- the waves that run in parallel with other disciplines from the planner's exclusion
  sets, where a schedule is planned;
- the wave each fencing official fences in, where a schedule and officials are planned;
- the club and nationality weights from the `plan` tab's preferences (`floor-plan`).

**Without a schedule.** With "Plánovat rozvrh" off there are no waves and no exclusion
sets, and the wave constraint binds nothing.

**Team disciplines.** The pool participants are the arrived members of the present
teams' lineups, each with their team.

**Disciplines that take over.** A discipline that takes over another's pool results has
no draw.

#### Scenario: Two clubmates are separated when they can be
- **WHEN** two fencers of one club fall into one pool under the snake, and swapping one of them within their tier separates them
- **THEN** the draw places them in different pools

#### Scenario: A dual-discipline fencer avoids the parallel wave
- **WHEN** a Longsword fencer also fences Sabre, and Longsword's second wave runs parallel to Sabre
- **THEN** that fencer is drawn into Longsword's first wave

#### Scenario: A fencing referee is drawn into their wave
- **WHEN** the published plan gives Jan Novák Longsword's last wave to fence in, because he referees the waves before it
- **THEN** the draw places Jan Novák in a last-wave Longsword pool

#### Scenario: A draw without a schedule
- **WHEN** "Plánovat rozvrh" is off and Longsword Open's draw is made
- **THEN** the draw places fencers by seeds, clubs and nationalities only, with no wave constraint

### Requirement: Seeds come from the snapshot
**Rated entrants.** The seed order SHALL be the snapshot's ratings for the discipline,
highest first, with the HEMA Ratings rank breaking ties. In a team discipline these are the
ratings of the members the teams field, each member seeded on their own.

**Unrated entrants** follow every rated one. Their order comes from a random seed stored
with the draw. The same draw stored again SHALL reproduce the same pools.

#### Scenario: The draw reproduces from its seed
- **WHEN** a stored draw is recomputed from its snapshot, its seed and its weights
- **THEN** the pools are identical

#### Scenario: Team members are seeded by their own ratings
- **WHEN** Draci field a member rated 1620 and Vlci one rated 1480 and one unrated, and Longsword Teams is drawn
- **THEN** the member rated 1620 is seeded above the one rated 1480, and the unrated one follows both

### Requirement: A team is spread evenly over the pools
In a team discipline, the draw SHALL spread each team's members evenly over the pools: a
team's numbers in any two pools SHALL differ by at most one. This is a condition, not a
penalty. It has no weight, and no club, nationality or snake gain outweighs it.

**What follows from it.**
- A team with no more members than there are pools has at most one in each, so no two
  teammates meet.
- A team with more members than there are pools has at most its members divided by the
  pools, rounded up, in any one pool.

**Fewer pools than members.** Where the largest drawn team has more members than there are
pools, the draw SHALL still be made. A warning SHALL state that teammates cannot be kept
apart, the number of pools, the members of the largest team, and the most of one team who
share a pool. The warning stands on the `pools` tab from the draw until the pools are closed.
It cannot be dismissed.

**With the wave constraint.** Both conditions SHALL hold. Where no draw meets both, the draw
SHALL be refused, naming the teams whose members the wave constraint keeps from being spread.
It SHALL NOT be refused where such a draw exists.

**Swaps.** A swap after which a team is not evenly spread SHALL be refused, naming the team.

#### Scenario: Teammates never meet where there are pools enough
- **WHEN** twelve teams of four are drawn into eight pools
- **THEN** no pool holds two members of one team

#### Scenario: A small club tournament
- **WHEN** four teams of three are drawn into two pools of six
- **THEN** each pool holds one or two members of every team and never three, and a warning states two pools, teams of up to three and at most two of one team in a pool

#### Scenario: The warning outlasts the announcement
- **WHEN** that draw is announced and its bouts are being recorded
- **THEN** the `pools` tab still states the warning

#### Scenario: The wave constraint leaves no even draw
- **WHEN** all four of Draci's members also fence Sabre, which runs beside every Longsword Teams wave but the one with three pools
- **THEN** the draw is refused, naming Draci and the waves that run beside Sabre

#### Scenario: A swap that joins teammates
- **WHEN** the organizer swaps two fencers and the swap would put a second member of Vlci in pool 3, with more pools than Vlci has members
- **THEN** the swap is refused, naming Vlci

### Requirement: The organizer may adjust before announcing
Before it is announced, the draw SHALL be shown pool by pool, with each fencer's seed,
club and nationality. Its score is shown broken into snake, club, nationality and wave;
without a schedule there are no waves, and neither the pools nor the score name one.

**Swaps.** The organizer MAY swap two fencers. The score is recomputed and shown beside
the previous one.

**What is refused.** A swap that breaks the wave constraint, or moves a locked row-1
seed, SHALL be refused, with the reason stated.

**Starting over.** The organizer MAY redraw, which draws a new random seed.

**A new plan.** Publishing a new plan version SHALL discard every draw not yet
announced, since its pool count and waves came from the plan it replaces. The next
draw reads the new plan. An announced draw is pinned and stays. The publishing
confirmation says so.

#### Scenario: A swap shows its cost
- **WHEN** the organizer swaps two fencers of tier 3
- **THEN** the draw shows the new club and nationality penalties beside the old

#### Scenario: Publishing discards an unannounced draw
- **WHEN** Longsword Open's draw of nine pools is made but not announced, and a plan version with eight pools is published
- **THEN** the draw is gone, and the next draw makes eight pools

#### Scenario: Publishing keeps an announced draw
- **WHEN** Longsword Open's draw is announced and a new plan version is published
- **THEN** the draw and its pools are unchanged

### Requirement: Announcing the draw is a gate
"Vyhlásit los" SHALL freeze the discipline's pools: who is in which pool, the pool's
piste and its wave. It SHALL also pin the pools for the planner, as the draw gate's pin.

**Requirements.** Announcing requires the discipline's check-in to be closed.

**Reopening.** Reopening the draw lists what it invalidates (printed pool sheets, the
call list). It is refused while any of the discipline's bouts has a result.

#### Scenario: The draw needs a closed check-in
- **WHEN** the organizer tries to announce Rapier's draw while Rapier's check-in is open
- **THEN** the announcement is refused, and links to check-in


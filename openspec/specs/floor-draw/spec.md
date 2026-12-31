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
Before it is announced, the draw SHALL be shown pool by pool, with each fencer's name and seed,
and their club and nationality on request (A fencer is a tile). Its score is shown broken into snake, club,
nationality and wave; without a schedule there are no waves, and neither the pools nor the
score name one.
Where the pools differ from those drawn, the score of the draw as it was drawn SHALL stand
beside it.

**Swaps.** The organizer MAY swap two fencers, or two pools (Two pools swap their fencers).
The score is recomputed.

Any fencer may be swapped, a pool's row-1 seed included: row 1 is locked for the draw itself
(owner, 2026-12-30), not for the organizer, and the score shows what the move costs.

**What is refused.** A swap of two fencers that breaks the wave constraint SHALL be refused,
with the reason stated.

**Starting over.** The organizer MAY redraw, which draws a new random seed. Where the pools
differ from those drawn, redrawing SHALL first ask for confirmation, saying that the swaps
will be lost.

**A new plan.** Publishing a new plan version SHALL discard every draw not yet
announced, since its pool count and waves came from the plan it replaces. The next
draw reads the new plan. An announced draw is pinned and stays. The publishing
confirmation says so.

#### Scenario: A swap shows its cost
- **WHEN** the organizer swaps two fencers of tier 3
- **THEN** the draw shows the new club and nationality penalties beside those of the draw as it was drawn

#### Scenario: The comparison holds over several swaps
- **WHEN** the organizer makes five swaps one after another
- **THEN** the score stands beside the score as drawn, not beside the one after the fourth swap

#### Scenario: Redrawing asks before losing swaps
- **WHEN** the organizer has swapped two fencers and follows "Rozlosovat znovu"
- **THEN** a confirmation says the swaps will be lost, and the draw is unchanged until it is given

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

**Reopening.** While the draw is announced and no bout of the discipline has a result, `pools`
SHALL offer "Znovu otevřít los". Check-in stays closed.

**What reopening keeps.** The pools SHALL stay as they were announced, swaps included, and can
again be adjusted, redrawn and announced. This holds also where a new plan version was published
since the announcement. Redrawing then reads the new plan.

**Before confirming,** reopening SHALL list what it cancels:
- the printed pool sheets;
- the pools' pin for the planner;
- the pools in the fencers' itineraries (`floor-public`), until the draw is announced again;
- the marks "Nepokračuje" (`floor-pools`), where there are any.

**Recorded results.** Reopening SHALL be refused while any of the discipline's bouts has a
result. `pools` then states this in one line in place of the offer. A result recorded while the
confirmation is open refuses it with the same reason, and the draw stays announced.

**Closed pools.** Pools closed without any result SHALL refuse it too, until they are reopened on
`ranking` (`floor-pools`, Closing the pools is a gate).

#### Scenario: The draw needs a closed check-in
- **WHEN** the organizer tries to announce Rapier's draw while Rapier's check-in is open
- **THEN** the announcement is refused, and links to check-in

#### Scenario: One fencer is moved after the announcement
- **WHEN** Sabre's draw is announced, no bout has a result, and the organizer reopens the draw, swaps two fencers and announces it again
- **THEN** the pools differ from those announced first by that swap alone, their sheets print with the new fencers, and Sabre's check-in was closed all along

#### Scenario: What reopening cancels is said first
- **WHEN** one Sabre fencer is marked as "Nepokračuje" and the organizer chooses "Znovu otevřít los"
- **THEN** the confirmation lists the printed sheets, the planner's pin, the fencers' itineraries and the marks, and the draw stays announced until it is confirmed

#### Scenario: No reopening over a result
- **WHEN** one bout of Sabre's pool 2 has a result
- **THEN** `pools` at Sabre does not offer "Znovu otevřít los", and states that bouts already have results

#### Scenario: A result comes in during the confirmation
- **WHEN** the confirmation is open and someone else records a bout of Sabre's pools before it is given
- **THEN** reopening is refused because pool bouts already have results, and the draw and the result stay

#### Scenario: Reopening after a new plan
- **WHEN** Sabre's draw is announced, a new plan version is published, and the organizer reopens the draw
- **THEN** the pools stand as announced, and "Rozlosovat znovu" draws them by the new plan

### Requirement: The draw is laid out by waves and pistes
With a schedule planned, a draw not yet announced SHALL be shown as a grid.
- **Columns** are the waves in order, each headed by its number and its earliest planned start.
- **Rows** are the pistes the discipline's pools stand on, in the order of Setup, each headed by
  its name.
- **A cell** holds the pool planned on that piste in that wave. A cell with no pool stays empty.

**A pool's head** states its number, its fencers and its bouts.

**Without a schedule** there are no waves and no pistes. The pools SHALL be listed by number,
with neither named.

**On a narrow screen**, below the canonical breakpoint (`responsive-layout`), the waves SHALL
stand one under another, each with its pistes in order.

#### Scenario: Two waves on three pistes
- **WHEN** Longsword Open has five pools on pistes 1 to 3, two of them in the second wave on pistes 1 and 2
- **THEN** the grid has two columns and three rows, and the cell of wave 2 on piste 3 is empty

#### Scenario: A draw without a schedule is a list
- **WHEN** "Plánovat rozvrh" is off and Longsword Open's draw of four pools is made
- **THEN** the four pools are listed by number, and no wave or piste is named

### Requirement: A fencer is a tile
In a draw not yet announced, each fencer SHALL be a tile in their pool, in seed order. The tile
states, a line each:
- the name, and at the line's far end the seed as an ordinal, both in the heaviest weight body
  text may have (`design-system`);
- in a team discipline, the team's name;
- the nationality's code and the club, separated by a middle dot.

**With "nic" chosen** in "Zvýraznit" (One category is highlighted at a time), the tile SHALL
state its first line alone. With any other choice it states them all.

What is not known is left out, with no placeholder. A text too long for its line is cut with an
ellipsis, and the whole of it stays available to assistive technology and on hover. The
nationality is text and never a flag.

#### Scenario: A tile in an individual discipline
- **WHEN** Jan Novák of Duelanti od sv. Rocha, nationality CZ, is seeded 27th in Longsword Open, and "detail" is chosen
- **THEN** his tile reads "Jan Novák" and "27." on one line and "CZ · Duelanti od sv. Rocha" under it, and names no team

#### Scenario: A tile in a team discipline
- **WHEN** Eva Malá is drawn in Longsword Teams as a member of Draci, and "detail" is chosen
- **THEN** her tile names Draci between her name and her nationality and club

#### Scenario: A compact tile
- **WHEN** the same two draws are shown with "nic" chosen
- **THEN** Jan Novák's tile reads "Jan Novák" and "27." alone, and Eva Malá's her name and seed alone, with no team

### Requirement: One category is highlighted at a time
The operations panel SHALL offer, under "Zvýraznit" and in this order, "nic", "detail", the
club, the nationality and, in a team discipline, the team. One is chosen at a time, "nic" to
begin with.

**Without a category.** "nic" and "detail" mark no tile. They differ in what a tile states
(A fencer is a tile).

**What is marked.** With a category chosen, every value of it that two or more of the
discipline's fencers share SHALL get a mark: the frame of each of their tiles, the same on all of
them (`design-system`, The draw's marks). The value itself is set in the heavier weight. The most frequent
nationality is not marked, as the draw counts it as domestic.

**The order of marks.** Marks go to the most shared values first, equals by name, so a swap
changes no one's mark. Values beyond the last mark stay unmarked, and the panel states how many.

**Nothing is stored.** The choice changes only what is shown.

#### Scenario: Clubmates are found at a glance
- **WHEN** the organizer highlights the club and six fencers are of Duelanti
- **THEN** those six tiles are framed in one and the same mark, and no other club carries it

#### Scenario: A fencer alone from their club
- **WHEN** the club is highlighted and one fencer only is of Digladior
- **THEN** that fencer's tile is not marked

#### Scenario: The home nationality is not marked
- **WHEN** the nationality is highlighted in a discipline of thirty CZ, four PL and three DE fencers
- **THEN** the PL and the DE tiles are framed, each value in its own mark, and the CZ tiles are not

#### Scenario: A draw opens compact
- **WHEN** the organizer opens a draw not yet announced
- **THEN** "nic" is chosen, and every tile states a name and a seed alone, with no mark

#### Scenario: Details without a highlight
- **WHEN** the organizer chooses "detail"
- **THEN** every tile states its nationality and club too, and no tile is marked

#### Scenario: A highlight brings the details
- **WHEN** "nic" is chosen and the organizer highlights the club
- **THEN** every tile states its nationality and club too, and shared clubs are marked

### Requirement: Swaps are switched on
Swaps SHALL be off until the organizer ticks "Aktivovat režim výměn" in the operations panel. The tick
is not stored: it is off again when the tab or another discipline is opened.

**Off.** Tiles and pools SHALL offer no action.

**On.**
- **Picking.** The first tile or pool picked SHALL stand out by a `--stamp` frame on
  `--stamp-tint`, in place of any mark, and report itself pressed to assistive technology. Picking it again
  releases it. Picking a tile of another pool makes the swap. Picking a tile of the same pool
  moves the choice there, since a swap within a pool changes nothing.
- **A refusal** is stated beside the grid, and the pools stay as they were.

#### Scenario: A draw opened for reading
- **WHEN** the organizer opens a draw not yet announced
- **THEN** "Aktivovat režim výměn" is not ticked and following a tile does nothing

#### Scenario: A picked tile is framed
- **WHEN** swaps are on and the organizer picks Jan Novák's tile
- **THEN** the tile is framed until a tile of another pool is picked or his is picked again

#### Scenario: Two first seeds swap
- **WHEN** swaps are on and the organizer picks the tiles of seeds 1 and 2
- **THEN** the two change pools, and the snake part of the score shows the cost

### Requirement: Two pools swap their fencers
With a schedule planned and swaps on, the organizer MAY pick two pools by their heads and swap
them, in one wave or across waves. The two pools SHALL exchange all their fencers, the row-1
seeds included. Each place keeps its number, wave, piste and planned start.

**The score.** A swap of two pools SHALL leave the snake, club and nationality parts of the
score as they were, since no pool's composition changed.

**What is refused.** A swap that would bring a fencer into a wave the wave constraint keeps
them out of SHALL be refused, naming each such fencer. A swap within one wave is never refused.

#### Scenario: Pools change waves
- **WHEN** the organizer swaps pool 1, on piste 1 in wave 1, with pool 6, on piste 3 in wave 2
- **THEN** the fencers of pool 1 stand in pool 6 on piste 3 in wave 2 and the other way round, and the snake, club and nationality parts of the score are unchanged

#### Scenario: A fencer who cannot change waves
- **WHEN** a pool of wave 1 holds Jan Novák, who fences Sabre beside wave 2, and the organizer swaps it with a pool of wave 2
- **THEN** the swap is refused, naming Jan Novák

#### Scenario: No pool swaps without a schedule
- **WHEN** "Plánovat rozvrh" is off and swaps are on
- **THEN** two fencers can be swapped, and the pools' heads offer no swap

### Requirement: Swaps can be taken back
Where the pools differ from those drawn, the operations panel SHALL offer "Vrátit výměny". It
SHALL return every fencer and every pool to where the draw put them. It restores the draw as it
was made, whatever has changed in the plan's preferences since. Where the pools are as drawn,
it is not offered.

#### Scenario: All swaps are taken back at once
- **WHEN** the organizer has swapped two pairs of fencers and two pools, and follows "Vrátit výměny"
- **THEN** the pools and the score are those of the draw as it was made, and "Vrátit výměny" is no longer offered

#### Scenario: Changed weights do not change what comes back
- **WHEN** the club weight was changed in the plan's preferences after the draw, and the organizer follows "Vrátit výměny"
- **THEN** the pools are the ones the draw made, not newly drawn ones

### Requirement: A pool's number is its plan's number
A drawn pool SHALL carry the number the published plan gave the pool at its place, the number
Rozvrh shows. The number belongs to the place and not to its fencers.

#### Scenario: Twelve pools
- **WHEN** a discipline's published plan has twelve pools and its draw is made
- **THEN** the pool on the piste and at the start where Rozvrh shows number 10 is pool 10 in the draw and on its sheet

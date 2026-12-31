## MODIFIED Requirements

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

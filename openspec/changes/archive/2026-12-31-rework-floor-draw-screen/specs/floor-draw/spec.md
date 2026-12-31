## MODIFIED Requirements

### Requirement: The organizer may adjust before announcing
Before it is announced, the draw SHALL be shown pool by pool, with each fencer's seed,
club and nationality. Its score is shown broken into snake, club, nationality and wave;
without a schedule there are no waves, and neither the pools nor the score name one.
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

## ADDED Requirements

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

What is not known is left out, with no placeholder. A text too long for its line is cut with an
ellipsis, and the whole of it stays available to assistive technology and on hover. The
nationality is text and never a flag.

#### Scenario: A tile in an individual discipline
- **WHEN** Jan Novák of Duelanti od sv. Rocha, nationality CZ, is seeded 27th in Longsword Open
- **THEN** his tile reads "Jan Novák" and "27." on one line and "CZ · Duelanti od sv. Rocha" under it, and names no team

#### Scenario: A tile in a team discipline
- **WHEN** Eva Malá is drawn in Longsword Teams as a member of Draci
- **THEN** her tile names Draci between her name and her nationality and club

### Requirement: One category is highlighted at a time
The operations panel SHALL offer to highlight nothing, the club, the nationality or, in a team
discipline, the team. One is chosen at a time, and nothing is highlighted to begin with.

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
- **THEN** the pool on the piste and at the start where Rozvrh shows number 10 is pool 10 in the draw, on its sheet and in the call list

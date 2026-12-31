## MODIFIED Requirements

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

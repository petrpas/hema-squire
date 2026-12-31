## MODIFIED Requirements

### Requirement: Team disciplines eliminate teams
In a team discipline, the bracket's entrants SHALL be teams. The first A of the present teams that
continue advance, where A is the format's advancing count, or all of them where the format says
"all". Their order is the one `ranking` shows (`floor-pools`).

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

#### Scenario: Not every team advances
- **WHEN** 18 teams continue and the format says that the first 16 advance
- **THEN** the bracket has 16 places and no byes, and the teams ranked 17th and 18th are not in it

#### Scenario: Every team advances
- **WHEN** 18 teams continue and the format says "všichni"
- **THEN** all 18 are in the bracket, which has 32 places

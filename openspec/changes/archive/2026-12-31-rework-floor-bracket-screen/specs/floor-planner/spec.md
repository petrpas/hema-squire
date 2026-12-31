## MODIFIED Requirements

### Requirement: Pool structure follows the format and the hard rule
For a discipline with N pool participants, the planner SHALL consider exactly the pool
counts k for which every pool size lies within the format's range. Pool sizes are
⌊N/k⌋ and ⌈N/k⌉. They SHALL differ by at most one.

**Who the pool participants are.** For an individual discipline, its entrants. For a
team discipline, the members of its teams, fencing individual pools.

**Enough pools for a team.** In a team discipline, a k smaller than the largest lineup puts
teammates in one pool (`floor-draw`, A team is spread evenly over the pools). The planner
SHALL consider such a k only where the format's range allows no k at least as large as that
lineup. A pinned k that the format's range allows is kept whatever the lineups are.

**A discipline that takes over.** A discipline that takes over another's pool results
(`floor-setup`) SHALL have no pools and no k. Only its elimination is planned.

**The bracket.** The bracket SHALL hold the advancing count A. A is the format's number,
or every one of the discipline's own entrants where the format says "all". It is never
more than those entrants. A team discipline's entrants are its teams. A is never more than
128 (`floor-bracket`). The bracket size is the smallest power of two that is at least A. Top seeds receive byes to fill it.

**When no k fits.** A discipline for which no k fits SHALL be reported as infeasible,
with its N and the format's range stated. It SHALL NOT be silently given out-of-range
pools.

#### Scenario: Feasible pool counts
- **WHEN** a discipline has N = 29 and a format of 5–7
- **THEN** k = 5 (sizes 6 and 5) is feasible, and k = 4 (sizes 8 and 7) and k = 6 (sizes 5 and 4) are not

#### Scenario: No k fits
- **WHEN** a discipline has N = 4 and a format of 5–7
- **THEN** the discipline is reported infeasible, stating N = 4 and the range 5–7

#### Scenario: A team discipline gets pools enough
- **WHEN** a team discipline has 24 members in teams of four and a format of 5–8
- **THEN** k = 4 (sizes 6) is considered, and k = 3 (sizes 8) is not, since it would put teammates in one pool

#### Scenario: A small team discipline takes what the format allows
- **WHEN** a team discipline has four teams of three and a format of 5–7
- **THEN** k = 2 (sizes 6) is considered, though a team has three members

#### Scenario: Byes fill the bracket
- **WHEN** 20 advance
- **THEN** the bracket has 32 places and 12 byes go to the top 12 seeds

#### Scenario: Not every team advances
- **WHEN** a team discipline has 18 teams, and its format says that the first 16 advance and asks for a third-place bout
- **THEN** its elimination is planned as a bracket of 16 with 15 matches and the third-place bout

#### Scenario: A taken-over discipline plans no pools
- **WHEN** Longsword Teams takes over the pool results of Longsword Open
- **THEN** no variant has a pool of Longsword Teams, and its elimination is planned

#### Scenario: Everyone of a large discipline
- **WHEN** 140 fencers are in a discipline whose format says "all"
- **THEN** its elimination is planned for 128

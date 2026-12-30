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
    - its entrant count N, and for a team discipline its member count and the number of
      members in its largest lineup as well;
    - its format;
    - the discipline whose pools it takes over, if any;
  - the pistes;
  - the number of persons shared by each pair of disciplines;
  - with "Plánovat rozhodčí" on, the officials by name (Referees are seated while
    activities are placed). Otherwise officials are not counted.
- **Decisions:** each one free or pinned.
- **Preferences:**
  - the pool-size preference;
  - with "Plánovat rozhodčí" on, whether referees rotate in pools ("Střídat rozhodčí
    ve skupinách", `floor-setup`). Otherwise it is off.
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
or every one of the discipline's own entrants where the format says "all". For a team
discipline, A is the number of teams. The bracket size is the smallest power of two
that is at least A. Top seeds receive byes to fill it.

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

#### Scenario: A taken-over discipline plans no pools
- **WHEN** Longsword Teams takes over the pool results of Longsword Open
- **THEN** no variant has a pool of Longsword Teams, and its elimination is planned

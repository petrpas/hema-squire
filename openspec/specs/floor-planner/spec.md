# floor-planner Specification

## Purpose
TBD - created by archiving change add-floor-planner. Update Purpose after archive.
## Requirements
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
  - with "Plánovat rozhodčí" on, the referees available per day and discipline,
    regular and reserve. Otherwise officials are not counted.
- **Decisions:** each one free or pinned.
- **Preferences:** the pool-size preference.
- **Constants:**
  - the lengths;
  - the pause between pools;
  - the minimum rest;
  - "Rezerva úseku".

**Which N.** Before check-in has closed for a discipline, N SHALL be the discipline's
entry count on the floor roster. Afterwards it is the count check-in froze.

**Determinism.** The same `Problem` SHALL produce the same plans in the same order.

#### Scenario: Determinism
- **WHEN** the planner is run twice on one `Problem`
- **THEN** both runs produce identical variants in identical order

#### Scenario: A plan made ahead counts registrations
- **WHEN** a plan is made a week before the tournament for a discipline with 31 seated entrants
- **THEN** the planner plans that discipline for N = 31

### Requirement: Pool structure follows the format and the hard rule
For a discipline with N pool participants, the planner SHALL consider exactly the pool
counts k for which every pool size lies within the format's range. Pool sizes are
⌊N/k⌋ and ⌈N/k⌉. They SHALL differ by at most one.

**Who the pool participants are.** For an individual discipline, its entrants. For a
team discipline, the members of its teams, fencing individual pools.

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

#### Scenario: Byes fill the bracket
- **WHEN** 20 advance
- **THEN** the bracket has 32 places and 12 byes go to the top 12 seeds

#### Scenario: A taken-over discipline plans no pools
- **WHEN** Longsword Teams takes over the pool results of Longsword Open
- **THEN** no variant has a pool of Longsword Teams, and its elimination is planned

### Requirement: Activities are scheduled within days, pistes and precedence
With a schedule planned, the planner SHALL place every activity on one piste with a
start and an end. The activities are each pool and each elimination bout, including
finals and any third-place bout. An activity's duration is set by the format:
- a pool takes the number of its bouts times the pool-bout length;
- an elimination bout takes the elimination length, or the team-match length in a team
  discipline.

**Segment by segment.** The planner SHALL fill each day's skeleton in order. A segment
starts when the previous one ends, or at its window's earliest start if later. Into
each segment or lane it places:
1. first, the activities of items whose deadline is that segment
   (`floor-day-skeleton`);
2. then, the activities of items listed there and later, in the time the segment
   already has.

The segment's planned end follows from its content and its slack (Each segment is
planned with its slack).

**What a placement SHALL respect:**
- **Segments.** Every activity lies within one segment, and within a segment or lane
  that lists its item. No activity crosses a segment's end.
- **Pistes.**
  - Every activity lies on a regular piste of its segment or lane.
  - A piste listed nowhere is never used.
  - A reserve piste of a segment or lane is used only where that segment cannot
    otherwise be planned within its upper bound. The variant states each reserve piste
    it uses, with its segment.
- **One at a time.** A piste holds at most one activity at a time. After a pool, the
  piste is kept for the format's pause between pools before its next activity.
- **Precedence.**
  - A discipline's elimination starts after all its pools have ended. For a discipline
    that takes over, that means its source's pools.
  - Round r+1 starts after round r has ended.
  - The final and the third-place bout follow the last round before them.
- **Rest.**
  - A discipline's elimination starts no earlier than the minimum rest after the last
    pool it seeds from.
  - Where two disciplines share persons and one is placed after the other, the gap
    between them is at least the minimum rest.
- **Officials.** With "Plánovat rozhodčí" on, the pistes running at once SHALL NOT
  need more referees than are available that day. Each running piste needs its
  discipline's referees per bout for its stage. Reserve referees count only where the
  regular ones cannot staff the day.
- **Main referees, tolerated.** Main referees do not cap the pistes. Where at some
  moment more pistes run than the day has main referees available, the variant SHALL
  state it as a warning, with the moment and the shortfall. The warning never makes a
  variant infeasible and is not a dominance axis.

**What cannot be placed.** The variant SHALL be infeasible where:
- an item's activities cannot all end within its deadline segment while it keeps
  within its upper bound;
- a segment cannot start before its window's latest start allows;
- the last segment ends after the day's end.

The segment concerned and the overrun in minutes SHALL be stated.

#### Scenario: Items keep to their segments
- **WHEN** Sabre's pools are listed only in Skupiny and its elimination only in Eliminace SA, with Oběd between them
- **THEN** every Sabre pool ends within Skupiny, and no Sabre bout starts before Eliminace SA starts

#### Scenario: Finals within the elimination
- **WHEN** a segment lists two disciplines' elimination and finals together
- **THEN** each final may start as soon as its semifinals have ended, before the other discipline's elimination ends

#### Scenario: Finals at the end of the tournament
- **WHEN** Sabre Open's pools and elimination are listed on Saturday, and a closing segment of Sunday lists the finals of Sabre Open and Longsword Open
- **THEN** Sabre Open's final and third-place bout are placed on Sunday, after every other activity of both days

#### Scenario: A day too short
- **WHEN** the last segment's activities cannot all end before the day's end, even with its reserve pistes
- **THEN** the variant is infeasible and states that the segment overruns the day's end, and by how many minutes

#### Scenario: Finals at the end of the day
- **WHEN** a segment "Finále" closes the day and lists the finals of Sabre and Longsword
- **THEN** neither final starts before every other activity of the day has ended

#### Scenario: Referees cap the pistes
- **WHEN** five pistes are regular in a segment, but four referees are available that day and its pools need two referees per bout
- **THEN** no moment of the segment has more than two pools running

#### Scenario: Too few main referees is a warning
- **WHEN** four pistes run at 10:00 and only three main referees are available that day
- **THEN** the variant is feasible and warns that at 10:00 one piste lacks a main referee

#### Scenario: A segment too short is named
- **WHEN** Eliminace SA has a maximum of 4 h, and Sabre's elimination and finals need 4 h 20 on its pistes, reserve included
- **THEN** the variant is infeasible and states that Eliminace SA overruns its maximum by 20 minutes

#### Scenario: A window missed is named
- **WHEN** Oběd must lie within 11:00–14:00, and the segment before it cannot end before 13:20
- **THEN** the variant is infeasible and states that Oběd misses its window by 20 minutes

### Requirement: Variants are the non-dominated plans, ordered by preference
With a schedule planned, the planner SHALL enumerate the free decisions, which are the
k of each discipline that has pools. It SHALL schedule each combination, keep those
that are feasible, and present the variants no other variant dominates. The skeleton
is a fact of Setup, not a decision.

**What dominance is judged on:**
- each day's last end time;
- the slack deviation (Each segment is planned with its slack);
- the number of persons who must be kept out of a parallel wave;
- the number of possible bracket collisions;
- the number of reserve pistes used.

**Ordering.** Variants SHALL be ordered by:
1. each day's last end, earlier first;
2. then the slack deviation, smaller first;
3. then the pool-size preference, "větší skupiny" or "menší skupiny". A variant with
   larger or smaller average pools, as preferred, comes first among otherwise equal
   variants.

Ordering never removes a variant.

**Explaining an empty result.** Where no variant is feasible, the planner SHALL say why.
It names one of:
- the hard rule or pin without which some variant would be feasible;
- the segment, with its overrun, that no k makes fit;
- where none of these suffices, the discipline whose structure is infeasible.

"Varianta neexistuje kvůli pinu X" is a different message from "varianta je o 40 minut
horší", and the two SHALL NOT be merged.

#### Scenario: A pin is named as the obstacle
- **WHEN** Sabre Open's k is pinned to 3, and its segment cannot hold three pools of that size within its maximum
- **THEN** no variant is presented, and the result names the pin of Sabre Open's k

#### Scenario: Preferences order and do not remove
- **WHEN** two variants differ only in pool size, and the preference is "menší skupiny"
- **THEN** both are presented, the smaller-pool variant first

#### Scenario: A sprawling variant does not win
- **WHEN** two variants end the day at 18:00, and one plans 10 % slack in each segment while the other plans 40 % in Skupiny because its minimum holds it
- **THEN** the first is ordered before the second

### Requirement: The plan hands exclusion sets and collision lists to the draw
For every pair of disciplines that share persons, the planner SHALL state which of one
discipline's pool waves run at the same time as activities of the other. That pair's
shared persons must be drawn into pools outside those waves. These are the draw's
exclusion sets (`floor-draw`).

**Shortage.** Where the waves outside the overlap cannot hold all the shared persons,
the planner SHALL report the shortage on the variant.

**Bracket collisions.** The planner SHALL also list every pair of elimination rounds of
two disciplines that share persons and overlap in time. These are possible bracket
collisions.

#### Scenario: Shared fencers are kept out of the parallel wave
- **WHEN** Longsword's second pool wave runs at the same time as Sabre's pools, and six fencers are in both
- **THEN** the exclusion sets state that those six must be drawn into Longsword's first wave

### Requirement: Sensitivity is reported with the chosen variant
For the chosen variant the planner SHALL report sensitivity:
- **Pool structure.** Per discipline, the nearest entrant counts below and above N at
  which its pool structure would change.
- **Pistes.** The change in each day's last end time with one regular piste more, and
  with one fewer, in every segment and lane with fencing.
- **The limit.** Whether pistes or officials limit that day: "šestá planš ušetří 40
  minut, sedmá už nic, protože dojdou rozhodčí".
- **Critical lanes.** The segments and lanes whose planned slack falls short of
  "Rezerva úseku", each with its slack in minutes and what bounds it: its maximum, a
  later window, or the day's end.

#### Scenario: The officials limit is named
- **WHEN** adding a sixth piste ends the day 40 minutes earlier, and a seventh changes nothing because the officials are exhausted
- **THEN** the sensitivity states both figures and names the officials as the limit

#### Scenario: A critical lane is named
- **WHEN** Eliminace SA's content is 3 h 50 and its maximum is 4 h
- **THEN** the sensitivity names Eliminace SA as critical, with 10 minutes of slack bounded by its maximum

### Requirement: Without a schedule the planner plans pool structure only
With "Plánovat rozvrh" off (`floor-setup`), the planner SHALL plan only each
discipline's pool count k and its pool sizes. It places no activity on a piste or in
time. It reads no day, piste, official, length or rest.

**Variants.** A variant is one choice of k per discipline. Every combination of
feasible k's is a variant. They are ordered by the pool-size preference, and among
equals by the discipline order and then the smaller k.

**What is reported.** Each variant states, per discipline, k and its pool sizes. There
are no exclusion sets, no collisions and no sensitivity. A pool has no wave.

**Feasibility.** Feasibility is the pool structure's alone. A discipline for which no k
fits is reported as infeasible, as with a schedule.

#### Scenario: Pool counts without times
- **WHEN** "Plánovat rozvrh" is off and Longsword Open has N = 29 with a format of 5–7
- **THEN** the planner offers k = 5 (sizes 6 and 5) and states no piste, start or day

### Requirement: Each segment is planned with its slack
With a schedule planned, the planner SHALL plan slack into every segment that has
items.

**A segment's content.** Its content is the time from the segment's start to the end of
its last activity. For a split segment it is that of its longest lane.

**Its planned length.** The planned length is the content times (1 + "Rezerva úseku"),
rounded up to a whole minute, then held within these bounds:
- **Lower bound:** the segment's fixed length or its minimum.
- **Upper bound:** the least of:
  - the segment's fixed length or its maximum;
  - the latest end that lets every later segment of the day keep its window, at the
    later segments' fixed lengths or minimums;
  - the latest end that lets the day end by its end, on the same terms.

**Where the slack lies.** The slack is the planned length less the content. It lies at
the segment's end, before the next segment starts.

**Segments without items** take their fixed length or their minimum, and no slack.

**The slack deviation.** The target slack of a segment is its content times "Rezerva
úseku". Per segment with items, the planner states the shortfall below the target, in
minutes, and the surplus above it. A variant's slack deviation is twice the sum of the
shortfalls plus the sum of the surpluses (owner decision 2026-11-21: missing slack is
the risk, surplus is sprawl).

#### Scenario: Ten percent added
- **WHEN** Eliminace SA has a maximum of 4 h, its content is 3 h, and "Rezerva úseku" is 10 %
- **THEN** Eliminace SA is planned at 3 h 18, and the next segment starts 18 minutes after its last bout ends

#### Scenario: A maximum cuts the slack short
- **WHEN** Eliminace SA has a maximum of 4 h and its content is 3 h 50
- **THEN** it is planned at 4 h, and its shortfall is 13 minutes, counting 26 in the slack deviation

#### Scenario: A minimum makes surplus
- **WHEN** Skupiny has a minimum of 2 h and its content is 1 h 20
- **THEN** it is planned at 2 h, and its surplus is 32 minutes


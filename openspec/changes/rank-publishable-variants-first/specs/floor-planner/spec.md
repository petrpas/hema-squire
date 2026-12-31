## MODIFIED Requirements

### Requirement: Variants are the non-dominated plans, ordered by preference
With a schedule planned, the planner SHALL enumerate the free decisions, which are the
k of each discipline that has pools. It SHALL schedule each combination, keep those
that are feasible, and present the variants no other variant dominates. The skeleton
is a fact of Setup, not a decision.

**What dominance is judged on:**
- whether the variant has a shortage (The plan hands exclusion sets and collision lists to
  the draw). Only whether there is one counts, not how many persons it is;
- each day's last end time;
- the slack deviation (Each segment is planned with its slack);
- the number of persons who must be kept out of a parallel wave;
- the number of possible bracket collisions;
- the number of reserve pistes used;
- with officials planned, the number of places filled by a reserve referee.

The highest individual referee load is stated on each variant and is not a dominance
axis.

**Ordering.** Variants SHALL be ordered by:
1. the variants without a shortage first, then those with one;
2. then each day's last end, earlier first;
3. then the slack deviation, smaller first;
4. then the pool-size preference, "větší skupiny" or "menší skupiny". A variant with
   larger or smaller average pools, as preferred, comes first among otherwise equal
   variants.

Ordering never removes a variant.

**A variant with a shortage.** It cannot be published (`floor-plan`, Publishing is a gate
with its obstacles listed), so it SHALL never remove a variant without one. It is presented
after them, where no other variant dominates it.

**Explaining an empty result.** Where no variant is feasible, the planner SHALL say why.
It names one of:
- the hard rule or pin without which some variant would be feasible;
- the segment, with its overrun, that no k makes fit;
- where none of these suffices, the discipline whose structure is infeasible.

**A fixed length.** Where the segment named overruns its own fixed length, the explanation
SHALL name the fixed length as the cause, with its minutes and the minutes the content
needs. It SHALL NOT call it a maximum.

**A missing referee.** Beside a hard rule or a segment, the explanation SHALL name a place no
referee could fill if and only if some variant would be feasible with officials not counted.
In such a variant, the place named is the first one that could not be filled in the
segment that then did not fit. Where every place there was filled, it is the first one in
the nearest segment before it that lacked a referee. A discipline that has, on a day it
is listed, too few qualified referees for one piste or no main referee has no such
moment; the explanation then names the officials rule alone.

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

#### Scenario: Calling a reserve referee is worse
- **WHEN** two variants end the day at 18:00 with equal slack and pistes, and one fills two places with a reserve referee while the other fills none
- **THEN** the second dominates the first, and only the second is presented

#### Scenario: A fixed length is named as the cause
- **WHEN** Eliminace SB is fixed at 30 minutes, and its content needs 130 on its pistes with the referees there are
- **THEN** no variant is presented, and the result names Eliminace SB with its fixed length of 30 minutes and the 130 it needs

#### Scenario: Referees are not blamed for a segment too short without them
- **WHEN** Eliminace SB is fixed at 30 minutes, its content needs 130 minutes with two referees and 109 with officials not counted
- **THEN** the result names Eliminace SB and its fixed length, and names no missing referee

#### Scenario: The referee was missing in an earlier segment
- **WHEN** Skupiny has no length and ends late for want of a referee, and Eliminace after it lacks nobody but misses the day's end, which it would not with officials not counted
- **THEN** the result names the place in Skupiny that could not be filled

#### Scenario: Referees are named where they are the cause
- **WHEN** Eliminace SB is fixed at 120 minutes, its content needs 130 minutes with two referees and 109 with officials not counted, and every other segment fits
- **THEN** the result names the discipline, the moment and the place that could not be filled

#### Scenario: An unpublishable variant does not remove a publishable one
- **WHEN** one variant ends the day at 18:48 with 24 shared fencers who do not fit outside the parallel waves, another ends at 19:23 with no shortage, and they are equal otherwise
- **THEN** both are presented, the one ending at 19:23 first

#### Scenario: The size of a shortage does not keep a variant
- **WHEN** one variant ends at 18:48 with a shortage of 24, another ends at 19:11 with a shortage of 14, and they are equal otherwise
- **THEN** the first dominates the second, and the second is not presented

#### Scenario: Every variant has a shortage
- **WHEN** no feasible variant is without a shortage
- **THEN** the variants are presented in the usual order, each with its shortage

### Requirement: The plan hands exclusion sets and collision lists to the draw
For every pair of disciplines that share persons, the planner SHALL state which of one
discipline's pool waves run at the same time as activities of the other. That pair's
shared persons must be drawn into pools outside those waves. These are the draw's
exclusion sets (`floor-draw`).

**Referees who fence.** For every official who fences in a discipline with pools and
whose draw is not announced, the planner SHALL state the wave of that discipline they
fence in (Referees are seated while activities are placed). It is handed to the draw
with the exclusion sets.

**Shortage.** Where the waves outside the overlap cannot hold all the shared persons
and the referees given to them, the planner SHALL report the shortage on the variant.
Each pair of disciplines is judged on those of the two that have a parallel wave:
- **Both have one:** the pair is short where neither has places enough outside its parallel
  waves, since either can keep the shared persons out. The shortage is the smaller of the
  two.
- **Only one has one:** its pools run beside the other's elimination alone, which no draw
  moves. The pair is short where that one has too few places outside its parallel waves.

The variant's shortage is the sum over its pairs.

**Bracket collisions.** The planner SHALL also list every pair of elimination rounds of
two disciplines that share persons and overlap in time. These are possible bracket
collisions.

#### Scenario: Shared fencers are kept out of the parallel wave
- **WHEN** Longsword's second pool wave runs at the same time as Sabre's pools, and six fencers are in both
- **THEN** the exclusion sets state that those six must be drawn into Longsword's first wave

#### Scenario: A fencing referee's wave is handed on
- **WHEN** Jan Novák fences Longsword and referees Longsword's first wave in the chosen variant, which has two waves
- **THEN** the plan states that Jan Novák fences in Longsword's second wave

#### Scenario: One discipline has room
- **WHEN** 24 fencers are in both Sabre and Sword & Buckler, Sabre has 36 places outside its parallel waves and Sword & Buckler 10
- **THEN** the variant has no shortage

#### Scenario: Pools beside an elimination
- **WHEN** ten fencers are in both Longsword and Sabre, Longsword's pools run beside Sabre's elimination alone, and Longsword has six places outside its parallel waves
- **THEN** the variant reports a shortage of four

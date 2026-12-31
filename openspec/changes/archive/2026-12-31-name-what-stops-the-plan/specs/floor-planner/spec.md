## MODIFIED Requirements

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
- the number of reserve pistes used;
- with officials planned, the number of places filled by a reserve referee.

The highest individual referee load is stated on each variant and is not a dominance
axis.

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

### Requirement: Sensitivity is reported with the chosen variant
For the chosen variant the planner SHALL report sensitivity:
- **Pool structure.** Per discipline, the nearest entrant counts below and above N at
  which its pool structure would change.
- **Pistes.** The change in each day's last end time with one regular piste more, and
  with one fewer, in every segment and lane with fencing.
- **The limit.** Whether pistes, referees or main referees limit that day: "šestá planš
  ušetří 40 minut, sedmá už nic, protože dojdou hlavní rozhodčí".
- **Critical lanes.** The segments and lanes whose planned slack falls short of
  "Rezerva úseku", each with its slack in minutes and what bounds it: its fixed
  length, its maximum, a later window, or the day's end.

#### Scenario: The officials limit is named
- **WHEN** adding a sixth piste ends the day 40 minutes earlier, and a seventh changes nothing because the officials are exhausted
- **THEN** the sensitivity states both figures and names the officials as the limit

#### Scenario: The main referees limit is named
- **WHEN** a seventh piste changes nothing because the day has six main referees
- **THEN** the sensitivity names the main referees as the limit

#### Scenario: A critical lane is named
- **WHEN** Eliminace SA's content is 3 h 50 and its maximum is 4 h
- **THEN** the sensitivity names Eliminace SA as critical, with 10 minutes of slack bounded by its maximum

#### Scenario: A lane held by its fixed length
- **WHEN** Eliminace SA is fixed at 4 h and its content is 3 h 50
- **THEN** the sensitivity names Eliminace SA as critical, with 10 minutes of slack bounded by its fixed length

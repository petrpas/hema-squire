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

### Requirement: Activities are scheduled within days, pistes, precedence and referees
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
  - Each later round of an elimination starts no earlier than half the minimum rest
    after the round before it has ended. Half is rounded up to a whole minute, so a rest
    of 10 gives 5 and a rest of 15 gives 8.
  - The final and the third-place bout start no earlier than the full minimum rest after
    the last round before them has ended (owner decision 2026-11-28: organizers plan the
    elimination longer than its bouts, and the finals get their own pause).
  - Where two disciplines share persons and one is placed after the other, the gap
    between them is at least the minimum rest.

  These gaps are all part of the minimum rest. No other parameter sets them. Where an
  empty result is explained by lifting the rest rule (Variants are the non-dominated
  plans, ordered by preference), the gaps between rounds and before the finals are
  lifted with it.
- **Officials.** With "Plánovat rozhodčí" on, every placement SHALL be staffed by name
  (Referees are seated while activities are placed). A placement whose places cannot
  all be filled is refused, as one with no free piste is, and the planner tries the
  next piste or a later start.

**What cannot be placed.** The variant SHALL be infeasible where:
- an item's activities cannot all end within its deadline segment while it keeps
  within its upper bound;
- a segment cannot start before its window's latest start allows;
- the last segment ends after the day's end.

The segment concerned and the overrun in minutes SHALL be stated. Where referees, not
pistes or time, stopped a segment's content, the statement SHALL name the discipline,
the moment and the place that could not be filled: "chybí hlavní rozhodčí pro šavli,
sobota od 13:40".

#### Scenario: Items keep to their segments
- **WHEN** Sabre's pools are listed only in Skupiny and its elimination only in Eliminace SA, with Oběd between them
- **THEN** every Sabre pool ends within Skupiny, and no Sabre bout starts before Eliminace SA starts

#### Scenario: Finals within the elimination
- **WHEN** a segment lists two disciplines' elimination and finals together
- **THEN** each final may start the minimum rest after its semifinals have ended, before the other discipline's elimination ends

#### Scenario: Half the rest between rounds
- **WHEN** the minimum rest is 10, and the last bout of Sabre's round of 16 ends at 14:20
- **THEN** no Sabre quarter-final starts before 14:25

#### Scenario: The full rest before the finals
- **WHEN** the minimum rest is 10, and Sabre's second semifinal ends at 15:00
- **THEN** neither Sabre's final nor its third-place bout starts before 15:10

#### Scenario: Half an odd rest rounds up
- **WHEN** the minimum rest is 15
- **THEN** each later round of an elimination starts no earlier than 8 minutes after the round before it has ended

#### Scenario: A bracket of 64 on four pistes
- **WHEN** a segment holds only Sabre's elimination and finals on four regular pistes, none of them a finals piste, "Plánovat rozhodčí" is off, 64 advance, the third-place bout is fought, an elimination bout is 7 minutes, the minimum rest is 10, and Sabre's pools ended more than 10 minutes before the segment starts
- **THEN** the segment's content is 149 minutes: 17 waves of bouts at 7 minutes, four gaps of 5 minutes between rounds, and 10 minutes before the finals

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

#### Scenario: Main referees cap the pistes
- **WHEN** nine pistes are regular in a segment, and five main referees and ten side referees are available that day
- **THEN** no moment of the segment has more than five pistes running

#### Scenario: Qualification caps a discipline
- **WHEN** six referees are available on Saturday, three of them serve only Longsword, and Sabre's pools need one referee each
- **THEN** no moment has more than three Sabre pools running

#### Scenario: A segment too short is named
- **WHEN** Eliminace SA has a maximum of 4 h, and Sabre's elimination and finals need 4 h 20 on its pistes, reserve included
- **THEN** the variant is infeasible and states that Eliminace SA overruns its maximum by 20 minutes

#### Scenario: A window missed is named
- **WHEN** Oběd must lie within 11:00–14:00, and the segment before it cannot end before 13:20
- **THEN** the variant is infeasible and states that Oběd misses its window by 20 minutes

### Requirement: Referees are seated while activities are placed
With "Plánovat rozhodčí" on, the planner SHALL seat named officials on the block an
activity joins or opens as it places the activity. A block is as `floor-officials`
defines it: one piste's run of one discipline's consecutive activities of one stage.
A block has as many places as its discipline's format states referees per bout for its
stage; its first place is the main place.

**Who may take a place (hard):**
- the official is available that day;
- they serve the block's discipline, as regular or as reserve;
- they hold no other place at an overlapping time;
- they do not fence then (Referees who fence);
- the main place only to an official who is main for the block's discipline.

**Whom the planner takes, in this order:**
1. a regular referee of the discipline before a reserve one; a reserve referee is
   taken for a block only where no regular one can fill the place;
2. for the main place, any official main for the discipline; for a side place, one
   who is side for it before one who is main for it, so main referees stay free to
   lead pistes;
3. the official already seated on this block, so a block keeps its referees;
4. the least loaded: the fewest minutes seated so far, summed over every block already
   seated on any day, rather than the first free official in order;
5. the official's order in Setup.

**Rotation in pools.** With "Střídat rozhodčí ve skupinách" on, every pool SHALL be a
block of its own (`floor-officials`), and the planner staffs each pool anew. For a pool's
places, items 3 and 4 above are replaced by:
3. the official free the longest: the longest time since the end of their last seat that
   day, on any piste and in any discipline. An official not yet seated that day counts
   as free the longest;
4. among equals, the least loaded, as above, a finals referee's minutes still counting
   double.

Items 1, 2 and 5 and every hard rule hold as they are. Where no other official may take
a place, the one who has just finished on that piste takes it. A pool SHALL NOT wait for
a fresher official.

**Who sits again keeps the piste** (owner decision 2026-11-28). Take two pools that
start at the same minute. One of their places may be held by an official whose last
seat was on another piste, while the official who held that place in the pool just
before it on its piste sits in the other pool. Then the two SHALL swap places, as long
as:
- every hard rule holds;
- the swap calls no reserve referee that was not called;
- no main referee takes a side place they did not hold before.

Both pools start together, so nobody's rest changes. An official on the piste of their
last seat is never moved. The changeover lies within the format's pause between pools, and
the plan adds no time for it (owner decision 2026-11-28). The elimination and the finals
do not rotate: their blocks and their order are as above, with rotation on or off.

Club conflicts are not judged by the planner, which plans before the draw.

**Referees who fence.** These apply only with "Šermující rozhodčí" on (`floor-setup`).
- **Pools, before the draw: referee first, then fence** (owner, 2026-11-22). An
  official who fences in a discipline fences in one of its pool waves, and referees
  during the waves before it. Once all the discipline's pools are placed, the planner
  SHALL choose that wave:
  - the last wave, where the official can be relieved of every place they hold over
    it;
  - otherwise the latest earlier wave where they can;
  - where no wave allows it, none. The variant reports it as a shortage, and the
    draw places the official without a wave constraint.

  **Handing over.** On a block of the discipline they fence, the official is relieved
  at the wave boundary. Another official takes the place from the first pool of the
  fence wave to the block's end, chosen by the same order and hard rules. This is the
  one way a block changes referees midway (`floor-officials`). A place the official
  holds on another discipline's block overlapping the fence wave cannot be handed
  over, and rules that wave out.

  A discipline with one pool wave hands over the whole block, so the official
  referees none of its pools.

  **With rotation in pools,** every pool is its own block, so nothing is handed over
  midway. The official is relieved of each pool overlapping their fence wave, in any
  discipline, and that pool is staffed again by the same order and hard rules. Only a
  place on an elimination or finals block overlapping the fence wave rules that wave
  out. Where an official fences two disciplines whose pools
  overlap, they count among the persons the two disciplines share, and the exclusion
  sets apply.
- **Pools, after the draw.** They are kept off while their own pool runs.
- **Elimination.** They are kept off for every activity of their discipline's
  elimination, until they are out of it (`floor-officials`).

**What the variant carries.** Each variant SHALL carry its seats: every block with its
officials by place and any handover with its moment, every place filled by a reserve referee with its official,
discipline, day and times, each official's seated minutes per segment, and the highest
share of a segment's span any one official is seated.

**Without officials.** With "Plánovat rozhodčí" off, or with no officials entered, no
one is seated and referees cap nothing.

#### Scenario: A reserve is called for one block
- **WHEN** Sabre's 10:00–11:30 block on piste 3 needs one referee, no regular Sabre referee is free then, and Petr Dvořák serves Sabre as reserve
- **THEN** Petr Dvořák is seated on that block only, and the variant states "Petr Dvořák, sobota 10:00–11:30, šavle"

#### Scenario: Main referees are spared
- **WHEN** an elimination block needs two referees, and Eva and Karel are free main referees and Petr is a free side referee
- **THEN** the block is staffed by one of Eva and Karel in the main place and Petr in the side place

#### Scenario: The load is spread
- **WHEN** Adam Alda and Zdeněk Zelený are both regular Longsword side referees, and both are free; so far Adam is seated for 90 minutes and Zdeněk for 30, counting Saturday and Sunday together
- **THEN** the next Longsword side place goes to Zdeněk

#### Scenario: A fencing referee referees first, then fences
- **WHEN** Longsword runs three pool waves on piste 2 as one block, Jan Novák holds its main place and fences Longsword, and Eva, a free main referee, can take piste 2 for the third wave
- **THEN** Jan Novák referees piste 2 in the first two waves, Eva takes over for the third, and the plan states that Jan Novák fences in Longsword's third wave

#### Scenario: No one to take over the last wave
- **WHEN** no official can relieve Jan Novák for Longsword's third wave, and Karel can relieve him for its second
- **THEN** Jan Novák fences in the second wave, Karel takes piste 2 from the second wave to the block's end, and Jan Novák does not return to it

#### Scenario: One wave leaves no room
- **WHEN** Rapier's pools run in a single wave, and Jan Novák fences Rapier
- **THEN** Jan Novák is seated on no block overlapping Rapier's pools

#### Scenario: Main in one discipline only
- **WHEN** Sabre's pool block needs one referee, and the only free Sabre referee is Eva, who is "hlavní" for Longsword and "vedlejší" for Sabre
- **THEN** Eva does not take the block's main place, and the variant states the main place as short

#### Scenario: Pools rotate through the free referees
- **WHEN** "Střídat rozhodčí ve skupinách" is on, Longsword runs three waves of equal pools on pistes 1–4, each pool needs one referee, and six regular Longsword main referees A–F, in that order in Setup, are available all day
- **THEN** the first wave is staffed by A, B, C and D, the second by E, F, A and B, and the third by C, D, E and F

#### Scenario: Nobody to spare, nobody rotates
- **WHEN** "Střídat rozhodčí ve skupinách" is on, four pistes run pools, and exactly four referees serve the discipline that day
- **THEN** each referee takes the next pool on their piste, and no pool starts later than it would with rotation off

#### Scenario: A changeover costs no time
- **WHEN** "Střídat rozhodčí ve skupinách" is on, Jan's pool on piste 2 ends at 10:30, the pause between pools is 10 minutes, and Eva, free since 9:00, takes the next pool on piste 2
- **THEN** that pool starts at 10:40, as it would with Jan

#### Scenario: The freshest is taken
- **WHEN** "Střídat rozhodčí ve skupinách" is on, a pool's side place is free at 11:00, and Adam, a side referee, has been free since 10:40 and Zdeněk, also a side referee, since 10:10, with Adam seated 60 minutes so far and Zdeněk 120
- **THEN** Zdeněk takes the place

#### Scenario: Who sits again keeps the piste
- **WHEN** "Střídat rozhodčí ve skupinách" is on, PP referees pool 1 on piste A and KH pool 2 on piste B, and both sit again in pools 3 on A and 4 on B, which start at the same minute
- **THEN** PP referees pool 3 on A and KH pool 4 on B, never the other way round

#### Scenario: The elimination does not rotate
- **WHEN** "Střídat rozhodčí ve skupinách" is on, and Sabre's elimination runs on piste 3 from 14:00 to 15:30 with no gap longer than its pause
- **THEN** piste 3's Sabre elimination is one block with the same referees throughout

#### Scenario: A fencing referee is relieved pool by pool
- **WHEN** "Střídat rozhodčí ve skupinách" and "Šermující rozhodčí" are on, Jan Novák fences Longsword, and Longsword runs three pool waves
- **THEN** the plan states that Jan Novák fences in a Longsword wave, no pool overlapping that wave is staffed by Jan Novák, and each of those pools is staffed by the same order

### Requirement: Finals go on finals pistes
Where the segment or lane that lists a final or a third-place bout holds a finals piste
(`floor-setup`, Finals pistes), the bout SHALL be placed only on a finals piste there.
Where every finals piste there is busy, it waits for one; it never moves to another
piste (owner, 2026-11-22: the organizer marked it for a reason). Every other activity is
placed as before, finals pistes included.

**A lane without a finals piste.** Where the tournament has a finals piste but the lane
listing a discipline's finals holds none, those finals are placed as any other bout,
and the variant SHALL warn of it, naming the discipline and the segment. Leaving the
finals piste out of a lane is how an organizer exempts a discipline's finals (owner,
2026-11-22). Where the tournament has no finals piste, nothing is warned.

#### Scenario: The final waits for its piste
- **WHEN** piste A is the only finals piste of Finále, and Longsword's final and Sabre's final are both ready at 17:00
- **THEN** both are placed on piste A, one after the other, and no final is placed on another piste

#### Scenario: A lane without a finals piste is warned of
- **WHEN** piste A is a finals piste, and the lane "Rapír" of Finále lists Rapier's finals on pistes D and E only
- **THEN** Rapier's final is placed on D or E, and the variant warns that Rapier's finals in Finále are not on a finals piste

#### Scenario: Without finals pistes nothing changes
- **WHEN** no piste is marked finals
- **THEN** each final is placed at the earliest start any piste of its lane allows

### Requirement: Finals referees are taken first and spared
With "Plánovat rozhodčí" on, a finals referee of a discipline is an official who serves
it as "finálový" (`floor-setup`). The planner SHALL seat them:

- **First on their finals.** On a block of the discipline's final or third-place bout,
  a finals referee of the discipline comes before any other regular referee, for the
  main place among main referees and for a side place before the side-place rule. A
  reserve referee is still taken only where no regular one can be.
- **Spared before them.** In the least-loaded choice, a finals referee's minutes seated
  so far count twice, on every block. They are taken less often during the day, and
  tend to referee early and then get a pause.

**A block splits at the finals.** A block SHALL NOT join a final or third-place bout
with the bouts before it, so the finals are staffed on their own (`floor-officials`).

**What the variant carries.** For each finals referee and each discipline they are
"finálový" for: the minutes they are seated before that discipline's final starts, and
the pause between their last seat before it and its start.

#### Scenario: A finals referee leads the final
- **WHEN** Eva and Karel are free Sabre referees, Eva "finálový" and Karel "hlavní" for Sabre
- **THEN** Eva takes the main place of Sabre's final

#### Scenario: A finals referee is spared
- **WHEN** Eva ("finálový" for Sabre) and Karel ("hlavní" for Sabre) are free regular Sabre referees, Eva has refereed 40 minutes and Karel 60
- **THEN** the next Sabre pool's side place goes to Karel, since Eva's 40 minutes count as 80

#### Scenario: The finals stand apart
- **WHEN** Sabre's semifinal and final follow each other on piste A within the pause
- **THEN** they are two blocks, and the final's referees are chosen for the final

### Requirement: A referee stays on their piste where it costs nothing
With "Plánovat rozhodčí" on, where an activity could start at its earliest start on more
than one regular piste, the planner SHALL take, in this order:
1. the piste that makes the fewest of its referees change pistes. A referee changes
   pistes where their last seat that day was on another one. A referee not yet seated
   that day changes none;
2. in an elimination, the finals piste where a finals referee of the discipline is
   seated, and another piste where none is;
3. the first piste in Setup's order.

**On the way to the final.** Where a discipline's elimination may use a finals piste, a
finals referee of the discipline seated off it counts as one change more, since they go
there for the final. So where the number of changes is the same, they go to the finals
piste when the elimination opens.

**It costs nothing:**
- no activity starts later to keep a referee on a piste;
- a reserve piste is not opened for it;
- who is seated is chosen as before (Referees are seated while activities are placed);
- a variant SHALL NOT be worse for it on anything dominance is judged on (Variants are
  the non-dominated plans, ordered by preference);
- no referee who fences is left without a pool wave to fence in (Referees who fence) where
  they would have one.

Where one of these would not hold, or where no change of piste is saved, the variant is
planned without it.

**A re-plan keeps the published pistes.** When a published plan is re-planned (`floor-plan`),
an activity that has not started SHALL, of the regular pistes free at its earliest start, take
the one it was published on, before the order above is asked. This holds even where it saves
no change of piste. The rest of "It costs nothing" applies as it does to a first plan.

**Rotating pools.** With "Střídat rozhodčí ve skupinách" on, this does not apply to
pools. They keep the rule for who sits again (Referees are seated while activities are
placed).

#### Scenario: The piste they stand on is free too
- **WHEN** Jan Blažek's pool on piste 2 ends at 13:10, he takes the next pool at 13:15, and pistes 1, 2 and 3 are all free then
- **THEN** the pool is placed on piste 2

#### Scenario: Nothing waits for a piste
- **WHEN** Jakub Záruba's pool on piste 3 ends at 13:55, piste 3 is kept for the pause until 14:00, and piste 1 is free
- **THEN** his next pool starts at 13:55 on piste 1

#### Scenario: The finals referee opens the elimination on the finals piste
- **WHEN** Sword & Buckler's elimination opens on pistes 1 and 2, piste 1 is the finals piste, and its finals referee Jakub Záruba was last seated on piste 1 and Jan Blažek on piste 2
- **THEN** Jakub Záruba referees on piste 1 through the final, and Jan Blažek on piste 2

#### Scenario: A variant is not made worse
- **WHEN** keeping referees on their pistes would end a variant's day six minutes later, or leave shared fencers no room outside the parallel waves where they had it
- **THEN** the variant is planned without it

#### Scenario: A fencing referee keeps their wave
- **WHEN** a referee who fences Sword & Buckler can be relieved for one of its pool waves, and keeping referees on their pistes would leave no wave they can be relieved for
- **THEN** the variant is planned without it

#### Scenario: A started day is re-planned with its referees
- **WHEN** a plan made with "Plánovat rozhodčí" on is published, its first pools have started, and the day is re-planned with nothing else changed
- **THEN** a pool placed on piste 2 stays on piste 2 where it is free at the pool's earliest start, also where piste 1 would save its referee a change

#### Scenario: Rotating pools keep their rule
- **WHEN** "Střídat rozhodčí ve skupinách" is on
- **THEN** the pools' pistes and referees are the same as without this requirement

### Requirement: Pools are numbered by wave
A discipline's pool waves SHALL follow the planned times, not the pistes. A wave is the pools
that start before any pool of that wave has ended; the first pool to start after that opens the
next wave. Pools that start together are therefore in one wave, whether or not their pistes held
a pool of the discipline before.

The planner SHALL number a discipline's pools once they are placed: by wave, then by planned
start, then by the pistes' order in Setup. The first wave's k pools are therefore pools 1 to k,
and the draw heads them with seeds 1 to k in that order (`floor-draw`).

A pool that has started, or that a pin places, SHALL keep its number, and the others share the
numbers left in the same order. Where an official is already drawn in a pool, no renumbering
SHALL make them referee while that pool runs.

Without a schedule there are no waves, and pools are numbered by size, the larger first.

#### Scenario: Thirteen pools on five pistes
- **WHEN** a discipline of thirteen pools is planned on five pistes
- **THEN** pools 1 to 5 run in the first wave on pistes 1 to 5, pools 6 to 10 in the second, and pools 11 to 13 in the third

#### Scenario: A piste joins later
- **WHEN** Sword & Buckler's pools 1 and 2 run from 10:10 to 11:10 on pistes 2 and 3, and pools 3 and 4 start at 11:15 on pistes 1 and 3, piste 1 having held Sabre until then
- **THEN** pools 3 and 4 are both in the second wave

#### Scenario: A started day is re-planned
- **WHEN** pools 1 to 5 have started and the day is re-planned with nothing else changed
- **THEN** every pool keeps its number, its piste and its start

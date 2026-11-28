## MODIFIED Requirements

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


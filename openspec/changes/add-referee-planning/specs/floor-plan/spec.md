## MODIFIED Requirements

### Requirement: A segment's detail
The selected segment's detail SHALL be laid out alike on Kostra and on a variant tab, so
the organizer reads the same places in both.

**On a variant tab it is read only.**
- It says so, and offers "upravit v kostře", which opens Kostra at the same segment.
- Length and window are stated as entered and as planned: "120–180 min → 140 min",
  "bez omezení → 10:00–12:20".
- Pistes and items are shown as on Kostra, not as controls. Pistes not in the lane are
  drawn faded.
- **Each lane card** ends with the planner's result per discipline: pool sizes, bouts,
  times, slack, and a toggle pinning the discipline's k (Decisions are pinned and
  unpinned). The pin fixes the discipline's total k, not its count in this segment, and
  takes effect on the next "Navrhnout".
- **An item split** links to the segment holding the rest: "skupiny 3 ze 6 · zbylé 3 v
  úseku 4".
- **Piste load:** each piste of the segment with the share of the segment's span it is
  in use.
- **Load by referee,** with officials planned, a second box drawn the same way: each
  official seated in the segment, by name, with the share of the segment's span they
  are seated, the most loaded first. A reserve official's row is marked reserve. The
  aggregate rows for the referees and the main referees as a whole are gone: with every
  piste staffed by name and led by a main referee, they say nothing the names do not
  (owner, 2026-11-22).

#### Scenario: No aggregate referee rows
- **WHEN** the organizer opens Skupiny's detail with officials planned
- **THEN** it shows the pistes' load and the load by referee, and no rows for the referees or the main referees as a whole

#### Scenario: Each referee's load
- **WHEN** Skupiny spans 100 minutes and Jan Novák is seated on blocks totalling 55 minutes of it
- **THEN** the load-by-referee box lists "Jan Novák" at 55 %

#### Scenario: Read only, with the way back
- **WHEN** the organizer opens Skupiny on Varianta 1 and chooses "upravit v kostře"
- **THEN** the Kostra tab opens with Skupiny selected and its fields editable

#### Scenario: A pin from the detail
- **WHEN** the organizer pins Sabre Open in Skupiny's detail on Varianta 1, where Sabre has six pools in all
- **THEN** Sabre Open's k is pinned to 6, the toggle reads "připnuto", and the current variants stay as they are until variants are asked for again

### Requirement: The variant's context box
On a variant tab, the context box SHALL show:
- **With a segment selected:** that segment across every variant, a row per variant
  with the segment's planned times, each discipline's count in it as "N ze M" with a
  mark where its k is pinned, and the day's end. The shown variant's row is marked.
- **With the variant's figures** under it, or alone where no segment is selected:
  - each day's end, the slack deviation, the exclusion-set load and any shortage, the
    bracket collisions, the reserve pistes used;
  - the referees (Referees that are not there are shown unasked), the reserve
    referees called, each with discipline, day and times, the highest individual load,
    and the wave each fencing referee fences in;
  - the sensitivity (`floor-planner`), on the working version's tab;
  - the pins, each with what it fixes and its removal, or its gate;
  - on the working version's tab, its difference from the published version (The
    working plan is compared with the published one).

#### Scenario: A segment compared across variants
- **WHEN** the organizer selects Skupiny on Varianta 1, with four variants
- **THEN** the context box lists four rows with Skupiny's times and pool counts in each variant and the day's end, Varianta 1's row marked

#### Scenario: A reserve called is listed
- **WHEN** Varianta 2 seats Petr Dvořák as a Sabre reserve on Saturday 10:00–11:30
- **THEN** its figures list "Petr Dvořák · šavle · sobota 10:00–11:30" among the reserve referees called

### Requirement: Referees that are not there are shown unasked
Where referees limit the plan, the Plan tab SHALL show it without a click (owner,
2026-11-21: the point is to find out that referees are not there).
- **Too few referees.** The planner staffs every placement by name; where no variant
  can be staffed, none is offered and the planner's explanation names the discipline,
  the moment and the place, main or side, that could not be filled (The organizer
  chooses a variant, When there are none).
- **Referees as the limit.** Where the sensitivity names referees or main referees as
  the day's limit, the variant's figures say so in words.
- **Reserves called.** A variant that calls a reserve referee says so on its tab and in
  the segments concerned on the timeline.
- **Officials not planned.** With "Plánovat rozhodčí" off, the variants state that
  referee availability is not checked.

Each variant's metrics carry, per day, the referees available and the main referees
among them.

#### Scenario: Main referees are the limit
- **WHEN** a variant runs five pistes in Skupiny on a day with nine pistes and five main referees
- **THEN** its figures state that the main referees limit the day

#### Scenario: No variant for want of a main referee
- **WHEN** every combination of k leaves a Rapier block on Sunday at 13:40 without a free main referee within the day
- **THEN** no variant is offered, and the explanation reads "chybí hlavní rozhodčí pro rapír, neděle od 13:40"

#### Scenario: Referees unchecked
- **WHEN** "Plánovat rozhodčí" is off and variants are asked for
- **THEN** the variants state that referee availability is not checked

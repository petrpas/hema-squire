## MODIFIED Requirements

### Requirement: The organizer chooses a variant on the Plan tab
The `plan` tab SHALL present the planner's variants, each in its tab after Kostra (A
variant is drawn on the skeleton's timeline). Each states, per discipline, k and the
pool sizes.
- **With a schedule planned,** each variant also states:
  - per day, the last end time;
  - per segment, its planned start and end. A segment with items also states its
    slack and its shortfall or surplus against "Rezerva úseku";
  - the slack deviation;
  - idle time between segments, where a window leaves some;
  - the exclusion-set load;
  - the bracket collisions;
  - the reserve pistes it uses, each with its segment.
- **A discipline that takes over** states its source in place of k.

**The default.** The first variant SHALL be marked as the default.

**Choosing.** Choosing a variant makes it the working version. It is done by the shown
variant's button, "Zvolit jako pracovní", at the head of the tab row (Publishing is a
gate with its obstacles listed).

**When there are none.** Where the planner returns no variant, the tab SHALL show the
planner's explanation in place of the variant tabs. A segment that overruns its fixed length
reads with that length and the minutes it needs: "Eliminace SB má pevnou délku 30 min,
potřebuje 130 min."

**Without a schedule.** With "Plánovat rozvrh" off, the tab SHALL show none of the
following:
- Kostra and the timeline;
- the sensitivity;
- the "Obsazení" section;
- place pins.

Variants then list k and pool sizes per discipline, with no segments.

#### Scenario: Choosing a variant
- **WHEN** the organizer opens the tab of the second variant and chooses it
- **THEN** it becomes the working version, its tab carries the stamp "pracovní", and the `schedule` tab draws it

#### Scenario: Choosing pool counts only
- **WHEN** "Plánovat rozvrh" is off and the organizer chooses a variant
- **THEN** it becomes the working version, stating k and pool sizes per discipline, with no times

#### Scenario: Slack is stated per segment
- **WHEN** a variant plans Eliminace SA at 4 h on 3 h 50 of content
- **THEN** Eliminace SA's lane ends in 10 minutes of slack, and its figures state 13 short of the target

#### Scenario: A fixed length too short
- **WHEN** no variant exists because Eliminace SB is fixed at 30 minutes and needs 130
- **THEN** the tab reads "Eliminace SB má pevnou délku 30 min, potřebuje 130 min." and does not mention a maximum

### Requirement: The skeleton is edited on the Kostra tab
The Kostra tab SHALL hold the tournament's skeleton (`floor-day-skeleton`). No other tab
offers a field for it.

**On the timeline.** Each lane block names its lane, its disciplines, its items and its
pistes. A segment can be dragged to another place in the order; a mark between two
segments inserts a new one there; a "+" after the last adds one at the end; an empty
row under a segment's lanes adds a lane.

**In the detail.** The selected segment's detail edits:
- **its name;**
- **its length,** one of: "pevná" with minutes; "od–do" with a minimum, a maximum or
  both; "určí plánovač", which is a range with neither;
- **its window,** earliest start and latest end, each optional;
- **its lanes,** each a card with:
  - its name, and a control to remove it;
  - each piste as a button that cycles "ne" → "běžně" → "rezerva" → "ne", each state
    drawn differently and named in the button's accessible name;
  - its disciplines, each with three toggles: skupiny, eliminace, finále. A discipline
    that takes over another's pools offers no skupiny. "+ disciplína" adds a discipline
    to the lane;
- **"Přidat dráhu",** which splits the segment or adds a lane.

**A ceremony's half hour.** A new segment is a ceremony of a fixed 30 minutes. A fixed length
of 30 minutes SHALL give way to "určí plánovač" when the segment gets its first piste or
item. Any other entered length stays. A segment that loses its last piste and item, and has
neither a fixed length, a minimum nor a maximum, SHALL be fixed at 30 minutes again.

The detail also moves the segment earlier or later and removes it. These do what
dragging does, and work from the keyboard.

**Kostra draws the skeleton, not the day.** Kostra SHALL NOT simulate how the day runs
(owner, 2026-11-22):
- a segment with a window stands in its window: centred where the window is wider than
  its determined length, else from its earliest start, or ending at its latest end
  where it has only that;
- the segments between two such segments, or between one and the day's start or end,
  fill that gap in order;
- a segment of determined length (fixed, or a maximum) takes that length, the part of a
  range beyond its minimum drawn lighter;
- a segment the planner sizes (no fixed length and no maximum) shares what the gap has
  left, and is never drawn shorter than 30 minutes or its minimum.

Each segment's head states its entered length, not a time. Where entered lengths do not
fit a gap, the blocks overrun it as entered; the planner, not Kostra, settles the times.

**A draft until saved.** Edits are a draft. It is stored two ways (owner, 2026-11-22):
- **"Uložit kostru"** at the head of the tab row stores every day's skeleton and plans
  nothing. It is offered only while there is a draft. The variants shown are then marked
  stale.
- **"Navrhnout varianty"** SHALL save every day's skeleton first, then plan from what was
  saved.
- **Refused.** Where either save is refused, nothing is stored and nothing is planned.
  Each reason is stated at its field in the detail, marks its segment on the timeline,
  and marks the day that holds it. This holds for every refusal, an empty name and a
  length out of range included. The reason says what is wrong with the value.
- **Leaving.** Leaving the tab with a draft unsaved is confirmed, as in floor Setup. The
  dialog offers "uložit a odejít" beside discarding: it saves, and leaves only where the
  save is stored.
- **Refused while leaving.** The dialog SHALL stay open, say that the skeleton was not
  saved, and list each reason, naming its segment where it concerns one. It offers
  "opravit" and "zahodit a odejít". "Opravit" closes the dialog and opens the Kostra tab
  at the first segment with a reason, by day and then by order.
- **Failed while leaving.** Where the save fails without a reason at a field, the dialog
  SHALL stay open, say that saving failed, and offer the same choices again.
- **The dialog's controls.** On a wide screen, cancelling stands at the left and the ways
  to leave stand together at the right, apart from each other, each label on one line.

**Before anything is stored.** The default skeleton is shown as the draft, and the first
"Navrhnout varianty" stores it.

#### Scenario: Asking saves the skeleton
- **WHEN** the organizer changes Skupiny to at most 2 h and asks for variants
- **THEN** the skeleton is stored with Skupiny at most 2 h, and the variants are planned from it

#### Scenario: Saving without planning
- **WHEN** the organizer renames Skupiny and chooses "Uložit kostru"
- **THEN** the skeleton is stored with the new name, no variant is computed, and the Kostra tab reads "uloženo"

#### Scenario: Saving on the way out
- **WHEN** the organizer edits the skeleton, opens Data, and chooses "uložit a odejít" in the dialog
- **THEN** the skeleton is stored and Data opens

#### Scenario: A refused save on the way out
- **WHEN** the organizer clears the name of úsek 1, selects úsek 3, opens Data, and chooses "uložit a odejít"
- **THEN** nothing is stored, Plan stays, and the dialog stays open saying that the skeleton was not saved and that úsek 1 needs its name

#### Scenario: Going to the error
- **WHEN** the dialog names úsek 1 as refused while a variant is shown, and the organizer chooses "opravit"
- **THEN** the dialog closes, the Kostra tab shows úsek 1 in the detail, and the reason stands at its name

#### Scenario: Discarding after a refusal
- **WHEN** the dialog lists the reasons and the organizer chooses "zahodit a odejít"
- **THEN** Data opens and the stored skeleton is unchanged

#### Scenario: Saving fails on the way out
- **WHEN** the organizer chooses "uložit a odejít" and the server cannot be reached
- **THEN** the dialog stays open, says that saving failed, and offers to save and leave again

#### Scenario: A length out of range is marked
- **WHEN** the organizer sets the length of úsek 1 to 0 minutes and chooses "Uložit kostru"
- **THEN** nothing is stored, úsek 1 is marked on the timeline, and its length states in the detail that the value is out of range

#### Scenario: A refused save plans nothing
- **WHEN** the organizer gives Oběd a window 18:30–19:30 on a day ending at 19:00 and asks for variants
- **THEN** nothing is stored, no variant is computed, Oběd is marked on the timeline, and its window states in the detail that it lies outside the day

#### Scenario: A piste cycles through its states
- **WHEN** the organizer clicks piste C of Dráha 1 three times, starting from "ne"
- **THEN** piste C reads "běžně", then "rezerva", then "ne"

#### Scenario: A window holds its segment in place
- **WHEN** Zahájení is fixed at 30 minutes, Skupiny has no length, and Oběd is fixed at 60 minutes in the window 12:00–13:00, on a day from 09:00
- **THEN** Kostra draws Zahájení 09:00–09:30, Skupiny filling 09:30–12:00, and Oběd 12:00–13:00

#### Scenario: A wide window centres its segment
- **WHEN** Oběd is fixed at 60 minutes in the window 11:00–16:00
- **THEN** Kostra draws Oběd 13:00–14:00

#### Scenario: A segment the planner sizes keeps half an hour
- **WHEN** a segment with no length stands in a gap of ten minutes
- **THEN** Kostra draws it 30 minutes long

#### Scenario: An edited length shows at once
- **WHEN** variants planned Zahájení at its fixed 60 minutes, and the organizer changes it to 30
- **THEN** Kostra draws Zahájení 30 minutes long, and every segment after it 30 minutes earlier

#### Scenario: A new segment is given fencing
- **WHEN** the organizer inserts a segment and ticks Sabre's elimination in it
- **THEN** its length reads "určí plánovač"

#### Scenario: An entered length survives the fencing
- **WHEN** the organizer inserts a segment, sets it to a fixed 120 minutes and ticks Sabre's elimination in it
- **THEN** its length stays fixed at 120 minutes

#### Scenario: A segment becomes a ceremony again
- **WHEN** a segment the planner sizes has one item and no piste, and the organizer unticks the item
- **THEN** its length is fixed at 30 minutes, and saving the skeleton is not refused for a missing length

### Requirement: Referees that are not there are shown unasked
Where referees limit the plan, the Plan tab SHALL show it without a click (owner,
2026-11-21: the point is to find out that referees are not there).
- **Too few referees.** The planner staffs every placement by name; where no variant
  can be staffed, none is offered and the planner's explanation names the discipline,
  the moment and the place, main or side, that could not be filled (The organizer
  chooses a variant, When there are none). Where no variant would exist with referees not
  counted either, the explanation SHALL NOT mention referees.
- **Referees as the limit.** Where the sensitivity names referees or main referees as
  the day's limit, the variant's figures say so in words.
- **Reserves called.** A variant that calls a reserve referee says so on its tab and in
  the segments concerned on the timeline.
- **Officials not planned.** With "Plánovat rozhodčí" off, the variants state that
  referee availability is not checked.

Each variant's metrics carry, per day, the referees available and the main referees
among them.

#### Scenario: Main referees short
- **WHEN** a variant runs five pistes in Skupiny on a day with nine pistes and five main referees
- **THEN** its figures state that the main referees limit the day

#### Scenario: No variant for want of a main referee
- **WHEN** every combination of k leaves a Rapier block on Sunday at 13:40 without a free main referee within the day
- **THEN** no variant is offered, and the explanation reads "chybí hlavní rozhodčí pro rapír, neděle od 13:40"

#### Scenario: Referees unchecked
- **WHEN** "Plánovat rozhodčí" is off and variants are asked for
- **THEN** the variants state that referee availability is not checked

#### Scenario: Referees are not the obstacle
- **WHEN** no variant exists because Eliminace SB is fixed at 30 minutes, and none would exist with "Plánovat rozhodčí" off
- **THEN** the explanation names Eliminace SB's fixed length and does not mention a missing referee

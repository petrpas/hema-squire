## MODIFIED Requirements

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

#### Scenario: Asking saves the skeleton
- **WHEN** the organizer changes Skupiny to at most 2 h and asks for variants
- **THEN** the skeleton is stored with Skupiny at most 2 h, and the variants are planned from it

#### Scenario: Saving without planning
- **WHEN** the organizer renames Skupiny and chooses "Uložit kostru"
- **THEN** the skeleton is stored with the new name, no variant is computed, and the Kostra tab reads "uloženo"

#### Scenario: Saving on the way out
- **WHEN** the organizer edits the skeleton, opens Data, and chooses "uložit a odejít" in the dialog
- **THEN** the skeleton is stored and Data opens

#### Scenario: A refused save plans nothing
- **WHEN** the organizer gives Oběd a window 18:30–19:30 on a day ending at 19:00 and asks for variants
- **THEN** nothing is stored, no variant is computed, Oběd is marked on the timeline, and its window states in the detail that it lies outside the day

#### Scenario: A piste cycles through its states
- **WHEN** the organizer clicks piste C of Dráha 1 three times, starting from "ne"
- **THEN** piste C reads "běžně", then "rezerva", then "ne"

#### Scenario: An edited length shows at once
- **WHEN** variants planned Zahájení at its fixed 60 minutes, and the organizer changes it to 30
- **THEN** Kostra draws Zahájení 30 minutes long, and every segment after it 30 minutes earlier

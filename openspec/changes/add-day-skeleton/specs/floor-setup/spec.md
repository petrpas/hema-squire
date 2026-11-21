## MODIFIED Requirements

### Requirement: Days are the tournament's working windows
With "Plánovat rozvrh" on, floor Setup's `schedule` tab SHALL hold the tournament's
days as a table. Each row has these columns:
- a date;
- a start time (od);
- an end time (do), the day's hard ceiling;
- the day's skeleton (`floor-day-skeleton`), stated as text: the segments' names in
  order, with each lane's name after its segment's.

**Editing the skeleton.** The skeleton SHALL be edited in a dialog (`Modal`) opened
from the row. It lists the segments in order. Each segment can be moved up or down,
split into lanes, and removed. A segment or lane edits its items by ticking each
discipline's Skupiny, Eliminace and Finále, and edits its pistes as "ne", "běžně" or
"rezerva".

**Disciplines held that day.** These are derived from the items the day's skeleton
lists. They are not edited separately. A discipline MAY be held on more than one day.

**One-day tournaments.** With "Vícedenní turnaj" off, the table has exactly one row
and offers no "add day".

**How times are read.** Times are wall-clock times in the tournament's timezone
(`day-boundaries`).

**What is refused.** The following SHALL be refused:
- a day whose start is not before its end;
- whatever `floor-day-skeleton` refuses for the day's skeleton.

**What is incomplete.** What `floor-day-skeleton` names incomplete.

**The default.** A tournament that has stated no day SHALL be offered one day, on the
tournament's date, from 09:00 to 19:00, with the default skeleton
(`floor-day-skeleton`). The offer is a default to save, not a stored day.

**Days stored before the skeleton.** Each stored day SHALL be given a skeleton once,
built so that it plans as the day did:
- **Segments from the day's stretches.** Each stretch of the day between its breaks
  becomes a segment. It is named "Turnaj", or "Turnaj 1", "Turnaj 2" where there are
  several. It has no minimum, a window of the stretch's own start and end, and its
  pistes are the pistes that served one of the day's disciplines, as they served it.
- **Items.** Every item of the day's disciplines is listed in every such segment.
  - Where the "finals" parameter read "na konci dne", the finals are listed instead in
    a last segment of the day named "Finále".
  - Where it read "na konci turnaje", they go in that segment of the last day only.
- **Breaks.** Each break becomes a segment without items, named "Přestávka", fixed at
  the break's length, with the break's own window.
- **Sequence pins.** A day's sequence pin splits each of its stretches into one
  segment per pinned discipline, in the pinned order.

#### Scenario: A break outside the day is refused
- **WHEN** the organizer saves a day 09:00–18:00 whose skeleton has a segment with the window 18:30–19:00
- **THEN** the save is refused and the segment states why

#### Scenario: The default day
- **WHEN** a tournament held on 2027-03-06 opens floor Setup for the first time
- **THEN** one day is offered: 2027-03-06, 09:00–19:00, with one segment "Turnaj" holding every item

#### Scenario: A discipline over two days
- **WHEN** Sabre's pools are listed on Saturday's skeleton and its finals on Sunday's
- **THEN** both rows state Sabre among their segments, and nothing is refused

#### Scenario: A stored day becomes a skeleton
- **WHEN** a day 09:00–18:00 with a break 12:00–13:00, served by pistes A–D, existed before this change
- **THEN** its skeleton reads Turnaj 1 (09:00–12:00), Přestávka (fixed 1 h, 12:00–13:00), Turnaj 2 (13:00–18:00), both Turnaj segments holding every item on A–D

### Requirement: Pistes and their availability
With "Plánovat rozvrh" on, floor Setup's `pistes` tab SHALL hold the pistes. Each piste
has a name.

**Where a piste is used.** Which disciplines a piste serves, and when, is decided by the
segments and lanes that list it (`floor-day-skeleton`). The Planše tab states, beside
each piste, the segments that use it, as regular or as reserve. A piste has no days and
no disciplines of its own.

**Free pistes.** A piste that no segment lists SHALL never be planned on. The Planše
tab states that it stays free for use on the spot.

**Removing a piste** that a segment lists SHALL be refused, naming the segments.

**Names.** Piste names SHALL be unique within the tournament.

**Order.** The order in which pistes are listed is their display order.

#### Scenario: A free piste is stated
- **WHEN** piste 6 is listed by no segment
- **THEN** the Planše tab states that piste 6 stays free for use on the spot, and no plan places an activity on it

#### Scenario: Where a piste is used is stated
- **WHEN** piste E is regular in the lane "Dlouhý meč" of Eliminace and reserve in Eliminace LS
- **THEN** the Planše tab states both beside piste E

### Requirement: Parameters have a default and one editor
Floor Setup's `params` tab SHALL hold these parameters:

| Kind | Parameter | Default |
|---|---|---|
| preference | "Rezerva úseku": the slack planned into each segment with fencing, as a percentage of its content | 10 % |
| estimate constant | minimum rest between a person's activities, minutes | 10 |

**Where finals are placed.** No parameter decides it. The skeleton does, by where each
discipline's Finále is listed (`floor-day-skeleton`).

**Rules that are not choices.** A rule that is not a choice SHALL NOT be shown as a
parameter. Pool sizes within a discipline differ by at most one, always
(`floor-planner`), and nothing in Setup states it as a setting.

**The plan's own preferences.** The pool-size preference and the draw weights are the
`plan` tab's (`floor-plan`). Floor Setup offers no field for them.

**Where parameters are edited.** Every parameter SHALL have its default. Each SHALL be
editable in one place only: those above in floor Setup, and the plan's preferences on
the `plan` tab. No other step panel offers a field for one.

**How kinds are labelled.** The kind of each parameter SHALL be stated beside it in
words: "pravidlo", "preference" or "odhad".

**What is refused.** "Rezerva úseku" SHALL be a whole number from 0 to 100.

#### Scenario: A weight is not edited from a step
- **WHEN** the organizer is on the `pools` tab
- **THEN** no field there edits a draw weight, and the weights are read from the `plan` tab's preferences

#### Scenario: Parameters on first opening
- **WHEN** the organizer opens Parametry for the first time
- **THEN** "Rezerva úseku" reads 10 % and the minimum rest reads 10, and no finals parameter is offered

### Requirement: Floor Setup saves as office Setup does
Floor Setup SHALL follow the office Setup's saving rules (`setup-navigation`):
- one save control per tab;
- row tables and dialogs are drafts until the tab is saved;
- leaving the console's Setup with unsaved changes is confirmed.

Each save SHALL be refused with field-level messages rather than partially stored. A
dialog's choices are part of its tab's draft. Closing the dialog keeps them in the
draft and saves nothing.

#### Scenario: Leaving with unsaved pistes
- **WHEN** the organizer has added a piste without saving and follows the rail to `data`
- **THEN** the console asks for confirmation before leaving

#### Scenario: A dialog does not save
- **WHEN** the organizer adds a segment in Saturday's skeleton dialog and closes it
- **THEN** Saturday's row names the new segment, Rozvrh carries the unsaved marker, and nothing is stored until Rozvrh is saved

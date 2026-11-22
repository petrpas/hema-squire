## MODIFIED Requirements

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

**Finals pistes.** A piste MAY be ticked "Finálová", whatever the discipline. A final
and a third-place bout are placed only on a finals piste (`floor-planner`, Finals go
on finals pistes). The tick is off for a new piste.

#### Scenario: A reserve piste is held back
- **WHEN** a segment lists pistes 1–4 as regular and piste 5 as reserve, and its Longsword Open fits on pistes 1–4
- **THEN** the plan uses pistes 1–4 for Longsword Open and leaves piste 5 empty

#### Scenario: A free piste is stated
- **WHEN** piste 6 is listed by no segment
- **THEN** the Planše tab states that piste 6 stays free for use on the spot, and no plan places an activity on it

#### Scenario: Where a piste is used is stated
- **WHEN** piste E is regular in the lane "Dlouhý meč" of Eliminace and reserve in Eliminace LS
- **THEN** the Planše tab states both beside piste E

#### Scenario: A finals piste is marked
- **WHEN** the organizer ticks "Finálová" beside piste A and saves
- **THEN** piste A is a finals piste for every discipline, and the Planše tab shows the tick

### Requirement: Officials and their availability
With "Plánovat rozhodčí" on, floor Setup's `officials` tab SHALL hold the tournament's
officials. Every official is a referee. Each official has:
- **"Šermuje jako"**, an optional link to a person on the floor roster, by person key.
  It is the row's first field.
- **A name.** While "Šermuje jako" names a person, the name field is greyed out and
  shows that person's name, which is the name used. Without a link, the name is typed.
- **"Hlavní rozhodčí"**, a tick, default yes. It marks a referee who can lead a piste
  (`floor-officials`, A block has one main referee).
- **Disciplines.** Each is one of "ne", "běžně", "finálový" or "rezerva", edited in a
  dialog as a piste's disciplines are. "Finálový" is "běžně" and more: the official is
  taken first for that discipline's final and third-place bout (`floor-planner`,
  Finals referees are taken first and spared).
- **Days available.** These are asked only with "Vícedenní turnaj" on. On a one-day
  tournament every official is available on the day.

**Reserve officials.** An official who serves a discipline as reserve SHALL be assigned
to that discipline only where no regular official can fill the role (`floor-officials`).

**Officials who also fence.** An official who also fences SHALL be linked to their
roster person, not entered twice. The planner and the officials assignment read the
link to keep that person off a piste while they fence (`floor-officials`).

**Links that are no longer valid.** A link whose person has left the floor roster SHALL
be stated as such beside the official. The official keeps the last name the link gave.
The link SHALL NOT be dropped silently.

#### Scenario: Choosing the fencer greys out the name
- **WHEN** the organizer chooses Jan Novák in "Šermuje jako"
- **THEN** the name field is greyed out and reads Jan Novák, and the roster and the official refer to the one person key

#### Scenario: A link whose person left is stated
- **WHEN** the linked person's registration is cancelled
- **THEN** the official keeps the name Jan Novák and their disciplines, and the row states that the link no longer finds a person

#### Scenario: A new referee is a main referee
- **WHEN** the organizer adds an official
- **THEN** "Hlavní rozhodčí" is ticked, and the organizer may untick it

#### Scenario: Reserve is per discipline
- **WHEN** Eva serves Longsword Open as regular and Sabre Open as reserve
- **THEN** Eva is assigned in Sabre only where no regular Sabre referee can fill the role

#### Scenario: Finals referee is per discipline
- **WHEN** Eva is "finálový" for Longsword Open and "běžně" for Sabre Open
- **THEN** Eva is taken first for Longsword Open's final and third-place bout, and as any regular referee in Sabre Open

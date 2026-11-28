## MODIFIED Requirements

### Requirement: A day's default skeleton follows its frame
A day that has no stored skeleton SHALL be offered a default, in this order:

| Segment | Length | Items |
|---|---|---|
| Kontrola zbraní a registrace | fixed 45 min, or 60 min where more than 40 persons fence that day | none |
| Zahájení turnaje | fixed 30 min | none |
| Skupiny | no bounds | every discipline's pools |
| Oběd | fixed 60 min, window 11:00–16:00 | none |
| Eliminace a finále | no bounds | every discipline's elimination and finals |
| Vyhlášení | fixed 30 min | none |
| Závěr turnaje | fixed 30 min | none |

Every piste is regular in each segment with items.

**Weapon check by headcount.** "Kontrola zbraní a registrace" SHALL be fixed at 45 minutes
where at most 40 persons fence that day, and at 60 minutes where more do (owner decision
2026-11-28: weapon check is the notorious slow start of the day). "Zahájení turnaje"
follows it at 30 minutes, and late checks are finished during it. The plan does not model
that overlap.
- **Who fences that day:** the persons of the disciplines whose items the offered day
  ticks. They are the disciplines' entrants on the floor roster and a team discipline's
  team members, without withdrawn entries. Each person is counted once, however many
  disciplines they enter, as check-in ticks them.
- **A day offered without items** counts nobody, so it is offered 45 minutes.
- **When it is counted:** when the default is offered. Once a skeleton is stored, its
  length is the organizer's and no later entry or withdrawal changes it.

**Several days.** On a multi-day tournament every day without a stored skeleton is
offered the same frame. Items are ticked only where no day has a stored skeleton, and
then on the first day only. Elsewhere, Skupiny and Eliminace a finále are offered with
no items until the organizer ticks some. A default never moves a deadline away from a
stored day.

**An offer.** The offer is a default to edit and save, not a stored skeleton. It is
stored when variants are first asked for.

**What it never touches.** A stored skeleton SHALL NOT be replaced by the default.

#### Scenario: The default skeleton
- **WHEN** a one-day tournament with pistes A–D opens the Plan tab with no skeleton stored
- **THEN** the seven segments are offered in order, Skupiny holding every discipline's pools and Eliminace a finále every elimination and finals, on A–D

#### Scenario: Several days start from the first
- **WHEN** a two-day tournament with no skeleton stored opens the Plan tab
- **THEN** both days are offered the seven segments, and only Saturday's Skupiny and Eliminace a finále have items ticked

#### Scenario: A stored skeleton is kept
- **WHEN** Saturday has a stored skeleton and Sunday has none
- **THEN** Saturday shows its stored segments, and Sunday is offered the seven segments with no items ticked

#### Scenario: A small day checks in 45 minutes
- **WHEN** a one-day tournament with 38 persons on its floor roster opens the Plan tab with no skeleton stored
- **THEN** "Kontrola zbraní a registrace" is offered fixed at 45 minutes, followed by "Zahájení turnaje" at 30

#### Scenario: A large day checks in 60 minutes
- **WHEN** a one-day tournament with 41 persons on its floor roster opens the Plan tab with no skeleton stored
- **THEN** "Kontrola zbraní a registrace" is offered fixed at 60 minutes

#### Scenario: A person in two disciplines is counted once
- **WHEN** 30 persons fence Longsword and 15 fence Sabre, 6 of them both
- **THEN** the day counts 39 persons and is offered 45 minutes

#### Scenario: The later days of a fresh tournament
- **WHEN** a two-day tournament with 60 persons and no skeleton stored opens the Plan tab
- **THEN** Saturday, whose items are ticked, is offered 60 minutes, and Sunday, offered with no items, 45 minutes

#### Scenario: A stored length is kept
- **WHEN** Saturday's skeleton was stored with "Kontrola zbraní a registrace" at 45 minutes, and the roster has since grown to 50 persons
- **THEN** the Plan tab still shows 45 minutes

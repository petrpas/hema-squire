## ADDED Requirements

### Requirement: A Fencing Time file gives the standing of one of its events
The organizer SHALL be able to upload a Fencing Time tournament file (`.ftx4`) as a
discipline's standing. The organizer SHALL choose which of the file's events it is: the
file knows no HEMA discipline, so Squire SHALL NOT guess one from its weapon.

**What is read.** One row for each fencer in the event's final results:
- the place Fencing Time gave them, equal places sharing;
- first and last name, joined in that order;
- the club, where the file states one;
- the country, a three-letter sporting code (GER, SUI) being read as the country it names.

A fencer whose result is not a place SHALL be listed unplaced. The places SHALL NOT be
computed from pools or bouts, and nothing else of the file SHALL be kept.

#### Scenario: The final places
- **WHEN** the organizer loads a finished event of 42 fencers for Longsword
- **THEN** Longsword's standing holds the 42 in the places the file gives, with their clubs and countries, and its source states the file, the event and 42 rows

#### Scenario: Shared places
- **WHEN** the event's results place two fencers third as a tie
- **THEN** both share third and the next fencer is fifth

#### Scenario: A sporting code
- **WHEN** a fencer's country in the file is GER
- **THEN** their nationality reads as Germany

#### Scenario: A fencer without a club
- **WHEN** the file states no club for a fencer
- **THEN** their row carries no club

### Requirement: A Fencing Time file is loaded only through its preview
Before an event becomes a source, the organizer SHALL see the file's events and, for the
chosen one, its first rows as they would load. An event SHALL be stated by its name where
it has one, and by its weapon, gender, start and number of fencers.

An event that cannot be loaded SHALL be listed with the reason and SHALL NOT be
choosable:
- a team event;
- an event whose results are not final.

Where exactly one event can be loaded, it SHALL be chosen when the preview opens. Loading
over an existing source SHALL state what it costs, as a table's preview does (`A new
source drops the hand order and keeps the person corrections`).

**Refusals.** Each of these SHALL be refused with its own reason, and no source is made:
- a file that is not a Fencing Time tournament;
- a file with no event that can be loaded;
- an event with two fencers whose names are one person, naming them;
- an individual event loaded for a team discipline.

#### Scenario: Several events
- **WHEN** the file holds two finished individual events and one still being fenced
- **THEN** the preview offers the two, lists the third as not finished, and loads the one the organizer chooses

#### Scenario: One event
- **WHEN** the file holds one finished individual event
- **THEN** the preview opens with it chosen and shows its first rows

#### Scenario: Not a Fencing Time file
- **WHEN** the organizer uploads another XML file renamed to `.ftx4`
- **THEN** the upload is refused as not a Fencing Time file, and the current source stands

#### Scenario: A team discipline
- **WHEN** the organizer uploads a Fencing Time file for Longsword Teams
- **THEN** it is refused, stating that team results cannot be loaded from Fencing Time

## MODIFIED Requirements

### Requirement: A discipline's final standing comes from one source at a time
Each discipline SHALL have at most one current source of its final standing. A source is
one of:
- **the office roster**, taken as a snapshot;
- **an uploaded table**;
- **a Fencing Time file**, one of its events.

The Zdroje tab SHALL state, per discipline:
- the current source's kind and label (the file name, for a Fencing Time file with the event, or "Soupiska");
- who loaded it and when;
- its number of rows.

**A replaced source is kept, and not offered.** A source that a newer one replaced SHALL
be kept, with the same facts, and SHALL travel in the tournament export (`data-export`).
The console SHALL NOT list it: nothing can be done with it, since no source is restored.

A source's rows SHALL be frozen when it is loaded. Nothing that later happens in the
office or in the file SHALL change them.

#### Scenario: A source is stated
- **WHEN** the organizer uploaded `longsword.xlsx` with 42 rows for Longsword
- **THEN** Zdroje states for Longsword: a table, `longsword.xlsx`, who uploaded it and when, 42 rows

#### Scenario: A replaced source is not listed
- **WHEN** the organizer loaded the office roster for Sabre and then a table over it
- **THEN** Zdroje states only the table for Sabre, and the tournament export still holds both

#### Scenario: The office changes after the snapshot
- **WHEN** a registration for Sabre is cancelled after Sabre's roster was taken
- **THEN** Board's Sabre source still holds that fencer

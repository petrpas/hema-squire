# board-sources Specification

## Purpose
Define where a discipline's final standing comes from: the office roster taken as a snapshot or an uploaded table read through a preview, one current source at a time, and what loading a new source does to the hand order and the person corrections already standing.

## Requirements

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

### Requirement: The office roster is taken as unplaced rows
Taking the office roster SHALL copy the discipline's seated entries:
- **On an individual discipline,** each seated registration's fencer, with the name,
  club and nationality the office displays, and the HR ID where the office holds it
  confirmed.
- **On a team discipline,** each seated team, with its name and its members.

Queued, cancelled and expired entries SHALL be left out. Every copied row SHALL start
unplaced, listed alphabetically.

A tournament whose office holds no seated entry for the discipline SHALL be told the
roster is empty, and no source is made.

#### Scenario: The queue stays out
- **WHEN** Sabre has 24 seated fencers and 3 queued, and the organizer takes the roster
- **THEN** Board's Sabre source holds the 24, all unplaced, in alphabetical order

#### Scenario: A team discipline
- **WHEN** the organizer takes the roster of Longsword Teams with 6 seated teams
- **THEN** the source holds 6 team rows, each with its members

### Requirement: An uploaded table's columns are recognised by their content
The organizer SHALL be able to upload a CSV or an XLSX (one of its sheets, `A table is
loaded only through its preview`) as a discipline's standing; a Google Sheet is uploaded as either, as Office's import takes one. Its columns SHALL be recognised by what their cells hold. A
column heading SHALL only break a tie between roles its content fits equally. It SHALL
NOT override the content.

The roles are:
- place;
- full name, or first name and last name as two columns;
- club;
- nationality;
- HR ID.

**A column of countries is a nationality.** A column whose cells are mostly read as a
country (either ISO code, the English name, or one of the aliases Squire keeps) SHALL be taken as
nationality, never as club, whatever its heading.

**No LLM** SHALL be involved in recognising columns.

#### Scenario: Club and country swapped
- **WHEN** a table's column headed "Klub" holds CZ, SK, AT, and its column headed "Země" holds club names
- **THEN** the preview proposes the first as nationality and the second as club

#### Scenario: First and last name apart
- **WHEN** a table holds a column of given names and a column of surnames beside it
- **THEN** the preview proposes them as first name and last name, and the loaded rows carry the joined full name

### Requirement: A table is loaded only through its preview
Before a table becomes a source, the organizer SHALL see a preview:
- its first rows under the proposed roles;
- for each column, a choice of its role, including "ignorovat";
- a switch, "příjmení je první", to read names surname first;
- for a workbook of more than one sheet, a choice of the sheet, "List".

The table SHALL become a source only when the organizer confirms the preview.

**Sheets.** The preview SHALL open on the sheet the workbook opens on. Choosing another
sheet SHALL preview that sheet afresh, its roles proposed from its own content. The
source SHALL be read from the sheet chosen, and where the workbook had more than one
sheet its label SHALL name the file and the sheet.

**What a table needs.** A table with neither a name column nor a first-and-last pair
SHALL be refused with that reason.

**Places.** A place column gives the order, and equal places share. A table without a
place column SHALL be ordered by its rows, and no one shares.

**One person once.** Two rows of one table whose names are one person (`board-standing`,
A person is their normalized name) SHALL be refused, naming both rows.

#### Scenario: Reassigning a column
- **WHEN** the preview proposes the third column as club and the organizer sets it to "ignorovat"
- **THEN** the loaded rows carry no club

#### Scenario: Results on another sheet
- **WHEN** the organizer uploads a workbook that opens on its sheet "Fencers" and chooses its sheet "Elim results"
- **THEN** the preview shows that sheet's columns, and the loaded source holds its rows, labelled `<file> · Elim results`

#### Scenario: No place column
- **WHEN** a table holding names and clubs only is loaded
- **THEN** its rows are placed 1, 2, 3, … in the order they stand in the file

#### Scenario: Shared places from a table
- **WHEN** a table's place column reads 1, 2, 3, 3, 5
- **THEN** the standing places the two thirds as sharing third

#### Scenario: Two rows of one name
- **WHEN** a table holds "Jan Novák" on row 4 and "Novák Jan" on row 17
- **THEN** the load is refused, naming rows 4 and 17

### Requirement: A new source drops the hand order and keeps the person corrections
Loading a source for a discipline that already has one SHALL:
- make the new source current, keeping the old one listed;
- delete every ordering rule of that discipline (`board-standing`) in the same act;
- keep every person rule.

Each deletion SHALL be journaled with the loading organizer as its actor.

Before the load, the organizer SHALL be told:
- how many ordering rules will be dropped;
- on a published discipline, that the public standing changes at once.

#### Scenario: Re-uploading a corrected table
- **WHEN** Longsword has 5 hand moves and a correction of Franta's nationality CZ → SK, and the organizer uploads a corrected table
- **THEN** the 5 moves are dropped and journaled, and Franta still reads SK

#### Scenario: Warned on a published discipline
- **WHEN** the organizer starts loading a new table for a published discipline
- **THEN** the confirmation states the number of hand moves dropped and that the public standing changes at once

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

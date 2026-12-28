# results-data-export Specification

## Purpose
Give the organizer the standings of every discipline as data rather than as a picture: one XLSX workbook with a sheet per discipline and one more for a team discipline's fencers, and one JSON document for programs, both taken from Board as it stands.

## Requirements

### Requirement: All standings download as one XLSX and one JSON
Pořadí's export card SHALL offer two actions, **XLSX** and **JSON**, each downloading one
file that holds the tournament's standings across its disciplines, whichever discipline is
chosen.

**When they are offered.** Both SHALL be available while at least one discipline of the
tournament has a placed row. While none has, they SHALL be disabled, and the server SHALL
refuse the request with that reason.

**Where they stand.** The card SHALL set them apart from the chosen discipline's PDF and
PNG, under a label stating that they cover all disciplines.

**Who may download.** Whoever may open Board (`board-console`). Everyone else SHALL be
refused as Board refuses them.

**The files.** They SHALL be named `<tournament slug>-results.xlsx` and
`<tournament slug>-results.json`.

#### Scenario: Another discipline is chosen
- **WHEN** Longsword and Sabre have placed rows and the organizer presses XLSX with Sabre chosen
- **THEN** one file downloads, holding both Longsword and Sabre

#### Scenario: The chosen discipline is empty
- **WHEN** Sabre is chosen with nothing placed, and Longsword has placed rows
- **THEN** PDF and PNG are disabled, and XLSX and JSON are not

#### Scenario: Nothing placed anywhere
- **WHEN** no discipline has a placed row
- **THEN** XLSX and JSON are disabled, and a request for either is refused as having nothing placed

#### Scenario: The files are named for the tournament
- **WHEN** the organizer downloads both on tournament `na-duel-2026`
- **THEN** the files are `na-duel-2026-results.xlsx` and `na-duel-2026-results.json`

#### Scenario: A stranger is refused
- **WHEN** a signed-in fencer outside the tournament's team requests either file
- **THEN** the request is refused as Board refuses them

### Requirement: Both files hold the placed rows of every discipline
Both files SHALL hold every discipline that has at least one placed row, published or not,
in the tournament's discipline order. A discipline with nothing placed SHALL be left out.

Each discipline SHALL hold its placed rows in the standing's order, as Pořadí shows them
when the action is pressed, with every person correction applied (`board-standing`). The
unplaced rows SHALL NOT be in either file. A place SHALL read as the standing numbers it,
two rows sharing a place both stating it.

A nationality SHALL be stated as the country's two-letter code, or as written where it
names no country Squire can identify.

Neither file SHALL state anything about registrations, payments, the source a standing
came from, or the rules that ordered it.

#### Scenario: An unpublished discipline is included
- **WHEN** Longsword is published and Sabre is placed but not published
- **THEN** both files hold Longsword and Sabre

#### Scenario: An empty discipline is left out
- **WHEN** Rapier has a source and no placed row
- **THEN** the workbook has no Rapier sheet, and the JSON no Rapier discipline

#### Scenario: Shared third
- **WHEN** a standing reads 1, 2, 3, 3, 5
- **THEN** its places in both files read 1, 2, 3, 3, 5

#### Scenario: A corrected nationality
- **WHEN** Franta's nationality was corrected from "Czech Republic" to "Slovakia" on Osoby
- **THEN** his row reads SK in both files

### Requirement: The workbook has a sheet per discipline
The XLSX SHALL hold one sheet per discipline, each opening with one header row and holding
one row per placed row beneath it. A team discipline SHALL have a second sheet, as `A team
discipline's fencers have a sheet of their own` fixes.

**Columns of an individual discipline,** in this order: No., Fencer, Nat., Club and HR ID.

**Columns of a team discipline,** in this order: No., Team and Members. A row SHALL be a
team, and Members SHALL hold its members' names joined by commas.

A cell with no value SHALL be empty. No. and HR ID SHALL be numbers, not text.

**A sheet's name.** A sheet SHALL be named by its discipline's name. Characters a workbook
does not allow in a sheet's name SHALL be replaced, and a name longer than the 31
characters allowed SHALL be shortened. Two sheets that would then carry one name, letter
case aside, SHALL be told apart by a number.

**Language.** The headers SHALL be in the console's language, or in English where the
card's English tick is on. Discipline names, fencers' names and clubs SHALL stay as they
are written.

**Text stays text.** A name or a club that begins as a formula does SHALL be stored as text
and read exactly as it is written, never evaluated.

#### Scenario: A sheet per discipline
- **WHEN** Longsword Open, Sabre Open and Team Longsword have placed rows, in that order
- **THEN** the workbook has three sheets of those names, in that order

#### Scenario: A long name
- **WHEN** two disciplines' names share their first 31 characters
- **THEN** the workbook opens without a repair prompt, with two sheets of different names, each at most 31 characters long

#### Scenario: A forbidden character
- **WHEN** a discipline is named "Sword/Buckler"
- **THEN** its sheet's name holds no slash and the workbook opens without a repair prompt

#### Scenario: A team sheet
- **WHEN** team Duelanti is placed 1st with members Petr Paščenko, Jan Blažek and Karel Daneš
- **THEN** its row reads 1, Duelanti, "Petr Paščenko, Jan Blažek, Karel Daneš"

#### Scenario: English headers from a Czech console
- **WHEN** a Czech-speaking organizer ticks English and presses XLSX
- **THEN** the individual sheets' headers read No., Fencer, Nat., Club, HR ID

#### Scenario: A name read as a formula
- **WHEN** a placed fencer's club reads `=HYPERLINK("x")`
- **THEN** the cell shows `=HYPERLINK("x")` as text

### Requirement: A team discipline's fencers have a sheet of their own
Right after a team discipline's sheet, the workbook SHALL hold a sheet of its fencers: one
header row, then one row per member of each placed team.

**Columns,** in this order: No., Team, Fencer, Nat. and Club. No. SHALL be the team's
place and Team the team's name, both repeated on every one of its members' rows, so the
sheet can be sorted and filtered.

**Order.** The teams SHALL follow the standing's order, and a team's members the order the
source carried them in.

**Its name** SHALL be the discipline's name followed by the word for fencers, in the
language of the headers. Where the two do not fit in 31 characters, the discipline's name
SHALL be shortened and the word kept. The rules on a sheet's name in `The workbook has a
sheet per discipline` otherwise apply, as do those on language and on text.

A team whose source carried no members SHALL have no row here. Where no placed team has a
member, the sheet SHALL be left out.

#### Scenario: Fencers with their team
- **WHEN** Duelanti is placed 1st with Petr Paščenko, Jan Blažek and Karel Daneš, and Fénix 2nd with three members
- **THEN** the fencers' sheet holds 6 rows, the first three reading 1 and Duelanti beside one member each, the next three 2 and Fénix

#### Scenario: Beside its team sheet
- **WHEN** Team Longsword and Sabre Open have placed rows, in that order, and the headers are English
- **THEN** the sheets read Team Longsword, Team Longsword – Fencers, Sabre Open

#### Scenario: Teams without members
- **WHEN** a team discipline's source is a table that names only teams
- **THEN** the workbook holds its team sheet and no sheet of its fencers

#### Scenario: A long team discipline's name
- **WHEN** a team discipline's name is 31 characters long
- **THEN** its fencers' sheet is named by the shortened name and the word for fencers, at most 31 characters together

### Requirement: The JSON document states the tournament and its standings
The JSON SHALL be one UTF-8 document of this shape, its field names the same in every
language and unaffected by the English tick:

- `format`: `squire-results`; `version`: `1`;
- `tournament`: `slug`, `name`, `date` (`YYYY-MM-DD`) and `city`;
- `disciplines`: a list, each with `slug`, `name`, `weapon`, `gender`, `material`, `team`,
  `published` and `standing`.

`weapon`, `gender` and `material` SHALL read as the public CSV states them
(`board-publication`).

Each row of `standing` SHALL state `place`, `name`, `club`, `nationality`, `hr_id` and
`members`. On an individual discipline `members` SHALL be null. On a team discipline
`hr_id` SHALL be null and `members` SHALL be a list, each member with `name`, `club` and
`nationality`; it SHALL be empty where the source carried none.

A value Squire does not have SHALL be null, never an empty string and never a missing
field.

#### Scenario: Two disciplines
- **WHEN** Longsword is published with 42 placed and Sabre unpublished with 28
- **THEN** `disciplines` holds two entries of 42 and 28 rows, `published` true on the first and false on the second

#### Scenario: A team's members
- **WHEN** a team discipline taken from the office roster has 6 placed teams of 3 members
- **THEN** its `standing` holds 6 rows, each with 3 `members` stating name, club and nationality

#### Scenario: Missing values
- **WHEN** a placed fencer has neither a club nor an HR ID
- **THEN** their row states `club` and `hr_id` as null

#### Scenario: The console's language does not reach it
- **WHEN** the same standings are downloaded from a Czech console and from an English one
- **THEN** the two documents are equal

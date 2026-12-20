## ADDED Requirements

### Requirement: The published results are also one CSV per tournament
A tournament's published results SHALL also be served as one CSV, at
`/api/tournaments/{slug}/results.csv`, to anyone who may read its results page. It is
for others to transform under their own rules: it states what Squire knows and does not
translate it into any ladder's terms.

**Rows.** One row per placed row of a published discipline, the disciplines in the
tournament's discipline order, each discipline's rows in its standing's order. On a team
discipline a row SHALL be a team, named by the team; its members SHALL have no rows of
their own.

**Columns,** in this order, under a header row of these names:
- `tournament`: the tournament's name;
- `date`: its date, `YYYY-MM-DD`;
- `city`: its city, empty where it has none;
- `discipline`: the discipline's name;
- `weapon`: the discipline's weapon code (`LS`, `SA`, `SB`, …), or the weapon as written
  where it is outside the taxonomy;
- `gender`: `Open`, `Men` or `Women`;
- `material`: `Steel` or `Plastic`;
- `place`: the place, as the public standing numbers it, two rows sharing a place both
  stating it;
- `name`: the name the public standing shows;
- `club`: the club, empty where there is none;
- `nationality`: the country as its ISO alpha-2 code where the nationality names one,
  else the nationality as written, else empty;
- `hr_id`: the HEMA Ratings ID, empty where there is none;
- `results_link`: the absolute address of the discipline's public results
  (`/t/{slug}/results/{discipline}`).

**Encoding.** The file SHALL be UTF-8 opened by a byte-order mark, with fields separated
by semicolons and quoted where they need it.

**A cell read as a formula.** A text cell that begins with `=`, `+`, `-`, `@`, a tab or a
carriage return SHALL be written with a leading apostrophe, so a spreadsheet shows it as
text and does not evaluate it.

**What it never holds:** everything the public results never show — unplaced rows,
unpublished disciplines, the source, anything about registrations or payments.

**What it is not.** No division of any ladder, no country of the tournament, no HEMA
Ratings event ID and no championship flag. No screen links to the address.

**No result yet.** A tournament that may be read but has no published discipline SHALL
answer the header row alone. One that may not be read SHALL be answered as its results
page is: not found.

#### Scenario: Two published disciplines
- **WHEN** Na Duel publishes Sabre (42 placed) and Sword & Buckler (28 placed), in that discipline order, and Longsword is not published
- **THEN** `/api/tournaments/na-duel/results.csv` holds a header row, then 42 Sabre rows, then 28 Sword & Buckler rows, and no Longsword row

#### Scenario: The weapon is Squire's code
- **WHEN** the CSV states Sabre and Sword & Buckler
- **THEN** their `weapon` cells read `SA` and `SB`

#### Scenario: Shared third
- **WHEN** a standing reads 1, 2, 3, 3, 5
- **THEN** the CSV's `place` cells for it read 1, 2, 3, 3, 5

#### Scenario: A fencer without an HR ID
- **WHEN** a placed fencer has no HR ID and no club
- **THEN** their row's `hr_id` and `club` cells are empty

#### Scenario: A team discipline
- **WHEN** Team Longsword is published with 6 placed teams of 3 members
- **THEN** the CSV holds 6 Team Longsword rows, each naming its team, and none for a member

#### Scenario: Unplaced rows stay out
- **WHEN** a roster-sourced discipline holds 24 rows and 22 are placed
- **THEN** the CSV holds 22 rows of it

#### Scenario: A name read as a formula
- **WHEN** a placed row's name reads `=HYPERLINK("x")`
- **THEN** its cell reads `'=HYPERLINK("x")`

#### Scenario: Nothing published
- **WHEN** a published tournament has no published discipline
- **THEN** the CSV holds the header row alone

#### Scenario: A draft tournament
- **WHEN** a visitor holding no credential asks for the CSV of a tournament not yet published
- **THEN** the answer is not found

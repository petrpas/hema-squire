## MODIFIED Requirements

### Requirement: Export scope
Deleted (withdrawn) rows SHALL be excluded from exports. Payment state SHALL be exported in the Paid column. Where
a table lists only free things (`export-tables`, A table of free things has no paid
column), its worksheet SHALL keep the Paid column under its header with the cells left
empty.

#### Scenario: Withdrawn fencer
- **WHEN** a row was deleted in the console before export
- **THEN** the fencer appears in no exported worksheet

#### Scenario: A free discipline's worksheet
- **WHEN** a discipline with a zero entry fee is exported to a new worksheet
- **THEN** the worksheet has its Paid column with every cell under the header empty

### Requirement: A team discipline's worksheet is flat
A team discipline's worksheet SHALL carry the columns position, team, name,
nationality, club, HEMA Ratings identifier, rating, rank and paid, and SHALL list
one row per fighter on a team's roster, in the tab's order of teams and each
team's roster order. A team with no fighter on its roster SHALL be one row stating
its team cells, with the fighter cells empty.

Every row SHALL state its team's number as the position, as the tab numbers teams,
and its team's name and paid, the paid being empty where the discipline is free
(`Export scope`). These three SHALL be repeated on every row of the
team, so the worksheet filters and sorts without parting a fighter from their
team. Unlike every other worksheet, its position therefore numbers teams, not the
worksheet's rows, and is refreshed from the console on every export.

The worksheet SHALL NOT carry the fencer who entered a team, nor the team's member
count against the discipline's bounds.

The team header SHALL read `Tým` (`Team` in English).

#### Scenario: Team cells on every row
- **WHEN** a team discipline listing Wolves with four fighters and Bears with three is exported
- **THEN** its worksheet holds seven rows, four stating position 1, Wolves and Wolves' paid, three stating 2, Bears and Bears' paid

#### Scenario: An empty team is one row
- **WHEN** a seated team has no fighter on its roster yet and the tournament is exported
- **THEN** the team's worksheet holds one row for it with its position, name and paid and empty fighter cells

#### Scenario: No console facts in the sheet
- **WHEN** a team entered by Petr Novák is exported
- **THEN** no cell of the worksheet states Petr Novák as its entering fencer or its member count against the bounds

### Requirement: Repeat-export preservation semantics
Re-exporting to an existing sheet SHALL always refresh the position, rating and rank columns of a table's worksheet, and SHALL write its other cells only when blank or unchanged, preserving downstream manual work. On a team discipline's worksheet the team's name and paid SHALL be refreshed too, since they identify and qualify the team rather than a fighter.

A row SHALL be recognised across exports by its identity: on a team discipline's
worksheet by its team's name together with the fighter — the fighter's HEMA
Ratings identifier where it has one, else the fighter's name, folded — and on
every other worksheet by the fighter alone in the same way. A fighter named on
two teams is therefore two rows, each kept under its own team.

On a free table's worksheet, a Paid cell holding the export's own word for no, in any
language Squire speaks, SHALL be emptied: an earlier export wrote it. Anything else in
that cell is staff's and SHALL be kept, except on a team discipline's worksheet, whose
paid is refreshed whole.

The `Summary` and `Revenue` worksheets SHALL be written whole on every export,
replacing what they held. Each is a report of figures, not a list staff work
through. Neither has a row
identity a merge could keep a cell by, and a preserved figure would be a stale
one. Anything written into either by hand SHALL NOT survive the next export.

These semantics SHALL survive the change of worksheet shape. Existing cells are
addressed by their header name, so a column that remains keeps its contents, a
column that goes is dropped, and a column that arrives is filled. A sheet written
while the format carried `Reg.` and `No.` columns loses them on its next export,
with whatever downstream staff had written into them.

A team discipline's worksheet still in the shape that listed team rows with their
fighters beneath them — recognised by carrying no team column — SHALL be written
whole on its next export, as the Summary is, since none of its rows can be
recognised by the team they belong to. What staff had written into it is lost
that once; every later export merges as above.

What the rating column refreshes to SHALL be the rating the console states,
including an organizer's correction. A correction is therefore never overwritten
by a re-export, and never preserved as a stale cell either: it is written afresh
every time, because it is what the tournament currently holds.

#### Scenario: Manual work survives
- **WHEN** the organizer re-exports after downstream staff corrected a fencer's club in the sheet
- **THEN** the correction is preserved while ratings refresh

#### Scenario: A sheet in an older format keeps what remains
- **WHEN** the organizer re-exports to a spreadsheet written in an older format
- **THEN** cells of the columns that remain keep their contents, the columns the current format drops are gone, and the columns it adds are filled

#### Scenario: The summary is rewritten
- **WHEN** downstream staff typed a note into the Summary worksheet and the organizer re-exports after two more shirts were ordered
- **THEN** the Summary worksheet states the new counts and the note is gone

#### Scenario: The revenue is rewritten
- **WHEN** downstream staff typed a note into the Revenue worksheet and the organizer re-exports with Include finances ticked after a registration was settled
- **THEN** the Revenue worksheet states the new amounts and the note is gone

#### Scenario: A correction is rewritten, not preserved
- **WHEN** the organizer corrects a rating and re-exports twice
- **THEN** the rating column carries the correction both times

#### Scenario: A team worksheet keeps its rows on a re-export
- **WHEN** staff wrote a note into the club cell of a Wolves fighter's row and the organizer exports the team discipline again unchanged
- **THEN** every row stands where it stood, the note is kept, and the Wolves rows still lie together

#### Scenario: A fighter on two teams keeps both rows
- **WHEN** a fighter bound to HEMA Ratings profile 7 is named on both Wolves and Bears and the organizer exports twice
- **THEN** the worksheet holds a Wolves row and a Bears row for that fighter after each export

#### Scenario: An old-shape team worksheet is rewritten once
- **WHEN** the spreadsheet holds a team discipline's worksheet with team rows and fighter rows and no team column, and the organizer exports
- **THEN** the worksheet is replaced by the flat shape, and a note staff had typed into it is gone

#### Scenario: An earlier no is emptied
- **WHEN** a free discipline's worksheet holds Ne in its Paid column from an earlier export and the organizer exports again
- **THEN** those cells are empty, and a Paid cell where staff wrote a note still holds it

### Requirement: The rail states the destination as a link
Where the tournament has a stored destination, the Export phase's rail SHALL state it as a
link that opens the spreadsheet. The export control, the link, the control that forgets
the destination, the JSON download and the PDF of every table (`roster-print`) SHALL
stand on one row, in that order, each as an
icon whose word is its accessible name and whose hint says what it does. The card holding
them SHALL be headed **Export all** (`Exportovat vše`). The English tick SHALL stand above
this card and the open tab's card, not in either (`export-tables`).

Every control of the card SHALL carry a hint saying what it does, opened by hovering or
focusing the control itself, and the card SHALL carry no standing paragraph explaining
them.

While an export is running the link SHALL be withdrawn, and SHALL return when the run
concludes. The withdrawal is how a run states that it is a run: the export has no progress
to report and no interruption to offer, so the one honest signal of "working, then done" is
the destination going away and coming back. It SHALL return on failure as well as on
success — the spreadsheet is still where it is — with the failure stated separately.

#### Scenario: A stored destination is a link on arrival
- **WHEN** the organizer opens the Export phase on a tournament that has a destination
- **THEN** the rail states it as a link, before any export has been run in this visit

#### Scenario: The link withdraws for the run
- **WHEN** the organizer presses export
- **THEN** the link is absent while the export runs and present again once it concludes

#### Scenario: A failed run still leaves the link
- **WHEN** an export fails
- **THEN** the failure is stated and the destination is stated as a link beside it

#### Scenario: The PDF needs no Google access
- **WHEN** the server holds no Google credentials
- **THEN** the card still offers the JSON download and the PDF of every table

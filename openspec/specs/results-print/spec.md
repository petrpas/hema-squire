# results-print Specification

## Purpose
Typeset a Board standing to PDF and PNG, as the organizer prints it for the venue and posts it after the day: which rows print and how they are numbered, the three-part heading and its language, the individual columns and the team template, the paging of the PDF and the split of the PNG, and how the files are named and offered.

## Requirements

### Requirement: A discipline's standing prints to PDF and PNG
Pořadí's operations panel SHALL offer, for the discipline chosen, an export card with
the actions **PDF** and **PNG**. Each SHALL download the discipline's standing typeset
as a document of that format. The same card carries the two actions that cover all
disciplines, which `results-data-export` fixes.

**When it is offered.** Both actions SHALL be available on any discipline with at least
one placed row, whether or not it is published. On a discipline with no placed row they
SHALL be disabled, and the server SHALL refuse the request with that reason.

**Who may print.** Whoever may open Board (`board-console`). Everyone else SHALL be
refused as Board refuses them.

**The files.** Each file SHALL be offered as a download. The PDF SHALL be named
`<tournament slug>-<discipline slug>-results.pdf`. A single PNG SHALL be named
`<tournament slug>-<discipline slug>-results.png`. Where the PNG is split
(`The PDF is paged at 35 rows, the PNG at most 50`), its images SHALL be named
`…-results-1.png`, `…-results-2.png` and onward in standing order, and one press of PNG
SHALL download every one of them as a separate file. The card SHALL state how many
images it downloaded.

#### Scenario: An unpublished discipline prints
- **WHEN** the organizer has placed 20 fencers in Longsword and has not published it
- **THEN** the export card offers PDF and PNG, and both download Longsword's 20 places

#### Scenario: Nothing placed
- **WHEN** every Sabre row is still unplaced
- **THEN** the export card's PDF and PNG are disabled

#### Scenario: The file is named for what it holds
- **WHEN** the organizer downloads the PDF of discipline `SA` on tournament `na-duel-2026`
- **THEN** the file is `na-duel-2026-SA-results.pdf`

#### Scenario: A split PNG is named in order
- **WHEN** the organizer presses PNG on discipline `SA` of `na-duel-2026` with 71 placed rows
- **THEN** two files download, `na-duel-2026-SA-results-1.png` and `na-duel-2026-SA-results-2.png`, and the card states that 2 images were downloaded

#### Scenario: A stranger is refused
- **WHEN** a signed-in fencer outside the tournament's team requests a results PDF
- **THEN** the request is refused as Board refuses them

### Requirement: The printout is the standing's placed rows
The printout SHALL list the discipline's placed rows in the standing's order, as Pořadí
shows them when the action is pressed, with every person correction applied
(`board-standing`). The unplaced rows SHALL NOT print.

The No. column SHALL state each row's place, not its row number. Shared places SHALL
read as the standing numbers them: two fencers sharing third both read 3, and the next
row reads 5.

#### Scenario: Shared third prints
- **WHEN** the fourth placed row shares the place of the third
- **THEN** the printout's No. column reads 1, 2, 3, 3, 5

#### Scenario: The unplaced do not print
- **WHEN** a roster source holds 24 fencers and the organizer has placed 22
- **THEN** the printout holds 22 rows

#### Scenario: A corrected nationality prints
- **WHEN** Franta's nationality was corrected CZ → SK on Osoby
- **THEN** his row prints SK

### Requirement: The printout's heading, columns and language
The printout SHALL carry a heading of three parts on one line:
- the tournament's name, at the left;
- the words "Final Standings", in the centre;
- the discipline's name, at the right.

Below it, an individual discipline SHALL stand as a table of four columns: No.,
Fencer, Nat. and Club. A team discipline SHALL stand as `A team discipline prints its
teams and their members` fixes.

**What a cell states.**
- Fencer SHALL state the row's displayed name: the HR name where an HR ID is set
  (`board-standing`).
- Nat. SHALL state the two-letter code of the row's nationality, or the nationality as
  written where it names no country Squire can identify.
- Club SHALL state the row's club.
- A cell with no value SHALL print empty.

**Language.** The heading's centre word and the column headers SHALL be in the
console's language. Where the export card's English tick is on, they SHALL be in
English. The tournament's and discipline's names, and every name and club, SHALL print
as they are written.

#### Scenario: An English printout
- **WHEN** the organizer ticks English and downloads the PDF of Sabre Open at Na Duel! 2026
- **THEN** its heading reads Na Duel! 2026 at the left, Final Standings in the centre, Sabre Open at the right, and its headers read No., Fencer, Nat., Club

#### Scenario: A Czech printout
- **WHEN** a Czech-speaking organizer downloads the printout with the English tick off
- **THEN** the heading's centre reads Konečné pořadí and the headers are Czech

#### Scenario: A nationality as a code
- **WHEN** a row's nationality was imported as "Czech Republic"
- **THEN** its Nat. cell reads CZ

### Requirement: The printout's look
The printout SHALL be typeset by Typst from a template carried in Squire, set in the
tournament's print face, GFS Neohellenic or Crimson Pro as `roster-print` decides it
("The print face follows the tournament's owner"), from the font files
`roster-print` carries. The output SHALL NOT depend on fonts installed on the host.

**The table.** The heading SHALL be bold, at 1.4 times the rows' size but never
larger than 19pt. The header row SHALL be bold and centred, with
one horizontal rule under it. The table SHALL have no frame, no vertical rules and no
other horizontal rules. No. SHALL be right-aligned, Nat. centred, Fencer and Club
left-aligned. A club or name too long for its column SHALL wrap within its row.

**The top four.** The rows placed 1 to 4 SHALL print their No. and Fencer in bold, as
the public results draw them (`board-publication`). Two rows sharing fourth are both
bold. On a team discipline every team's name SHALL print in bold, not only the top
four's; its place and its members' names SHALL NOT.

**Long names.** The heading's left and right thirds SHALL be of equal width, so the
centre words stand at the middle of the page. A tournament or discipline name too long
for its third SHALL wrap within that third, aligned to the heading's last line, and
SHALL NOT push into the centre.

**Data, not source.** The text the printout prints SHALL be data to the template and
never part of its source: a name, club, tournament or discipline name containing Typst
syntax SHALL print as the characters it is.

#### Scenario: The top four in bold
- **WHEN** a standing reads 1, 2, 3, 3, 5
- **THEN** the No. and Fencer of the first four rows print in bold, and the fifth row's do not

#### Scenario: A long tournament name
- **WHEN** the tournament is named "Mistrovství České republiky v historickém šermu 2026"
- **THEN** its name wraps onto a second line within the heading's left third, and Final Standings stays at the middle of the page

#### Scenario: Typst syntax prints as text
- **WHEN** a fencer's club is entered as `#set page(width: 1cm)`
- **THEN** the printout prints `#set page(width: 1cm)` in the club column and renders at its usual width

#### Scenario: The same on every host
- **WHEN** the printout is rendered on a host with neither GFS Neohellenic nor Crimson Pro installed
- **THEN** it is set in the tournament's print face

#### Scenario: Another organizer's standings
- **WHEN** a tournament whose owner is not on `house_font_owners` downloads its final standings
- **THEN** the printout is set in Crimson Pro, and its pages still hold 35 rows each, filled to their foot

### Requirement: The PDF is paged at 35 rows, the PNG at most 50
The **PDF** SHALL be set on A4 pages holding 35 rows each, the last page holding the
rest. A team discipline's PDF SHALL hold 16 teams to a page, and its PNG at most 20
teams to an image; the rules below apply to those counts as to 35 and 50. The whole PDF SHALL be set in one text size: the largest at which every page
holds its rows, so a full page is filled to its foot and no page spills onto another.

The **PNG** SHALL be one image, as tall as its content, where the standing has at most
50 rows. A longer standing SHALL be split into the fewest images that hold at most 50
rows each, and their sizes SHALL differ by at most one row. Where they differ, the
earlier images SHALL hold the extra rows.

Every PDF page and every image SHALL open with the heading and the header row, so it
reads on its own. Rows SHALL keep their places across pages and images. A later page
or image SHALL NOT renumber from 1.

#### Scenario: Two full pages
- **WHEN** a discipline has 70 placed rows and the organizer downloads its PDF
- **THEN** the PDF has two A4 pages of 35 rows, each opening with the heading and the header row

#### Scenario: A full page is filled
- **WHEN** a discipline has 37 placed rows, none of whose clubs wraps
- **THEN** the first page's 35 rows reach the foot of the page, and the second page's two rows are set in the same size

#### Scenario: Wrapping clubs set the size smaller
- **WHEN** a third of a 70-row standing's clubs wrap onto a second line
- **THEN** the PDF still has two pages, each opening with the heading, in a size smaller than a standing whose clubs do not wrap

#### Scenario: A short last page
- **WHEN** a discipline has 37 placed rows
- **THEN** the PDF's first page holds rows 1 to 35 and its second page rows 36 and 37

#### Scenario: Fifty rows are one image
- **WHEN** a discipline has 50 placed rows and the organizer downloads its PNG
- **THEN** one image holds all 50 rows

#### Scenario: Seventy-one rows split evenly
- **WHEN** a discipline has 71 placed rows and the organizer downloads its PNG
- **THEN** two images download, the first holding places 1 to 36 and the second places 37 to 71, each under the heading and the header row

#### Scenario: Three images
- **WHEN** a discipline has 101 placed rows
- **THEN** three images download, holding 34, 34 and 33 rows

#### Scenario: Exactly two full images
- **WHEN** a discipline has 100 placed rows
- **THEN** two images download, holding 50 rows each

### Requirement: A team discipline prints its teams and their members
A team discipline's printout SHALL be typeset from a template of its own, in the same
page, font and heading as an individual discipline's. It SHALL have no columns and no
header row.

Each placed team SHALL stand as:
- a line stating the team's place and the team's name;
- beneath it, in smaller type, its members' names joined by commas, where the source
  carried members.

It SHALL NOT print a nationality, a club or an HR ID, neither the team's nor a
member's. A team whose source carried no members SHALL be its line alone.

**The PNG's width.** A team PNG SHALL be as wide as its widest line or its heading,
whichever is wider, plus its margins, and never narrower than 26em nor wider than the
48em an individual PNG is. A narrow list SHALL NOT stand in an image mostly empty on
the right.

#### Scenario: A team and its members
- **WHEN** team Duelanti is placed 1st with members Petr Paščenko, Jan Blažek and Karel Daneš
- **THEN** the printout reads 1 and Duelanti, the name in bold, and beneath it, smaller and not bold, Petr Paščenko, Jan Blažek, Karel Daneš

#### Scenario: Every team in bold
- **WHEN** a team discipline has 7 placed teams
- **THEN** all 7 team names print in bold, and none of their places

#### Scenario: No nationality, no club
- **WHEN** a team's members fence for three clubs from two countries
- **THEN** neither a club nor a nationality appears anywhere on the printout

#### Scenario: A team without members
- **WHEN** a team discipline's source is a table that names only teams
- **THEN** each team is one line of place and name, with nothing beneath it

#### Scenario: A narrow team image
- **WHEN** 16 teams with short names and three members each are downloaded as PNG
- **THEN** the image is narrower than an individual discipline's PNG and its heading still stands on one line

#### Scenario: Seventeen teams
- **WHEN** a team discipline has 17 placed teams and the organizer downloads its PDF
- **THEN** the PDF has two pages, the first holding 16 teams

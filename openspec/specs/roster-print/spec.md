# roster-print Specification

## Purpose
Typeset a discipline tab of the Export phase to PDF and PNG, as the organizer posts it before a tournament: which rows, order and columns it prints, where the capacity rule falls, its title and language, the template and font it is set in, and how the file is named and offered.

## Requirements

### Requirement: The printout is the tab as it stands
The roster SHALL list the rows the tab lists, in the order it lists them, with the
filter it applies: the active-only switch and the seeding order as they are set
when the action is pressed. Its position column SHALL number the rows as the tab
numbers them.

Where the tab draws its capacity line, the roster SHALL draw a rule under the last
row above it; where the tab draws no line, the rule SHALL fall under the last row.

#### Scenario: The seeding order prints
- **WHEN** the organizer ticks the seeding order on Sabre Open and downloads its PDF
- **THEN** the PDF lists the fencers in seeding order, numbered as on screen

#### Scenario: Active only prints only the active
- **WHEN** Sabre Open lists 24 fencers, 20 of them paid, and the organizer switches it to active only and downloads its PNG
- **THEN** the PNG lists the 20, numbered 1 to 20

#### Scenario: The capacity rule
- **WHEN** Sabre Open has capacity 24, 24 seated fencers and 3 queued
- **THEN** the roster has a rule under its 24th row and lists the 3 queued below it

### Requirement: The roster's columns, title and language
An individual discipline's roster SHALL carry the columns No., Fencer, Nat., Club,
HRID, Rank and Paid, stating what the tab states for each row; Paid SHALL read yes
or no as the tab's paid column does. A team discipline's roster SHALL carry the
columns `A team discipline prints as a flat roster` fixes. An item category's list SHALL
carry the columns No., Name, Nat., Club, Items and Paid, stating what the tab
states for each row; an items cell too long for one line SHALL wrap within its row.
The Seminars tab is printed as `Each seminar prints as its own list` fixes instead.
A list whose table has no paid column (`export-tables`, A table of free things has
no paid column) SHALL be printed without one, its other columns taking the width.

A printout's title SHALL read the tournament's name and the discipline's or the
category's name joined by a dash.

The headers, the category's name and the yes/no SHALL be in the console's language, or in English where
the English tick is on. The tournament's and the discipline's names, and every
fencer's name and club, and every team's name, SHALL be printed as they are
written.

#### Scenario: A Czech roster
- **WHEN** a Czech-speaking organizer downloads a roster with the English tick off
- **THEN** its headers are Czech and its paid column reads Ano or Ne

#### Scenario: An English roster
- **WHEN** the same organizer ticks English and downloads the roster
- **THEN** its headers read No., Fencer, Nat., Club, HRID, Rank, Paid and the paid column reads Yes or No

#### Scenario: The title
- **WHEN** the organizer downloads the roster of Sabre Open at Na Duel! 2026
- **THEN** its title reads Na Duel! 2026 — Sabre Open

#### Scenario: A seminar list
- **WHEN** a Czech-speaking organizer downloads the PDF of the Seminars tab
- **THEN** the PDF's headers are Czech, and each seminar's list keeps the tab's order

#### Scenario: A rental list
- **WHEN** a fencer borrows a sabre and two masks and the organizer prints the Rentals tab
- **THEN** the fencer's row names the sabre and the masks with their quantity of two

#### Scenario: A free discipline's roster
- **WHEN** the organizer prints a discipline whose entry is free
- **THEN** the roster's columns are No., Fencer, Nat., Club, HRID and Rank, and its frame spans the page

### Requirement: The roster keeps its established look
The roster SHALL be typeset by Typst from a template carried in Squire, set in the
tournament's print face ("The print face follows the tournament's owner") from font
files carried in Squire, in the layout the organizer's
existing `disciplines.typ` fixes: a bold title above a framed table, and
horizontal rules only under the header, under the last row in and under the last
row. The PDF SHALL be set on A4 pages, since it is printed, with the table's header
row repeated at the top of every page. The PNG SHALL be set on one page as tall as
its content, since it is posted. A team discipline SHALL be typeset in the same
look, which there adds a thin rule between one team and the next. An
item category SHALL be typeset in the individual roster's layout; having no capacity
line, its heavier rule falls under its last row. The
output SHALL NOT depend on fonts installed on the host.

The text the roster prints SHALL be data to the template and never part of its
source: a name, club or team name containing Typst syntax SHALL print as the
characters it is.

The PNG SHALL be one image, however long the roster.

#### Scenario: Typst syntax prints as text
- **WHEN** a fencer's club is entered as `#import "x"`
- **THEN** the roster prints `#import "x"` in the club column and renders normally

#### Scenario: A team name prints as text
- **WHEN** a team is named `#set page(width: 1cm)`
- **THEN** the team roster prints that name in the team column and renders at its usual width

#### Scenario: A long roster is one image
- **WHEN** a discipline lists 60 fencers and the organizer downloads its PNG
- **THEN** one PNG holds all 60 rows

#### Scenario: A long roster prints on A4 pages
- **WHEN** a discipline lists 90 fencers and the organizer downloads its PDF
- **THEN** the PDF holds A4 pages, each opening with the header row

#### Scenario: The same on every host
- **WHEN** the roster is rendered on a host with neither GFS Neohellenic nor Crimson Pro installed
- **THEN** it is set in the tournament's print face

### Requirement: A team discipline prints as a flat roster
A team discipline's roster SHALL carry the columns No., Team, Fencer, Nat., Club,
HRID, Rank and Paid — without Paid where the discipline is free (`export-tables`, A
table of free things has no paid column) — and SHALL list one row per fighter on a team's roster, in the
tab's order of teams and each team's roster order. A team's number, its name and
its paid cell SHALL each be one cell spanning all of the team's rows, so a team
name too long for one line wraps within the team's height rather than stretching
its first row. On the A4 PDF a team SHALL NOT be split across pages: a team that
does not fit moves to the next page whole. A team with no fighter on its roster SHALL be one
row stating its number, name and paid, with the fighter cells empty.

No. SHALL number teams as the tab numbers them, not fighters. Paid SHALL read the
team's paid, yes or no, as the tab's team row does. The fighter's cells SHALL state
what the tab states for that fighter.

The roster SHALL NOT print the fencer who entered a team, nor the team's member
count against the discipline's bounds. Those are the console's; the printout is
posted.

The rule the capacity line places SHALL fall under the last fighter of the last
team above the line, and a thin rule SHALL separate each team from the next.

#### Scenario: A team's cells on its first row
- **WHEN** the organizer prints a team discipline whose first team, Wolves, names four fighters and has paid
- **THEN** 1, Wolves and Ano each stand in one cell spanning the four rows, beside each fighter's own cells

#### Scenario: A long team name does not stretch a row
- **WHEN** a team of three is named `Duelanti od Svatého Rocha`, which wraps onto two lines
- **THEN** the name wraps within the team's three rows and each fighter's row keeps its single-line height

#### Scenario: A team is not split across pages
- **WHEN** the PDF's page ends partway through a team's rows
- **THEN** the whole team starts the next page, below the repeated header

#### Scenario: Teams are numbered, fighters are not
- **WHEN** a team discipline lists three teams of four
- **THEN** the roster has twelve rows and its No. column reads 1, 2 and 3, once each

#### Scenario: The console's facts are not printed
- **WHEN** the organizer prints a team entered by Petr Novák naming four of three to five
- **THEN** neither Petr Novák as the entering fencer nor the count 4 against 3–5 appears on the roster

#### Scenario: An empty team still prints
- **WHEN** a seated team has no fighter on its roster yet
- **THEN** the roster lists one row for it with its number, name and paid, and empty fighter cells

#### Scenario: The capacity rule falls between teams
- **WHEN** a team discipline with capacity for two teams lists two seated teams and one waitlisted team, each naming three fighters
- **THEN** the heavier rule falls under the sixth row, the last fighter of the second team

#### Scenario: An English team roster
- **WHEN** the organizer ticks English and prints a team discipline
- **THEN** its headers read No., Team, Fencer, Nat., Club, HRID, Rank, Paid

### Requirement: The print face follows the tournament's owner
Every printout Squire typesets for a tournament (its rosters here, its final
standings in `results-print`) SHALL be set in one of two faces Squire carries:
**GFS Neohellenic**, the house face, or **Crimson Pro**, the face of every other
tournament.

A tournament SHALL print in the house face when its Tournament Owner's account
address is one of the addresses the deployment setting `house_font_owners` lists.
Squire SHALL compare addresses without regard to letter case or surrounding
whitespace. Every other tournament SHALL print in Crimson Pro. That includes a
tournament with no owner, one whose owner's account has no address, and every
tournament on a deployment whose setting is empty.

The face SHALL be decided at each download from the owner the tournament has at
that moment, and SHALL NOT be stored. A tournament transferred to another owner
prints in that owner's face from its next download, and a change to the setting
applies to every tournament, past ones included, once the deployment restarts.
The face SHALL NOT depend on who downloads the printout: a console team member of
a house tournament gets the house face, and the owner downloading from someone
else's tournament gets Crimson Pro.

The addresses SHALL live only in the deployment's configuration and SHALL NOT
appear in the repository.

#### Scenario: A house tournament
- **WHEN** the setting lists `owner@example.org` and that account owns the tournament
- **THEN** its rosters and its final standings print in GFS Neohellenic

#### Scenario: Another organizer's tournament
- **WHEN** the setting lists `owner@example.org` and another account owns the tournament
- **THEN** its rosters and its final standings print in Crimson Pro

#### Scenario: Letter case does not matter
- **WHEN** the setting lists `Owner@Example.org ` and the owner's address is `owner@example.org`
- **THEN** the tournament prints in GFS Neohellenic

#### Scenario: An empty setting
- **WHEN** the deployment sets no `house_font_owners`
- **THEN** every tournament prints in Crimson Pro

#### Scenario: The downloader does not choose the face
- **WHEN** a console team member who is not on the list downloads a roster of a tournament whose owner is on it
- **THEN** the roster prints in GFS Neohellenic

#### Scenario: A transferred tournament
- **WHEN** a house tournament is transferred to an owner not on the list
- **THEN** its next roster download prints in Crimson Pro

### Requirement: A discipline and an item category print to PDF and PNG
A discipline tab and an item category tab of the Export phase SHALL each offer two
actions, **PDF** and **PNG**, each downloading the tab's table typeset as a document
of that format. The Fencers, Summary and Revenue tabs SHALL NOT offer them.

The file SHALL be named `<tournament slug>-<discipline slug>`, or
`<tournament slug>-<category>` for an item category, with the format's extension,
and SHALL be offered as a download. The category in a file's name SHALL be the
same in every language.

#### Scenario: A discipline offers both
- **WHEN** the organizer opens the Sabre Open tab
- **THEN** its rail card offers PDF and PNG

#### Scenario: Seminars and rentals offer both
- **WHEN** the organizer opens the Seminars tab and then the Rentals tab
- **THEN** each tab's rail card offers PDF and PNG

#### Scenario: Other tabs do not
- **WHEN** the organizer opens the Fencers, Summary or Revenue tab
- **THEN** its rail card offers neither PDF nor PNG

#### Scenario: The file is named for what it holds
- **WHEN** the organizer downloads the PNG of Sabre Open on tournament `na-duel-2026` whose discipline slug is `SA`
- **THEN** the file is `na-duel-2026-SA.png`

#### Scenario: An item category's file
- **WHEN** a Czech-speaking organizer downloads the PDF of the Rentals tab on tournament `na-duel-2026`
- **THEN** the file is `na-duel-2026-rental.pdf`

### Requirement: Each seminar prints as its own list
The Seminars tab SHALL print one list per seminar the tournament offers, in the order
it offers them. Each SHALL be titled with the tournament's name and the seminar's name
joined by a dash, and SHALL list those who selected that seminar, in the tab's order
and under its active-only switch where the seminar is priced, numbered from 1. Someone who selected two seminars
SHALL be on both lists. The tab on screen SHALL stay one table.

A seminar's list SHALL carry the columns No., Name, Nat., Club and Paid, without Paid
where that seminar is free. Where the seminar asks for an option or allows more than
one piece, a column before Paid SHALL state the answer and any quantity above one,
headed by the option's label, or by the word for quantity where it has no option.

The **PDF** SHALL be one file, each seminar starting on a new page. The **PNG** SHALL
be one image per seminar: a single press SHALL download them all, and the card SHALL
state how many. Several images SHALL be named `<tournament slug>-seminar-1.png`,
`<tournament slug>-seminar-2.png` and onward in the order of the seminars; one alone
SHALL carry no number. A seminar nobody is listed on SHALL be printed as its title and
header row.

Every other item category SHALL print as one list with its items column.

#### Scenario: Two seminars in one PDF
- **WHEN** a tournament offers the seminars Rapier Basics and Messer and the organizer downloads the Seminars PDF
- **THEN** one file holds Rapier Basics' list and, from a new page, Messer's, each under its own title and numbered from 1

#### Scenario: Two seminars as images
- **WHEN** the organizer of `na-duel-2026` presses PNG on the same tab
- **THEN** `na-duel-2026-seminar-1.png` holds Rapier Basics, `na-duel-2026-seminar-2.png` holds Messer, and the card states that 2 images were downloaded

#### Scenario: On both lists
- **WHEN** a fencer signed up for both seminars
- **THEN** they are on both lists, and on one row of the tab on screen

#### Scenario: A free seminar beside a paid one
- **WHEN** Rapier Basics is free and Messer costs 300
- **THEN** only Messer's list has a paid column

#### Scenario: A seminar that asks something
- **WHEN** a seminar asks for an option labelled Úroveň
- **THEN** its list has a column headed Úroveň with each person's answer

### Requirement: Every table prints as one PDF
The **Export all** card SHALL offer an action downloading the export tables as one PDF
named `<tournament slug>-export.pdf`. The PDF SHALL hold, in the band's order, the
Fencers table, every discipline, every item category and the Summary, and last the
Revenue only where **Include finances** is ticked (`export-revenue`).

Every table SHALL start on a new page under its own title, which reads the
tournament's name and the table's name joined by a dash, and SHALL be set on A4 with
its header row repeated on every page it runs to. A discipline or an item category
SHALL be typeset as its own PDF is, so the seminars SHALL be one list each. The Fencers table SHALL carry the columns No.,
Name, Nat., Club, HRID, Disciplines and Paid. The Summary and the Revenue SHALL carry
the tables, columns and figures their worksheets carry (`export-summary`,
`export-revenue`), and the Revenue's title SHALL state the currency of its amounts.

The PDF SHALL follow what the organizer has set in the phase: the active-only switch
on every table it narrows on screen, the seeding order on every individual
discipline, and the English tick on all of it. It SHALL NOT depend on which tab is
open. A table that lists nobody SHALL be printed as its title and header row, so that
a reader sees that nobody is on it.

The PDF SHALL be set in the tournament's print face. While it is being made the
action SHALL be disabled, and a failure SHALL be stated in the card.

#### Scenario: Everything in one file
- **WHEN** a tournament offering Sabre Open, a team longsword, two seminars and rentals is exported as one PDF with Include finances off
- **THEN** one file holds Fencers, Sabre Open, the team longsword, Rentals, each seminar and Summary in that order, each starting on a new page, and no Revenue

#### Scenario: With finances
- **WHEN** the organizer ticks Include finances and downloads the PDF
- **THEN** its last table is the Revenue, stating the figures the Revenue tab states

#### Scenario: The switches reach every table
- **WHEN** the organizer has the active-only switch and the seeding order on, stands on the Merch tab and downloads the PDF
- **THEN** every list of priced things holds the paid only, every free one holds everybody, and every individual discipline is in seeding order

#### Scenario: A discipline reads as its own PDF
- **WHEN** the organizer downloads Sabre Open's PDF and the PDF of everything without changing anything between
- **THEN** both list the same fencers in the same order under the same numbers, with the capacity rule in the same place

#### Scenario: An empty table is stated
- **WHEN** nobody has borrowed equipment and the tournament offers it
- **THEN** the PDF holds the Rentals title and header row with no rows under it

#### Scenario: An event without disciplines
- **WHEN** an event offering only one seminar is exported as one PDF
- **THEN** the file holds Fencers, that seminar's list and Summary

#### Scenario: A draft
- **WHEN** the PDF is asked for on an unpublished tournament
- **THEN** it is refused with a reason naming publication

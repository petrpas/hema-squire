## MODIFIED Requirements

### Requirement: Each tab states its own columns and order
Every tab but Summary and Revenue SHALL open with a **position** column numbering its rows
from 1 in the order they are displayed — after the tab's filter and in the tab's
own order. On a discipline tab the numbering SHALL run straight across the
capacity line, so the first fencer below it states how far past capacity they
stand; the line itself SHALL carry no number. On screen the position SHALL be drawn as the
table's gutter, as **Position in the list** (`etl-console`) draws it, with no heading; the
copy SHALL head it `Poř.` (`Pos.` in English), as the spreadsheet does.

The **Fencers** tab SHALL list, after the position, name, nationality, club, HEMA
Ratings identifier, disciplines and paid, in registration order.

An **individual discipline** tab SHALL list, after the position, name,
nationality, club, HEMA Ratings identifier, rating, rank and paid, ordered by
paid then registration order.

A **team discipline** tab SHALL list its teams, ordered by paid then the moment
the team entered, each team stating after the position its name and paid — the
standing of the registration it was entered on. The fencer who entered the team
SHALL be stated by a hint over the team's name, and not in the row; the team's
member count against the discipline's bounds SHALL NOT be stated on this tab,
since the roster beneath it shows who is on it. Each team's fighters
SHALL stand beneath it in roster order, each stating name, nationality, club,
HEMA Ratings identifier, rating and rank, and no paid of its own: a fighter holds
no registration, and a team is paid for once. The position column SHALL number
teams, not fighters, since the tab is read as a list of teams.

An **item category** tab SHALL list, after the position, name, nationality, club,
the items the fencer selected in that category with their quantities, and paid,
ordered by paid then registration order. It SHALL list only fencers holding a
selection in that category.

The **Summary** tab SHALL list the columns and rows `export-summary` fixes. It
carries no position column, because its order is the offer's and a number
stating a place in it would state nothing. The **Revenue** tab SHALL list the
columns and rows `export-revenue` fixes, without a position column for the same
reason.

A row a deletion has taken out of the table SHALL appear in no tab, as it appears
in no export.

The columns that state a number — the position, the HEMA Ratings identifier,
the rating and the rank — SHALL stand right-aligned with their digits in columns
under one another; every other column SHALL stand left-aligned.

Where a row is bound to a HEMA Ratings profile, its nationality and club SHALL be
stated as HEMA Ratings records them, over what the fencer gave; a value the
profile does not carry SHALL leave the fencer's own standing. A row with no
profile SHALL state what the fencer gave. The nationality SHALL be stated as its
ISO code in every case.

Every paid column this requirement names SHALL be left out where `A table of free
things has no paid column` says so.

The paid column SHALL state the registration's settled state as yes or no and
nothing else — settled as `payment-ledger` derives it, from a live waiver or a
lane credited to within tolerance, never from a mark a reader could find
disagreeing with the money behind it. A registration settled short of its total
SHALL read as paid here;
what it still owes is stated in the Payments phase, which is where that shortfall
is worked. This narrows `payments`' rule that a settled registration short of its
total states the shortfall, and it is narrowed deliberately: these tables are
read by a check-in desk and consumed by a spreadsheet downstream, where a column
that is sometimes a word and sometimes a sum can be neither counted nor filtered.

#### Scenario: The fencers table is the whole tournament
- **WHEN** the organizer opens the Fencers tab
- **THEN** every fencer the tournament knows is listed in registration order with their disciplines and their paid mark

#### Scenario: HEMA Ratings speaks for a bound fencer
- **WHEN** a fencer who left the club blank is bound to a profile that records a club
- **THEN** every tab and the worksheet state the profile's club and its nationality code

#### Scenario: Rows are numbered as displayed
- **WHEN** the organizer switches a tab of thirty fencers, twenty of them paid, to active only
- **THEN** the position column reads 1 to 20 down the table

#### Scenario: The numbering runs across the line
- **WHEN** a discipline of capacity 24 has 24 seated fencers and 3 queued
- **THEN** the first fencer below the line is numbered 25 and the line has no number

#### Scenario: An item tab lists only its buyers
- **WHEN** four of thirty fencers ordered a T-shirt
- **THEN** the Merch tab lists those four and states which shirt each ordered

#### Scenario: Quantity is stated
- **WHEN** a fencer ordered two T-shirts
- **THEN** their row states the item with its quantity

#### Scenario: The summary has no position column
- **WHEN** the organizer opens the Summary tab
- **THEN** its first column is the item

#### Scenario: The revenue has no position column
- **WHEN** the organizer opens the Revenue tab
- **THEN** its first column names what each line prices

#### Scenario: A deleted row is in no tab
- **WHEN** a row is deleted on the Fencers phase and the organizer opens Export
- **THEN** it appears on no tab

#### Scenario: A tolerated shortfall reads as paid
- **WHEN** a registration is settled within tolerance for 50 less than its total
- **THEN** its paid column reads yes on every tab, and the shortfall is stated on Payments

#### Scenario: A registration owing nothing has not paid
- **WHEN** a fencer's entries all sit in a queue, so the registration is priced at zero and has been credited nothing
- **THEN** their paid column reads no on every tab

#### Scenario: A team tab reads as teams with their fighters
- **WHEN** the organizer opens the tab of a team discipline holding six teams of four
- **THEN** six numbered team rows are listed, each with its four fighters beneath it stating their ratings and ranks, and no fighter carries a paid cell

#### Scenario: A team row states only its name and paid
- **WHEN** the organizer opens a team tab whose team Wolves was entered by Petr Paščenko and names four of three to four
- **THEN** Wolves' row reads its number, Wolves and its paid, with no "entered by" and no member count in it

#### Scenario: Who entered a team is a hint
- **WHEN** the organizer points at Wolves' name on the team tab
- **THEN** a hint states that Petr Paščenko entered the team

### Requirement: Every tab filters to the paid
Each tab but Summary, Revenue and a table of free things SHALL offer a switch between all rows and active
rows only. The Summary and Revenue tabs SHALL NOT offer it: their columns already
state the paid and the unpaid side by side, and narrowing them would empty one
of them. Active SHALL
mean the registration is settled — whether Squire collected the money or the
organizer waived the price by hand — so that the switch answers the same question
on a tournament whose payments Squire does not handle. A registration credited
nothing and waived by nobody SHALL NOT be active, whatever it owes.

A table of free things (`A table of free things has no paid column`) SHALL NOT offer the
switch and SHALL list all its rows whatever the switch holds: nobody on it has anything
to settle, and narrowing it would empty it. This SHALL hold wherever the table goes. In
print a free seminar's list SHALL hold everyone who selected it, even where the Seminars
tab also offers priced ones and is narrowed on screen.

On an item tab the switch SHALL narrow the tab's own population: those who
ordered the item **and** paid.

The switch SHALL filter and nothing else: it SHALL NOT change the order a tab
lists its rows in.

The switch SHALL hold one value for the whole band. Moving between tabs SHALL
keep it, a free table between them included, so that an organizer who has narrowed to the paid keeps reading the paid
on every tab they open.

#### Scenario: The switch narrows to the paid
- **WHEN** twenty of thirty fencers have paid and the organizer switches the Fencers tab to active only
- **THEN** twenty rows are listed

#### Scenario: A hand-marked registration is active
- **WHEN** the tournament's payments are handled outside Squire and the organizer has marked a registration paid by hand
- **THEN** that registration is listed under active only

#### Scenario: A reversed credit takes a row off the active list
- **WHEN** the organizer reverses the credited transaction that had settled a registration
- **THEN** the next read of any tab lists that registration under all rows and not under active only

#### Scenario: The switch holds across tabs
- **WHEN** the organizer switches the Merch tab to active only and moves to the Fencers tab
- **THEN** the Fencers tab lists only the paid, and its switch is on

#### Scenario: The summary is not narrowed
- **WHEN** the organizer has switched the Merch tab to active only and opens Summary
- **THEN** the summary states both its paid and its unpaid counts, and on returning to Merch its switch is still on

#### Scenario: An item tab narrows twice
- **WHEN** four fencers ordered a T-shirt and two of them have paid, and the organizer switches the Merch tab to active only
- **THEN** those two are listed

#### Scenario: A free table is not narrowed
- **WHEN** the organizer has switched Sabre Open to active only and opens the Seminars tab, where every seminar is free
- **THEN** everyone signed up is listed and no switch is offered, and on returning to Sabre Open its switch is still on

#### Scenario: A free event
- **WHEN** nothing an event offers costs anything
- **THEN** neither its Fencers tab nor any item tab offers the switch, and each lists everyone

#### Scenario: A free seminar printed beside a priced one
- **WHEN** the Seminars tab offers a free and a priced seminar and is switched to active only, and the organizer prints it
- **THEN** the free seminar's list holds everyone who selected it and the priced one's the paid only

### Requirement: A tab's controls are the phase's operations
Above its table, the Export phase SHALL show only the band. The controls acting on
the open tab SHALL be offered in the phase's operations rail, as every other
phase offers its operations there:
- the active-only switch, on every tab but Summary, Revenue and a table of free things,
- on a discipline tab, the seeding order tick,
- the copy action,
- on a discipline tab, the HR ratings refresh,
- on a discipline tab and an item category tab, the PDF and PNG actions
  (`roster-print`).

The copy, the ratings refresh, the PDF and the PNG SHALL stand in one row as
icons, in that order — the copy a copy icon, the refresh a refresh icon, the
others their format — each named by its word for assistive technology and
carrying a hint that opens on hovering or focusing it and says what pressing it
does, as the actions of the export card do. The ratings refresh's hint SHALL say
that it refreshes the whole tournament, not the open discipline alone. Neither
the copy nor the refresh SHALL be a text button.

These controls SHALL be grouped in one card headed by the open tab's name, so
that the organizer can see which table a switch or a copy acts on without looking
back at the band. The card SHALL follow the selected tab: moving to another tab
SHALL keep the switch and the seeding order as they were, and SHALL offer the
seeding order and the ratings refresh only where that tab is a discipline, and the
PDF and PNG only where it is a discipline or an item category.

The English tick SHALL stand in the rail above both cards — the open tab's and
the export card, headed **Export all** (`Exportovat vše`) — because it governs
what leaves the phase by the copy, the printouts and the spreadsheet alike, not
what one tab shows. The **Include finances** tick (`export-revenue`) SHALL sit in
the export card, because it governs what the spreadsheet write and the PDF of every
table carry.

The outcome of a copy or a ratings refresh SHALL be stated in the card that
offered it.

#### Scenario: Nothing but the band above the table
- **WHEN** the organizer opens the Export phase
- **THEN** no switch, tick or button stands between the band and the table

#### Scenario: The card names the tab it acts on
- **WHEN** the organizer opens the Merch tab
- **THEN** the rail holds a card headed Merch with the active-only switch, the copy, the PDF and the PNG, and neither the seeding order nor the ratings refresh

#### Scenario: The card follows the tab
- **WHEN** the organizer switches Merch to active only and opens the Sabre Open tab
- **THEN** the card is headed Sabre Open, its switch is still on, and it offers the seeding order and the ratings refresh

#### Scenario: The seeding order holds across disciplines
- **WHEN** the organizer ticks the seeding order on Sabre Open, opens Merch and then Longsword
- **THEN** Merch offers no seeding order, and Longsword is listed in seeding order with the tick on

#### Scenario: The summary card offers the copy alone
- **WHEN** the organizer opens the Summary tab
- **THEN** the rail holds a card headed Summary with the copy action and no switch, tick or refresh

#### Scenario: The revenue card offers the copy alone
- **WHEN** the organizer opens the Revenue tab
- **THEN** the rail holds a card headed Revenue with the copy action and no switch, tick or refresh

#### Scenario: The copy is an icon with a hint
- **WHEN** the organizer hovers or focuses the copy action on any tab
- **THEN** it is a copy icon, and a hint opens beside it saying it copies the table to the clipboard

#### Scenario: A discipline's actions in one row
- **WHEN** the organizer opens the Sabre Open tab
- **THEN** the copy, the ratings refresh, the PDF and the PNG stand in one row of icons in that order, each with its hint, and the refresh's hint says it refreshes the whole tournament

#### Scenario: The English tick stands above both cards
- **WHEN** a Czech-speaking organizer opens the Export phase
- **THEN** the English tick stands in the rail above the open tab's card and the card headed Export all, and is in neither

#### Scenario: The finances tick stays with the spreadsheet write
- **WHEN** a Czech-speaking organizer opens the Export phase
- **THEN** the card headed Export all holds Include finances, unticked

#### Scenario: A copy reports where it was asked
- **WHEN** the organizer copies a tab from the rail card
- **THEN** the card states how many rows were copied

## ADDED Requirements

### Requirement: A table of free things has no paid column
A table SHALL carry no paid column where nothing it lists costs anything, since a "no"
on every row would read as a debt nobody has:

- a discipline's table, where the discipline's entry fee is zero
- an item category's table, where every item the tournament offers in that category is
  priced at zero
- the Fencers table, where nothing the tournament offers costs anything

A thing SHALL count as free only where every price it states is zero: its early price
and its EUR price as well as its ordinary one. A price not yet decided SHALL NOT count
as zero. Discounts, discount codes and waivers SHALL NOT make a table free, since they
lower what a person owes and not what the thing costs.

The column SHALL be left out on screen, in the copy and in the printouts. The
worksheet SHALL keep the column and leave its cells empty (`data-export`), so that the
shape of the spreadsheet does not depend on a price. The column SHALL return once
something in the table is priced. A category offering both free and priced items SHALL
keep it for all its rows on screen and in the copy. In print each seminar is a list of
its own (`roster-print`) and SHALL be judged by its own price.

Leaving the column out SHALL change nothing else. Rows keep the order they had. That the
active-only switch does not reach such a table is fixed by `Every tab filters to the
paid`. The Summary and the Revenue
keep their columns, which hold counts and amounts.

#### Scenario: A free seminar at a paid tournament
- **WHEN** a tournament with paid disciplines offers seminars, all at zero, and the organizer opens the Seminars tab
- **THEN** the table has no paid column, and the Fencers tab and the paid disciplines keep theirs

#### Scenario: A free discipline
- **WHEN** a discipline's entry fee is zero and the organizer opens, copies and prints its tab
- **THEN** neither the screen, the copy nor the printout has a paid column

#### Scenario: One priced item keeps the column
- **WHEN** a tournament offers one free seminar and one for 300
- **THEN** the Seminars tab states paid on every row, and in print the free seminar's list has no paid column and the other's has

#### Scenario: Free only until a date
- **WHEN** a discipline's early fee is zero and its ordinary fee is 500
- **THEN** its table keeps the paid column

#### Scenario: A free event
- **WHEN** nothing an event offers costs anything
- **THEN** neither its Fencers table nor any item table has a paid column, and the Summary still counts its lines

#### Scenario: A discount is not a free thing
- **WHEN** every fencer of a priced discipline holds a code covering the whole fee
- **THEN** the discipline's table keeps its paid column

#### Scenario: A price brings the column back
- **WHEN** the organizer prices a seminar that was free, the only one offered
- **THEN** the Seminars tab states paid again

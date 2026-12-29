# export-tables Specification

## Purpose
Fix what leaves a tournament as a table: the Export phase's band of tabs — the fencer list, one per individual discipline, one per extra-item category — their columns and order, the paid filter, the seeding roster and its capacity line, the organizer's correction of a rating, and the two ways a table leaves the screen.

## Requirements

### Requirement: The Export phase is a band of tables
The Export phase SHALL replace the single fencer table with a band of tabs, each
tab one table. The band SHALL be derived from the tournament rather than fixed:
a **Fencers** tab first, then one tab per discipline — individual and team
alike — in the tournament's discipline order, then one tab per extra-item category for which
the tournament offers at least one item, goods categories before programme
categories, then a **Summary** tab, whose table `export-summary` fixes, and
last a **Revenue** tab, whose table `export-revenue` fixes. Every tournament
has both.

A category the tournament offers nothing in SHALL have no tab, and a category
the tournament does offer SHALL have one whatever it is — a tournament selling
parking or running a seminar SHALL be exported as completely as one selling
T-shirts. A **team** discipline SHALL have a tab on the same terms as an
individual one: its fighters carry ratings, and rating and rank are stated on a
discipline tab and nowhere else, so a team discipline's fighters would otherwise
have their ratings fetched with nothing to show them. What that tab holds is
teams rather than registrations, which **Each tab states its own columns and
order** fixes.

The band SHALL stand on the line of the phase's title where both fit, and SHALL be as long as its tabs and end at its last tab. It SHALL NOT
draw an empty stretch of frame after it. Where the tabs are wider than the
screen, the band SHALL be one full-width strip that scrolls, as every other tab
band in the console is, and the selected tab SHALL be kept visible in it.

#### Scenario: Tabs follow what the tournament offers
- **WHEN** a tournament offering two individual disciplines, a rental and a merch item is exported
- **THEN** the band holds Fencers, the two disciplines, Rentals, Merch, Summary and Revenue, and no afterparty or seminar tab

#### Scenario: A category with no items has no tab
- **WHEN** the same tournament has no afterparty item
- **THEN** no afterparty tab is shown, and the tournament's export is complete without one

#### Scenario: An unnamed category is not omitted
- **WHEN** a tournament offers a seminar and an item in the "other goods" category
- **THEN** each has a tab of its own

#### Scenario: A team discipline has its tab
- **WHEN** a tournament offers one individual and one team longsword discipline
- **THEN** each has a tab of its own

#### Scenario: Summary and Revenue close the band
- **WHEN** a tournament offering one discipline and nothing else is exported
- **THEN** the band holds Fencers, the discipline, Summary and Revenue, in that order

#### Scenario: The band stands beside the title
- **WHEN** the organizer opens the Export phase on a wide screen
- **THEN** the band is on the same line as the tables' title, after it

#### Scenario: The band ends at its last tab
- **WHEN** a tournament with four tabs is exported on a wide screen
- **THEN** the band's frame ends at the fourth tab, which is Revenue

### Requirement: Every tab states how many it lists
Every tab but Summary and Revenue SHALL state, beside its name, how many rows it
lists. The Summary and Revenue tabs SHALL state no number: their rows are lines
of an offer, not a population, and a number beside them would read as one
comparable with the others.

A **discipline** tab SHALL state two numbers: the fencers holding a seated entry
in the discipline, then the fencers holding a substitute entry in it, joined as
`24 + 3`. Where nobody holds a substitute entry, the second number and its `+`
SHALL be left out. That is always the case on a tournament whose conduct creates
no substitute placements. The seated number SHALL be stated even when it is
zero, because a discipline with nobody entered is something the organizer needs
to see.

The **Fencers** tab and each **item category** tab SHALL state one number: the
rows the tab lists.

The counts SHALL be of the tab's whole population, as the tab lists it with the
active-only switch off, and a row a deletion took out of the table SHALL count
nowhere. The switch SHALL NOT change a count. The count states how large the tab
is, and a number that changed with a per-tab switch would make two tabs
incomparable at a glance.

The counts SHALL follow the tournament's rows. A registration entered, deleted,
restored or moved in or out of a queue SHALL be reflected in the band on the
next read, without the organizer reopening the phase.

#### Scenario: A discipline states its seated fencers and its queue
- **WHEN** Sabre Open has 24 fencers holding a seated entry and 3 holding a substitute entry
- **THEN** its tab reads SABRE OPEN 24 + 3

#### Scenario: An empty queue is not stated
- **WHEN** Longsword has 16 seated fencers and nobody queued
- **THEN** its tab reads LONGSWORD 16, with no + 0

#### Scenario: The Fencers and item tabs state one number
- **WHEN** a tournament knows 41 fencers and 7 of them have borrowed equipment
- **THEN** the Fencers tab reads 41 and the rental tab reads 7

#### Scenario: The summary and the revenue state no count
- **WHEN** the organizer opens the Export phase
- **THEN** the Summary and Revenue tabs carry their names alone

#### Scenario: The switch does not change the count
- **WHEN** 20 of Sabre Open's 24 seated fencers have paid and the organizer switches that tab to active only
- **THEN** the tab still reads 24 + 3

#### Scenario: A deleted row is not counted
- **WHEN** the organizer deletes one of the 41 rows on the Fencers phase and opens Export
- **THEN** the Fencers tab reads 40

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

### Requirement: A discipline tab is a seeding roster
An individual discipline tab SHALL offer, beside its active-only switch, a tick
ordering its fencers by rating, highest first — the seeding order — rather than by
registration. A **team** discipline tab SHALL NOT offer it: a team has no rating
to order by, and what a tournament makes of its fighters' ratings when it seeds is
the tournament's decision and not Squire's. The tab states the fighters' ratings
and the organizer seeds with them. The tick SHALL be independent of the switch: either may be on
without the other, so that the organizer can see the seeding of everybody
entered or of the paid alone. A fencer with no rating SHALL sort last, in
registration order among their like. The tick SHALL be offered on a discipline
tab only, since no other tab has a rating to order by, and SHALL hold one value
across every discipline tab, as the active-only switch holds across the band.

A team discipline tab SHALL draw its line at the discipline's capacity in teams,
with waitlisted teams below it in waitlist order, as the public team roster draws
it (`public-entrants`); the paragraphs below govern an individual tab.

The tab SHALL draw one line at the discipline's capacity. Fencers holding a
seated entry SHALL be above it; fencers holding a substitute entry in that
discipline SHALL be below it whatever the sort key says, in the queue order
`seating-queue` fixes.

Where the tournament's conduct creates no substitute placements, no fencer SHALL
be marked as queued and the line SHALL mark where capacity falls in the tab's
own order — paid first, then registration order. The seeding order SHALL NOT
move a fencer across that line: it orders the fencers above it among
themselves, and those below it keep the tab's own order, as a queue does. The line SHALL state which of the two it is, so that a reader is
never left to infer it from a setting they may not know about.

The line SHALL be a marking within one table, not a split into two. What leaves
the tab — copied or written to a spreadsheet — SHALL carry every fencer in one
block in the displayed order and SHALL NOT carry the line.

#### Scenario: The seeding order orders by rating
- **WHEN** the organizer ticks the seeding order on a discipline tab
- **THEN** the highest-rated fencer is first and the lowest last

#### Scenario: The seeding order does not filter
- **WHEN** the organizer ticks the seeding order with active only off
- **THEN** unpaid fencers are listed too, in their places by rating

#### Scenario: Active only does not reorder
- **WHEN** the organizer switches a discipline tab to active only without the seeding order
- **THEN** the paid fencers are listed in registration order

#### Scenario: An unrated fencer sorts last
- **WHEN** one fencer in that discipline has no rating and the seeding order is ticked
- **THEN** they are listed after every rated fencer

#### Scenario: The queue is below the line
- **WHEN** a discipline with capacity 16 has 16 seated fencers and 3 holding substitute entries
- **THEN** the 16 are above the line in the tab's current order and the 3 below it in queue order

#### Scenario: A highly rated substitute stays below
- **WHEN** one of those 3 has the highest rating in the discipline and the seeding order is ticked
- **THEN** they are still below the line

#### Scenario: No queue, only a capacity mark
- **WHEN** a tournament whose conduct creates no substitute placements has 20 fencers in a discipline of capacity 16
- **THEN** the line falls after the 16th row, states that it marks capacity rather than a queue, and no fencer is marked as queued

#### Scenario: Seeding does not cross the capacity mark
- **WHEN** a tournament whose conduct creates no substitute placements has 44 paid fencers in a discipline of capacity 42 and the organizer ticks the seeding order
- **THEN** the first 42 in the tab's own order stay above the line, ordered by rating, and the other 2 stay below it in registration order however they rate

#### Scenario: The line does not leave the screen
- **WHEN** the organizer copies a discipline tab holding a queue
- **THEN** the copied rows are every fencer in the displayed order and carry no line

#### Scenario: Other tabs offer no seeding order
- **WHEN** the organizer opens the Fencers tab or an item tab
- **THEN** no seeding order tick is offered

#### Scenario: No seeding tick on a team tab
- **WHEN** the organizer opens a team discipline's tab
- **THEN** no seeding tick is offered, and the active-only switch is

### Requirement: The rating is the organizer's to correct
The rating cell of a discipline tab SHALL be editable. A typed rating SHALL
persist as a rule replayed over the projection, keyed to the row and the
discipline, so a fencer entered in two disciplines carries two independent
corrections.

The typed rating SHALL be the rating every reader gets: the tab's order, the
capacity line, and the spreadsheet export alike. A ratings refresh SHALL NOT
overwrite it — a refresh stores what HEMA Ratings currently says, and the
correction is replayed over that, so the correction stands until it is removed.
Removing it SHALL expose the fetched value again, as removing any rule exposes
what it covered.

A corrected rating SHALL be marked as an organizer's edit wherever it is shown,
by the same marking every other manual edit carries, and SHALL appear in the
phase's manual-edits log with its discipline named.

Rank SHALL NOT be editable. It states what HEMA Ratings says, and an overridden
rating standing beside an unchanged rank is the intended reading: the correction
is the organizer's, the rank is the register's.

#### Scenario: A typed rating stands
- **WHEN** the organizer types a rating into a discipline tab and reloads the console
- **THEN** the typed rating is shown, marked as a manual edit

#### Scenario: A refresh does not overwrite it
- **WHEN** the organizer refreshes ratings after typing one
- **THEN** the typed rating is still shown and every other fencer's rating is the freshly fetched one

#### Scenario: Removing the correction exposes the fetch
- **WHEN** the organizer removes that edit from the manual-edits log
- **THEN** the cell states the fetched rating again

#### Scenario: The correction reaches the order and the line
- **WHEN** a typed rating puts a fencer above another
- **THEN** the seeding order lists them in that order

#### Scenario: Two disciplines, two corrections
- **WHEN** a fencer entered in longsword and rapier has their longsword rating corrected
- **THEN** their rapier rating is unchanged

#### Scenario: Rank is not editable
- **WHEN** the organizer clicks a rank cell
- **THEN** no edit opens

### Requirement: A table leaves by the clipboard
Every tab SHALL offer a copy action putting the table on the clipboard as
tab-separated values with a header row, in the order and with the filter on
screen, so it pastes into a spreadsheet as the columns it is.

Marker and layout SHALL NOT travel: the capacity line does not, and a manual-edit
marking does not. What travels is the values. The position column SHALL travel
as the first column, numbering the copied rows as they were numbered on screen,
because the order it states — a seeding position, a place past capacity — is a
value the reader keeps. The spreadsheet write carries a position column of its
own, numbering the worksheet as `data-export` fixes.

A **team discipline** tab SHALL be copied flat, in the columns its worksheet
carries (`data-export`, A team discipline's worksheet is flat): one row per
fighter, in the tab's order of teams and each team's roster order, each row
stating its team's number as the position, the team's name, the fighter's name,
nationality, club, HEMA Ratings identifier, rating and rank, and the team's paid.
The team's number, name and paid SHALL be repeated on every one of its rows, so
that a pasted copy sorts and filters without parting a fighter from their team.
A team with no fighter on its roster SHALL be one row with the fighter cells
empty. The entering fencer and the member count do not travel. The screen itself SHALL keep the team rows with their fighters beneath
them that `Each tab states its own columns and order` fixes.

#### Scenario: A tab is pasted into a spreadsheet
- **WHEN** the organizer copies the Fencers tab and pastes into a spreadsheet
- **THEN** the columns land in their own cells under their own headers, the first headed `Poř.`

#### Scenario: The copy follows the filter
- **WHEN** the organizer copies a tab switched to active only
- **THEN** only the active rows are copied, numbered from 1

#### Scenario: The spreadsheet numbers its own rows
- **WHEN** the organizer writes the export to the organizer's spreadsheet
- **THEN** each worksheet but Summary and Revenue opens with a position column headed `Poř.`, numbered as `data-export` fixes

#### Scenario: A team tab is copied flat
- **WHEN** the organizer copies a team discipline tab listing Wolves with four fighters and Bears with three
- **THEN** the clipboard holds a header and seven rows, the first four stating 1, Wolves and Wolves' paid, the last three stating 2, Bears and Bears' paid, each with its own fighter

#### Scenario: A team copy carries no console facts
- **WHEN** the organizer copies a team discipline tab
- **THEN** no cell states the fencer who entered a team or its member count against the bounds

#### Scenario: A team copy follows the filter
- **WHEN** the organizer switches a team tab to active only, where one of its two teams has not paid, and copies it
- **THEN** only the paid team's fighters are copied, numbered 1

### Requirement: A table can leave in English
The Export phase SHALL offer a tick rendering what leaves it in English: the
copied values and the worksheets written to the organizer's spreadsheet, headers
and yes/no values alike. The table on screen SHALL stay in the organizer's own
language, because the table is also where they work.

The tick SHALL be offered only to an organizer whose interface language is not
already English, where it would change nothing.

#### Scenario: An English copy from a Czech console
- **WHEN** a Czech-speaking organizer ticks the English option and copies the Fencers tab
- **THEN** the pasted header reads Name, Nat., Club and the paid column reads Yes and No

#### Scenario: The screen is not switched
- **WHEN** the same organizer ticks it
- **THEN** the table on screen is still in Czech

#### Scenario: Not offered where it would do nothing
- **WHEN** an organizer whose interface is English opens the Export phase
- **THEN** no such tick is shown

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

### Requirement: Export acts on no seat and no money
No Export tab SHALL offer an action on a row that changes who holds a seat or what anybody owes. Export states the tournament as it stands, for it to leave; promotion and return to the queue belong to the Queue phase, and every money action to Payments.

The rating correction is not such an action and SHALL remain: it changes what a roster is seeded by, not a seat or a sum.

#### Scenario: No arrows on Export
- **WHEN** the organizer opens a discipline tab on Export holding a queue
- **THEN** no row offers promotion or return to the queue, and the rating remains correctable

### Requirement: A discipline tab states whose ratings are not fetched
A discipline tab, individual or team, SHALL state in its rail card, beside the
ratings refresh, when the ratings it shows were last fetched. It SHALL also
state how many of its fighters are bound to a HEMA Ratings identifier that no
snapshot has asked for the discipline's category (`hr-integration`, A snapshot
records the categories it asked).

These count as missing:

- a fighter bound after the latest snapshot, such as a team member matched or
  typed in since
- every bound fighter of a discipline whose category the latest snapshot did
  not read

Where none is missing, the card SHALL state the moment alone. Where no snapshot
was ever taken, it SHALL say so in place of the moment.

The statement SHALL NOT fetch anything. Fetching stays the refresh's, which an
organizer starts.

A fighter whose fetched page holds no rating in the discipline's category is
not missing. HEMA Ratings was asked and has no rating for them, and the rating
cell stays empty.

#### Scenario: No snapshot yet
- **WHEN** the organizer opens a team tab whose 56 bound fighters have never had a snapshot taken
- **THEN** the card states that ratings have not been fetched yet and that 56 fighters wait for them, beside the refresh

#### Scenario: Members bound after the snapshot
- **WHEN** a snapshot was taken on 10 November and three team members were matched to profiles since
- **THEN** the card states the 10 November fetch and that 3 fighters have no fetched rating

#### Scenario: Everything fetched
- **WHEN** every bound fighter of the tab was in the latest snapshot
- **THEN** the card states only when the ratings were fetched

#### Scenario: Unrated in the category is not missing
- **WHEN** a fighter was in the latest snapshot but holds no sabre rating on HEMA Ratings
- **THEN** the fighter is not counted as missing and their rating cell is empty

#### Scenario: A discipline added after the snapshot
- **WHEN** a rapier discipline with 12 bound fighters is added after a snapshot that read longsword only
- **THEN** the rapier tab states that 12 fighters have no fetched rating, even though each of them was in that snapshot for longsword

### Requirement: An inactive fencer's rank reads as inactive
Where a fencer's fetched page states a rating in the discipline's category but
no rank, the discipline tab's rank cell SHALL read "neakt." ("inactive" in
English) on the screen. HEMA Ratings withholds the rank of a fencer who has not
competed for 24 months. An empty cell would say the fencer is unrated, which
they are not.

A rating the organizer typed for a fencer with no fetched rating SHALL leave
the rank cell empty, since nothing was fetched to be inactive.

The seeding order SHALL be unaffected, since it orders by rating. The
clipboard copy, the spreadsheet export and the roster print SHALL carry an
empty rank as before.

#### Scenario: Inactive shown
- **WHEN** a fencer's sabre page states a rating of 1471.9 and "Inactive" in place of a rank
- **THEN** the sabre tab's rank cell reads "neakt." and the rating cell reads 1471.9

#### Scenario: Copy carries the empty rank
- **WHEN** the organizer copies that tab
- **THEN** the fencer's rank is empty in the copied rows

#### Scenario: Unrated is still empty
- **WHEN** a fencer's page holds no sabre rating at all
- **THEN** the sabre tab's rating and rank cells are both empty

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

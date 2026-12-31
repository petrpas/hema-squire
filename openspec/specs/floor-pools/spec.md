# floor-pools Specification

## Purpose
TBD - created by archiving change add-floor-pools. Update Purpose after archive.

## Requirements

### Requirement: The pools tab follows the discipline's state
The `pools` tab SHALL show the selected discipline in one of four states:
- **draw:** before the announcement (`floor-draw`);
- **running:** after the announcement, while any bout is unrecorded;
- **complete:** every bout is recorded, and the pools are not yet closed;
- **closed:** the ranking is frozen.

Each state's content replaces the previous one's. The tab itself is always present.

**A discipline that takes over.** A discipline that takes over another's pool results
(`floor-setup`) has no pools of its own. Its `pools` tab SHALL state that its pools are
taken over from the source. The statement links to the source's `pools` tab, and the
source's state is given in words.

**On `today`.** The Skupiny column of `today` SHALL state the same four states as
"čeká", "běží", "dokončeny" and "uzavřeny". A discipline that takes over reads "převzaty
z" followed by the source's name.

#### Scenario: The matrix follows the pools
- **WHEN** Sabre's draw is announced and one bout is recorded
- **THEN** Sabre's Skupiny cell on `today` reads "běží"

#### Scenario: A taken-over discipline names its source
- **WHEN** Longsword Teams takes over the pool results of Longsword Open
- **THEN** its Skupiny cell on `today` reads "převzaty z Longsword Open", and its `pools` tab links to Longsword Open's pools

### Requirement: Pool sheets list the bouts in order
Every announced pool SHALL have a sheet stating:
- its discipline and number;
- its piste and planned start, where a schedule is planned;
- the pool bout point target, where the format states one;
- its fencers, with a table for their scores and totals;
- its bouts, in the standard order for its size, with room for the score and a note.

**One order.** The bouts on the sheet SHALL be the pool's bouts as the console lists them, with
the same numbers and the same sides.

**Printing.** "Vytisknout skupiny" SHALL print the sheets of all the discipline's pools into one
PDF, ordered by the pools' numbers. It is offered once the draw is announced. A single pool's
sheet can be printed beside that pool, on its own.

**The pools for the wall.** That PDF SHALL open with a list of the discipline's pools, each with
its number and its fencers. It takes one page, and more only where the names would be too small
to read from the wall.

**Initials.** Each fencer's column in the score table SHALL be headed by their initials. Within a
pool no two columns SHALL have the same heading: fencers sharing initials get further letters of
the surname, and a number where those do not tell them apart.

**Sizes.** A sheet SHALL exist for every pool size a format allows, 3 to 10. Up to 8 fencers it
SHALL fit one A4 page, whatever the length of the tournament's, the discipline's and the
fencers' names. A pool of 9 or 10 takes two pages, the scores on the first and the bouts on the
second, each with the heading.

**Names.** A name too long for its cell SHALL be set smaller, never cut off.

**Language.** The sheet's own words are English.

#### Scenario: A pool of six has fifteen bouts
- **WHEN** a pool of six fencers is announced
- **THEN** its sheet lists fifteen bouts in the standard order for six

#### Scenario: Paper and console agree
- **WHEN** a pool of seven is announced and its sheet printed
- **THEN** bout 3 on the sheet names the same two fencers, on the same sides, as bout 3 in the console

#### Scenario: All sheets at once
- **WHEN** Longsword Open's draw of twelve pools of six is announced and the organizer follows "Vytisknout skupiny"
- **THEN** one PDF of thirteen pages opens: the list of the twelve pools, then their sheets from pool 1 to pool 12

#### Scenario: Two fencers share initials
- **WHEN** a pool holds Jan Novák, Jiří Němec and Eva Malá
- **THEN** their columns are headed "JNo", "JNě" and "EM"

#### Scenario: A lost sheet
- **WHEN** the organizer prints the sheet beside pool 3
- **THEN** the PDF holds pool 3's sheet and no list of the pools

#### Scenario: Nothing to print before the announcement
- **WHEN** Sabre's draw is made and not announced
- **THEN** "Vytisknout skupiny" is not offered

#### Scenario: A full heading on a full sheet
- **WHEN** a pool of eight is printed with a long tournament name, its piste, its start and a point target
- **THEN** its sheet is one page and lists all twenty-eight bouts

#### Scenario: A pool of nine
- **WHEN** a pool of nine is printed
- **THEN** its scores stand on one page and its thirty-six bouts on the next, both headed with the discipline and the pool's number

#### Scenario: The point target is on the sheet
- **WHEN** Longsword Open's format states 7 points for a pool bout
- **THEN** every Longsword Open pool sheet states the target of 7 points

#### Scenario: A sheet without a schedule
- **WHEN** "Plánovat rozvrh" is off and a pool is announced
- **THEN** its sheet states no piste and no planned start

### Requirement: Bouts are recorded by the adopted model
A bout result SHALL be recorded as the adopted `hema-agent` model records it:
- each side's score;
- each side's outcome: Win, Loss, Draw or No;
- an optional note, such as a walkover or a medical.

**How results are entered.** The console SHALL offer two ways:
- bout by bout;
- transcribing a whole paper sheet at once, for tournaments where one person enters at
  a table.

**Correcting.** A recorded result can be corrected until the discipline's pools are
closed. A correction replaces the result, and the floor keeps who changed it and when.

#### Scenario: A whole sheet is transcribed
- **WHEN** a pool of five's paper sheet is entered as one form of ten bouts
- **THEN** all ten bouts are recorded, and the pool reads complete

### Requirement: Standings are the adopted calculation
A pool's standings, and the discipline's overall pool ranking across its pools, SHALL be
computed by the calculation adopted from `hema-agent`'s `compute_pool_stats`. It states,
per fencer:
- V, the victories;
- M, the bouts;
- V/M;
- TS, touches scored;
- TR, touches received;
- the index.

These rules are not restated here. They are the adopted solution's (owner decision
2026-11-16).

**Warnings.** The adopted consistency checks SHALL be shown as warnings on the pool:
- a fencer with fewer recorded bouts than expected;
- a pool whose touches scored and received do not balance.

#### Scenario: An unbalanced pool is flagged
- **WHEN** a pool's recorded touches scored total 41 and touches received total 39
- **THEN** the pool states the imbalance as a warning

### Requirement: Closing the pools is a gate
"Uzavřít skupiny" SHALL be offered once every bout of the discipline is recorded.

**Before confirming,** it SHALL state:
- the overall pool ranking;
- the advancing count from the format;
- who advances.

**Confirming** freezes the ranking that seeds the elimination.

**Reopening** is refused once any elimination bout of the discipline has a result.

#### Scenario: Who advances is shown before closing
- **WHEN** the format advances 16 of 29 fencers
- **THEN** the confirmation lists the 16 by their pool ranking, and the 13 who do not advance

### Requirement: A call list names who is wanted next
The `pools` tab SHALL offer a call list. It names the fencers of the next wave's pools
that have not started, with their pool, piste and planned start, and orders them by
planned start.

#### Scenario: The next wave is called
- **WHEN** wave 1 of Longsword is running
- **THEN** the call list names wave 2's fencers by pool, piste and planned time

### Requirement: Pools report progress
A pool starts when its first bout is recorded and ends when its last bout is recorded.
These moments SHALL be reported to the planner, as frozen activities for re-planning,
and to `today`, as slip.

#### Scenario: A late pool is slip
- **WHEN** Sabre pool 2 was planned to start at 10:00 and its first bout is recorded at 10:20
- **THEN** `today` states Sabre 20 minutes behind

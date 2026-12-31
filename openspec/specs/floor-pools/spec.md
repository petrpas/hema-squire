# floor-pools Specification

## Purpose
TBD - created by archiving change add-floor-pools. Update Purpose after archive.

## Requirements

### Requirement: The pools have four states, worked on in three tabs
A discipline's pools SHALL be in one of four states:
- **draw:** before the announcement (`floor-draw`);
- **running:** after the announcement, while any bout waits for its result;
- **complete:** no bout waits for its result, and the pools are not yet closed;
- **closed:** the ranking is frozen.

A bout waits for its result until it is recorded, or until one of its fencers is marked as
not continuing.

**Three tabs.** Each tab does one job in every state, and none takes over another's:

| Tab | Draw | Running and complete | Closed |
|---|---|---|---|
| `pools` | the draw | the announced pools and their sheets | the same |
| `pool-results` | states that the draw is not announced, and links to `pools` | records and corrects results | shows the results, unchangeable |
| `ranking` | the same statement and link | the ranking so far, and the close gate | the frozen ranking |

**The announced pools.** After the announcement, `pools` SHALL keep showing who is in which
pool, laid out as the draw is, with nothing left to swap.

**A discipline that takes over.** A discipline that takes over another's pool results
(`floor-setup`) has no pools of its own. Each of its three tabs SHALL state that its pools
are taken over from the source, give the source's state in words, and link to the same tab
of the source.

**On `today`.** The Skupiny column of `today` SHALL state the same four states as
"čeká", "běží", "dokončeny" and "uzavřeny". A discipline that takes over reads "převzaty
z" followed by the source's name.

#### Scenario: The matrix follows the pools
- **WHEN** Sabre's draw is announced and one bout is recorded
- **THEN** Sabre's Skupiny cell on `today` reads "běží"

#### Scenario: The pools stay readable while they run
- **WHEN** Sabre's draw is announced and half of its bouts are recorded
- **THEN** `pools` at Sabre still shows every pool with its fencers, piste and planned start, and offers no swaps

#### Scenario: Nothing to record before the announcement
- **WHEN** the organizer opens `pool-results` at a discipline whose draw is made and not announced
- **THEN** the tab states that the draw is not announced, and links to `pools`

#### Scenario: A taken-over discipline names its source
- **WHEN** Longsword Teams takes over the pool results of Longsword Open
- **THEN** its Skupiny cell on `today` reads "převzaty z Longsword Open", and its `ranking` tab links to Longsword Open's `ranking`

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

**A bout not fenced.** The console SHALL let a bout be recorded as not fenced, without
scores. Both sides then have the outcome No. A bout broken off after it began is recorded
with the score it had.

**How results are entered.** `pool-results` SHALL offer two ways:
- bout by bout;
- transcribing a whole paper sheet at once, for tournaments where one person enters at
  a table.

Both SHALL work in every tournament, whatever else can fill the results in.

**Correcting.** A recorded result can be corrected until the discipline's pools are
closed. A correction replaces the result, and the floor keeps who changed it and when.

#### Scenario: A whole sheet is transcribed
- **WHEN** a pool of five's paper sheet is entered as one form of ten bouts
- **THEN** all ten bouts are recorded, and the pool reads complete

#### Scenario: A bout is not fenced
- **WHEN** the organizer marks bout 7 as not fenced, with the note "zranění", and saves it
- **THEN** bout 7 is recorded with no score and its note, and no longer waits for a result

### Requirement: Standings rank by four criteria
The discipline's overall ranking across its pools SHALL state per fencer:
- V, the victories;
- M, the bouts fenced;
- V/M;
- TS, touches scored;
- TR, touches received;
- the index, TS − TR.

A single pool's table states V, TS, TR and the index, as the paper sheet does (Results are
entered one pool at a time); M and V/M stand in the overall ranking only (owner, 2026-12-31).

**The order.** Fencers SHALL be ranked by these criteria, each deciding only where all
before it are equal (owner, 2026-12-31):
1. the higher V/M;
2. the higher index;
3. the fewer touches received;
4. the higher seed number in the draw, so the one seeded lower goes first.

V/M favors small pools, where all bouts are easier to win. The index gives that back to
large pools, where more touches can be gained, and touches received balance it again. The
seed counts against its holder, because drawing level with a stronger fencer says more about
the weaker one. An unrated fencer has a seed number like everyone (`floor-draw`, Seeds come
from the snapshot), so no two fencers share a place.

This order replaces the one adopted from `hema-agent`, which put touches scored third.

**Bouts not fenced.** A bout where either side's outcome is No SHALL NOT count for either
fencer in any figure. A fencer with no bout fenced has V/M 0.

**Warnings.** The adopted consistency checks SHALL be shown as warnings on the pool:
- a fencer with fewer recorded bouts than expected. A bout not fenced, and one left without a
  result because a fencer does not continue, is not expected;
- a pool whose touches scored and received do not balance.

#### Scenario: Fewer touches received go first
- **WHEN** two fencers both have V/M 0.8 and index 10, one with 24 scored and 14 received, the other with 20 scored and 10 received
- **THEN** the one with 10 received is ranked above the other

#### Scenario: The lower seeded fencer goes first
- **WHEN** the fencers seeded 3 and 12 are equal in V/M, index and touches received
- **THEN** the fencer seeded 12 is ranked above the one seeded 3

#### Scenario: A bout not fenced hurts nobody
- **WHEN** a fencer won all four bouts they fenced, and their fifth was recorded as not fenced
- **THEN** they have V 4, M 4 and V/M 1.00, and the pool shows no warning about them

#### Scenario: An unbalanced pool is flagged
- **WHEN** a pool's recorded touches scored total 41 and touches received total 39
- **THEN** the pool states the imbalance as a warning

### Requirement: How many advance can be changed until the pools are closed
Until a discipline's pools are closed, the operations panel of `ranking` SHALL offer how many advance
as a field, as in "Postupuje [16] z 24". In a team discipline it counts teams.

**What it holds.** It SHALL be filled in with how many advance by the discipline's format
(`floor-setup`). With "všichni" that is everyone who continues.

**Changing it changes the format.** Setup SHALL show the new number, and so SHALL the line under the
last who advances, the print and the bracket. The working and the published plan stay as they are,
and the next re-plan counts with it. Left unchanged, the field changes nothing in the format.

**Disciplines that take over.** Where other disciplines take over the pools (`floor-setup`), the panel
SHALL offer the same field for each of them, named by its discipline, with how many of its own
entrants advance. It changes that discipline's format alone. The confirmation of closing the pools
SHALL state the count of each. On the `ranking` of a discipline that takes over there is no field.

**The number in the field is the one that holds.** Printing the ranking or closing the pools SHALL use
the numbers last typed. Where one of them is refused, neither SHALL happen.

**What is refused.** A number below 2 or above those who continue SHALL be refused, stating the bound.

**Closed pools.** Once the pools are closed, the count SHALL be stated without a field. Changing it on
`ranking` takes reopening them.

**Refreshing.** A refresh SHALL NOT change a number being typed.

#### Scenario: Time is short
- **WHEN** the format of Sabre advances 16, 24 have fenced its pools, and the organizer changes the field to 8 before closing the pools
- **THEN** the line stands under the 8th, the print states 8 of 24, Setup shows 8, and the bracket has 8 places

#### Scenario: The field is filled in from Setup
- **WHEN** the format advances 16 and the organizer opens `ranking` with 24 fencers
- **THEN** the panel reads "Postupuje [16] z 24"

#### Scenario: Everyone stays everyone
- **WHEN** the format says "všichni", 24 continue, the organizer closes the pools without touching the field
- **THEN** the panel stated 24 of 24, and the format still says "všichni"

#### Scenario: Printed right after typing
- **WHEN** the organizer types 12 in place of 16 and follows "Vytisknout pořadí" at once
- **THEN** the print has its line under the 12th

#### Scenario: More than there are
- **WHEN** 24 fenced the pools, one of them does not continue, and the organizer types 24
- **THEN** the number is refused, stating that at most 23 can advance

#### Scenario: Teams are counted
- **WHEN** a team discipline has 18 teams and the organizer changes the field from 18 to 16
- **THEN** the line in the teams' table stands under the 16th team

#### Scenario: Women seeded from the open pools
- **WHEN** Longsword Women, with 14 fencers and a format that advances 8, takes over Longsword Open, and the organizer opens `ranking` at Longsword Open
- **THEN** the panel has a field for Longsword Open and another that reads 8 of 14 for Longsword Women, and changing the second to 4 moves the line on the page of Longsword Women alone

#### Scenario: Closed pools
- **WHEN** Sabre's pools are closed
- **THEN** the panel states how many advance and of how many, for Sabre and for each discipline that takes over its pools, and offers no field

### Requirement: Closing the pools is a gate
"Uzavřít skupiny" SHALL be offered on `ranking` once no bout of the discipline waits for its
result.

**Before confirming,** it SHALL state:
- how many advance, and of how many;
- who is marked as not continuing;
- the warnings that stand.

The ranking itself, with the line under the last who advances, stands on the tab behind it.

**Confirming** freezes the ranking that seeds the elimination, together with the marks.

**Reopening** is refused once any elimination bout of the discipline has a result, or of a
discipline that takes over its pools.

**Waiting.** Pools that are complete and not closed SHALL badge `ranking` and stand on the
waiting list of `today`.

#### Scenario: Who advances is shown before closing
- **WHEN** the format advances 16 of 29 fencers and every bout is recorded
- **THEN** `ranking` shows all 29 with a line under the 16th, and the confirmation states 16 of 29

#### Scenario: A missing bout holds the gate
- **WHEN** one bout of pool 4 has no result and both its fencers continue
- **THEN** "Uzavřít skupiny" is not offered, and `ranking` names pool 4 as incomplete

#### Scenario: Complete pools wait to be closed
- **WHEN** the last bout of Sabre's pools is recorded
- **THEN** `ranking` carries a badge, and the waiting list of `today` links to it at Sabre

### Requirement: Pools report progress to the planner alone
A pool starts when its first bout is recorded and ends when its last bout is recorded.
These moments SHALL be reported to the planner, as frozen activities for re-planning.

**No slip.** They are when results were entered, not when the pool was fenced. The floor SHALL
NOT compare them with the planned times, for the organizer or for the public.

#### Scenario: A sheet entered after the pool
- **WHEN** Sabre pool 2 was planned to start at 10:00 and its whole sheet is entered at 10:50
- **THEN** no screen states Sabre as late, and a re-plan keeps pool 2 on its piste at 10:00

### Requirement: Results are entered one pool at a time
`pool-results` SHALL list the discipline's pools and show one of them open for entry.

**The list.** Each pool SHALL state its number, its piste where a schedule is planned, and how
many of its bouts have a result. A complete pool is marked in words or by a mark, never by
color alone.

**The open pool.** It SHALL show side by side, or one under the other on a narrow screen:
- its bouts, in the order and with the sides of the paper sheet, each with both scores, the
  mark for a bout not fenced, and the note;
- a table of its fencers with the score of each pair and their victories, touches scored,
  touches received and index, as the paper sheet has it. A victory's score is set heavier, and
  a dash fills the cells where a fencer meets themselves.

**Tab order.** The Tab key SHALL go from score to score in the order of the bouts, and from the
last one to saving what is typed. The mark for a bout not fenced, the note, the mark of an
unusual score and a bout's own save are not among its stops.

**Unusual scores.** Where the format states a point target, a bout whose typed or recorded score
is other than the target for the winner and less for the loser SHALL have an exclamation mark
beside it, which discloses the reason when activated. The mark never keeps a score from being
saved: time runs out, and a hit can be worth more points.

The table SHALL follow the scores as they are typed, so it can be checked against the paper
before saving.

**Unsaved scores.** Opening another pool of the discipline SHALL keep the scores typed and
not saved, and the list SHALL mark that pool as unsaved.

**Refreshing.** A refresh SHALL NOT change a bout being edited. Saving a bout that someone
else changed meanwhile is refused, and the present result is shown.

#### Scenario: The sheet's totals are checked before saving
- **WHEN** the organizer has typed all fifteen bouts of a pool of six and saved none
- **THEN** the table states every fencer's victories, touches and index from the typed scores

#### Scenario: A score short of the target
- **WHEN** a pool bout goes to 5 points and the organizer types 3:2
- **THEN** the bout is marked as unusual, and can be saved as typed

#### Scenario: Another pool is opened in the middle
- **WHEN** the organizer has typed four bouts of pool 2 and opens pool 5
- **THEN** pool 2 is marked as unsaved in the list, and opening it again shows the four bouts as typed

#### Scenario: Progress in the list
- **WHEN** twelve of pool 3's fifteen bouts are recorded
- **THEN** the list states 12 of 15 at pool 3

### Requirement: The ranking tab lists who has finished
`ranking` SHALL show the discipline's overall ranking across its pools, computed from the
results recorded so far.

**While results are missing,** it SHALL say that the ranking is provisional and name the pools
that are not complete.

**Who advances.** Once the pools are complete, a line SHALL stand under the last entrant who
advances by the format's count. Everyone below it is shown too. How many advance, and of how
many, SHALL always count the whole discipline, not only the listed.

**Who is listed.** The ranking SHALL list only those whose result is settled (owner, 2026-12-31):
- **a fencer** once every bout of theirs is recorded. A missing bout against somebody who does
  not continue is not theirs to fence. Whoever does not continue themselves is listed at once,
  below everyone who continues;
- **a team** once at least as many of its members are listed as a team has to have.

Places SHALL be numbered among the listed fencers, and a team's figure SHALL be computed from
those places. Once the pools are complete, everyone is listed.

**The count.** Opposite the heading of each table, at the right edge, SHALL stand how many are
listed of how many in the discipline, as "3/12".

**Who is still fencing.** Under each table SHALL stand how many are not listed yet. Their names
are shown only when the organizer opens them, without a place or figures. With nobody listed, the
tab SHALL say so in place of the table.

**A team discipline** SHALL show two tables:
- first the teams, in the order that seeds the bracket (`floor-bracket`, Team disciplines
  eliminate teams), each with its figure and the places it was computed from. Each
  place discloses the name of the member who holds it, on hover, on focus and on a tap. The
  line of who advances belongs to this table;
- below it the members' ranking.

#### Scenario: A provisional ranking
- **WHEN** seven of Sabre's nine pools are complete
- **THEN** `ranking` shows the order of those who have finished, says that it is provisional, and names the two pools

#### Scenario: Only the finished are listed
- **WHEN** team sizes are 3–5, three of Draci's four members have fenced all their bouts and two of Vlci's three have
- **THEN** the teams' table lists Draci alone with the count 1/2, and the members' table lists those five with the count 5/7

#### Scenario: One victory does not lead
- **WHEN** a fencer has won the only bout they have fenced and four of theirs are missing
- **THEN** they have no place in `ranking`, and the best of those who have finished is 1st

#### Scenario: A team's places are those shown
- **WHEN** Draci have three finished members, and a fourth still fencing who has won every bout so far
- **THEN** Draci's figure is the average of the places the members' table shows for the three

#### Scenario: Complete pools list everyone
- **WHEN** the last awaited bout of a discipline of 29 is recorded, and one of the 29 does not continue and has bouts missing
- **THEN** `ranking` lists all 29 with the count 29/29, and nobody is stated as still fencing

#### Scenario: Nobody has finished yet
- **WHEN** Sabre's draw of 12 is announced and no bout is recorded
- **THEN** `ranking` says that nobody has finished yet, with the count 0/12

#### Scenario: Teams come first
- **WHEN** the organizer opens `ranking` at Longsword Teams, team sizes are 3–5, and Draci's best three members are placed 2, 4 and 9
- **THEN** the first table states Draci with the figure 5.0 and the places 2, 4 and 9, and the members' ranking stands below the teams

### Requirement: The ranking prints for the wall
"Vytisknout pořadí" SHALL print the discipline's overall ranking after the pools as a PDF.

**When.** It SHALL be offered on `ranking` once no bout of the discipline waits for its result,
both before the pools are closed and after. While a bout waits, the print SHALL be refused.

**What it states.** The print SHALL show everyone in the same order as `ranking`, each with:
- the place;
- the name and the club;
- the victories and the bouts fenced, as "4 / 5";
- the index with its sign, and the touches scored and received it comes from.

**Who advances.** A line SHALL stand under the last entrant who advances, with how many advance
and of how many. An entrant marked as not continuing SHALL be marked so in the print.

**A team discipline** SHALL print the teams first, each with its figure and the members it was
computed from with their places. The members' ranking follows on a page of its own. The line of
who advances belongs to the teams.

**Shared pools.** Where other disciplines take over the discipline's pools (`floor-setup`), the
same PDF SHALL go on with each of them, on a page of its own that names the source:
- **a team discipline** prints its teams, by the members' places in the source's ranking;
- **an individual discipline** prints its own fencers, numbered from 1, with their figures from
  the source.

Each has its own line of who advances. Their order SHALL be the one that seeds their bracket
(`floor-bracket`, A discipline that takes over seeds from its source). Entrants the source does
not place stand last, without figures.

**Pages.** Up to 39 fencers SHALL fit one A4 page. A longer ranking takes more pages. Every page
SHALL be headed with the tournament and the discipline, and numbered where there are more than
one.

**Names.** A name or a club too long for its cell SHALL be set smaller, never cut off.

**Language.** The print's own words are English.

#### Scenario: The ranking hangs before the pools are closed
- **WHEN** every bout of Sabre's pools is recorded, the pools are not closed, and the organizer follows "Vytisknout pořadí"
- **THEN** a PDF opens with Sabre's fencers in the order `ranking` shows

#### Scenario: Nothing to print while a bout is missing
- **WHEN** one bout of pool 4 has no result and both its fencers continue
- **THEN** "Vytisknout pořadí" is not offered

#### Scenario: The line of who advances is on paper
- **WHEN** the format advances 16 of 29 fencers and the ranking is printed
- **THEN** all 29 are listed on one page, with a line under the 16th that states 16 of 29

#### Scenario: A fencer's figures
- **WHEN** a fencer won 4 of 5 bouts, scored 20 touches and received 1
- **THEN** their row states wins 4 / 5 and the index +19 = 20 − 1

#### Scenario: An injured fencer is marked
- **WHEN** a fencer is marked as "Nepokračuje" and the ranking is printed
- **THEN** they stand below everyone who continues, marked as not continuing

#### Scenario: A large discipline
- **WHEN** the ranking of 65 fencers is printed
- **THEN** it takes two pages, both headed with the tournament and the discipline and numbered

#### Scenario: Teams come first on paper
- **WHEN** team sizes are 3–5, Draci's best three members are placed 2, 4 and 9, and the ranking of Longsword Teams is printed
- **THEN** the first page states Draci with the figure 5.0 and those three members with the places 2, 4 and 9, and the members' ranking begins on the next page

#### Scenario: Teams seeded from the individual pools
- **WHEN** Longsword Teams takes over the pools of Longsword Open, and the ranking of Longsword Open is printed
- **THEN** the PDF states all fencers of Longsword Open with its line of who advances, and then, on a page naming Longsword Open as the source, the teams of Longsword Teams with their figures and members

#### Scenario: Women seeded from the open pools
- **WHEN** Longsword Women takes over Longsword Open, and one of its fencers did not fence Longsword Open
- **THEN** its page lists its own fencers from place 1 with their figures from Longsword Open, and that fencer last without figures

#### Scenario: The print stands at the source
- **WHEN** the organizer opens `ranking` at Longsword Teams, which takes over Longsword Open
- **THEN** no print is offered there, and the link leads to `ranking` at Longsword Open, which offers it

### Requirement: An entrant may be marked as not continuing
On `ranking`, the organizer SHALL be able to mark an entrant as "Nepokračuje", and to take the
mark back, from the announcement until the pools are closed. In a team discipline both a member
and a team can be marked. Whoever is still fencing SHALL be marked among those not listed
yet (The ranking tab lists who has finished).

**What the mark does.**
- **Their results stay.** Bouts already recorded count for both fencers.
- **Their missing bouts** no longer wait for a result, count for nobody, and do not hold back
  closing. A result that arrives late can still be recorded.
- **Their place.** They are listed at once, whatever bouts they miss, and ranked below
  everyone who continues. Several marked are ordered among themselves by the criteria.
- **Advancing.** They do not advance, and the next in the ranking takes their place.

Marking a team does not mark its members, and leaves their pool bouts as they are.

**How long it lasts.** Taking the mark back restores what stood before it. Reopening the pools
keeps the marks. Reopening the draw discards them.

#### Scenario: Injured after two victories
- **WHEN** a fencer wins two bouts, is injured, and is marked as "Nepokračuje"
- **THEN** both victories count against their opponents, the fencer is ranked below everyone who continues, and their remaining bouts do not hold back closing

#### Scenario: Marked while still fencing
- **WHEN** an injured fencer with two bouts missing is not listed yet, and the organizer opens those still fencing and marks them as "Nepokračuje"
- **THEN** they move to the ranking, below everyone who continues, and the count grows by one

#### Scenario: The next one advances
- **WHEN** 16 advance and the fencer ranked 5th is marked as "Nepokračuje"
- **THEN** the fencer who was 17th is 16th and advances

#### Scenario: The mark is taken back
- **WHEN** the organizer takes the mark back before closing
- **THEN** their bouts without a result wait for one again. With none missing they return to the place their results give, otherwise to those still fencing

#### Scenario: Closed pools keep their marks
- **WHEN** the pools are closed
- **THEN** no mark can be added or taken back until they are reopened

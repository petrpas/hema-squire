## RENAMED Requirements

- FROM: `### Requirement: The pools tab follows the discipline's state`
- TO: `### Requirement: The pools have four states, worked on in three tabs`
- FROM: `### Requirement: Standings are the adopted calculation`
- TO: `### Requirement: Standings rank by four criteria`

## MODIFIED Requirements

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

## ADDED Requirements

### Requirement: Results are entered one pool at a time
`pool-results` SHALL list the discipline's pools and show one of them open for entry.

**The list.** Each pool SHALL state its number, its piste where a schedule is planned, and how
many of its bouts have a result. A complete pool is marked in words or by a mark, never by
color alone.

**The open pool.** It SHALL show side by side, or one under the other on a narrow screen:
- its bouts, in the order and with the sides of the paper sheet, each with both scores, the
  mark for a bout not fenced, and the note;
- a table of its fencers with the score of each pair and their victories, touches scored,
  touches received and index, as the paper sheet has it.

The table SHALL follow the scores as they are typed, so it can be checked against the paper
before saving.

**Unsaved scores.** Opening another pool of the discipline SHALL keep the scores typed and
not saved, and the list SHALL mark that pool as unsaved.

**Refreshing.** A refresh SHALL NOT change a bout being edited. Saving a bout that someone
else changed meanwhile is refused, and the present result is shown.

#### Scenario: The sheet's totals are checked before saving
- **WHEN** the organizer has typed all fifteen bouts of a pool of six and saved none
- **THEN** the table states every fencer's victories, touches and index from the typed scores

#### Scenario: Another pool is opened in the middle
- **WHEN** the organizer has typed four bouts of pool 2 and opens pool 5
- **THEN** pool 2 is marked as unsaved in the list, and opening it again shows the four bouts as typed

#### Scenario: Progress in the list
- **WHEN** twelve of pool 3's fifteen bouts are recorded
- **THEN** the list states 12 of 15 at pool 3

### Requirement: The ranking has a tab of its own
`ranking` SHALL show the discipline's overall ranking across its pools, computed from the
results recorded so far.

**While results are missing,** it SHALL say that the ranking is provisional and name the pools
that are not complete.

**Who advances.** Once the pools are complete, a line SHALL stand under the last entrant who
advances by the format's count. Everyone below it is shown too.

**Who has finished.** The names of those who have finished SHALL stand out by their weight, and no
other name does (owner, 2026-12-31):
- **a fencer** once every bout of theirs is recorded. A missing bout against somebody who does
  not continue is not theirs to fence. Whoever does not continue themselves has finished only
  with every bout recorded;
- **a team** once at least as many of its members have finished as a team has to have.

**A team discipline** SHALL show two tables:
- first the teams, in the order that seeds the bracket (`floor-bracket`, Team disciplines
  eliminate teams), each with its figure and the places it was computed from. The line of
  who advances belongs to this table;
- below it the members' ranking.

#### Scenario: A provisional ranking
- **WHEN** seven of Sabre's nine pools are complete
- **THEN** `ranking` shows the order so far, says that it is provisional, and names the two pools

#### Scenario: Finished names stand out
- **WHEN** team sizes are 3–5, three of Draci's four members have fenced all their bouts and two of Vlci's three have
- **THEN** those five names and Draci stand out in `ranking`, and Vlci and the other members do not

#### Scenario: Teams come first
- **WHEN** the organizer opens `ranking` at Longsword Teams, team sizes are 3–5, and Draci's best three members are placed 2, 4 and 9
- **THEN** the first table states Draci with the figure 5.0 and the places 2, 4 and 9, and the members' ranking stands below the teams

### Requirement: An entrant may be marked as not continuing
On `ranking`, the organizer SHALL be able to mark an entrant as "Nepokračuje", and to take the
mark back, from the announcement until the pools are closed. In a team discipline both a member
and a team can be marked.

**What the mark does.**
- **Their results stay.** Bouts already recorded count for both fencers.
- **Their missing bouts** no longer wait for a result, count for nobody, and do not hold back
  closing. A result that arrives late can still be recorded.
- **Their place.** They are ranked below everyone who continues. Several marked are ordered
  among themselves by the criteria.
- **Advancing.** They do not advance, and the next in the ranking takes their place.

Marking a team does not mark its members, and leaves their pool bouts as they are.

**How long it lasts.** Taking the mark back restores the entrant's place. Reopening the pools
keeps the marks. Reopening the draw discards them.

#### Scenario: Injured after two victories
- **WHEN** a fencer wins two bouts, is injured, and is marked as "Nepokračuje"
- **THEN** both victories count against their opponents, the fencer is ranked below everyone who continues, and their remaining bouts do not hold back closing

#### Scenario: The next one advances
- **WHEN** 16 advance and the fencer ranked 5th is marked as "Nepokračuje"
- **THEN** the fencer who was 17th is 16th and advances

#### Scenario: The mark is taken back
- **WHEN** the organizer takes the mark back before closing
- **THEN** the fencer returns to the place their results give, and their bouts without a result wait for one again

#### Scenario: Closed pools keep their marks
- **WHEN** the pools are closed
- **THEN** no mark can be added or taken back until they are reopened

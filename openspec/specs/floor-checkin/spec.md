# floor-checkin Specification

## Purpose
Check-in at the desk on the day: who came to the tournament, who of them enters each discipline, and the gate that closes a discipline and freezes its entrants.
## Requirements
### Requirement: The desk ticks persons, once
Check-in SHALL decide who goes in, in two steps kept on separate tabs of the discipline strip:
- **"Všichni"** answers who came to the tournament;
- **a discipline's tab** answers who of them enters that discipline.

**Check-in edits nothing.** The `checkin` tab SHALL offer no correction of a person, a rating
or a rank, no new person and no change to a team's lineup. Those are made on Data
(`floor-data`, The sheet is the floor's to correct).

**"Všichni"** SHALL list every person on the floor roster once, on one line each, and SHALL
stand also where the tournament has a single discipline. Each row shows:
- the arrival tick;
- the person's name and club;
- the disciplines the person entered, in floor Setup's order, with the team's name in
  parentheses for a team discipline;
- the paid mark: "Ano" when every entry is paid, "Ne" when none is, and otherwise "Ne"
  with the names of the unpaid disciplines.

Among a row's disciplines, one the person was withdrawn from is struck through, and one they
do not enter for another reason is in italics.

**The tick** stands on "Všichni" and nowhere else. Ticking a person SHALL mark them arrived,
and by that entering every discipline they entered, as themselves or in a team's lineup. The
person's name is part of the tick's target. The tick states a fact about the person, so it
can be set and undone whatever the state of their disciplines.

**Payment.** The paid mark is shown and decides nothing. An unpaid person can be ticked
(`floor-roster`, Payment marks an entry and filters nothing).

#### Scenario: One tick for two disciplines
- **WHEN** the desk ticks a fencer entered in Longsword Open and Sabre Open
- **THEN** both entries count as arrived

#### Scenario: Unpaid is shown, not blocked
- **WHEN** the desk ticks a fencer whose entry is unpaid
- **THEN** the tick is recorded, and the row still shows the entry unpaid

#### Scenario: Entries stand in one order
- **WHEN** Setup lists Sabre Open before Sword & Buckler Open, and two fencers entered both in a different order
- **THEN** both rows under "Všichni" read "Sabre Open, Sword & Buckler Open"

#### Scenario: One discipline, two questions
- **WHEN** the desk opens check-in of a tournament with Team Sabre Open alone
- **THEN** the strip offers "Všichni" with the ticks and Team Sabre Open with the teams

#### Scenario: Nothing to edit
- **WHEN** the desk opens any discipline's tab
- **THEN** no tick, no editable cell, no lineup control and no addition is offered

### Requirement: Withdrawal is per entry and stays in the floor
Whoever has arrived SHALL be taken to enter every discipline they entered, until the desk
withdraws them from one on that discipline's tab. The desk SHALL be able to withdraw a person
from an individual discipline, and a team from a team discipline. Removing an entrant on the
Data sheet is the same withdrawal (`floor-data`, The sheet is the floor's to correct). It is
one state, shown on both tabs and undone from either.

A withdrawn entry SHALL NOT count toward its discipline's N.

**Where it is offered.** The action stands at the end of the row it acts on, as an icon with
its name as hint and accessible name:
- **an individual discipline:** the row of each entrant who has arrived;
- **a team discipline:** the row of each team with at least one arrived fencer in its lineup,
  for the whole team. A fencer's row SHALL NOT offer it;
- **"Všichni":** nowhere.

**Whoever has not arrived** SHALL have no withdrawal offered: they do not enter anyway. An
entry known to be off before the day is removed on Data.

**A withdrawn entry stays listed,** struck through, with the undo in place of the withdrawal.

**Undoing.** A withdrawal can be undone while the discipline's check-in is open, also for a
person who has not arrived. Undoing an arrival leaves a withdrawal as it was.

**The office is untouched.** Withdrawing SHALL NOT cancel, amend or refund anything in
the office. The office console states nothing about it. A refund, where one is due,
remains the organizer's act there.

#### Scenario: A withdrawal does not cancel the registration
- **WHEN** the desk withdraws a fencer from Sabre Open
- **THEN** Sabre Open's N drops by one, and the fencer's registration in the office is unchanged

#### Scenario: Withdrawn at the desk, shown on Data
- **WHEN** the desk withdraws a fencer from Sabre Open
- **THEN** Sabre's Data sheet shows the fencer's row struck through with "Vrátit"

#### Scenario: Here, but not for this one
- **WHEN** a fencer entered in Sabre Open and Sword & Buckler Open has arrived, and the desk withdraws them on Sabre Open's tab
- **THEN** they do not count in Sabre Open, they count in Sword & Buckler Open, and "Všichni" shows them arrived with Sabre Open struck through

#### Scenario: Nobody to withdraw yet
- **WHEN** a fencer has not arrived and the desk opens Sabre Open
- **THEN** their row offers no withdrawal

#### Scenario: A fencer's row cannot withdraw the team
- **WHEN** UbitaTeam's fencers have arrived and the desk opens Team Sabre Open
- **THEN** the withdrawal stands on UbitaTeam's row, and none of its fencers' rows offers one

### Requirement: A team fields a lineup for the day
Each team in a team discipline SHALL have a lineup for the day. A team whose lineup was never
set fields all its members. The lineup is set on Data (`floor-data`, The sheet is the
floor's to correct), and check-in reads it.

**Who can be in it.** The lineup is chosen from the persons on the floor roster. A person
absent from the roster MAY be added by name, as a floor-only person. A floor-only person
exists only on the floor, carries a key the floor issues, and is never written to the office.

**What it means.** The lineup SHALL be within the discipline's team size bounds. A team
is present when at least the minimum number of its lineup has arrived. The lineup's
arrived members are the team's pool participants (`floor-planner`).

**Outside the lineup.** A member taken out of the lineup SHALL stay listed under "Všichni" by
name, with the discipline marked "mimo sestavu". They are not counted as the team's fencer.

#### Scenario: A substitute on the day
- **WHEN** a team's member did not come, and the organizer puts "Petr Dvořák" in their place on Data
- **THEN** Petr Dvořák joins the lineup as a floor-only person and is listed under "Všichni" with the team's discipline, once ticked he counts toward the team's minimum, and the team's roster in the office is unchanged

#### Scenario: A team short of its minimum is not present
- **WHEN** a team discipline requires 3 and only 2 of a team's lineup have arrived
- **THEN** the team is not present, and its row says it is short by one

#### Scenario: Out of the lineup, still among everybody
- **WHEN** Adam Gibson was taken out of UbitaTeam's lineup on Data
- **THEN** "Všichni" lists him by name with Team Sabre Open marked "mimo sestavu"

### Requirement: Closing check-in is a gate with its impact shown
For each discipline, the desk SHALL offer "Uzavřít prezenci" on that discipline's tab.

**Before confirming,** it SHALL state:
- the discipline's N with its unit: arrived entries that have not withdrawn, in fencers, or
  present teams, in teams together with the number of fencers they field;
- the pool structure the published plan's variant gives for that N;
- the change in its day's last end time against the published plan.

For example: "Uzavřít prezenci šavle: N = 29 šermířů, vychází 5 skupin místo 6, konec o 25
minut dřív". For a team discipline N reads "N = 17 týmů (62 šermířů)". Where the new N has no
feasible structure, the impact SHALL say so.

**Confirming SHALL:**
- freeze the discipline's snapshot: for each entrant, their key, name, club,
  nationality, HEMA Ratings id and that discipline's rating and rank as the Data sheet
  stated them at that moment, with the floor's corrections and fetched figures included
  (`floor-data`), and for a team discipline each present team and its lineup, with the same
  figures for each member it fields;
- pin N for the planner, as the check-in gate's pin (`floor-plan`).

**After closing.** Office changes after the close SHALL NOT change the snapshot. No
correction can be made on the Data sheet while the discipline is closed. The discipline's tab
SHALL show who is in the snapshot, and offers no withdrawal and no undo. An arrival ticked
later is recorded but does not enter the closed discipline until its check-in is reopened and
closed again.

#### Scenario: Closing pins N and freezes the list
- **WHEN** the desk closes Sabre's check-in at N = 29
- **THEN** Sabre's snapshot lists the 29, the planner's N for Sabre is pinned to 29, and a registration cancelled in the office afterwards does not change the snapshot

#### Scenario: A corrected rating is what the snapshot keeps
- **WHEN** a fencer's Sabre rating was corrected on the Data sheet to 1550 and the desk then closes Sabre's check-in
- **THEN** the snapshot holds 1550 for that fencer, and the draw seeds by it

#### Scenario: A team member's rating is kept
- **WHEN** Draci field a member whose Longsword Teams rating was corrected on the Data sheet to 1480 and the desk closes the discipline's check-in
- **THEN** the snapshot holds 1480 for that member, and a later change of their club in the office does not change it

#### Scenario: Teams are not mistaken for fencers
- **WHEN** the desk asks to close Team Sabre Open with 17 teams present, fielding 62 arrived fencers
- **THEN** the confirmation reads 17 teams and 62 fencers

#### Scenario: Too late for Sabre
- **WHEN** Sabre's check-in is closed and the desk then ticks a Sabre entrant who came late
- **THEN** "Všichni" shows them arrived with Sabre in italics, Sabre's tab keeps them in italics, and Sabre's N is unchanged

### Requirement: Reopening states what it invalidates
A closed check-in SHALL be reopenable.

**Before confirming,** reopening SHALL list what it invalidates:
- the N pin;
- the snapshot;
- the discipline's draw, where one exists.

**Recorded results.** Reopening SHALL be refused while any bout of the discipline has a
recorded result. That refusal names the recorded bouts.

#### Scenario: Reopening after the draw
- **WHEN** the organizer reopens Sabre's check-in after its draw was made but before any bout is recorded
- **THEN** the confirmation lists the snapshot, the N pin and the draw as invalidated, and confirming discards all three

#### Scenario: Reopening after a result is refused
- **WHEN** a Sabre pool bout has a recorded result
- **THEN** reopening Sabre's check-in is refused and names that bout

### Requirement: Check-in badges
The `checkin` tab SHALL carry a badge when a discipline whose first activity in the
published plan starts within 30 minutes still has check-in open.

#### Scenario: Open check-in before the first pool
- **WHEN** Rapier's first pool is planned for 10:00 and its check-in is still open at 09:35
- **THEN** the `checkin` tab carries a badge, and Rapier is named among what waits

### Requirement: A discipline's tab shows who enters it
A discipline's tab SHALL list that discipline's entrants and mark each by whether they enter:

| State | Drawn |
|---|---|
| enters: arrived and not withdrawn, or in the snapshot once closed | upright |
| does not enter: not arrived, or not in the snapshot once closed | italics |
| withdrawn | struck through |

The state SHALL also be given in words to assistive technology. A line above the list SHALL
say what the italics mean, and link to "Všichni", where arrivals are ticked.

**An individual discipline** lists its entrants with their name, club and the entry's paid mark.

**A team discipline** lists every team, present or not, alphabetically by name. Beneath a
team stand the fencers of its lineup with their name and club. The team's row shows:
- its name, in italics while the team is not present;
- how many of its lineup have arrived out of how many;
- that it is present, or by how many it is short;
- its paid mark.

#### Scenario: Not here yet
- **WHEN** a fencer entered in Sabre Open and Sword & Buckler Open has not arrived
- **THEN** both tabs list them in italics

#### Scenario: A team fills up
- **WHEN** teams need 3, UbitaTeam's lineup has 4 and three of them were ticked under "Všichni"
- **THEN** Team Sabre Open shows UbitaTeam as 3 / 4 and present, three fencers upright and one in italics

#### Scenario: An absent team is not hidden
- **WHEN** nobody from KebuTeam has arrived
- **THEN** Team Sabre Open lists KebuTeam and its fencers in italics, and the team's row offers no withdrawal

### Requirement: The desk is ordered by surname or by first name
Names SHALL be written as everywhere else, given name first, and SHALL be ordered by surname
when the tab is opened. Clicking the heading of the name column SHALL switch the order to
first name, and clicking it again back to surname. The heading SHALL state the current order
in words. The order holds on every tab of the strip until the console leaves Prezence. At a
team discipline it orders the fencers within each team.

**The surname** is the last word of the name with the lower-case particles before it ("Jan
von Muster" is ordered by "von Muster"). A one-word name is ordered by that word. Equal
surnames go by first name, and equal first names by surname.

**The alphabet** is Czech, so an accented initial stands with or beside its base letter and
never after "Z".

#### Scenario: Ordered by surname
- **WHEN** the roster holds Zdeněk Brýdl, Adam Gibson and Ágnes Nagy
- **THEN** the list reads "Zdeněk Brýdl", "Adam Gibson", "Ágnes Nagy"

#### Scenario: Ordered by first name
- **WHEN** the desk clicks the heading of that list's name column
- **THEN** the list reads "Adam Gibson", "Ágnes Nagy", "Zdeněk Brýdl", and the heading says it is ordered by first name

#### Scenario: Czech letters
- **WHEN** the roster holds Martin Černý, Jan Cibulka and Petr Dvořák
- **THEN** the list by surname reads Cibulka, Černý, Dvořák

### Requirement: The desk is searched and narrowed
**Search.** The list SHALL be searchable by name and club, and at a team discipline by the
team's name. Case, accents and the order of words do not matter, and each typed word matches
the start of a word. At a team discipline a match on a team, or on any of its fencers, shows
the whole team.

**"Jen nepřítomní".** "Všichni" SHALL offer to show only those not yet arrived. A row ticked
while the filter is on SHALL stay until the filter or the tab changes, so a mistaken tick can
be undone where it was made.

**Nobody found.** An empty result is stated in one line.

#### Scenario: Without accents, surname or first name
- **WHEN** the desk types "pek vac"
- **THEN** Václav Pekárek is listed

#### Scenario: A fencer brings the team
- **WHEN** the desk searches "gibson" at Team Sabre Open
- **THEN** UbitaTeam is listed with all its fencers

#### Scenario: Who is missing
- **WHEN** 65 of 67 fencers have arrived and the desk turns on "Jen nepřítomní"
- **THEN** two persons are listed

### Requirement: Every count names what it counts
The operations panel SHALL state the current tab's count of fencers, and only a team
discipline SHALL also state a count of teams:

| Tab | States |
|---|---|
| "Všichni" | "Šermíři 52 / 67": arrived of all on the floor roster |
| an individual discipline | "Šermíři 12 / 42": arrived of those entered |
| a team discipline | "Týmy 3 / 18": present of those entered, and "Šermíři 14 / 67": arrived of those in lineups, with one line saying from how many arrivals a team is present |
| a closed discipline | that check-in is closed, and N with its unit |

At a discipline, withdrawn entries are left out of both figures.

#### Scenario: Teams and fencers apart
- **WHEN** Team Sabre Open has 18 teams with 67 fencers in their lineups and nobody has arrived
- **THEN** its tab reads "Týmy 0 / 18" and "Šermíři 0 / 67", and "Všichni" reads "Šermíři 0 / 67" and names no teams

### Requirement: The desk is worked on a phone
Below the canonical breakpoint (`responsive-layout`), the list SHALL fit the screen's width
without scrolling sideways. The club stands under the name there. The tick and each row
action SHALL offer a target of at least 44 by 44 pixels.

#### Scenario: Ticking on a phone
- **WHEN** the desk opens "Všichni" on a 390-pixel-wide phone
- **THEN** the tick, the name, the disciplines and the paid mark are visible at once, and the page does not scroll horizontally

## MODIFIED Requirements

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

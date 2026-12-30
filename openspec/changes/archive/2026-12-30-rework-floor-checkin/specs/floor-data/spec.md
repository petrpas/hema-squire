## MODIFIED Requirements

### Requirement: The sheet is the floor's to correct
Until the discipline's check-in closes, the organizer SHALL be able to correct the
sheet in place. These are the day's manual corrections, and this sheet is where they are
made (owner decision 2026-11-17). The desk keeps only its own acts, arrival and
withdrawal (`floor-checkin`), and edits nothing (owner decision 2026-12-30). No later tab
corrects an entrant.

**A cell.** The name, club, nationality and HR ID cells are a person's and apply in
every discipline that person entered. The rating and rank cells are the entry's, for
this discipline only. Each cell opens for editing as the office's rating cell does. An
emptied cell returns the cell to the value beneath it. A corrected cell is marked the
way the office marks a manual edit.

**An added entrant.** The operations panel SHALL offer "Přidat účastníka" (`floor-console`). The organizer either
picks a person already on the floor, or names a new one as a registrant names a team
member: the name typed once, then looked up in HEMA Ratings (which fills HR ID, club
and nationality) or taken as typed. A new person is a floor-only person (`floor-checkin`, A team
fields a lineup for the day). An added entrant is an entry like any other: the desk
ticks them and they count toward N.

**An added team.** On a team discipline, "Přidat účastníka" SHALL add a team instead
(owner decision 2026-11-17). The team is given a name and its members, and the members
are named in the registrant's own roster editor (`team-disciplines`), each looked up in
HEMA Ratings or taken as typed (owner decision 2026-11-18). A member whose HR ID a person
already on the floor holds SHALL be that person. Any other member is a new floor-only
person. A person who already stands on another team of the discipline SHALL be refused,
since a person fences for one team in a discipline. The number of members is held
to the discipline's team size bounds. The team exists only on the floor. Its members
are its lineup, which is changed as any team's.

**Editing a team.** Each team's row SHALL offer "Upravit" (owner decision 2026-12-30). It
opens the team's edit window, which:
- states the team's name, which can be corrected. The office's team keeps its own, and a
  corrected name is marked as a corrected cell is;
- lists the fencers in the team's lineup, each of whom can be taken out. A fencer is not
  renamed here: a name is the person's in every discipline, and is corrected in its cell;
- adds a fencer: a person already on the floor who is in no other lineup of the discipline,
  or a new one named as an added entrant is;
- states how many are in the lineup and the discipline's bounds. A changed lineup cannot be
  saved outside them;
- saves the team as a whole. Abandoning it changes nothing and creates nobody.

A new fencer whose HR ID a person already on the floor holds SHALL be that person. A person
in another team's lineup of the discipline SHALL be refused. The refusal is stated in the
window, which stays open. A member taken out stays on the floor roster and can be added
back. The office's team is unchanged (`floor-checkin`, A team fields a lineup for the day).

**Paid is shown, never changed.** The paid mark SHALL be read from the office and SHALL
NOT be editable on the sheet. An entrant or team added on the floor has no registration
behind it, and its paid cell is empty. Whoever needs to settle a payment does it in the
office or outside Squire (owner decision 2026-11-17).

**Row actions.** "Odebrat", "Vrátit" and "Upravit" are icons at the end of the row, each with
its name as hint and accessible name.

**A removed entrant.** Each row SHALL offer "Odebrat". Removing an entry that came from
the office is the check-in withdrawal (`floor-checkin`, Withdrawal is per entry and
stays in the floor). It is one state, shown and undone on either tab. A withdrawn row
stays on the sheet, struck through, with "Vrátit". The same holds for a team. Removing
an entrant or a team added on the floor deletes the addition.

**What it reaches.** Every floor reader SHALL read the corrected sheet: the check-in
desk, the snapshot, the planner's N, the draw, the bracket, the results and the public
floor pages.

**What it never reaches.** A correction SHALL NOT be written to the office. The office
console, its exports and its rules state nothing about it (owner decision 2026-11-16,
confirmed 2026-11-17).

**Who may.** The organizer and the tournament's team (`floor-console`).

#### Scenario: A club is corrected once
- **WHEN** the organizer corrects the club of a fencer entered in Longsword Open and Sabre Open on Longsword Open's sheet
- **THEN** both sheets, and the check-in desk, state the corrected club, and the office's export table still states the old one

#### Scenario: A walk-in
- **WHEN** "Jana Nováková" turns up unregistered and the organizer adds her to Sabre Open by name
- **THEN** she is listed on Sabre's sheet and at the desk, Sabre's count rises by one, and no registration exists for her in the office

#### Scenario: A team formed on the day
- **WHEN** on a team discipline with team size 3 to 4, the organizer adds the team "Brno B" with two fencers already on the floor and one new floor-only person
- **THEN** "Brno B" is listed on the sheet with its three members and an empty paid cell, the desk shows it with that lineup, and nothing is written to the office

#### Scenario: A member found in HEMA Ratings is the person already on the floor
- **WHEN** the organizer names a member of a new team, finds them in HEMA Ratings, and that HR ID belongs to a fencer on another team of the discipline
- **THEN** the team is refused, since the member is that fencer and already fences for another team

#### Scenario: A nationality is a code
- **WHEN** a member's nationality arrives from HEMA Ratings as "Czech Republic"
- **THEN** the sheet states "CZ", as the office's export does

#### Scenario: Paid cannot be ticked on the floor
- **WHEN** the organizer opens Data at a discipline with an unpaid entrant
- **THEN** the paid cell states the office's mark and does not open for editing

#### Scenario: A no-show removed on Data appears withdrawn at the desk
- **WHEN** the organizer removes a fencer from Sabre on the Data sheet
- **THEN** the check-in desk shows the fencer withdrawn from Sabre, and "Vrátit" on either tab restores the entry

#### Scenario: A rating corrected by hand
- **WHEN** the organizer types 1550 into a fencer's rating cell on Sabre's sheet
- **THEN** the sheet reorders by the new rating, the cell is marked as edited, and the office Export still states the fetched rating

#### Scenario: A substitute on the day
- **WHEN** a team of 4 on a discipline of 3 to 4 has a member who did not come, and the organizer takes them out, adds "Petr Dvořák" as new and saves
- **THEN** the team's sheet lists Petr Dvořák in their place, the desk lists him among everybody to be ticked, and the team's roster in the office is unchanged

#### Scenario: A full lineup
- **WHEN** the organizer adds a fifth fencer to a lineup on a discipline of 3 to 4 and takes nobody out
- **THEN** the window states 5 against 3–4 and cannot be saved

#### Scenario: A team renamed for the day
- **WHEN** the organizer changes "Draci" to "Saně" in the team's edit window and saves
- **THEN** Data and the desk state "Saně", the name is marked as corrected, and the office still states "Draci"

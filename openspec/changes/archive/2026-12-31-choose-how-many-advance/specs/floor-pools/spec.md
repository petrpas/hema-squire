## ADDED Requirements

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

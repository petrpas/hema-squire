## ADDED Requirements

### Requirement: Floor prints are set in the tournament's print face
Every PDF the floor prints SHALL be set in the tournament's print face, as `roster-print` decides
it (The print face follows the tournament's owner). The floor SHALL have no rule or setting of its
own for the face.

A print SHALL state the same things in either face, and every limit on its pages SHALL hold in
both. The output SHALL NOT depend on fonts installed on the host.

**Digits.** All digits SHALL be equally wide in either face, so that numbers standing under one
another line up.

#### Scenario: A house tournament's pool sheets
- **WHEN** the tournament's owner is listed in `house_font_owners` and the organizer follows "Vytisknout skupiny"
- **THEN** the list for the wall and every pool's sheet are set in GFS Neohellenic

#### Scenario: Another organizer's prints
- **WHEN** the tournament's owner is not listed and the organizer prints a pool's sheet, the bracket, an official's rozpis, a piste's sheet and the final standing
- **THEN** all five are set in Crimson Pro

#### Scenario: Floor and office agree
- **WHEN** the organizer prints Sabre's roster in the office console and Sabre's pool sheets on the floor
- **THEN** both are set in the same face

#### Scenario: A helper prints for a house tournament
- **WHEN** a team member who is not listed prints a pool's sheet of a tournament whose owner is
- **THEN** the sheet is set in GFS Neohellenic

#### Scenario: Numbers line up in Crimson Pro
- **WHEN** a pool's sheet with bouts 10 to 15 is printed for a tournament whose owner is not listed
- **THEN** bout numbers 10 and 11 are equally wide, and their digits stand under one another

#### Scenario: A pool of eight in either face
- **WHEN** a pool of eight fencers with long names is printed, once for a house tournament and once for another
- **THEN** each sheet fits one A4 page

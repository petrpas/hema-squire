## ADDED Requirements

### Requirement: Parked features are not shown
A parked feature SHALL NOT be shown in the floor console. Its requirements stay as
written in their capability and apply again when it is unparked; while parked, they
bind only what the backend does. Parking hides; it removes nothing stored and changes no
endpoint.

Parked (owner, 2026-11-22):
- the "Obsazení" section of the `plan` tab (`floor-officials`), with the re-run of the
  assignment and the rozpisy and piste-sheet prints at its head;
- "Přeplánovat" at the head of the `plan` tab's row (`floor-plan`, Re-planning is asked
  for and never automatic).

What is not parked keeps working: the assignment is still made on publication and on a
draw, and the `schedule` tab names the officials.

#### Scenario: No Obsazení while parked
- **WHEN** "Plánovat rozhodčí" is on and a plan is published
- **THEN** the `plan` tab shows no "Obsazení" section, and the `schedule` tab names each block's officials

#### Scenario: No Přeplánovat while parked
- **WHEN** a plan is published and the organizer opens `plan`
- **THEN** the head of the tab row offers no "Přeplánovat"

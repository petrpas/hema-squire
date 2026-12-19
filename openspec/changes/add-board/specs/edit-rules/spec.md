## ADDED Requirements

### Requirement: Office and Board each replay their own rules
A rule SHALL belong either to Office or to Board, and each module SHALL replay only its
own:
- A Board rule SHALL change nothing in the office console's tables, its exports or its
  audit.
- An Office rule SHALL change nothing in Board's standings or persons.

Both SHALL keep their lifecycle in the same append-only journal, with the same terms of
retention and erasure.

#### Scenario: A Board correction stays in Board
- **WHEN** the organizer corrects a fencer's club on Board's Osoby
- **THEN** the office console's fencer table still shows the club the office holds

#### Scenario: An office correction stays in Office
- **WHEN** the organizer corrects a fencer's nationality in the office console after Board took the roster
- **THEN** Board's standing still shows the nationality the snapshot holds

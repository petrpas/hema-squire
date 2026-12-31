## RENAMED Requirements

- FROM: `### Requirement: Slip and what is waiting`
- TO: `### Requirement: What is waiting`

## MODIFIED Requirements

### Requirement: What is waiting
Below the matrix, the `today` tab SHALL list everything that waits on the organizer, from
every tab's badge conditions. Each item links to where it is resolved.

**No slip.** The matrix SHALL NOT state how far a discipline runs behind or ahead of the
published plan. The plan serves planning and stays as published while the day runs (owner,
2026-12-31).

#### Scenario: Waiting items link to their tab
- **WHEN** Rapier's check-in is open 20 minutes before its first pool
- **THEN** the waiting list names it and links to `checkin` at Rapier

#### Scenario: The matrix holds steps alone
- **WHEN** the organizer opens `today` with a published plan and pools running
- **THEN** each discipline's row holds its steps' states and no number of minutes

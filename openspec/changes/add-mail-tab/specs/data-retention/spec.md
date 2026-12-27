## ADDED Requirements

### Requirement: Mail records are removed 12 months after the tournament
When a tournament's contact and free-text details are removed, twelve months after its date, its mail records SHALL be deleted with them. Until then they SHALL NOT age out. A mail record SHALL be deleted with its tournament.

#### Scenario: Before the period ends
- **WHEN** eleven months have passed since the tournament
- **THEN** its console still shows the messages sent

#### Scenario: After it
- **WHEN** a tournament has been pruned
- **THEN** none of its mail records exists

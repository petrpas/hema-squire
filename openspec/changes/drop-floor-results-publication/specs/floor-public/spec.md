## MODIFIED Requirements

### Requirement: The detail page carries the tournament day once there is one
A published tournament's detail page SHALL offer a "Program" tab from the floor once a
floor plan is published, and SHALL NOT show it before then. Its "Výsledky" tab is Board's
(`board-publication`), and the floor adds nothing to it.

**Where the content comes from.** The content is the floor's public answer
(`floor-public`). The detail page renders it and restates none of its rules.

#### Scenario: No program before publication
- **WHEN** a published tournament has no published floor plan
- **THEN** its detail page offers no "Program" tab

## REMOVED Requirements

### Requirement: Published results are public
**Reason**: Final results are published in Board and read from its public answer.
**Migration**: Read `/api/tournaments/{slug}/results`; `/floor/public/results` is gone.

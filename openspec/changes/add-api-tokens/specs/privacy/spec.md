## MODIFIED Requirements

### Requirement: A tournament owner accepts the organizer data terms
The owner of a tournament SHALL accept the current organizer data terms before using its console. The terms SHALL state that the organizer is controller for entries, payments and matching, that the operator acts as its processor, the listed sub-processors, the retention periods, and that exports are the organizer's responsibility. They SHALL state that data read through a personal access token is such an export: what the organizer's own tools, scripts or AI agents do with it, and whom they send it to, is the organizer's responsibility, and those tools are not the operator's sub-processors. The system SHALL record the accepted version and the moment. A new version SHALL require acceptance again.

#### Scenario: Existing owner opens a console
- **WHEN** an owner who has not accepted the current version opens a console
- **THEN** the terms are shown in a dialog and the console is usable only after acceptance

#### Scenario: The server holds the owner to the terms
- **WHEN** an owner who has not accepted the current version makes any request of that tournament's console, by the console or otherwise
- **THEN** it is refused as owing the terms, and the console shows the terms in place of itself until they are accepted

#### Scenario: Team member is not asked
- **WHEN** a console team member who owns no tournament opens the console
- **THEN** no terms are shown

#### Scenario: A token is held to the terms
- **WHEN** an owner who has not accepted the current version calls an endpoint about their tournament with a personal access token
- **THEN** it is refused as owing the terms, and the terms can be accepted only in the browser

## MODIFIED Requirements

### Requirement: Tournament qualification statement
Each tournament SHALL carry a qualification statement consisting of an openness
flag and optional criteria text. The flag SHALL default to open, so a tournament
that never sets it presents as open to everyone.

When the organizer marks the tournament as requiring qualification, criteria
text SHALL be required and SHALL be free text (for example "national
championship placement, HR top 500"). The field SHALL carry a help hint offering
such examples. Where the qualification feature is on (`tournament-features`),
the hint SHALL also say that conditions belonging to one discipline are set on
that discipline. Marking the tournament open again SHALL clear the criteria
text.

The statement SHALL be editable in the Setup phase between the description and
the registration dates, and SHALL be presented wherever the tournament is
described.

Where the statement is open and at least one discipline carries qualification
criteria in force (`qualification-criteria`), the statement SHALL be presented
as qualification by discipline rather than as open to everyone. In Czech that
reads "Kvalifikace podle disciplín". A statement requiring qualification SHALL
be presented as written, whatever the disciplines carry.

The statement is informational: it SHALL NOT restrict, block, or flag any
registration.

#### Scenario: Default is open
- **WHEN** a tournament is created and its qualification is never touched
- **THEN** it is stored as open to everyone and presented as such

#### Scenario: Qualification criteria recorded
- **WHEN** the organizer marks the tournament as requiring qualification and enters "mistrovství ČR, HR top 500"
- **THEN** that text is stored and presented as the tournament's qualification criteria

#### Scenario: Criteria required when qualification is required
- **WHEN** the organizer marks the tournament as requiring qualification and saves with empty criteria
- **THEN** the save is rejected with a field-level message and the tournament's stored qualification is unchanged

#### Scenario: Reopening clears criteria
- **WHEN** a tournament with qualification criteria is switched back to open to everyone and saved
- **THEN** the criteria text is cleared and the tournament presents as open to everyone

#### Scenario: Statement sits after the description
- **WHEN** the organizer opens the `TOURNAMENT` tab
- **THEN** the qualification statement appears below the description and above the registration-opens field

#### Scenario: Qualification does not gate registration
- **WHEN** a fencer registers for a tournament that requires qualification
- **THEN** the registration proceeds exactly as it would for an open tournament

#### Scenario: Open tournament with tiers
- **WHEN** a tournament open to everyone has its qualification feature on and its Basic longsword states "HEMA Rating below 1400"
- **THEN** its entry condition reads "Kvalifikace podle disciplín" and not "Otevřeno pro všechny"

#### Scenario: Tiers hidden, open again
- **WHEN** the organizer turns the qualification feature off on that tournament
- **THEN** its entry condition reads "Otevřeno pro všechny" again

#### Scenario: A written statement stands
- **WHEN** a tournament requiring qualification with the text "mistrovství ČR" has disciplines carrying conditions
- **THEN** its entry condition still reads as the organizer wrote it

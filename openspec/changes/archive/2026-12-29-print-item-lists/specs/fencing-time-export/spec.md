## MODIFIED Requirements

### Requirement: The file lists whom the tabs list above the line
Each event SHALL list the fencers its discipline tab shows above the capacity line under
the same active-only switch, which does not reach a free discipline (`export-tables`,
Every tab filters to the paid). Fencers in the queue, and those past the capacity where the
tournament has no queue, SHALL be left out. A deleted row SHALL be left out.

A person entered in several disciplines SHALL be one fencer of the file entered in each.
Everybody SHALL be listed as absent, for the check-in desk to mark.

#### Scenario: The switch narrows the file
- **WHEN** the organizer has switched to active only and exports
- **THEN** the file lists the paid only

#### Scenario: The queue stays out
- **WHEN** a discipline has 16 seated fencers and 3 in its queue
- **THEN** its event lists 16

#### Scenario: One person, two events
- **WHEN** a fencer is entered in both disciplines
- **THEN** the file holds that fencer once and both events refer to them

#### Scenario: A free discipline is not narrowed
- **WHEN** the switch is on active only and one discipline's entry is free
- **THEN** its event lists everyone seated in it, and the priced disciplines' events the paid only

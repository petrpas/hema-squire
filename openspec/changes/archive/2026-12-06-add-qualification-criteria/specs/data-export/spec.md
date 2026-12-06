## ADDED Requirements

### Requirement: Qualification criteria survive an export
The canonical export document SHALL carry each discipline's qualification
conditions in their order, each with its kind, its bound and threshold or its
text. It SHALL also carry the tournament's qualification feature, as it carries
each of its features (The document carries the tournament's settings).

A restore SHALL reconstruct the conditions in the same order and SHALL accept
them only as a discipline save would (`qualification-criteria`). A document
whose conditions a discipline save would refuse SHALL be refused, and nothing
of it SHALL be restored.

The document version SHALL be raised for this addition. A document produced
before it SHALL restore with no conditions on any discipline and with the
qualification feature off.

#### Scenario: Conditions round-trip
- **WHEN** a tournament with the qualification feature on, whose Basic longsword carries "HEMA Rating below 1400" and a free-text condition, is exported and restored
- **THEN** the restored tournament has the feature on and the Basic longsword carries both conditions in the same order

#### Scenario: Older document
- **WHEN** a version 24 document is restored
- **THEN** no discipline carries conditions and the qualification feature is off

#### Scenario: A malformed condition refuses the document
- **WHEN** a document carries a HEMA Rating condition on a team discipline
- **THEN** the restore is refused and no tournament is created

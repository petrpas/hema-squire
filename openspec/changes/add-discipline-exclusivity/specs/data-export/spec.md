## ADDED Requirements

### Requirement: Exclusive pairs survive an export
The canonical export document SHALL carry the tournament's exclusive pairs
(`discipline-exclusivity`), each as the slugs of its two disciplines.

A restore SHALL reconstruct the same pairs. It SHALL accept them only as a
save of the pairs would: a document whose pair names a discipline it does not
carry, a team discipline, or one discipline twice SHALL be refused, and
nothing of it SHALL be restored.

The document version SHALL be raised to 26 for this addition. A document
produced before it SHALL restore with the pairs the seed names among its
individual disciplines (`discipline-exclusivity`, Men's and women's divisions
of one weapon are seeded as exclusive). Every tournament existing when the
capability was introduced holds these same pairs.

#### Scenario: Pairs round-trip
- **WHEN** a tournament whose Longsword Basic and Longsword Elite are exclusive, and whose seeded pair of Longsword Men and Longsword Women was removed, is exported and restored
- **THEN** the restored tournament holds Basic and Elite as an exclusive pair and Men and Women as combinable

#### Scenario: Older document
- **WHEN** a version 25 document offering Sabre Men, Sabre Women and Rapier is restored
- **THEN** Sabre Men and Sabre Women form an exclusive pair and Rapier forms none

#### Scenario: A malformed pair refuses the document
- **WHEN** a document carries a pair naming a team discipline
- **THEN** the restore is refused and no tournament is created

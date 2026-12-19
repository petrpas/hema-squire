## ADDED Requirements

### Requirement: Board survives an export
The canonical JSON export SHALL carry Board, from schema version 27:
- every source of every discipline, superseded ones included, in the order loaded, with
  its discipline's slug, kind, label, author, time and rows;
- the publication history of each discipline.

Board's rules SHALL travel with the tournament's other rules.

Restoring a v27 document SHALL recreate them, so that the restored Board shows the same
standings, persons and publications. Like Office's, Board's rule journal is not carried. A document before v27 SHALL restore with no
Board data.

#### Scenario: A board round-trips
- **WHEN** a tournament with a published Longsword standing, two Longsword sources and three person corrections is exported and restored
- **THEN** the restored Board shows the same Longsword standing, published, both sources listed, and the three corrections

#### Scenario: An older document
- **WHEN** a v26 document is restored
- **THEN** the tournament has no Board source and no published results

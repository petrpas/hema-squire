## MODIFIED Requirements

### Requirement: A tab's operations stand in a panel on the right
Beside the work, Board SHALL draw an operations panel for the current tab, built as the
office console's rail is. Its title reads "Operace · <tab label>".

| Tab | Its operations panel |
|---|---|
| `sources` | taking the office roster; uploading a table; uploading a Fencing Time file; each for the discipline chosen |
| `standing` | publishing or withdrawing the discipline; printing its results to PDF or PNG (`results-print`); downloading all disciplines' results as XLSX or JSON (`results-data-export`); adding a fencer by hand; dropping the hand order |
| `people` | the journal of Board's rules |

An action on one row SHALL stay in that row: moving it up or down, sharing a place,
unplacing it, picking it into the standing, and correcting a person's cell.

On a narrow screen the panel SHALL open as a drawer with its own close control.

#### Scenario: Publishing stands in the panel
- **WHEN** the organizer opens Pořadí at Longsword
- **THEN** the panel titled "Operace · Pořadí" holds the publish action for Longsword

#### Scenario: Printing stands beside publishing
- **WHEN** the organizer opens Pořadí at Longsword
- **THEN** the panel holds Longsword's export card, with PDF, PNG and the English tick, below the publish card, and in the same card XLSX and JSON for all disciplines

#### Scenario: A row's action stays in the row
- **WHEN** the organizer moves a fencer one place up
- **THEN** the control used sits in that fencer's row, not in the panel

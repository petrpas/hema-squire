## ADDED Requirements

### Requirement: A snapshot records the categories it asked
A ratings snapshot SHALL record, for every taxonomy code it read, the category
keyword it read that code under. That record sits beside the identifiers it
fetched pages for.

A fighter SHALL count as asked for a discipline's category only when both of
these hold:

- the latest snapshot fetched that fighter's page
- the snapshot read the discipline's taxonomy code under the keyword the code
  maps to now

A discipline whose taxonomy code the snapshot did not read, or whose mapping
has changed since, SHALL therefore count every bound fighter as not asked,
until the next refresh.

A snapshot taken before this record existed SHALL be taken to have read the
codes it holds any rating for, under their present keywords.

#### Scenario: A discipline added after the snapshot
- **WHEN** a snapshot was taken for a tournament offering longsword only, and a rapier discipline is added after it
- **THEN** every bound fighter of the rapier discipline counts as not asked, and the longsword fighters still count as asked

#### Scenario: A changed mapping
- **WHEN** the longsword keyword is overridden after the latest snapshot
- **THEN** the longsword fighters count as not asked until the next refresh

#### Scenario: An older snapshot
- **WHEN** the latest snapshot predates the record and holds longsword ratings only
- **THEN** longsword counts as read and any other code as not read

## ADDED Requirements

### Requirement: Detail other actions carry capacity meters
Each seminar, afterparty and other program item listed in the detail's other-actions section that has a capacity SHALL state its count as entered/capacity in its row and carry beneath it the static capacity meter a discipline there carries (`design-system`, A capacity meter is a static figure). This SHALL hold on a tournament with disciplines and on an event alike, and whether or not the item's attendees are listed publicly (`public-entrants`). A full item's meter SHALL fill in `--stamp`. An item keeps no queue, so none SHALL be stated. An item without a capacity SHALL state no count and carry no meter.

The figure SHALL be the one the event's card states for the item (`public-browsing`, A list entry states its public aggregates), so the list and the detail agree. The count SHALL be a link to the item's roster where it has one, and plain text where it has none and in the console's Setup preview.

#### Scenario: A tournament's seminar
- **WHEN** a visitor opens the detail of a tournament with one discipline and a seminar of capacity 20 holding 12
- **THEN** the seminar's row states 12/20 over a meter and the count leads to the seminar's roster, while the tournament's card meters the discipline alone

#### Scenario: An unlisted dormitory
- **WHEN** a tournament's dormitory of capacity 10, whose attendees are not listed publicly, holds 7
- **THEN** its row states 7/10 over a meter, and the count leads nowhere

#### Scenario: A full item
- **WHEN** every place of an item is taken
- **THEN** its meter is filled in `--stamp` and no queue is stated

#### Scenario: No capacity, no count
- **WHEN** a workshop has no capacity
- **THEN** its row states neither a count nor a meter

## MODIFIED Requirements

### Requirement: An event's card meters its program
A card for an event (`discipline-less-events`) SHALL show, where a tournament's card shows its discipline rows, one row per meter the entry's `program_meters` carries (`public-browsing`): the item's name at the left and its figure at the right over a capacity meter, drawn and stated exactly as a discipline's (`design-system`, A capacity meter is a static figure), with `plno` / `full` in place of the fraction once the figure reaches the capacity. An item keeps no queue, so no waiting count SHALL be stated. An item's name SHALL wrap as a discipline's does. Whether the item's attendees are listed publicly (`public-entrants`) SHALL make no difference to its meter.

An event with no program meter SHALL show no meter rows. Its foot SHALL state the fencer and club counts its entry carries, as a tournament's foot does. A tournament's card SHALL show its discipline meters only, and no meter for any of its items.

#### Scenario: A seminar filling up
- **WHEN** the list shows an event whose seminar of capacity 20 holds 12
- **THEN** its card has one meter row reading the seminar's name and `12/20`

#### Scenario: A full seminar
- **WHEN** the event's seminar of capacity 20 holds 20
- **THEN** its meter is filled in `--stamp` and reads `plno`, with no waiting count

#### Scenario: Uncapped program and the afterparty
- **WHEN** an event offers an uncapped workshop holding 14 fencers and an afterparty of capacity 50 holding 30
- **THEN** its card shows one meter row, the afterparty's reading `30/50`, and its foot states 14 fencers

#### Scenario: An unlisted dormitory keeps its meter
- **WHEN** an event's dormitory of capacity 10, whose attendees are not listed publicly, holds 7
- **THEN** its card has a meter row reading the dormitory's name and `7/10`

#### Scenario: A tournament's seminar has no meter
- **WHEN** a tournament with one discipline also offers a seminar of capacity 20
- **THEN** its card shows the discipline's meter alone

## MODIFIED Requirements

### Requirement: Amendments of different fields stand side by side
A registration MAY hold an amendment of its disciplines and an amendment of its
rentals at once. Each SHALL state the whole of its own field and nothing about
the other, and applying one SHALL NOT restore or discard what the other decided.

The last change of a registration SHALL hold, whoever made it. An organizer's
correction of one field SHALL leave every other field as the registration holds
it at that moment, a fencer's own later amendment included; it SHALL NOT bring
back an earlier correction.

Withdrawing one SHALL return the withdrawn field to what the remaining
amendments of that field produce — the last one still standing, or what the
registration was issued with where none is — and SHALL likewise leave every
other field as the registration holds it.

#### Scenario: Two fields corrected on one row
- **WHEN** the organizer corrects a registration's disciplines and then its rentals
- **THEN** the registration holds both corrections and its total accounts for both

#### Scenario: Withdrawing one field leaves the other
- **WHEN** the organizer withdraws the disciplines amendment of a row whose rentals were also amended
- **THEN** the registration returns to its issued disciplines and keeps its amended rentals

#### Scenario: A correction keeps what the fencer has changed since
- **WHEN** the organizer corrects a registration's disciplines, the fencer then amends them, and the organizer corrects the rentals
- **THEN** the registration holds the disciplines the fencer chose and the corrected rentals, and its total accounts for both

#### Scenario: A withdrawal keeps what the fencer has changed since
- **WHEN** the organizer then withdraws that rentals correction
- **THEN** the registration still holds the disciplines the fencer chose

## MODIFIED Requirements

### Requirement: Team capacity and the team waitlist
A team discipline's capacity SHALL be consumed by teams on every reserved registration, paid or not, until the registration stops being reserved, as `registration` fixes under **Capacity and substitutes**. When a team discipline is full, further teams SHALL be recorded as waitlisted, in waitlist order — for a team waitlisted at entry, its entry moment. A waitlist position SHALL count only teams on live registrations.

A waitlisted team SHALL NOT be charged: its fee SHALL be excluded from the entering fencer's total, exactly as an individual substitute placement is excluded. A team's waitlisted state SHALL be shown to the entering fencer and to the organizer.

The organizer SHALL admit a waitlisted team into a free slot, and return a seated team to the waitlist, from the Queue phase, as `seating-queue` fixes under **The team waitlist in the Queue phase**.

#### Scenario: Team entered into a full discipline
- **WHEN** a fencer enters a team into a team discipline that already holds teams to capacity
- **THEN** the team is recorded as waitlisted in entry order, its fee is not charged, and the fencer is told the team is waitlisted

#### Scenario: Waitlisted team excluded from the total
- **WHEN** a registration carries one placed team at 3000 and one waitlisted team at 3000
- **THEN** the registration totals 3000

#### Scenario: Team discipline fills between form load and submission
- **WHEN** a team discipline shown as open has filled by the time the fencer submits
- **THEN** the submission is accepted with that team waitlisted, and the fencer is told which teams were waitlisted

#### Scenario: Admitted from the Queue phase
- **WHEN** a slot frees in a full team discipline
- **THEN** the organizer can admit a waitlisted team from the Queue phase

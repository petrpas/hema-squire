## MODIFIED Requirements

### Requirement: Substitute registration chosen in place
When a discipline has no free place, its row SHALL state that it is full, with the taken and capacity numbers, and that selecting it registers the fencer as a substitute. Selecting such a row SHALL submit the registration directly as accepting substitute placement, without any intermediate confirmation step. If a discipline fills between form load and submission, the submission SHALL be accepted and placed in the substitute queue, as any submission to a full discipline is, and the fencer SHALL be told which of their choices were queued. This SHALL hold for simultaneous submissions too: of several racing for the last free place, one SHALL be seated and the others SHALL be queued.

#### Scenario: Full discipline stated on its row
- **WHEN** a discipline has 25 registrations against a capacity of 20
- **THEN** its row states it is full at 25/20 and that selection means substitute placement

#### Scenario: Substitute registration submitted without a dialog
- **WHEN** a fencer selects a full discipline and submits
- **THEN** the registration is created with that discipline in the substitute queue and no confirmation dialog is shown

#### Scenario: Discipline fills during the session
- **WHEN** a discipline shown as open has filled by the time the fencer submits
- **THEN** the registration is created with that discipline in the substitute queue, and the fencer is told it was queued

#### Scenario: Two submissions race for the last seat
- **WHEN** two fencers submit at the same moment for a discipline with one free place
- **THEN** both registrations are created, one seated and the other in the substitute queue

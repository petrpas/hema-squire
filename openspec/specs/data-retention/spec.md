# data-retention Specification

## Purpose
Define the periods after which personal data ages out: finished mail and expired tokens by age, and a tournament's bank text, contact addresses and free-text details twelve months after its date, while money stays reconcilable and rosters are kept without a period.

## Requirements

### Requirement: Finished mail and expired tokens are deleted
A scheduler pass SHALL delete an outgoing message 30 days after it was sent or given up on, an expired pending signup, an expired password reset, and an expired address change. A message still waiting for delivery SHALL NOT be deleted.

#### Scenario: Sent message ages out
- **WHEN** a pass runs 31 days after a message was sent
- **THEN** the message no longer exists

#### Scenario: Waiting message stays
- **WHEN** a message has not finished delivery
- **THEN** it stays and keeps being retried

#### Scenario: An expired address change goes
- **WHEN** a pass runs after an address-change link has expired unfollowed
- **THEN** the pending change, with the address it named, no longer exists

### Requirement: Bank text is removed 12 months after the tournament
Twelve months after a tournament's date, its bank transactions SHALL lose payer name, payer account, message and every other free-text field. Amount, currency, date, variable symbol, matching status, matched registration and the bank's transaction id SHALL remain, and every balance and revenue figure SHALL read as before. A statement imported again SHALL NOT re-create a pruned transaction.

#### Scenario: Balances unchanged
- **WHEN** a tournament passes its 12 months
- **THEN** payer details are gone and every registration's credited sum and the revenue figures are unchanged

#### Scenario: Statement imported again
- **WHEN** a statement holding a pruned transaction is imported
- **THEN** no row is added and no text returns

### Requirement: Contact and free-text details are removed with it
At the same moment, the tournament's registrations SHALL lose their contact address, notes and accommodation, its manual rows their address and notes, and its imported rows their addresses and free-text values. Each tournament SHALL be pruned once and the moment SHALL be recorded.

#### Scenario: Held roster unchanged
- **WHEN** a tournament has been pruned
- **THEN** its rosters and Export tab list the same people in the same order

### Requirement: Rosters are not subject to a period
No retention period SHALL remove a name, HR ID, club or nationality from a roster. Such data SHALL leave only through `account-deletion`'s rules and Admin erasure.

#### Scenario: Ten years later
- **WHEN** a tournament is ten years old
- **THEN** its rosters still list their entrants

### Requirement: Token activity and ended tokens are deleted after 90 days
A scheduler pass SHALL delete a token's recorded write 90 days after it was made, and a personal access token, with its permissions and its remaining record, 90 days after it was revoked or expired. A live token SHALL keep its record of the last 90 days.

#### Scenario: An old write ages out
- **WHEN** a pass runs 91 days after a write made with a live token
- **THEN** that line no longer exists and the token does

#### Scenario: An ended token goes
- **WHEN** a pass runs 91 days after a token expired
- **THEN** the token, its permissions and its record no longer exist

### Requirement: Mail records are removed 12 months after the tournament
When a tournament's contact and free-text details are removed, twelve months after its date, its mail records SHALL be deleted with them. Until then they SHALL NOT age out. A mail record SHALL be deleted with its tournament.

#### Scenario: Before the period ends
- **WHEN** eleven months have passed since the tournament
- **THEN** its console still shows the messages sent

#### Scenario: After it
- **WHEN** a tournament has been pruned
- **THEN** none of its mail records exists

### Requirement: An expired contact address change is deleted
A scheduler pass SHALL delete a tournament's contact address change that was never confirmed once its link has expired. The contact address in force SHALL NOT be affected.

#### Scenario: Link never followed
- **WHEN** a pass runs after a contact address link has expired unfollowed
- **THEN** the pending change, with the address it named, no longer exists

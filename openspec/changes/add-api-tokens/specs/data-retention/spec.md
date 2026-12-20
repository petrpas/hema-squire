## ADDED Requirements

### Requirement: Token activity and ended tokens are deleted after 90 days
A scheduler pass SHALL delete a token's recorded write 90 days after it was made, and a personal access token, with its permissions and its remaining record, 90 days after it was revoked or expired. A live token SHALL keep its record of the last 90 days.

#### Scenario: An old write ages out
- **WHEN** a pass runs 91 days after a write made with a live token
- **THEN** that line no longer exists and the token does

#### Scenario: An ended token goes
- **WHEN** a pass runs 91 days after a token expired
- **THEN** the token, its permissions and its record no longer exist

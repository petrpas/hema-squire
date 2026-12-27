## ADDED Requirements

### Requirement: An expired contact address change is deleted
A scheduler pass SHALL delete a tournament's contact address change that was never confirmed once its link has expired. The contact address in force SHALL NOT be affected.

#### Scenario: Link never followed
- **WHEN** a pass runs after a contact address link has expired unfollowed
- **THEN** the pending change, with the address it named, no longer exists

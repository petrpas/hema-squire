## ADDED Requirements

### Requirement: A registration message leaves a readable record
Every message about a registration SHALL be recorded for its tournament in the same transaction that queues it, stating the registration, recipient, subject, text and the names of its attachments. The record SHALL follow the message's delivery: waiting, sent or failed, with the last error. It SHALL be kept apart from the queue, so that it outlives the queued message.

The record SHALL NOT hold a personal link or key, at any time, a waiting message included. It SHALL NOT hold the contents of attachments. A message about an account SHALL leave no such record.

#### Scenario: The queue is emptied
- **WHEN** a message was sent 31 days ago to an entrant of a coming tournament
- **THEN** the queued message has been deleted and its record still states the text and that it was sent

#### Scenario: A guest's key
- **WHEN** a message carrying a guest's manage link is queued
- **THEN** its record states that a personal link was included and does not contain it

#### Scenario: Rolled back
- **WHEN** the action that composed a message is rolled back
- **THEN** neither the message nor a record of it exists

#### Scenario: An erased person
- **WHEN** an account deletion executes
- **THEN** every record addressed to an address the account has held is deleted

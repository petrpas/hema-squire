## ADDED Requirements

### Requirement: A reply to a registration message reaches the organizer
Every message about a registration SHALL carry the tournament's contact address (`tournament-contact-email`) as the address replies go to, and SHALL say in its text that a reply reaches the organizer. This SHALL include the message to a fencer whose seat another has taken. The address SHALL be the one in force when the message is composed. Where the tournament has no contact address, the message SHALL carry neither.

The message SHALL be sent from Squire's own address under the tournament's name. It SHALL NOT be sent from the contact address, which receiving servers would treat as forged.

A message about an account rather than a registration SHALL carry no contact address of any tournament.

#### Scenario: Reply to a payment request
- **WHEN** a fencer replies to a payment reminder
- **THEN** the reply is addressed to the tournament's contact address

#### Scenario: Reply after losing a seat
- **WHEN** a fencer moved to the queue for non-payment replies to that notice
- **THEN** the reply is addressed to the tournament's contact address

#### Scenario: Password reset
- **WHEN** an account holder asks for a password reset
- **THEN** the message carries no contact address

### Requirement: Squire's messages are marked automatic
Every message Squire sends SHALL be marked as automatically generated in the way mail systems recognise, so that a recipient's automatic reply is not provoked.

#### Scenario: Recipient out of office
- **WHEN** a reminder reaches a mailbox with an automatic reply that honours the marking
- **THEN** no automatic reply is sent to the organizer

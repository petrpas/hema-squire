# tournament-contact-email Specification

## Purpose
Where a reply to a tournament's messages goes: the owner's address by default, or another mailbox the owner has set and that mailbox has confirmed.

## Requirements

### Requirement: A tournament has a contact address
A tournament's contact address SHALL be the address its owner has set and confirmed for it, and where there is none, the account address of its current owner. A new tournament SHALL therefore have its creator's address without anyone entering it. While no address is set, the contact address SHALL follow a transfer of ownership and a change of the owner's account address. A set address SHALL be kept through both.

A tournament with neither a set address nor an owner holding one SHALL have no contact address.

#### Scenario: A new tournament
- **WHEN** an organizer creates a tournament and sets no contact address
- **THEN** its contact address is that organizer's account address

#### Scenario: Ownership is transferred
- **WHEN** a tournament with no address set is transferred to another account
- **THEN** its contact address is the new owner's, and the former owner receives no further replies

#### Scenario: A set address survives a transfer
- **WHEN** a tournament whose contact address was set to `info@klub.cz` is transferred
- **THEN** its contact address is still `info@klub.cz`

### Requirement: Another address is confirmed from its mailbox
Only the tournament's owner SHALL be able to change the contact address. Asking for another address SHALL mail a confirmation link to it, naming the tournament, and SHALL leave the current contact address in force until the link is followed and confirmed. The link SHALL work once and for a limited time, SHALL NOT require signing in, and SHALL grant nothing else. A newer request, a return to the default, and a transfer of ownership SHALL each end an earlier link.

Returning to the owner's address SHALL take effect at once and mail nobody, and entering the owner's own account address SHALL do the same.

An address Squire itself sends from or receives at SHALL be refused, so that a reply never comes back to Squire.

#### Scenario: Setting a club's address
- **WHEN** the owner enters `info@klub.cz`
- **THEN** a link is mailed there, Setup states that the address awaits confirmation, and messages keep the previous contact address until it is confirmed

#### Scenario: A mistyped address
- **WHEN** the link sent to a mistyped address is never followed
- **THEN** the contact address does not change

#### Scenario: A dead link
- **WHEN** someone follows a link that was used, replaced or has expired
- **THEN** the screen says it no longer works and nothing changes

#### Scenario: Squire's own address
- **WHEN** the owner enters the address Squire sends from, or one at `mail.hemasquire.eu`
- **THEN** it is refused and the field says why

#### Scenario: A team member
- **WHEN** a console team member who is not the owner asks to change the address
- **THEN** the request is refused

### Requirement: Setup says who will see the address
The contact address section SHALL state the address in force, whether it is the owner's account address or one that was set, any address awaiting confirmation, and that fencers see it in the messages they receive.

The section's heading SHALL carry the console's help marker, whose text explains what arrives at the address: fencers' replies to the messages Squire sends about their registration, such as payment requests, reminders and notices of being moved to the queue. It SHALL also say what does not: Squire's messages themselves and replies about accounts do not arrive there, and Squire neither reads nor keeps the replies.

#### Scenario: Default in force
- **WHEN** the owner opens `OTHER` on a new tournament
- **THEN** the section states their account address, that it is the default, and that fencers see it

#### Scenario: What will arrive there
- **WHEN** the owner opens the help marker beside the section's heading
- **THEN** it explains that fencers' replies to registration messages arrive at the address, names examples, and says that Squire does not keep them

### Requirement: An erased account's address is not a contact address
When an account deletion executes, every tournament whose set contact address, or address awaiting confirmation, is one the account has held SHALL lose it.

#### Scenario: A former helper's address
- **WHEN** a tournament's set contact address belongs to an account whose deletion executes
- **THEN** the address is removed and the contact address is the owner's again

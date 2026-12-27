# mail-console Specification

## Purpose
Let an organizer see what Squire has written to each entrant of a tournament and take the entrants' addresses to a mail client of their own. Squire is not a mail client: nothing is written or sent here.

## Requirements

### Requirement: The Mail phase lists registrations with their addresses
The Mail phase SHALL list the registrations of the tournament, one row each, over the same population the Payments phase lists. A row SHALL name the fencer and any team the registration entered, or the team first where its holder fights nothing, and SHALL state on a second line the address Squire writes to for that registration. A registration without an address SHALL be listed and SHALL say so.

A registration that is cancelled or expired but has messages SHALL remain listed, marked as no longer live and after the live ones.

The list SHALL be narrowed by a search over names, teams and addresses, ignoring case and diacritics, and by discipline where the tournament has more than one.

#### Scenario: A fencer who also entered a team
- **WHEN** one registration enters a fencer in a discipline and a team in another
- **THEN** it occupies one row naming both, with one address

#### Scenario: A seat with its own contact address
- **WHEN** a registration carries a contact address that differs from its holder's account address
- **THEN** the row states the contact address

#### Scenario: No address
- **WHEN** a fencer was entered by hand without an address
- **THEN** the row states that there is none and offers nothing to copy

### Requirement: Messages are shown with their delivery state
With no row selected the phase SHALL list every recorded message of the tournament, newest first, and with a row selected, that registration's messages. Each SHALL state its subject, date and state: waiting, sent, or failed. A waiting message that has already failed an attempt, and a failed one, SHALL state the last error. The wording SHALL NOT claim that a sent message was delivered or read, since Squire knows only that the mail server accepted it.

A message whose recipient differs from the address of the row it is listed under SHALL state its recipient.

Account mail SHALL NOT appear in any tournament.

#### Scenario: Whole tournament
- **WHEN** an organizer opens Mail and selects nobody
- **THEN** every recorded message of the tournament is listed, newest first

#### Scenario: A seat that changed hands
- **WHEN** a seat was taken over and both people were written to
- **THEN** both messages are listed under the registration, and the one to the departed fencer states their address

#### Scenario: A failing address
- **WHEN** the mail server refuses a message
- **THEN** it is listed as waiting with the error stated, and as failed once Squire gives up

#### Scenario: Password reset
- **WHEN** an entrant has asked for a password reset
- **THEN** the message is not shown in the console

### Requirement: A message is previewed as text
Opening a message SHALL show its recipient, subject, date, state and text, and the names of its attachments. The text SHALL be shown as plain text. Where the message carried a personal link, the preview SHALL say in its place that a link was there, and SHALL NOT reveal it.

#### Scenario: A guest's confirmation
- **WHEN** an organizer opens the confirmation sent to a guest
- **THEN** the text is shown with a note where the manage link stood, and no usable link can be read from the console or its API

#### Scenario: Payment codes
- **WHEN** an organizer opens a payment request that carried QR codes
- **THEN** the attachments are named and not shown

### Requirement: Addresses can be copied
Each address SHALL have a copy control beside it. The operations panel SHALL state how many addresses the listed live registrations hold and how many of them have none, and SHALL offer copying addresses at once. The copy SHALL open a dialog choosing between every discipline and each single one, stating the number of addresses of each, and SHALL open on the discipline the list is narrowed to. Where the tournament has fewer than two disciplines, it SHALL copy without asking. The copied text SHALL hold each address once, whatever its letter case, separated so that mail clients accept it as a list of recipients. It SHALL follow the search in force and the discipline chosen, and SHALL hold live registrations only. The panel SHALL advise putting the addresses in blind copy.

#### Scenario: Copy everyone
- **WHEN** no search is set and the organizer copies the addresses of every discipline
- **THEN** the clipboard holds the address of every live registration, each once

#### Scenario: Copy one discipline
- **WHEN** the organizer chooses one discipline in the dialog
- **THEN** only the addresses of its live registrations are copied, and the count stated beside it matches

#### Scenario: Cancelled registrations
- **WHEN** the list shows cancelled registrations
- **THEN** their addresses are not among those copied

#### Scenario: Shared address
- **WHEN** two registrations share one address
- **THEN** it is copied once

### Requirement: Mail is read by the console team only
The phase and its data SHALL be available to those with console access to the tournament and to nobody else, and SHALL be refused to a personal access token. A request naming another tournament's message SHALL be answered as if the message did not exist.

#### Scenario: Another tournament's message
- **WHEN** an organizer asks through their own tournament for a message of another
- **THEN** the answer is that it was not found

### Requirement: The phase works on a narrow screen
Below the width at which the list and the messages fit side by side, the phase SHALL show one of them at a time and offer the way back, without the page scrolling sideways.

#### Scenario: Phone
- **WHEN** an organizer selects a registration on a phone
- **THEN** its messages take the place of the list, and a control returns to it

## MODIFIED Requirements

### Requirement: Manual entry of a fencer
The organizer MAY add a fencer to the fencer list by hand, without a file and without the fencer registering. The action SHALL be offered on the Fencers tab and nowhere else, and SHALL open a dialog rather than an editable blank row — a row is entered whole or not at all. A team is entered by hand from the Teams tab, in a dialog of its own (`team-disciplines`, **A team entered by hand**).

Where the tournament offers a team discipline and no individual one, the Fencers tab SHALL NOT offer the entry, since there is nothing a fencer could be entered into alone. On an automatic tournament it SHALL say in its place that the fencers of a team tournament are its teams' members, added through the rosters on the Teams tab, where a team is entered, and the words SHALL lead to that tab. On a manual tournament it SHALL say nothing there, since a team cannot be entered by hand there either.

**What an entry becomes depends on the tournament's mode.** On an **automatic** tournament it SHALL become a registration at once, as `registration` fixes under **A registration entered by hand**: placed against capacity, carrying a variable symbol, and sent nothing. On a **manual** tournament it SHALL be a source record, as follows in the rest of this requirement.

On a manual tournament a manually entered row SHALL be a source record of the tournament in its own right, a third population beside in-app registrations and imported rows. It SHALL take a fixed number when it is entered, SHALL sort by the registration moment it states, SHALL carry its note, and SHALL travel through matching, deduplication and export exactly as an imported row does. It SHALL be editable and deletable by the same means as any other row.

A manual entry SHALL NOT create an account for the fencer, and SHALL NOT cause any mail to be sent, in either mode. **On a manual tournament it SHALL NOT be given a variable symbol or a payment instruction when it is entered.** It states who is competing; entering it does not enrol them in the application.

On a manual tournament a row SHALL become billable when registrations are issued for the fencer list, which happens as a step of payment intake rather than by any action the organizer takes on this phase (`imported-registrations`). Issuing SHALL apply to manually entered rows and imported rows alike — both state who is competing, and neither is enrolled by arriving. Being issued a registration SHALL NOT cause mail to be sent either, and SHALL NOT create an account.

The Fencers phase SHALL NOT offer an action that issues registrations. An organizer reconciling a payment SHALL NOT have to know that issuing exists, and SHALL NOT be sent to another phase to make the roster billable first.

A manually entered row SHALL NOT appear on the Import view, in any state. The Import view records what a file contained, and a manual entry came from no file.

The entry SHALL be offered whenever the tournament is published, including after registration closes and after seating settles: the fencer at the door on the tournament's day is the case it exists for.

#### Scenario: Entered at the door of an automatic tournament
- **WHEN** the organizer of an automatic tournament enters a fencer by hand for a discipline with a free place, before seating settles
- **THEN** a registration is created at once, seated, carrying a variable symbol, and no mail is sent

#### Scenario: Entered after seating settled
- **WHEN** the organizer of an automatic tournament enters a fencer by hand after seating settled
- **THEN** the registration is placed in the queue, from where the organizer may promote it

#### Scenario: Fencer entered at the door
- **WHEN** the organizer enters a fencer by hand on the Fencers tab
- **THEN** one new row joins the fencer list, carrying a fixed number of its own, in the chronological place its registration moment gives it

#### Scenario: A team tournament's Fencers tab points to Teams
- **WHEN** the organizer opens the Fencers tab of an automatic tournament whose only discipline is a team discipline
- **THEN** no manual entry is offered there, and the panel says that the fencers are the teams' members, added through the rosters on the Teams tab, leading to it

#### Scenario: A manual team tournament's Fencers tab offers nothing
- **WHEN** the organizer opens the Fencers tab of a manual tournament offering a team discipline and no individual one
- **THEN** no manual entry is offered and nothing is said in its place

#### Scenario: Manual entry absent from Import
- **WHEN** the organizer enters a fencer by hand while an imported batch is present
- **THEN** the Import view is unchanged and lists only the file's rows

#### Scenario: Manual entry is not offered on Import
- **WHEN** the organizer opens the Import tab
- **THEN** no manual entry action is offered there

#### Scenario: Manual row deduplicates like any other
- **WHEN** a manually entered fencer shares an hr_id with an imported row
- **THEN** the pair is queued for the organizer's review as a duplicate pair

#### Scenario: Manual row is editable afterwards
- **WHEN** the organizer corrects the club of a manually entered fencer in the table
- **THEN** the correction is recorded in the fencer list's manual-edits log, as it would be for any other row

#### Scenario: No account is created
- **WHEN** a fencer is entered by hand
- **THEN** no account exists for them, no confirmation mail is sent, and no payment instruction is issued

#### Scenario: Entry alone issues no variable symbol
- **WHEN** a fencer is entered by hand on a manual tournament whose payments feature is on
- **THEN** the row carries no variable symbol until the next payment intake issues registrations for the list

#### Scenario: Manual rows are issued alongside imported ones
- **WHEN** a statement is imported against a manual tournament's list holding both imported and manually entered rows
- **THEN** both populations are issued registrations, and neither is sent mail

#### Scenario: The Fencers phase offers no issuing action
- **WHEN** the organizer opens the Fencers tab on a tournament whose rows have no registrations
- **THEN** no action to issue registrations is offered there

### Requirement: Manual entry fields follow the tournament's structure
The manual entry dialog SHALL offer the tournament's own structure rather than a generic fencer form. Disciplines SHALL be offered as the tournament's own offered individual disciplines, by their names. A choice the tournament does not offer SHALL NOT be presented.

**Items follow what the entry becomes.** On an automatic tournament, where the entry is a registration, the items SHALL be offered as the registration form offers them (`registration`): every item the tournament offers, under the form's own sections, each with its price, a quantity up to the item's maximum, and its option where it declares one. An item's capacity SHALL be stated as the form states it, and SHALL NOT limit the entry, since the organizer's own entry is not refused by a full item (`item-capacity`, **The organizer's own entry is not refused**). On a manual tournament, where the entry is a source row, items to borrow SHALL be offered as the items the tournament lends, by their names, and the afterparty SHALL be offered only where the tournament holds one, since a row states nothing more.

Team disciplines SHALL NOT be offered in the dialog. A team is entered from the Teams tab (`team-disciplines`, **A team entered by hand**), not by naming a team discipline on a fencer's row.

Where at least two individual disciplines are chosen, the dialog SHALL offer the participation condition as the registration form does (`registration`, **Participation condition**), as one tick, unticked by default. It SHALL be offered on an automatic tournament only: a manual tournament queues nobody, so the condition would have nothing to govern.

The dialog SHALL additionally take the fencer's name, nationality, club, HEMA Ratings id, e-mail, a registration moment, and a note. The registration moment SHALL default to the present moment in the tournament's own time zone and SHALL be changeable, so that a form received last week can be entered with the moment it was received.

#### Scenario: Only the offered disciplines appear
- **WHEN** a tournament offers three individual disciplines and one team discipline, and the organizer opens the dialog
- **THEN** the three individual disciplines are offered and the team discipline is not

#### Scenario: Rentals named as the tournament names them
- **WHEN** a manual tournament lends a mask and a longsword under those names
- **THEN** those are the items the dialog offers to borrow, and no others

#### Scenario: Items as the form offers them
- **WHEN** an automatic tournament offers a sabre to borrow up to four pieces and a T-shirt with a size, and the organizer opens the dialog
- **THEN** both are offered under the form's sections, the sabre with a quantity up to four and the T-shirt with its size

#### Scenario: A full item is stated, not closed
- **WHEN** an item of an automatic tournament has no free piece left
- **THEN** the dialog states it is sold out and still lets the organizer take it

#### Scenario: No afterparty, no question
- **WHEN** a manual tournament holds no afterparty
- **THEN** the dialog asks nothing about one

#### Scenario: Backdated entry
- **WHEN** the organizer changes the registration moment to a date three days ago and submits
- **THEN** the row is listed among the rows registered that day, not among today's

#### Scenario: The condition offered at the door
- **WHEN** the organizer of an automatic tournament chooses two disciplines in the dialog
- **THEN** the participation condition tick is offered, unticked

### Requirement: Strict validation of a manual entry
A manual entry SHALL be accepted whole or refused whole. The system SHALL NOT repair, guess at, or silently drop any value the organizer supplied.

A name SHALL be required and SHALL NOT be blank. At least one individual discipline or one team SHALL be required, as the registration form requires one or the other: a registration may consist of teams alone (`team-disciplines`, **A team is entered by one registered fencer**). Items alone SHALL NOT suffice on a tournament, as they do not on the form. A discipline SHALL be one the tournament offers as individual. A team SHALL name a discipline the tournament offers as team and SHALL carry a name that is not blank; on a manual tournament an entry carrying a team SHALL be refused. On an automatic tournament an item SHALL be one the tournament offers, in a quantity within its maximum, with its option answered where it declares one and absent where it does not, and items named the manual way SHALL be refused; on a manual tournament items in the form's shape SHALL be refused, and an item to borrow SHALL be one the tournament lends; a HEMA Ratings id SHALL be a whole number; an e-mail SHALL have the shape of an e-mail address; a registration moment SHALL be a readable moment. Nationality, club, e-mail, HEMA Ratings id and note SHALL be optional and, when left empty, SHALL be recorded as absent rather than as an empty value.

A refusal SHALL name the field it refuses and why, SHALL keep everything else the organizer has typed, and SHALL add no row. A refusal SHALL be shown against the field itself, not only as a summary.

An entry duplicating a fencer already on the list SHALL NOT be refused for that reason: duplicates are the deduplication phase's business, and refusing here would prevent the organizer from recording what actually happened.

#### Scenario: Blank name refused
- **WHEN** the organizer submits with no name
- **THEN** the entry is refused, the name field is marked, and no row is added

#### Scenario: No discipline refused
- **WHEN** the organizer submits without choosing a discipline
- **THEN** the entry is refused and says a discipline is required

#### Scenario: A team alone suffices
- **WHEN** an entry names one team and no individual discipline
- **THEN** the entry is accepted

#### Scenario: A team posted to a manual tournament refused
- **WHEN** an entry carrying a team is posted to a manual tournament directly
- **THEN** it is refused with a reason naming teams, and nothing is added

#### Scenario: An unanswered option refused
- **WHEN** the organizer of an automatic tournament takes a T-shirt that declares a size and gives none
- **THEN** the entry is refused, saying which item needs its option, and nothing is added

#### Scenario: Items in the wrong shape refused
- **WHEN** an entry naming a rental the manual way is posted to an automatic tournament directly
- **THEN** it is refused, and nothing is added

#### Scenario: Non-numeric HEMA Ratings id refused
- **WHEN** the organizer types a profile URL into the HEMA Ratings id field
- **THEN** the entry is refused against that field and the rest of the form stands as typed

#### Scenario: Duplicate is allowed through
- **WHEN** the organizer enters a fencer whose name and hr_id match a row already on the list
- **THEN** the row is added, and the pair is left for deduplication to raise

#### Scenario: Empty optional field
- **WHEN** the organizer leaves the club empty
- **THEN** the row is added with no club, and the table shows a dash there

### Requirement: Where the two source actions live
The Import tab's operation panel SHALL carry both actions that concern a file: uploading one and clearing what has been imported. The Fencers tab's panel SHALL carry the manual entry action, except where the tournament offers a team discipline and no individual one (**Manual entry of a fencer**). On an automatic tournament the Teams tab's panel SHALL carry the entry of a team (`team-disciplines`, **A team entered by hand**). Import SHALL NOT carry either entry, and neither the Fencers tab nor the Teams tab SHALL carry a file's action: each panel holds only the operations its own phase performs.

#### Scenario: Clear belongs to Import
- **WHEN** the organizer opens the Import tab
- **THEN** the upload and the clear action are both offered in its panel

#### Scenario: Fencers offers entry, not clearing
- **WHEN** the organizer opens the Fencers tab of a tournament offering an individual discipline
- **THEN** manual entry is offered and no clear action is

#### Scenario: Teams offers the entry of a team
- **WHEN** the organizer opens the Teams tab of a published automatic tournament
- **THEN** its panel offers entering a team by hand, and no file action

#### Scenario: No team entry on a manual tournament's Teams tab
- **WHEN** the organizer opens the Teams tab of a manual tournament
- **THEN** no entry is offered there


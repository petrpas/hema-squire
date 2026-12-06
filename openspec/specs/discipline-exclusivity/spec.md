# discipline-exclusivity Specification

## Purpose
Which individual disciplines of a tournament a fencer may not enter at the
same time: how the pairs are seeded and edited in Setup, how the registration
form shows them, and where they bind (the fencer's own submission only, never
the organizer).
## Requirements
### Requirement: A tournament states which individual disciplines may not be entered together
A tournament SHALL hold a set of **exclusive pairs** of its individual
disciplines. An exclusive pair is two disciplines that a fencer SHALL NOT
enter together on one registration of their own making. The relation SHALL be
symmetric: a pair is exclusive or it is not, whichever discipline it is read
from. No discipline SHALL form a pair with itself.

Only individual disciplines SHALL form pairs. The fencer who enters a team
need not fence in it, so a team discipline SHALL hold no pair. A discipline
that becomes a team discipline SHALL lose every pair it held, in the same
save. A deleted discipline's pairs SHALL be deleted with it.

The pairs SHALL be editable at any point in the tournament's life, including
after publication and while registrations exist. Changing them SHALL NOT move,
refuse, flag or mail any registration that exists. Every registration SHALL
keep its entries, seats and total.

The pairs SHALL be offered in Setup only on a tournament whose registrations
Squire keeps (`tournament-mode`). On a tournament whose registrations the
organizer keeps, they SHALL stay stored and SHALL NOT be offered. Squire takes
no submission there for them to govern.

A save that names a discipline the tournament does not hold, a team
discipline, or one discipline twice in one pair SHALL be refused, and nothing
of it SHALL be stored.

#### Scenario: A pair read from either side
- **WHEN** Longsword Men and Longsword Women form an exclusive pair
- **THEN** a fencer who selected Longsword Women cannot add Longsword Men, and a fencer who selected Longsword Men cannot add Longsword Women

#### Scenario: A team discipline holds no pair
- **WHEN** the organizer saves a pair naming an individual longsword discipline and a team longsword discipline
- **THEN** the save is refused and no pair is stored

#### Scenario: Becoming a team discipline drops its pairs
- **WHEN** an unfrozen individual discipline holding two exclusive pairs is changed to a team discipline and saved
- **THEN** it holds no pair, and the pairs among the remaining disciplines are unchanged

#### Scenario: Deleting a discipline drops its pairs
- **WHEN** a discipline holding an exclusive pair is deleted
- **THEN** the pair is gone and no other pair changes

#### Scenario: Changing the pairs moves nobody
- **WHEN** the organizer makes Longsword Men and Longsword Women exclusive while three registrations hold both
- **THEN** all three keep both entries, their seats and their totals, and no mail is sent

### Requirement: Men's and women's divisions of one weapon are seeded as exclusive
When an individual discipline is created, it SHALL be made exclusive with
every individual discipline the tournament already holds that has the same
weapon and the same material and the opposite gender. Men's is opposite to
women's. An open discipline has no opposite. No other pair SHALL be seeded:
- disciplines of one classification, such as tiers of one weapon, combine
- disciplines of different materials combine
- an open discipline combines with a men's and a women's one

The seed SHALL be written once, at creation. A later change to a discipline's
weapon, gender or material SHALL neither write nor clear any pair. A pair the
organizer removed SHALL stay removed.

Setup holds a new discipline in its draft until the tab is saved. Confirming
the identity dialog of such a discipline SHALL set its pairs to the seed of
the classification the dialog now holds. Its seed is therefore the one its
classification gives when it is first saved.

When this capability is introduced, every existing tournament SHALL be seeded
with every pair the rule names among its individual disciplines. No
registration SHALL be changed by it.

#### Scenario: Women's beside men's
- **WHEN** a tournament holds an individual steel Longsword Men and the organizer adds an individual steel Longsword Women
- **THEN** the two form an exclusive pair

#### Scenario: Open combines with both
- **WHEN** the same tournament then gains an individual steel open longsword
- **THEN** the open longsword forms no pair with either

#### Scenario: Tiers combine by default
- **WHEN** a tournament adds Longsword Basic and Longsword Elite, both individual steel open longsword
- **THEN** they form no pair

#### Scenario: Materials combine
- **WHEN** a tournament holding steel Longsword Men adds a plastic Longsword Women
- **THEN** they form no pair

#### Scenario: A correction after saving seeds nothing
- **WHEN** the organizer saves two men's longsword disciplines and then corrects the second to women's
- **THEN** the two form no pair until the organizer makes them exclusive in the dialog

#### Scenario: A correction before saving does seed
- **WHEN** the organizer adds a men's longsword beside a saved Longsword Women, reopens its identity dialog before saving, changes it to open, changes it back to men's and saves
- **THEN** the two form an exclusive pair

#### Scenario: Existing tournaments backfilled
- **WHEN** the capability is introduced on a deployment where a published tournament offers Sabre Men and Sabre Women and two registrations hold both
- **THEN** the two disciplines form an exclusive pair, and both registrations keep both entries

### Requirement: The organizer edits the pairs in a dialog
Setup's disciplines section SHALL state the tournament's exclusive pairs on a
line beneath the discipline table and its controls, with a control that opens
a dialog on them:

- With at least one pair, the line SHALL list them by the disciplines' names,
  one pair per bullet, two names joined per pair.
- With none, the line SHALL state that every discipline may be entered
  together.

The line SHALL be offered only where it governs something: on a tournament
whose registrations Squire keeps, holding at least two individual disciplines.
Disciplines added in the tab's unsaved draft SHALL count.

With exactly two individual disciplines, the dialog SHALL present their one
pair as a single checkbox naming both. With more, it SHALL present the
individual disciplines in the tournament's order as a triangular matrix,
centred in the dialog:
- each row is named
- with at most three disciplines, each column SHALL be headed by its
  discipline's name
- with more, each row SHALL be numbered, and each column SHALL be headed by a
  row's number
- each pair below the diagonal holds one checkbox, which names its pair in a
  popup
- each cell of the diagonal holds a ticked checkbox that cannot be changed

A ticked checkbox means the pair may be entered at the same time, and an
unticked one means it is exclusive.

The dialog SHALL state that the matrix binds the fencer's own registration
only, and that the organizer may enter any combination. It SHALL include the
disciplines added in the tab's unsaved draft, with the pairs their seed gives
them.

For each pair the dialog holds as exclusive that live registrations already
hold both disciplines of, the dialog SHALL state how many registrations do,
and that they stay as they are. A live registration is one that is neither
cancelled nor expired.

Confirming the dialog SHALL update the tab's draft, to be saved with the tab's
other changes. Cancelling it SHALL change nothing.

#### Scenario: The seeded pair stated
- **WHEN** the organizer opens Setup on a tournament offering Longsword Men, Longsword Women and Sabre, with only the seeded pair
- **THEN** the line beneath the table names Longsword Men and Longsword Women as a pair that may not be entered together, with a control to edit

#### Scenario: Nothing to combine
- **WHEN** the tournament offers one individual discipline and one team discipline
- **THEN** no line about combining disciplines is shown

#### Scenario: Not offered where the organizer keeps registrations
- **WHEN** the tournament's registrations are kept by the organizer
- **THEN** no line about combining disciplines is shown, and its stored pairs are unchanged

#### Scenario: Making tiers exclusive
- **WHEN** the organizer opens the dialog, unticks the cell of Longsword Basic and Longsword Elite, confirms and saves the tab
- **THEN** the two form an exclusive pair and the line names them

#### Scenario: Cancelling changes nothing
- **WHEN** the organizer unticks a cell and cancels the dialog
- **THEN** the line states what it stated before, and the tab reports no further unsaved changes than before

#### Scenario: Registrations already holding a pair
- **WHEN** the organizer unticks the cell of Sabre and Rapier while two live registrations hold both and one cancelled registration held both
- **THEN** the dialog states that two registrations hold both and stay as they are

#### Scenario: Two disciplines are one checkbox
- **WHEN** the organizer opens the dialog on a tournament offering only Longsword Basic and Longsword Elite
- **THEN** the dialog holds one ticked checkbox naming both, and no matrix

#### Scenario: Columns named or numbered
- **WHEN** the dialog holds three disciplines
- **THEN** each column is headed by its discipline's name, and each diagonal cell is ticked and cannot be changed
- **WHEN** it holds four
- **THEN** each column is headed by a number, and each checkbox below the diagonal names its pair in a popup

#### Scenario: A discipline added in the draft
- **WHEN** the organizer adds Longsword Women beside a saved Longsword Men and opens the dialog before saving
- **THEN** the matrix holds Longsword Women, and its cell with Longsword Men is unticked

### Requirement: The registration form greys a discipline that cannot join the selection
On the registration form, an individual discipline row SHALL NOT be
selectable when all three of these hold:
- it is not selected
- it forms an exclusive pair with a selected discipline
- the registration being amended does not already hold that pair

Such a row SHALL state beneath it the names of the selected disciplines it
cannot be entered with ("Nelze současně s: Dlouhý meč muži."). Deselecting those
disciplines SHALL make the row selectable again and remove the statement.

Whether a row is greyed SHALL NOT depend on capacity. A full discipline
counts, whether selected or greyed.

The row SHALL NOT name the organizer or say how an exception is obtained. The
tournament's public detail SHALL NOT state the exclusive pairs.

#### Scenario: Selecting one side greys the other
- **WHEN** a fencer ticks Longsword Men on a form where it forms an exclusive pair with Longsword Women
- **THEN** the Longsword Women row cannot be ticked and states that it cannot be entered with Longsword Men

#### Scenario: Deselecting restores the row
- **WHEN** the same fencer unticks Longsword Men
- **THEN** Longsword Women can be ticked again and its statement is gone

#### Scenario: A full discipline still excludes
- **WHEN** a fencer ticks Longsword Men while it is full and would place them in the queue
- **THEN** Longsword Women is greyed all the same

#### Scenario: A held exception is not greyed
- **WHEN** a fencer whose registration holds Rapier and Sabre, an exclusive pair the organizer entered for them, opens the amendment form, unticks Sabre and ticks it again
- **THEN** Sabre can be ticked again, since the registration holds the pair

#### Scenario: The detail says nothing
- **WHEN** a visitor opens the public detail of a tournament with exclusive pairs
- **THEN** no statement about which disciplines combine appears there

#### Scenario: No pointer to the organizer
- **WHEN** a fencer reads a greyed row
- **THEN** the row names the disciplines it cannot be entered with and nothing about the organizer or an exception

### Requirement: A fencer's submission may not create an exclusive pair
A fencer's submission SHALL be refused when its individual disciplines include
a pair that is exclusive at the moment of submission and that the registration
does not already hold. A fencer's submission is any of these:
- an in-app registration
- a guest registration
- a registration again after cancellation or expiry
- the fencer's own amendment

The pairs a registration holds SHALL be the pairs among the individual
disciplines it holds, seated or queued, before the submission. A new
registration holds none, and neither does one made again after cancellation or
expiry.

A pair a registration holds SHALL therefore stay through any later amendment
that keeps both disciplines. A pair given up by an amendment SHALL NOT be taken
up again by a later one.

The refusal SHALL name every offending pair by the disciplines' names, and
nothing of the submission SHALL be written. The form SHALL state the refusal
inline, so the fencer can change the selection. This happens where the pairs
changed while the form was open.

The price preview and the amendment's placement preview SHALL NOT be refused
on account of exclusive pairs.

#### Scenario: Both sides submitted
- **WHEN** a fencer submits Longsword Men and Longsword Women, an exclusive pair
- **THEN** the registration is refused, the refusal names the pair, and no registration, variable symbol or mail is created

#### Scenario: The pairs changed while the form was open
- **WHEN** a fencer opened the form while Sabre and Rapier combined, the organizer made them exclusive, and the fencer then submits both
- **THEN** the submission is refused naming Sabre and Rapier, and the form states it inline

#### Scenario: A held pair survives an amendment
- **WHEN** a fencer whose registration holds the exclusive pair Rapier and Sabre amends it to add a t-shirt
- **THEN** the amendment is accepted

#### Scenario: A pair given up is not taken up again
- **WHEN** that fencer amends to drop Sabre, and later amends to add Sabre again
- **THEN** the first amendment is accepted and the second is refused naming Rapier and Sabre

#### Scenario: A pair made exclusive after registering
- **WHEN** a registration holds Sabre and Rapier, the organizer then makes them exclusive, and the fencer amends to change a t-shirt's size
- **THEN** the amendment is accepted and both disciplines are kept

#### Scenario: The preview prices anything
- **WHEN** a price preview is requested for Longsword Men and Longsword Women
- **THEN** the preview returns their total instead of a refusal

### Requirement: The organizer is not bound by exclusive pairs
Exclusive pairs SHALL govern the fencer's own submissions only. Every
organizer path SHALL accept any combination of disciplines without refusal or
warning:
- the console's change to a registration's disciplines (`discipline-amendment`)
- a registration entered by hand
- a manual entry
- an imported row
- issuing
- a restore

A registration that acquires an exclusive pair this way SHALL hold it, and
SHALL keep it through the fencer's later amendments, as fixed above. This is
how an organizer grants an exception.

#### Scenario: An exception granted at the console
- **WHEN** the organizer adds Sabre to a fencer's in-app registration holding Rapier, Rapier and Sabre being exclusive
- **THEN** Sabre is added, priced and placed as any discipline amendment is, the fencer receives the surcharge notice, and nothing states the pair

#### Scenario: A hand entry with both
- **WHEN** the organizer enters a fencer by hand with Longsword Men and Longsword Women on an automatic tournament
- **THEN** the registration is created holding both


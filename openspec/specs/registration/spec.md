# registration Specification

## Purpose
Handle in-app registration: reservations with per-reservation payment windows, QR payment confirmation emails, capacity and substitute queues, the public participant list, and cancellation policy.

## Requirements

### Requirement: In-app registration
An authenticated fencer, or a visitor registering without an account as `guest-registration` fixes, SHALL register for a tournament by selecting disciplines and any of the tournament's configured extra services, each with a quantity up to the item's per-registration limit and an option value where the item declares an option label, plus one non-billable field: a free-text note to the organizer. For legacy tournaments without configured extra services, the fixed weapon-rental and afterparty options SHALL remain accepted as before and SHALL be presented as rows in the same checklist. The system SHALL record the registration time, compute the total from the tournament's itemized pricing and discounts, and create a reservation with a unique VS. The confirmation email and exports SHALL list the selected items with their quantities and option values. Registration is exposed through the API and through the fencer-facing tournament detail page (fencer-home capability).

A guest registration and an account holder's registration of the same selection at the same moment SHALL be placed, priced, numbered and timed identically. They SHALL differ only in how the fencer behind them is identified and in the manage link that `guest-registration` adds to a guest's messages.

The registration API SHALL continue to accept and store the after-sparring flag and the accommodation note, because the table-import path still parses both from legacy sources; a registration created in-app SHALL simply carry neither, and their absence SHALL NOT change any total, export, or email.

#### Scenario: Successful registration
- **WHEN** a fencer submits a registration with two disciplines, weapon rental quantity 1, and "afterparty saturday"
- **THEN** a reservation is created with a unique VS and a total computed from the tournament's items and discounts
- **AND** a confirmation email itemizing the selection with payment instructions is sent

#### Scenario: A guest registers on the same terms
- **WHEN** a guest submits the same selection on the same tournament
- **THEN** a reservation is created with a unique VS, the same total and the same payment window, and the confirmation email itemizes the selection with payment instructions and carries the registration's manage link

#### Scenario: Quantity above the item limit
- **WHEN** a fencer submits an extra-service quantity above the item's per-registration limit
- **THEN** the registration is rejected with a validation error

#### Scenario: Note retained
- **WHEN** a fencer writes a note to the organizer and registers
- **THEN** it is stored on the registration, appears wherever the registration is presented to the organizer, and does not change the computed total

#### Scenario: In-app registration carries no after-sparring or accommodation
- **WHEN** a fencer completes the in-app form
- **THEN** the created registration has no after-sparring flag set and no accommodation note, and every total, export and email is exactly what it would have been with those fields empty

#### Scenario: Imported registration keeps both
- **WHEN** a registration is created through the table-import path from a source row declaring after-sparring and an accommodation note
- **THEN** both are stored on the registration as before

### Requirement: The form offers only what the tournament configures
Every priced row on the registration form SHALL come from an item the tournament configures — a discipline or an extra service. The form SHALL NOT synthesize rows from the tournament's legacy fixed fees: no afterparty row and no weapon-rental row SHALL be rendered from `afterparty_fee` or `weapon_rental_fee`, whether or not the tournament configures any extra services. A tournament that configures none SHALL therefore show its disciplines and nothing else purchasable.

The legacy fee values SHALL remain stored, editable in Setup, and honored in existing registrations, exports, and imports that already carry them. This requirement governs what the form offers, not what the system remembers.

#### Scenario: New tournament offers no invented rows
- **WHEN** a fencer opens the registration form of a tournament that has disciplines and no extra services
- **THEN** the form shows the discipline rows, the note field and the total, and no afterparty row and no weapon-rental row

#### Scenario: Configured items are the only priced rows
- **WHEN** a tournament configures a seminar and a t-shirt as extra services while its legacy afterparty fee is still set to a non-zero amount
- **THEN** the form offers the seminar and the t-shirt and no row derived from the legacy fee

#### Scenario: Legacy values survive the form
- **WHEN** a registration recorded before this change carries a weapon rental and an afterparty
- **THEN** its stored selection, its total, and its exports are unchanged, and the amounts still appear on that registration wherever it is presented

#### Scenario: Preview matches the fencer's form
- **WHEN** an organizer opens the registration-form preview in the console for a tournament with no extra services
- **THEN** the preview shows the same rows the fencer would see, with no afterparty or weapon-rental row

### Requirement: Registration form as a priced checklist
The registration form SHALL present everything a tournament offers as a single ordered checklist of sections. Each row SHALL carry a selection control, the item's name, and its price aligned in a shared column, with the item's optional `when`, `where`, and `remark` text as indented lines beneath it. A row whose per-registration limit is 1 SHALL be a checkbox alone; a row allowing more SHALL offer a quantity, defaulting to 1 when selected.

A discipline row SHALL be labelled by the discipline's name alone. A discipline's slug SHALL NOT appear on the registration form or anywhere else a fencer reads, as fixed by `discipline-identity`; it is the identifier the form submits, never text the form shows. Where a tournament offers several disciplines classified alike, their names are what distinguish them, and the form SHALL present those names as the organizer wrote them without prefixing, suffixing, or otherwise decorating them to mark the distinction.

Sections SHALL be derived from item categories, not from a separate list: the tournament's individual disciplines; the tournament's team disciplines; the optional programme, one section covering `seminar`, `afterparty`, and `other_action` together; and the goods, one section per item category — `rental`, then `merch`, then `other_item`, in that order. Each goods section SHALL be headed by the name of the category it holds, so the heading states what the rows are rather than that they are optional; no section SHALL pool the three item categories under one shared heading. A section with no rows SHALL be omitted entirely, so a tournament that only lends gear shows exactly one goods section. Within a section, rows SHALL keep the order the tournament states them in. The form SHALL show the tournament's display name, its subtitle when set, and its registration instructions when set, above the first section, and the running total below the last.

A team-discipline row SHALL NOT be a checkbox. It SHALL state the discipline, its roster bounds, and its per-team price, and SHALL offer an action that adds a team, which requires a team name. Each team the fencer has added SHALL appear as its own line beneath the discipline, showing the team name and the per-team price, and SHALL be removable. Adding a second team to the same discipline SHALL be offered, and each added team SHALL be priced separately rather than as a quantity. The composition deadline, when the tournament sets one, SHALL be stated in the team section together with the statement that rosters may be filled in later.

The form SHALL set the registration instructions and the total apart from the checklist by a vertical space visibly larger than the space between sections, so neither reads as a continuation of the block above it. The total SHALL be aligned to the trailing edge of the price column it sums, so it reads as that column's sum rather than as a line of prose.

Below the total the form SHALL offer exactly one non-billable field: a free-text note to the organizer, under its own section heading. It SHALL NOT offer an after-sparring checkbox or an accommodation field.

#### Scenario: Sections rendered from categories
- **WHEN** a tournament offers two disciplines, one seminar, one afterparty, and one merch item and a fencer opens the registration form
- **THEN** the disciplines appear in the tournament section, the seminar and afterparty together in the optional programme, the merch item under a section headed for merch, and each row shows its price

#### Scenario: Goods headed by their own category
- **WHEN** a tournament lends three weapons as rentals and sells one shirt as merch
- **THEN** the form shows two goods sections, the rental one first holding the three weapons and the merch one after it holding the shirt, each under its own category's heading

#### Scenario: Lending only, one section
- **WHEN** a tournament's only goods are three weapons offered as rentals
- **THEN** the form shows exactly one goods section, headed as equipment rental, and no heading naming the rows merely as optional appears anywhere on the form

#### Scenario: Discipline rows carry names, not slugs
- **WHEN** a fencer opens the registration form of a tournament whose disciplines have slugs
- **THEN** every discipline row reads as its name alone, and no slug appears anywhere on the form

#### Scenario: Two tiers distinguished by name
- **WHEN** a tournament offers two longsword disciplines named for its top and open brackets and a fencer opens the registration form
- **THEN** two rows appear, each labelled by its own name, each separately selectable and separately priced

#### Scenario: Team section rendered
- **WHEN** a tournament offers one individual and one team discipline
- **THEN** the form shows a team section stating the team discipline's roster bounds and per-team price, with an action to add a named team, and the composition deadline when one is set

#### Scenario: Individual and team in one weapon both offered
- **WHEN** a tournament offers both an individual and a team longsword discipline
- **THEN** the individual one appears in the disciplines section and the team one in the team section, each under its own name

#### Scenario: Two teams added to one discipline
- **WHEN** a fencer adds two named teams to the same team discipline
- **THEN** both appear as separate lines with the per-team price each, and the running total counts the fee twice

#### Scenario: Team requires a name
- **WHEN** a fencer adds a team without giving it a name
- **THEN** the form refuses the addition and asks for a name

#### Scenario: No team section without team disciplines
- **WHEN** a tournament offers only individual disciplines
- **THEN** no team section is rendered

#### Scenario: Empty section omitted
- **WHEN** a tournament offers disciplines and no extra services of any programme category
- **THEN** the optional programme section is not rendered

#### Scenario: Descriptive lines shown per row
- **WHEN** an extra service carries when, where, and remark text
- **THEN** those lines appear indented under that item's row and nowhere else

#### Scenario: Quantity offered only above limit one
- **WHEN** one item has a per-registration limit of 1 and another a limit of 5
- **THEN** the first renders as a checkbox alone and the second offers a quantity that defaults to 1 on selection

#### Scenario: Instructions and subtitle carried
- **WHEN** the tournament has a subtitle and registration instructions
- **THEN** both appear above the first section, and a tournament with neither renders the form correctly without them

#### Scenario: Instructions and total set apart
- **WHEN** a fencer opens a form with registration instructions and at least one section
- **THEN** the gap above the instructions and the gap above the total are each visibly larger than the gap between two consecutive sections

#### Scenario: Total aligned over the price column
- **WHEN** a fencer reads the total on a form whose rows show prices in a shared right-hand column
- **THEN** the total's amount is aligned to that column's trailing edge

#### Scenario: Only the note remains below the total
- **WHEN** a fencer reaches the bottom of the form
- **THEN** they find one free-text note field under its own heading, and no after-sparring checkbox and no accommodation field anywhere on the form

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

### Requirement: Extra-service option answered per selection
When a selected extra service declares an option label, the registration SHALL carry exactly one option value for that selection. The value MUST be one of the item's configured choices when choices exist, and MUST be non-empty trimmed text within the length limit when they do not. Selecting an item that declares an option without supplying a value SHALL be rejected with a validation error. Supplying a value for an item that declares no option SHALL be rejected. The stored option value SHALL appear in the registration summary, the confirmation email, and the exports beside its item.

Option validation SHALL apply to registration submission only. The price preview SHALL NOT require an option value, since options never affect price and refusing to price an unanswered row would misreport the running total while the form is still being filled in.

#### Scenario: Preset choice selected
- **WHEN** a fencer selects a t-shirt with quantity 2 and size M
- **THEN** the registration records two t-shirts with option value M, and the summary, email, and export show the size beside the item

#### Scenario: Missing required option rejected
- **WHEN** a fencer selects an item that declares an option label and submits without a value
- **THEN** the registration is rejected with a validation error naming that item

#### Scenario: Value outside the configured choices rejected
- **WHEN** a submitted option value is not among the item's configured choices
- **THEN** the registration is rejected with a validation error

#### Scenario: Option supplied for an option-less item rejected
- **WHEN** a submitted selection carries an option value for an item that declares no option label
- **THEN** the registration is rejected with a validation error

#### Scenario: Preview prices an unanswered option
- **WHEN** a price preview is requested for an item that declares an option label with no value supplied
- **THEN** the preview returns the full total for that selection instead of an error

#### Scenario: Pre-existing selections tolerate a newly added option
- **WHEN** an organizer adds an option label to an item that already has selections recorded without one
- **THEN** those selections remain valid and render with no option value

### Requirement: Amounts presented in the tournament's currency
Every amount presented to a fencer — row prices, the running total, the registration total, and payment instructions — SHALL be rendered from a stored price or a stored total together with the currency it is denominated in. When the tournament prices in EUR as a second currency, each presented figure SHALL additionally show the EUR figure, taken from the EUR price or the EUR total. No presented amount SHALL be produced by converting another amount at an exchange ratio. No EUR figure SHALL be presented when the tournament does not price in EUR, and no second figure SHALL be presented when the local currency is already EUR. No user-facing string SHALL contain a hardcoded currency unit.

A registration SHALL store a total per configured currency, computed when the registration is created. A subsequent change to any configured price or to the recorded exchange ratio SHALL NOT alter a stored total.

#### Scenario: Both figures shown from stored prices
- **WHEN** a CZK + EUR tournament presents a registration totalling 1500 Kč and 60 €
- **THEN** both figures are presented from the stored totals and neither is computed from the other

#### Scenario: No EUR figure in single-currency mode
- **WHEN** a tournament prices in CZK only
- **THEN** every amount is presented in CZK only

#### Scenario: EUR-priced tournament shows one figure
- **WHEN** a tournament's local currency is EUR
- **THEN** amounts are presented in EUR once, with no second currency figure

#### Scenario: Ratio change moves nothing
- **WHEN** the organizer changes the recorded exchange ratio after a reservation exists
- **THEN** that reservation's presented totals in both currencies are unchanged

#### Scenario: Price change does not move an existing registration
- **WHEN** the organizer raises a discipline price after a reservation exists
- **THEN** that reservation's stored totals are unchanged in both currencies

### Requirement: Reservation lifecycle
A reservation's lifecycle SHALL depend on the tournament's payment mode, and SHALL be governed by two independent clocks that produce two different outcomes:

- The **payment window** is the interval between money being requested and money being due, configured per tournament in days. It belongs to one registration. A reservation whose payment window passes unpaid SHALL expire, freeing any capacity it held and leaving the fencer outside the substitute queue — **except where the registration also holds a substitute placement**, in which case it SHALL be demoted rather than expired, as fixed below. Where the window was opened by a promotion, what the lapse takes back is first the placements that promotion seated, as `seating-queue` fixes under **Organizer promotion from the queue**; a paid seat SHALL NOT be lost for an unpaid promotion.
- The **seating deadline** is a single date for the whole tournament, on which seating settles. A reservation still owing money when the seating deadline passes SHALL be moved to the substitute queue — it SHALL NOT expire, and the placements it is moved out of seats with SHALL join the end of the queue, as **Seating settlement at the deadline** fixes.

The seating deadline SHALL NOT be expressed as a payment window on individual registrations, so that the expiry of a payment window can never release a seat that the seating deadline would have queued.

**A registration holding a substitute placement SHALL NOT expire.** When its payment window passes unpaid, it SHALL be demoted instead: every seated placement becomes a substitute placement joining the end of its discipline's queue, every seated team is waitlisted at the end of its discipline's waitlist, the payment window closes, its stored totals are recomputed, the fencer is notified as **Demotion is announced** fixes, and the registration stays reserved. It loses the seat it did not pay for and keeps, in the queue moment it already held, the queue place it never owed for. A queue place SHALL NOT be forfeited for money owed on a different placement, for the same reason a lapsed promotion after seating settles returns to the queue rather than expiring out of it (`seating-queue`): the fencer's place in line was never what the money was for.

A registration holding no substitute placement SHALL expire on a lapsed payment window exactly as it does today.

**Both clocks SHALL be dormant while the tournament's payments feature is off**, and dormancy SHALL reach every lifecycle pass alike, as fixed by **One dormancy predicate governs the lifecycle passes**. Such a registration SHALL be seated on the same capacity terms as any other, SHALL carry no due date, SHALL open no payment window, SHALL never expire for non-payment, and **SHALL NOT be demoted to the substitute queue when the seating deadline passes**. A seat given without asking for money SHALL NOT be lost for money not paid. Its total SHALL still be computed and presented, as a statement of what the tournament costs rather than a demand, and it SHALL be presented to the fencer as registered rather than as awaiting payment, and as paid only once the organizer marks it settled (`fencer-home`). No payment mode SHALL apply to it: the mode describes how money is collected, and no money is being collected.

Dormancy SHALL suspend the demotion, never the closing of seating. A tournament whose registrations are all dormant SHALL still settle its seating on its deadline and SHALL still place subsequent registrations in the queue rather than in seats, because seats are finite whether or not they were paid for; settlement SHALL simply find no registration to move.

A registration issued for an imported or manually entered row SHALL have both clocks dormant **by virtue of its origin**, permanently, whatever the tournament's payments setting, payment mode or seating deadline says at any time. That origin SHALL be one of the causes the predicate above answers with, and it SHALL outlast every setting the others depend on: turning payments on, changing the payment mode or moving the seating deadline SHALL NOT wake it. It SHALL carry no due date, SHALL open no payment window, SHALL never expire for non-payment, SHALL never be demoted when seating settles, and SHALL never be sent a reminder or an expiry notice. Its total SHALL still be computed, stored and presented, and it SHALL still be matched and credited like any other registration: what its origin makes dormant is the passage of time, not the money. The row it came from stated who was competing and, often, that they had already paid; a clock started long afterwards would demand money from people who owe none and mail people who registered a season ago (`imported-registrations`).

A registration taken while payments were off SHALL NOT acquire a due date retroactively when the payments feature is turned on. It SHALL remain seated and SHALL NOT expire on account of a window that never opened; what becomes of it is the organizer's decision.

Per mode, on a tournament whose payments feature is on, a seated reservation SHALL be held as follows:

- **immediate** — the full amount is owed at registration and a payment window opens. Unpaid at the end of it, the reservation expires.
- **deposit** — the deposit is owed at registration and a payment window opens for it. Crediting the deposit SHALL close the payment window, leaving the balance owed by the seating deadline. Unpaid at the end of the payment window, the reservation expires; deposit paid but balance unpaid at the seating deadline, it is moved to the substitute queue.
- **reservation** — nothing is owed at registration and no payment window opens. The seat is held until the seating deadline, by which the full amount is owed.

A paid reservation SHALL become a confirmed registration in every mode.

An expired reservation SHALL NOT bar the fencer from the tournament. A fencer whose reservation has expired SHALL be able to register again on the same terms as a fencer who cancelled: the existing registration is reused in place, a fresh window opens where the mode calls for one, and a fresh VS is issued. Capacity SHALL be re-evaluated at that moment like any new registration, so a discipline that filled in the meantime places the returning fencer in the substitute queue rather than seating them. The number of such cycles SHALL NOT be limited.

#### Scenario: Reservation expires unpaid
- **WHEN** the payment window passes with no matched payment
- **THEN** the reservation expires automatically, its discipline capacity is freed, and the fencer is notified

#### Scenario: Mixed registration demoted rather than expired
- **WHEN** the payment window passes unpaid on a registration holding one seated placement and one queued placement
- **THEN** the seated placement becomes a substitute placement at the end of its discipline's queue, its capacity is freed, the registration stays reserved, and the placement that was already queued keeps its place

#### Scenario: Queue place survives money owed elsewhere
- **WHEN** a fencer never pays for the discipline they were seated in
- **THEN** they remain in the queue for the discipline they were queued in, at the position their queue moment gives them, owing nothing

#### Scenario: Payment arrives in time
- **WHEN** a matching payment is ingested before the payment window closes
- **THEN** the reservation becomes a confirmed registration

#### Scenario: Deposit closes the payment window
- **WHEN** a deposit-mode reservation is credited its deposit on day 3 of a 5-day payment window
- **THEN** the payment window closes, the reservation does not expire on day 5, and the balance is owed by the seating deadline

#### Scenario: Free reservation holds without a payment window
- **WHEN** a fencer registers in reservation mode
- **THEN** nothing is owed, no payment window opens, and the seat is held until the seating deadline

#### Scenario: Payments-off registration is seated outright
- **WHEN** a fencer registers for a tournament whose payments feature is off
- **THEN** the registration is seated with no due date and no payment window, its total is shown as information, and it is presented as registered

#### Scenario: Payments-off registration never expires
- **WHEN** the scheduler runs against a payments-off tournament long after any configured payment window would have closed
- **THEN** no registration expires, no capacity is freed, and no expiry notice is sent

#### Scenario: Payments-off registration keeps its seat past the seating deadline
- **WHEN** the seating deadline passes on a payments-off tournament holding seated registrations
- **THEN** none of them is demoted, every seat is kept, and no capacity is freed

#### Scenario: Seating still closes on a payments-off tournament
- **WHEN** the seating deadline has passed on a payments-off tournament and a fencer registers afterwards
- **THEN** that registration is placed in the substitute queue rather than seated, exactly as it would be on a tournament that collects

#### Scenario: Turning payments on does not expire what came before
- **WHEN** a tournament that took registrations with payments off turns payments on and the scheduler runs
- **THEN** those registrations remain seated, none expires, and none is sent an expiry notice

#### Scenario: Re-registration after expiry with seats free
- **WHEN** a fencer whose reservation expired registers again while the selected disciplines have free places
- **THEN** the registration is accepted, reusing the existing row with a fresh window and a fresh VS, and a confirmation email with payment instructions is sent

#### Scenario: Re-registration after expiry into a full discipline
- **WHEN** a fencer whose reservation expired registers again for a discipline that has since filled
- **THEN** that discipline is entered as a substitute placement rather than seated, and no waiting substitute is displaced

#### Scenario: Repeated expiry not penalized
- **WHEN** a fencer's reservation expires unpaid for the second time and they register again
- **THEN** the registration is accepted on the same terms as the first time

#### Scenario: An issued registration never expires
- **WHEN** the lifecycle passes run against a tournament holding issued registrations, long after any configured payment window would have closed
- **THEN** none of them expires, no capacity is freed, and none is sent an expiry notice or a reminder

#### Scenario: Configuration cannot wake an issued registration's clocks
- **WHEN** the payments setting is turned on, or the payment mode or the seating deadline is changed, after registrations have been issued
- **THEN** those registrations remain seated, acquire no due date, are not demoted when seating settles, and are sent nothing

### Requirement: Seating settlement at the deadline
Seating SHALL settle when the tournament's seating deadline passes, or earlier if the organizer settles it by hand. Settling SHALL do the same thing in both cases: every registration that is still reserved — that is, still owing money — and whose lifecycle clocks are not dormant SHALL have each of its seated discipline entries marked as a substitute placement and each of its non-waitlisted teams waitlisted, in place, freeing the capacity they held. The registration SHALL remain reserved, SHALL keep its VS, SHALL have no payment window, and SHALL have its stored totals recomputed, so that it no longer states the price of a seat it does not hold. Its fencer SHALL be notified as **Demotion is announced** fixes.

A dormant registration SHALL NOT be demoted, for whichever cause made it dormant, as fixed by **One dormancy predicate governs the lifecycle passes**. Being reserved is what identifies a debtor only where money was asked for; where none was, the state means nothing about what is owed and SHALL NOT be read as though it did.

Closing seating SHALL NOT depend on there being anything to demote. Settlement SHALL record the tournament as settled whether it moved every registration or none, so that seating closes on its deadline on every tournament alike and later registrations join the queue.

Each placement moved by settlement SHALL join the **end** of its discipline's queue: its queue moment SHALL be the moment of settlement, so that it ranks after every fencer already waiting, however early it registered. A fencer who held a seat and did not pay for it SHALL NOT take precedence over one who waited in the queue from the start. Registrations moved by one settlement SHALL rank among themselves by registration time. A placement the registration already held in the queue SHALL keep its queue moment. Teams SHALL join the end of their discipline's waitlist on the same terms.

Settlement SHALL be recorded per registration under a distinct audit event.

Settlement SHALL run at most once per tournament, whether triggered by the deadline or by the organizer. A tournament whose seating has settled SHALL NOT settle again, so that registrations the organizer subsequently promotes are never demoted by a later pass.

Settlement SHALL run before payment windows are expired in the same processing pass, so that a registration holding both an expiring payment window and an unmet seating deadline is queued rather than expired, regardless of processing timing.

In **immediate** mode settlement SHALL demote nobody, because no unpaid reservation survives its payment window; it SHALL still close seating, so that later registrations join the queue rather than taking seats.

Seating SHALL be treated as settled when it has been settled explicitly, and also once the seating deadline has passed but the settlement pass has not yet run — so that no registration is seated in the interval between the deadline and the next processing pass.

#### Scenario: Unpaid reservation moved below the line
- **WHEN** the seating deadline passes on a reservation-mode tournament and a seated registration has paid nothing
- **THEN** its entries become substitute placements, its capacity is freed, it stays reserved with its VS, and the demotion is recorded

#### Scenario: Paid registration untouched
- **WHEN** the seating deadline passes and a registration is fully paid
- **THEN** it keeps its seat and nothing about it changes

#### Scenario: Dormant registration untouched
- **WHEN** the seating deadline passes on a registration whose clocks are dormant
- **THEN** it keeps its seat, its capacity is not freed, and no demotion is recorded against it

#### Scenario: Deposit paid, balance not
- **WHEN** the seating deadline passes on a deposit-mode registration that paid its deposit but not its balance
- **THEN** it is moved to the substitute queue, the deposit stays recorded against it and is not refunded, and it does not read as paid

#### Scenario: Demoted registrations join the end of the queue
- **WHEN** two registrations are demoted at settlement and a third, registered between them, was already queued
- **THEN** the already-queued one ranks first, and the two demoted ones follow it in registration order

#### Scenario: Demotion reprices the registration
- **WHEN** a reservation-mode registration owing 1750 for its one seat is demoted at settlement
- **THEN** its stored total no longer includes the seat, and its balance does not state 1750 as owed

#### Scenario: Teams follow their registration
- **WHEN** a demoted registration carries a team that was not waitlisted
- **THEN** that team is waitlisted and its discipline's team capacity is freed

#### Scenario: Settlement does not repeat
- **WHEN** the organizer promotes a fencer off the queue after settlement and the next processing pass runs
- **THEN** the promoted fencer keeps their seat and is not demoted again

#### Scenario: Immediate mode demotes nobody but closes seating
- **WHEN** the seating deadline passes on an immediate-mode tournament
- **THEN** no registration is demoted, because every unpaid one already expired, and subsequent registrations join the queue

#### Scenario: Settlement with nothing to demote still closes seating
- **WHEN** the seating deadline passes on a tournament every one of whose registrations is dormant
- **THEN** no registration is demoted and the tournament is recorded as settled

#### Scenario: Deadline reached before the processing pass runs
- **WHEN** the seating deadline has passed but the settlement pass has not yet run
- **THEN** a registration submitted in that interval is placed in the queue rather than seated

### Requirement: Registration after seating has settled
Registration SHALL remain open after seating has settled until registration closes, but SHALL NOT grant a seat. A registration submitted after seating has settled SHALL be placed entirely in the substitute queue regardless of available capacity, and SHALL owe nothing until the organizer promotes it.

The fencer SHALL be told at submission that they are joining the queue rather than the tournament.

#### Scenario: Late registration is queued despite free seats
- **WHEN** a fencer registers after the seating deadline for a discipline with free places
- **THEN** the registration is accepted as a substitute placement, no seat is taken, and nothing is owed

#### Scenario: Queued after an early manual settlement
- **WHEN** the organizer settles seating a week before the seating deadline and a fencer then registers for a discipline with free places
- **THEN** the registration joins the queue, because seating has settled even though the deadline has not arrived

#### Scenario: Late registrant informed
- **WHEN** a fencer submits a registration after seating has settled
- **THEN** the confirmation states that they are in the substitute queue and that the organizer decides on promotion

#### Scenario: Registration close still applies
- **WHEN** a fencer attempts to register after registration has closed
- **THEN** the submission is refused, as it is today, regardless of the seating deadline

### Requirement: Registration amendment
A fencer SHALL be able to amend their own registration — changing disciplines, team entries, extra-service selections, quantities, option values, and the non-billable fields — without cancelling it. The amendment SHALL be validated exactly as an initial registration is, and the total SHALL be recomputed from the pricing rules in force, and the effect on the registration SHALL depend on what it has been credited:

- A registration **owing money** SHALL have its selection replaced and its total recomputed, while its VS and its expiry instant remain unchanged. Amending SHALL NOT extend the reservation window, and SHALL NOT issue a new VS. An updated confirmation carrying the new summary, the new amount, and the payment QR SHALL be sent.
- A **settled** registration whose new total exceeds its credits by more than the tolerance SHALL owe the difference against the same VS, and SHALL be read from that moment as owing it: whether a registration is paid for is derived from its credits against its total, and there is no state held over to say otherwise. Payment instructions for the difference SHALL be sent. Because money is being asked for, a **fresh payment window SHALL open**, on the same terms as the window a promotion out of the queue opens — the configured window or the remainder of the time until the tournament, whichever is shorter, and none at all where the tournament's clocks do not run for that registration. Without it the registration would carry the deadline it registered under, which has usually long passed, and the next expiry pass would take a seat from a fencer who had paid.
- A **settled** registration whose new total its credits still cover within tolerance SHALL stay settled, and its expiry instant SHALL be unchanged: nothing was asked for, so no hold is renewed.
- A **settled** registration whose new total is below what it has been credited SHALL record the excess as an overpayment and SHALL enter the tournament's refund tracking for manual settlement, consistent with the cancellation refund policy. It SHALL continue to read as paid, its balance stating the overpayment.

An amendment that leaves the registration **wholly in the substitute queue** SHALL close its payment window, whoever made the amendment and whatever the registration owed before: a registration waiting in the queue owes nothing, so it carries no expiry instant. Its VS SHALL remain unchanged.

An amendment that takes a registration that was **wholly in the substitute queue** to one holding a free seat, and leaves it owing money, SHALL open a payment window of the ordinary length from the moment of the amendment, however the registration came to be in the queue and on the same terms as the window a promotion out of the queue opens. No window SHALL open where the registration's clocks do not run. Its VS SHALL remain unchanged. Without the window the seat would be held unpaid with no deadline.

Adding an individual discipline that is at capacity SHALL place that discipline in the substitute queue rather than rejecting the amendment; adding a team to a full team discipline SHALL waitlist that team. Removing a team SHALL remove its roster with it. Amendment SHALL be refused for a cancelled or expired registration, which returns through re-registration instead. Amendment SHALL be refused once the tournament's amendment window has closed.

Editing the members of a team already entered is **not** an amendment: it changes no total, is governed solely by `team-disciplines`, and SHALL remain available after the amendment window has closed.

#### Scenario: Reserved amendment keeps the VS and the window
- **WHEN** a fencer with an unpaid reservation adds an afterparty ticket
- **THEN** the total is recomputed, and the registration's VS and expiry instant are unchanged from before the amendment

#### Scenario: Amendment wholly into the queue closes the window
- **WHEN** an unpaid registration under a payment window is amended, by the fencer or by the organizer, to hold only a discipline that is full
- **THEN** it waits in the queue owing nothing, carries no payment window, and keeps its VS

#### Scenario: Amendment from the queue to a free seat opens a window
- **WHEN** a registration waiting wholly in the queue, whether it registered there or was amended or moved there, is amended to a priced discipline with a free place
- **THEN** it holds the seat, owes for it under the same VS, and a payment window of the ordinary length runs from the moment of the amendment

#### Scenario: Reserved amendment reissues the confirmation
- **WHEN** a reserved registration is amended
- **THEN** an updated confirmation email is sent carrying the new item list, the new amount, and a QR code for that amount against the unchanged VS

#### Scenario: Paid amendment upward owes the difference and opens a window for it
- **WHEN** a fencer who has paid 1500 amends to a selection totalling 1800
- **THEN** 300 is owed against the same VS, the registration reads as owing it, the fencer receives payment instructions for the difference, and a fresh payment window opens for it

#### Scenario: A surcharge is not expired on the old deadline
- **WHEN** the expiry pass runs against a registration that paid in full and was then amended upward, whose original window has long passed
- **THEN** it is not expired, because the amendment opened a window for the money it newly owes

#### Scenario: An amendment the tolerance absorbs renews no hold
- **WHEN** a settled registration is amended upward by less than the tolerance allows
- **THEN** it stays paid and its expiry instant is unchanged

#### Scenario: Paid amendment downward records an overpayment
- **WHEN** a fencer who has paid 1800 amends to a selection totalling 1500
- **THEN** the excess is recorded against the registration, it still reads as paid, and its refund state becomes pending for manual settlement

#### Scenario: Amendment adding a full discipline
- **WHEN** an amendment adds a discipline that is at capacity
- **THEN** the amendment is accepted and that discipline is recorded as a substitute placement

#### Scenario: Removing a team drops its roster
- **WHEN** an amendment removes a team that carried four members
- **THEN** the team and its members are gone and the total no longer carries that team's fee

#### Scenario: Roster edit is not an amendment
- **WHEN** a fencer changes two members of an entered team after the amendment window has closed
- **THEN** the change is accepted and the registration's total, VS, and payment state are untouched

#### Scenario: Amendment refused after the window closes
- **WHEN** a fencer attempts to amend after the tournament's amendment window has closed
- **THEN** the amendment is rejected with a distinct reason naming the closed window

#### Scenario: Amendment refused on an expired registration
- **WHEN** a fencer attempts to amend a registration that has expired or been cancelled
- **THEN** the amendment is rejected and the fencer is directed to register again

### Requirement: Outstanding balance on a registration
A registration's credited amount **per currency** — local and, when the tournament prices in EUR, EUR — SHALL be the sum of the credits recorded against it in that currency, never converted between the two and never summed across them. It SHALL NOT be stored as a figure of its own; a registration holds credits, and what it has been credited is read from them.

The amount still owed in a currency SHALL be derived from that currency's credited sum against the registration's total in that same currency, rather than tracked as a second stored figure, so that a recomputed total is immediately reflected in what is owed. A registration reads as settled when either currency's credited sum covers that currency's own total within tolerance; a registration part-paid in each currency SHALL be flagged for the organizer rather than aggregated.

Because both figures are derived, a credit that ceases to count — reversed, or belonging to a link the organizer withdrew — SHALL be reflected by the next reading with no figure adjusted anywhere.

A fencer viewing their registration SHALL be shown the outstanding amount in each configured currency when it is non-zero, rather than being left to compute the difference from a total and a payment history.

#### Scenario: Balance follows a recomputed total
- **WHEN** a paid registration's total is raised by an amendment
- **THEN** the outstanding amount in that currency equals the new total less what was credited in it, with no separate figure to reconcile

#### Scenario: Balance follows a reversed credit
- **WHEN** a credit against a registration is reversed
- **THEN** the outstanding amount in that currency equals the total less what the remaining credits sum to, with no separate figure to reconcile

#### Scenario: Credited amount survives a rate change
- **WHEN** a EUR payment is credited and the tournament's recorded exchange ratio is later edited
- **THEN** the amount credited to that registration in EUR is unchanged, because no conversion is ever performed and the ratio is not read by matching

#### Scenario: Outstanding amount presented to the fencer
- **WHEN** a fencer whose registration carries an outstanding surcharge views it
- **THEN** the outstanding amount is presented with its currency alongside the total

### Requirement: Confirmation email with QR payment
On registration for a tournament whose payments feature is on, the system SHALL send a localized confirmation email containing the registration summary — items with quantities and option values — the total amount with its currency, the bank account, the VS, and a QR code encoding amount, currency, account, VS, and message in the format its currency takes, as fixed by `payments` (**A payment code's format follows its currency**). When the tournament prices in EUR as a second currency, the email SHALL additionally carry the EUR total and a second QR code denominated in EUR against the same account.

**What the confirmation states about when money is due follows the tournament's payment mode**, and it SHALL NOT state a consequence the mode does not have:

- In `immediate` mode it SHALL state the date the payment window closes and that an unpaid reservation is released then.
- In `deposit` mode it SHALL state the deposit amount and the date the payment window closes, that the deposit holds the seat, and that the balance is due by the seating deadline, naming that date. It SHALL carry two QR codes per currency the tournament takes: one encoding the deposit and one encoding the full total. Each SHALL be labelled — in the body and in its attachment name — with what it pays and in which currency, so that a CZK + EUR tournament's four codes cannot be confused.
- In `reservation` mode it SHALL state that the full amount is due by the seating deadline, naming that date, and that a seat still unpaid on that day is moved to the substitute queue. It SHALL NOT state an expiry date and SHALL NOT state that the place is released.

**On a tournament whose payments feature is off, the confirmation email SHALL carry the summary and the total and nothing about paying it**: no bank account, no variable symbol, no QR code, no expiry date and no payment instruction. It SHALL confirm the registration rather than request money, and where the organizer has written registration instructions those SHALL be the tournament's own statement of how it is settled. No reminder, expiry notice, surcharge or payment-received mail SHALL be sent for such a tournament, because nothing generates one.

A registration placed wholly in the queue at submission SHALL, where the tournament lets paying substitutes take free places, carry instructions and a QR code for its claim instead of a total owed, with the statement of when the payment takes a place.

Each discipline entered SHALL be summarized by its name alone. The email SHALL NOT carry discipline slugs, which are not fencer-facing text (`discipline-identity`); where a tournament offers several disciplines classified alike, the name is what tells the fencer which one they entered.

Each total QR code SHALL encode the stored total of its own currency, and each deposit QR code the tournament's stored deposit amount of its own currency, with its currency taken from that currency. No amount in any QR code SHALL be produced by conversion.

The account SHALL be stated in the same form as the in-app instructions: a Czech account as its domestic form together with its IBAN, any other account as its IBAN alone. The two surfaces SHALL NOT differ in how they present one account, because a fencer comparing the email against the page must not have to work out whether they are looking at the same thing. The QR code SHALL continue to encode the IBAN whatever form the email states, since the payment descriptor admits no other.

#### Scenario: QR payment
- **WHEN** the fencer scans the QR code from the confirmation email in a banking app
- **THEN** the prefilled payment carries the exact amount, currency, account, and VS needed for automatic matching

#### Scenario: Czech account stated in both forms
- **WHEN** a confirmation email goes out for a tournament whose account is Czech
- **THEN** it states the domestic form and the IBAN, while the QR code encodes the IBAN

#### Scenario: Email and page agree
- **WHEN** a fencer compares their confirmation email against the in-app payment instructions
- **THEN** the account is presented identically in both

#### Scenario: Disciplines summarized by name
- **WHEN** a fencer registers for two disciplines
- **THEN** the email lists each by its name alone, with no slug alongside it

#### Scenario: Tiers legible in the summary
- **WHEN** a fencer registers for one of two longsword disciplines that differ only by name
- **THEN** the email names the one they entered, and it is distinguishable from the one they did not

#### Scenario: EUR QR carries the stored EUR total
- **WHEN** a CZK + EUR tournament confirms a reservation totalling 1500 Kč and 60 €
- **THEN** the email carries a CZK QR for 1500 and a EUR QR for 60, the CZK one a SPAYD string with `CC:CZK` and the EUR one an EPC code for `EUR60`

#### Scenario: No EUR block in single-currency mode
- **WHEN** a tournament prices in one currency and its payment mode is not `deposit`
- **THEN** the email carries exactly one amount and one QR code

#### Scenario: Deposit-mode confirmation carries the deposit and the total
- **WHEN** a fencer registers on a CZK-only deposit-mode tournament with a 500 Kč deposit, a total of 1800 Kč and a seating deadline of 1 March
- **THEN** the email states the 500 Kč deposit and the date the window closes, the 1800 Kč total and that the balance is due by 1 March, and carries a QR code for 500 and one for 1800, each labelled

#### Scenario: Deposit-mode confirmation with EUR carries four labelled codes
- **WHEN** a fencer registers on a CZK + EUR deposit-mode tournament whose deposit is 500 Kč and 20 € and whose total is 1800 Kč and 72 €
- **THEN** the email carries four QR codes — deposit CZK, deposit EUR, total CZK, total EUR — each labelled with what it pays and its currency

#### Scenario: Reservation-mode confirmation states the seating deadline
- **WHEN** a fencer registers on a reservation-mode tournament whose seating deadline is 1 March
- **THEN** the email states that the total is due by 1 March and that an unpaid seat is moved to the substitute queue that day, and states no expiry date and no release of the place

#### Scenario: Payments-off confirmation carries no payment block
- **WHEN** a fencer registers for a payments-off tournament totalling 1200 Kč
- **THEN** the email states the summary and the total, and carries no account, no VS, no QR code and no expiry date

#### Scenario: No payment mail for a payments-off tournament
- **WHEN** the scheduler runs against a payments-off tournament holding registrations of every age
- **THEN** no reminder, expiry notice, surcharge or payment-received mail is sent

#### Scenario: Emailed amounts stable against configuration changes
- **WHEN** the organizer changes prices or the recorded ratio after a confirmation email was sent
- **THEN** the reminder and the in-app instructions for that reservation state the same amounts and carry the same QR codes as the original confirmation

#### Scenario: Queued at submission, told what to pay
- **WHEN** a fencer registers into a full discipline on a tournament that lets paying substitutes take places
- **THEN** the confirmation states they are queued and carries instructions and a QR code for their claim, with its condition

### Requirement: Capacity and substitutes
Discipline capacity SHALL be consumed by every reserved registration, paid or not. A seat SHALL be free when its registration has stopped being reserved, or no longer holds it, and not when its payment window has passed: until the expiry pass has acted on a lapsed window, the seat, the queue place and the items SHALL stay taken. When an individual discipline is full, further registrations SHALL join a substitute queue, in the queue order `seating-queue` fixes — for a placement queued at registration, its registration time. When a team discipline is full, further teams SHALL join a team waitlist in entry order, counted in teams rather than fencers, as fixed by `team-disciplines`. When a spot frees, the organizer SHALL be able to admit substitutes from the individual queue and waitlisted teams from a team waitlist, as `seating-queue` fixes.

**Each discipline in a submission without a participation condition SHALL be placed against its own capacity**, independently of every other discipline in the same submission. A submission carrying a participation condition is placed as **Participation condition** fixes. A selection mixing full and open disciplines SHALL seat the open ones and queue the full ones, in one operation. A full discipline SHALL NOT cost the fencer a seat in an open one, and an open discipline SHALL NOT seat a fencer in a full one. Teams follow the same rule per team, as they already do.

The system SHALL NOT ask the fencer to choose between trimming a full discipline from their selection and waiting for all of them. The placement follows from capacity and the fencer's own participation condition alone, and the fencer SHALL be told, per discipline, which of their choices were seated and which were queued.

A registration holding both seated and queued placements SHALL be billed for its seated placements only, on the ordinary terms of the tournament's payment mode. Its queued placements SHALL remain unpriced, as `seating-queue` fixes for every substitute placement.

#### Scenario: Discipline full
- **WHEN** a fencer registers for a discipline at capacity
- **THEN** the registration enters the substitute queue and the fencer is informed of their position

#### Scenario: A passed window frees nothing by itself
- **WHEN** the payment window of the fencer holding a discipline's last seat has passed, the expiry pass has not yet run, and another fencer registers for that discipline
- **THEN** the first fencer still holds the seat and is listed among the entrants, and the second enters the substitute queue

#### Scenario: Team discipline full
- **WHEN** a fencer enters a team into a team discipline holding teams to capacity
- **THEN** the team is waitlisted in entry order, its fee is not charged, and the fencer is informed

#### Scenario: Mixed selection placed per discipline
- **WHEN** a fencer submits one registration for a full discipline and a discipline with free places
- **THEN** the open discipline is seated and the full one is queued, in the same registration

#### Scenario: Mixed registration billed for its seat only
- **WHEN** a registration holds one seated placement and one queued placement
- **THEN** its total covers the seated placement and its extras, the queued placement adds nothing, and a payment window opens on the ordinary terms of the tournament's payment mode

#### Scenario: Fencer told what was seated and what was queued
- **WHEN** a submission mixing full and open disciplines is accepted
- **THEN** the response and the confirmation state, per discipline, which placements are seated and which are queued, with the queue position of each queued placement

#### Scenario: No trim-or-wait choice is demanded
- **WHEN** a fencer submits a selection containing a full discipline
- **THEN** the submission is accepted and placed, and is never refused in order to ask the fencer to choose between trimming the selection and queueing all of it

### Requirement: Registration availability
The system SHALL accept a registration only when the tournament's registrations are kept by Squire, the tournament has been published, and the current moment is within the registration window: at or after the tournament's opening moment when an opens date is set, and on or before the registration-closes date when set (otherwise up to the tournament date). When registration is unavailable, the rejection SHALL carry a distinct reason — kept by the organizer, not yet published, not yet open, or closed — so clients can present it (with the opening moment where applicable). The gate SHALL NOT re-check mandatory setup completeness: publication already guarantees it, and a published tournament cannot be edited into incompleteness.

A tournament in manual mode SHALL be refused before every other reason is considered, and with a reason of its own, as fixed by `tournament-mode`. It SHALL NOT be reported as closed: the closed reason means a window has passed, and telling a fencer they were too late for a window that never existed on this tournament is a falsehood the client would then present.

The two edges of the window SHALL be evaluated differently, because they mean different things. The opening edge is an **instant**: the tournament's opens date, its opening time when set (the start of the day otherwise), read in the tournament's timezone as fixed by `tournament-admin`. The closing edge remains a **whole day**: registration is accepted through the end of the closing date in the tournament's timezone. No edge SHALL be evaluated against a day boundary in any other zone, so a tournament announced as opening at a given hour opens at that hour for every caller, wherever the system or the caller happens to run.

Amendment availability SHALL follow the same evaluation: it is closed by every reason registration is, plus its own amendments-close boundary when set, which is a whole day in the tournament's timezone.

The gate SHALL remain the sole authority on whether a registration may be created. A client MAY present the window and MAY reveal its registration form when the opening moment passes, but a submission that arrives before the opening moment SHALL still be rejected with the not-yet-open reason, and that rejection SHALL carry the opening moment so the client can return to presenting the wait rather than a generic failure.

#### Scenario: Kept by the organizer
- **WHEN** a fencer attempts to register for a published, open tournament in manual mode
- **THEN** the registration is rejected with the kept-by-the-organizer reason

#### Scenario: Not published
- **WHEN** a fencer attempts to register for a tournament that has not been published
- **THEN** the registration is rejected with the not-yet-published reason, whether or not its mandatory setup is complete

#### Scenario: After close
- **WHEN** a fencer attempts to register after the registration-closes date
- **THEN** the registration is rejected with the closed reason

#### Scenario: Before the opening hour
- **WHEN** a fencer submits a registration one minute before the tournament's opening moment
- **THEN** the registration is rejected with the not-yet-open reason, and the rejection states the opening moment

#### Scenario: At the opening hour
- **WHEN** a fencer submits a registration at the tournament's opening moment
- **THEN** the registration is accepted

#### Scenario: Opening is not a UTC day boundary
- **WHEN** a tournament in a zone ahead of UTC opens registration on a given date with no opening time, and a fencer submits during the hour after midnight UTC but before midnight locally
- **THEN** the registration is rejected with the not-yet-open reason

#### Scenario: Closing runs to the end of the local day
- **WHEN** a fencer submits a registration late in the evening, local to the tournament, on the registration-closes date
- **THEN** the registration is accepted

### Requirement: Cancellation and refund policy
A fencer SHALL be able to cancel a registration. The freed spot SHALL be offered to substitutes, whatever the cancellation's refund standing.

Refund standing SHALL be settled only where there is money to return, that is on a registration that was paid at the moment it was cancelled. Such a cancellation on or before the tournament's refundable-until date SHALL be marked refundable and SHALL enter refund tracking as pending; after that date, or on a tournament carrying no such date, it SHALL be marked not refundable. A registration cancelled while unpaid SHALL carry no refund standing at all rather than being marked not refundable. Refund execution is manual; the system SHALL track refund state on the registration.

Because the refundable-until date is no longer offered to the organizer (see `tournament-admin`), a tournament configured after that field was withdrawn carries none, and every paid cancellation on it is therefore marked not refundable. That marking SHALL be read as *the system makes no refund commitment*, not as a refusal: refunds on such a tournament are settled between the fencer and the organizer outside the system. Nothing in the fencer-facing cancellation flow SHALL present the marking as either a promise of a refund or a denial of one, as fixed by `fencer-home`. A tournament that already carries a stored refundable-until date SHALL continue to be evaluated against it, so the rule can be offered again without a migration.

#### Scenario: Cancellation after the refundable date
- **WHEN** a paid fencer cancels after the refundable-until date
- **THEN** the registration is cancelled without refund and the spot is offered to the substitute queue

#### Scenario: Cancellation on a tournament with no refundable date
- **WHEN** a paid fencer cancels a registration on a tournament carrying no refundable-until date
- **THEN** the registration is cancelled, marked not refundable, and the spot is offered to the substitute queue, and the fencer is told only that any refund is arranged with the organizer

#### Scenario: Stored refundable date still honoured
- **WHEN** a paid fencer cancels before a refundable-until date already stored on the tournament
- **THEN** the cancellation is marked refundable and enters refund tracking as pending, even though the date can no longer be set

#### Scenario: Unpaid cancellation carries no refund standing
- **WHEN** a fencer cancels a registration that has not been paid
- **THEN** the registration is cancelled with no refund standing recorded, and it is not marked not-refundable

### Requirement: Price preview
The system SHALL compute the total price for a hypothetical selection (individual disciplines, team entries, and extra services with quantities and option values) for a tournament without creating a registration, using the same pricing engine — itemized pricing with discounts, or the legacy fee fields for legacy tournaments — that applies at registration time, evaluated as of the current date. The preview SHALL return a total per configured currency, each summed from that currency's prices by the same computation the registration will use.

A previewed team entry SHALL contribute its discipline's per-team price once, regardless of how many members the hypothetical roster names, and SHALL be identified by its team discipline alone: a team's name and roster are not pricing inputs and SHALL NOT be required by the preview.

The preview SHALL additionally return a discount breakdown: one entry for every discount the tournament configures, in configured order, each carrying the discount's name, its effect, and whether that discount applied to the previewed selection. An entry that applied SHALL also carry the amount the discount deducted, per configured currency for a fixed effect and as a single figure for a currency-neutral percentage effect. Applicability SHALL be reported once for the whole entry, since a discount's condition is evaluated from discipline counts and dates and never from money, and therefore cannot differ between currencies. The breakdown SHALL report the discounts the priced computation actually applied and SHALL NOT be evaluated separately from it. A tournament with no configured discounts SHALL return an empty breakdown.

#### Scenario: Preview matches registration
- **WHEN** a price preview is requested for a selection and the same selection is then submitted as a registration at the same date
- **THEN** the previewed totals equal the registration's computed totals in every configured currency

#### Scenario: Team previewed without a roster
- **WHEN** a preview is requested for one team entry with no team name and no members
- **THEN** the preview returns the total including that discipline's per-team price once

#### Scenario: Two teams previewed
- **WHEN** a preview is requested for two team entries in the same team discipline
- **THEN** the per-team price is counted twice

#### Scenario: Preview carries both totals
- **WHEN** a price preview is requested on a CZK + EUR tournament
- **THEN** the response carries the CZK total and the EUR total, each summed from its own prices

#### Scenario: Preview in single-currency mode
- **WHEN** a price preview is requested on a tournament pricing in one currency
- **THEN** the response carries exactly one total

#### Scenario: Breakdown reports applied and unapplied discounts
- **WHEN** a tournament configures a discount for exactly 2 disciplines and one for exactly 3, and a preview is requested for a 2-discipline selection
- **THEN** the breakdown carries both discounts, the 2-discipline one marked as applied and the 3-discipline one marked as not applied

#### Scenario: Applied fixed discount reports its deduction per currency
- **WHEN** a preview on a CZK + EUR tournament activates a fixed discount of 500 Kč / 20 € that is fully absorbed by its scoped subtotal
- **THEN** its breakdown entry reports 500 deducted in CZK and 20 deducted in EUR, each read from that currency's own computation

#### Scenario: Applied percentage discount reports one figure
- **WHEN** a preview activates a −10 % discount
- **THEN** its breakdown entry reports the percentage effect without a second, EUR-denominated value

#### Scenario: Deduction floored at the scoped subtotal is reported as taken
- **WHEN** a fixed discount of 500 activates against a scoped subtotal of 300
- **THEN** the entry is marked as applied and reports 300 deducted, matching what the total reflects

#### Scenario: Early-bird applicability judged by the server date
- **WHEN** a preview is requested on a tournament whose early-bird date has passed
- **THEN** the early-bird entry is marked as not applied, and the total carries no early-bird reduction

#### Scenario: Tournament without discounts
- **WHEN** a price preview is requested on a legacy tournament, or on any tournament with no configured discounts
- **THEN** the response carries its totals and an empty discount breakdown

### Requirement: In-app payment instructions retrieval
The system SHALL provide, to the owning account only, the payment data for its unpaid reservation: the remaining total with its currency, the bank account, variable symbol, payment message, reservation expiry, and the QR code in the format its currency takes (`payments`) — plus the remaining EUR total and a EUR-denominated QR code when the tournament prices in EUR as a second currency. Every amount SHALL be what is still owed in its own currency — the stored total of that currency less what has been credited in it, which for a first payment is the stored total — and every QR code SHALL encode that same amount. No amount SHALL be produced by conversion. The remaining total SHALL be the one a payment email sent at that moment states. The EUR fields SHALL be absent, not empty, when they do not apply.

The account SHALL be presented in the form the payer can use. Where the tournament's account is Czech, both its domestic form and its IBAN SHALL be presented, because a Czech payer enters the domestic form in their banking application and a foreign payer needs the IBAN. Where it is not Czech, the IBAN alone SHALL be presented and no domestic form SHALL be invented. The domestic form SHALL be derived from the stored account rather than stored a second time, and SHALL be carried as its own field rather than requiring the presenting surface to take an IBAN apart. No label SHALL name the account as an IBAN where a domestic form may be shown beside it.

Whether anything is owed SHALL be decided in one place, by the system that holds the registration, and SHALL NOT be decided a second time by the surface that displays the answer. A registration owes nothing exactly when every individual entry it carries is queued as a substitute **and** every team it carries is waitlisted; a registration carrying nothing on one of those axes SHALL be judged on the other alone, so that a team-only registration is judged on its teams. No presentation SHALL predict this answer before requesting the instructions.

A fencer holding a reservation SHALL be told either how to pay or why they cannot yet. Where instructions cannot be produced, the reason SHALL be shown in terms the fencer can act on, and the absence of instructions SHALL NOT be presented as an empty space. Where the tournament lets paying substitutes take free places, a registration wholly in the queue whose clocks run SHALL instead be given instructions for its **claim** (`seating-queue`, **A paying substitute takes free places**), in the same form as any instructions, stating that the payment takes the places waited for only if all of them are free when it is credited, and otherwise waits until they free or the organizer decides. Once what the registration has been credited covers its claim in either currency, it SHALL be given no instructions and SHALL be told that the reservation is no longer awaiting payment; no zero or negative amount SHALL be stated as a sum to pay. Three reasons SHALL be distinguished: that nothing is owed because every place requested is queued, where the tournament does not let paying substitutes take places; that the tournament has recorded no bank account to pay into; and that the reservation is no longer awaiting payment. A reason the fencer cannot resolve SHALL say who will resolve it rather than instructing the fencer to act.

#### Scenario: Owner retrieves payment data
- **WHEN** the fencer who holds an unpaid reservation requests its payment instructions
- **THEN** the amount with its currency, the account, VS, message, expiry, and QR code are returned

#### Scenario: Part payment leaves the remainder to pay
- **WHEN** 400 Kč has been credited to a reservation totalling 1000 Kč and the fencer retrieves their payment instructions
- **THEN** the amount is 600 Kč and the QR code encodes 600 Kč

#### Scenario: Each currency states its own remainder
- **WHEN** 400 Kč has been credited to a reservation totalling 1500 Kč and 60 €, and nothing in EUR
- **THEN** the instructions state 1100 Kč and 60 €, each with a QR code for that amount

#### Scenario: Czech account presented in both forms
- **WHEN** payment instructions are retrieved for a tournament whose account is Czech
- **THEN** both the domestic form and the IBAN are returned, each as its own field

#### Scenario: Foreign account presented as IBAN alone
- **WHEN** payment instructions are retrieved for a tournament banking outside Czechia
- **THEN** the IBAN is returned and no domestic form is

#### Scenario: Domestic form is derived, not stored
- **WHEN** the organizer saves the account as an IBAN and a fencer then retrieves payment instructions
- **THEN** the domestic form is present just as it would be had the organizer typed it, without having been stored

#### Scenario: EUR pair present only when applicable
- **WHEN** payment instructions are requested on a CZK + EUR tournament and again on a CZK-only one
- **THEN** the first response carries the EUR total and EUR QR and the second omits both fields entirely

#### Scenario: Instructions match the original email after a configuration change
- **WHEN** prices or the recorded ratio change and the fencer, to whom nothing has been credited, then retrieves their payment instructions
- **THEN** the amounts and QR codes returned are the ones from their confirmation email

#### Scenario: Other accounts denied
- **WHEN** a different account requests those payment instructions
- **THEN** the request is rejected

#### Scenario: Team-only registration is judged on its teams
- **WHEN** a fencer holds a reservation carrying one team and no individual entries, and that team is not waitlisted
- **THEN** payment instructions are produced for it, and it is not treated as owing nothing

#### Scenario: Team-only waitlisted registration owes nothing
- **WHEN** a fencer holds a reservation carrying only teams and every one of them is waitlisted
- **THEN** the fencer is told nothing is owed yet, and no payment instructions and no empty space are shown

#### Scenario: Queued entries do not hide an owed team
- **WHEN** a reservation's individual entries are all queued as substitutes while one of its teams is not waitlisted
- **THEN** payment instructions are shown for the amount owed, and the fencer is not told that everything is queued

#### Scenario: Missing bank account explained, not blank
- **WHEN** a fencer holds a reservation on a tournament that has recorded no bank account
- **THEN** the fencer is told that payment details are not available and that the organizer will supply them, rather than being shown nothing

#### Scenario: Reservation settled while its instructions were open
- **WHEN** the fencer's reservation is matched to a payment between the page being opened and the instructions being requested
- **THEN** the fencer is told the reservation is no longer awaiting payment rather than being shown an empty panel

#### Scenario: Claim instructions for a waiting fencer
- **WHEN** a fencer wholly in the queue opens their registration on a tournament that lets paying substitutes take places
- **THEN** they are shown instructions for their claim with its condition, not told that nothing is owed

#### Scenario: A covered claim asks for nothing
- **WHEN** a fencer wholly in the queue, whose claim is 1000, has been credited 1050 and opens their registration
- **THEN** they are told the reservation is no longer awaiting payment, and no amount and no QR code are shown

### Requirement: Fencer-facing tournament list
The system SHALL expose a tournament list for fencers containing only published, non-cancelled tournaments, each with its public information — including its subtitle and a reference to its logo when set, and its local currency — its per-discipline registered numbers (seats taken per capacity, counting confirmed registrations and unexpired reservations), the registration availability status (open, not yet open with the opening moment, or closed), and whether the requesting account has an active registration. The subtitle and logo reference SHALL be omitted (null/absent) when not set, and their absence SHALL NOT change the rest of the payload.

A not-yet-open entry SHALL carry the opening moment as a **resolved absolute instant bearing its offset**, not as a bare date, so that no consumer has to know the tournament's timezone rules to display it or to compare against it. The tournament's timezone identifier SHALL be carried alongside it, so a consumer can name the zone the hour is stated in. The same resolved instant and identifier SHALL appear on the fencer-facing tournament detail payload.

Every response carrying an opening moment SHALL also carry the **server's own current instant**, so that a consumer can measure its own clock against the system's rather than counting down against a clock that may be wrong.

The list SHALL be served in three scopes, carrying the same entry shape so one presentation serves all three:

- **upcoming** — tournaments dated today or later, ordered by date ascending;
- **held** — tournaments dated before today, ordered by date descending, listed for every requesting account whether or not it was involved with them;
- **own** — tournaments in either direction of today where the requesting account holds or held a registration in any state, including cancelled, or is the tournament's owner or a member of its console team, ordered by date descending.

Every entry SHALL carry the requesting account's own relationship to that tournament: its registration state when it holds or held one, and an organizer mark when the account is its owner or console team member. An entry SHALL be able to carry both facts, and a consumer SHALL be able to tell a registration from an organizer relationship without a second request.

A per-discipline count SHALL be stated in the unit its discipline is entered in: fencers for an individual discipline, teams for a team discipline. No scope SHALL apply the fencer-counting rule to a team discipline.

#### Scenario: Counts and own status included
- **WHEN** a logged-in fencer requests the fencer-facing tournament list
- **THEN** each tournament carries taken/capacity numbers per discipline, its registration status, and a flag for the fencer's own active registration

#### Scenario: Held scope is public
- **WHEN** an account with no registration and no organizer role requests the held scope
- **THEN** every published, non-cancelled tournament dated before today is returned, each with no registration state and no organizer mark for that account

#### Scenario: Own scope spans both directions
- **WHEN** an account holding a reservation for a tournament next month and a paid registration for one last year requests the own scope
- **THEN** both are returned, newest first, each carrying its registration state

#### Scenario: Organizer relationship reported
- **WHEN** an account that organizes a tournament but never registered for it requests the own scope
- **THEN** that tournament is returned carrying the organizer mark and no registration state

#### Scenario: Own scope excludes the unrelated
- **WHEN** a published tournament exists that the account neither registered for nor organizes
- **THEN** it is absent from the own scope while remaining present in the scope its date puts it in

#### Scenario: Team discipline counted in teams
- **WHEN** any scope lists a tournament offering a team discipline
- **THEN** that discipline's count states entered teams against its capacity in teams, and the request succeeds

#### Scenario: Subtitle and logo carried when set
- **WHEN** a listed tournament has a subtitle and a logo
- **THEN** its list entry carries the subtitle and a reference to its logo, and entries without them omit those fields

#### Scenario: Currency carried
- **WHEN** a fencer requests the list
- **THEN** each entry carries the tournament's local currency so amounts render without a hardcoded unit

#### Scenario: Unpublished excluded
- **WHEN** a tournament has not been published, or it is cancelled
- **THEN** it is absent from the fencer-facing list, in every scope

#### Scenario: Setup-complete draft still excluded
- **WHEN** a tournament's mandatory setup is complete but nobody has published it
- **THEN** it is absent from the fencer-facing list

#### Scenario: Opening moment carried as an instant
- **WHEN** a fencer lists tournaments and one of them opens registration at 18:00 local time on a future date
- **THEN** that entry's status is not-yet-open and its opening moment is an absolute instant carrying its offset, alongside the tournament's timezone identifier

#### Scenario: Response states the server's clock
- **WHEN** any fencer-facing tournament list or detail is fetched
- **THEN** the response states the server's current instant

### Requirement: One dormancy predicate governs the lifecycle passes
Whether Squire runs its lifecycle clocks against a registration SHALL be settled by a single predicate over the tournament and the registration, and every lifecycle pass SHALL consult that predicate and no other condition of its own. The passes so governed are the reminder pass, the expiry pass, the demotion carried out at seating settlement, and the count of pending demotions the console states before the organizer confirms one.

The predicate SHALL yield the **cause** of dormancy rather than a bare yes or no, drawn from a closed set of reasons, so that why a registration is not moving is readable rather than inferred. The causes SHALL be:

- the tournament is **unpublished**, so it is a tournament being written and holds nobody for a clock to run against (`tournament-publication`);
- the tournament's **payments feature is off**, so no money was ever requested;
- the registration was **issued from an imported row**, so its clocks are dormant by origin;
- the registration was **entered by hand** on an automatic tournament, so its clocks are dormant by origin.

A cause SHALL be read from the tournament wherever it is a live setting, so that changing that setting takes effect at once and no stale copy governs a pass. A cause SHALL be stored only where it records an origin that cannot be recomputed from the registration's present contents.

**The selection of tournaments a pass considers SHALL exclude unpublished tournaments**, as it already excludes those a tournament's organizer keeps the roster for. The exclusion and the cause are both stated deliberately, and neither replaces the other: the exclusion means no pass ever reaches such a tournament, and the cause means the paths a person triggers by hand — the count the console states, the settlement an organizer asks for — answer alike. That is the difference between a guarantee and a guard, and the guarantee is what makes the property true of a registration created by any path, including one that neglects to mark it dormant.

Adding a further reason to leave a registration alone SHALL be an addition to this predicate and SHALL NOT be a condition placed in any pass.

#### Scenario: Every pass agrees
- **WHEN** a registration is dormant for any cause and the lifecycle runs
- **THEN** it receives no reminder, does not expire, is not demoted at settlement, and is not counted among the pending demotions

#### Scenario: The count and the settlement select alike
- **WHEN** the console states how many registrations settling seating would demote, and the organizer then settles
- **THEN** the registrations demoted are exactly those counted, with no registration counted that settlement leaves alone

#### Scenario: A live cause is read live
- **WHEN** a tournament's payments feature is turned on
- **THEN** its registrations cease to be dormant for that cause from that moment, without any registration being rewritten

#### Scenario: The cause is stated
- **WHEN** a registration is dormant
- **THEN** which of the reasons made it dormant is available, rather than only the fact that it is

#### Scenario: A draft is not among the tournaments a pass considers
- **WHEN** the lifecycle pass selects the tournaments it will run against
- **THEN** no unpublished tournament is among them

#### Scenario: Publication starts the clocks
- **WHEN** a tournament is published
- **THEN** its registrations cease to be dormant for that cause from that moment, without any registration being rewritten

#### Scenario: A hand entry names its own cause
- **WHEN** the dormancy of a registration entered by hand on an automatic tournament is asked
- **THEN** the cause stated is that it was entered by hand, not that it was issued from an import

### Requirement: A registration's fencer is not fixed for its lifetime
A registration SHALL be capable of being moved from one fencer to another by a substitution (`fencer-substitution`), and SHALL be the same registration afterwards: the same id, the same variable symbol, the same registration moment, the same total, the same entries, the same journal and the same derived state.

Everything the lifecycle reads SHALL be unaffected. The reservation's expiry, its payment window, its reminders, its dormancy and its place in the seating settlement SHALL stand exactly as they stood, because none of them is a property of the person.

The uniqueness of one registration per fencer per tournament SHALL continue to hold. A substitution that would breach it SHALL be refused rather than accepted and repaired.

#### Scenario: The same registration, a different fencer
- **WHEN** a registration is moved to a substitute
- **THEN** its id, variable symbol, registration moment, total, entries and journal are unchanged, and it belongs to the substitute

#### Scenario: The lifecycle does not notice
- **WHEN** a reservation with a payment window still open is moved to a substitute and the lifecycle then runs
- **THEN** it is reminded and expires on exactly the schedule it had before

#### Scenario: One registration per fencer still holds
- **WHEN** a substitution would give a fencer a second registration on one tournament
- **THEN** it is refused

### Requirement: A registration may carry a contact address of its own
A registration SHALL be able to carry a **contact address** distinct from its fencer's account address. Where one is present, every message Squire sends about that registration SHALL go to it; where none is present, messages SHALL go to the fencer's own address as they do today.

It exists because a seat's address and a person's login are not the same thing: a club that entered three people under one address keeps that address when one of the three is replaced, and the address cannot be written onto the substitute's fencer record, which is a different person's and may have an address already. For the same reason, a guest entering several people from one address (`guest-registration`) writes it as the contact address of every registration after the first.

A contact address SHALL NOT be credentials. It SHALL grant no access of its own, and no account SHALL be created for it. A guest registration's manage link is sent to it like every other message about the registration. What that link grants is fixed by `guest-registration` and belongs to the link, not to the address.

#### Scenario: Messages follow the contact address
- **WHEN** a registration carrying a contact address is reminded, receives a payment, or is amended
- **THEN** the message goes to the contact address and not to the fencer record's own

#### Scenario: Without one, nothing changes
- **WHEN** a registration carries no contact address
- **THEN** its messages go to its fencer's address exactly as before

#### Scenario: A contact address is not a login
- **WHEN** a registration carries a contact address belonging to no account
- **THEN** nobody can sign in with it and no account exists for it

#### Scenario: A signup on a contact address takes nothing over
- **WHEN** somebody verifies a signup on an address that a guest registration carries only as its contact address
- **THEN** the registration stays with its own fencer record and remains managed through its link

### Requirement: Demotion is announced
A registration moved to the substitute queue for non-payment SHALL be notified, as an expired one is. This SHALL hold for every path by which non-payment demotes: seating settlement, whether reached by the deadline or triggered by the organizer; a promotion window lapsing after seating has settled; and a payment window lapsing on a registration that also holds a queued placement.

The notice SHALL name each discipline and each team the registration was moved out of a seat in, and the queue position it now holds in each. It SHALL state that nothing is owed while the registration waits, that no payment should be sent, and that a place is offered by the organizer promoting the fencer, at which point a new payment window opens — except where the tournament lets paying substitutes take free places, where it SHALL instead carry instructions and a QR code for the registration's claim, with the statement of when the payment takes a place. Where the registration holds credit — a deposit paid, or any partial payment — the notice SHALL state that the amount stays recorded against the registration and counts if the fencer is promoted, and SHALL NOT promise its refund.

A registration the organizer returns to the queue by hand SHALL NOT be sent this notice; the organizer's return is a correction they communicate themselves. A dormant registration is never demoted and so SHALL never be sent it. The notice SHALL be sent once per demotion, and a demotion that moves nothing SHALL send nothing.

The notice SHALL be recorded in the audit trail alongside the demotion it announces.

#### Scenario: Settlement announces the demotion
- **WHEN** a reservation-mode registration is demoted at seating settlement
- **THEN** its fencer is mailed that they were moved to the queue, in which disciplines and at which positions, and that nothing is owed now

#### Scenario: Deposit named in the notice
- **WHEN** a deposit-mode registration that paid its 500 deposit and not its balance is demoted at settlement
- **THEN** the notice states that the 500 stays recorded against the registration and counts on promotion, and does not promise a refund

#### Scenario: A lapsed promotion is announced
- **WHEN** a fencer promoted after settlement lets the promotion window lapse unpaid
- **THEN** they are returned to the queue and mailed that they were

#### Scenario: The organizer's return is not announced
- **WHEN** the organizer returns a seated registration to the queue by hand
- **THEN** no demotion notice is sent

#### Scenario: Nothing moved, nothing sent
- **WHEN** seating settles on a tournament where no registration owes money
- **THEN** no demotion notice is sent to anyone

#### Scenario: Demotion notice carries the claim where the tournament allows it
- **WHEN** a registration is demoted at settlement on a tournament that lets paying substitutes take places
- **THEN** the notice carries instructions for its claim rather than asking the fencer not to pay

### Requirement: A registration entered by hand
On an **automatic** tournament a fencer entered by hand at the console SHALL become a registration at the moment of entry. It SHALL be one of the tournament's registrations in every respect the rest of this capability fixes, except where this requirement says otherwise.

- **Placement.** Each discipline SHALL be placed against its own capacity exactly as an in-app submission is: seated where a place is free, queued where the discipline is full, and queued in every discipline once seating has settled. The organizer MAY promote it from the queue like any other. Capacity SHALL NOT be waived for it: an organizer who wants a fencer seated in a full discipline raises the capacity or promotes into a place that frees.
- **Teams.** It MAY hold teams, and MAY consist of teams alone, as a submitted registration may (`team-disciplines`, **A team is entered by one registered fencer**). Each team SHALL be created and placed exactly as a submitted registration's team is, by the same rules: seated where its discipline holds a free team place, waitlisted where the discipline is full, assigning the remaining places to the entry's teams in the order they were entered, and waitlisted once seating has settled. A waitlisted team SHALL NOT be charged. The organizer MAY admit it from the Queue phase like any other team. A team SHALL be entered with an empty roster, and nobody SHALL be recorded as its captain.
- **Items.** It SHALL take its items in the shape an in-app submission takes them — each item, its quantity within the item's maximum, its option where the item declares one — and SHALL hold them as a submitted registration holds them. A full item SHALL NOT refuse it: it counts against the item's capacity and may exceed it (`item-capacity`, **The organizer's own entry is not refused**).
- **Money.** It SHALL be priced like an in-app registration of the same moment and SHALL carry a variable symbol from the tournament's sequence, so that a payment quoting it is matched. It SHALL be matchable, linkable, creditable and waivable like any other.
- **Clocks.** Its lifecycle clocks SHALL be dormant by origin, permanently, under the cause *entered by hand*: no payment window, no due date, no reminder, no expiry, and no demotion at seating settlement. The organizer may still return it to the queue by hand while it is unpaid.
- **Mail.** Squire SHALL send it no mail of any kind — no confirmation, no payment instruction, no reminder, no payment receipt, no promotion notice, no demotion notice, no notice of a payment held. The organizer who entered the fencer is the one in contact with them.
- **Identity.** It SHALL create no account. The fencer record SHALL carry the address the organizer typed only where no other fencer record holds that address; otherwise it SHALL carry none. An entry whose address belongs to a fencer already registered on this tournament SHALL be refused with a reason naming that registration, because the person is certainly already on the list. Any other likeness SHALL be left to deduplication, as for every row.

On a manual tournament a hand entry SHALL remain a source row, as `etl-console` fixes.

#### Scenario: Seated where there is room
- **WHEN** the organizer enters a fencer by hand for a discipline with free places on an automatic tournament before seating settles
- **THEN** a registration is created, seated, priced and given a variable symbol, and nothing is mailed

#### Scenario: Queued where there is none
- **WHEN** the same entry names a full discipline and a discipline with a free place
- **THEN** the free one is seated and the full one queued, in one registration

#### Scenario: Queued after settlement
- **WHEN** the organizer enters a fencer by hand after seating settled
- **THEN** every discipline is queued, nothing is owed, and the organizer may promote them

#### Scenario: A team entered by hand
- **WHEN** the organizer enters a person by hand with the team "Brno B" in a team discipline with a free place and no individual discipline, before seating settles
- **THEN** one registration is created holding that team, seated, with an empty roster, priced at the team fee, given a variable symbol, and nothing is mailed

#### Scenario: A team entered by hand into a full discipline
- **WHEN** the organizer enters a team by hand into a team discipline already holding its capacity of teams
- **THEN** the team is waitlisted, its fee is not charged, and nothing is mailed

#### Scenario: Two teams for one free place
- **WHEN** one hand entry names two teams in a team discipline with a single free place
- **THEN** the team named first is seated and the second waitlisted

#### Scenario: A team entered by hand after settlement
- **WHEN** the organizer enters a team by hand after seating settled
- **THEN** the team is waitlisted, nothing is owed for it, and the organizer may admit it from the Queue phase

#### Scenario: Items by quantity
- **WHEN** the organizer enters a team by hand with four sabres to borrow
- **THEN** the registration holds the sabre four times over, priced as a submission holding four is

#### Scenario: Promoted in silence
- **WHEN** the organizer promotes a hand-entered registration into a free place
- **THEN** it is seated and billed the placement, no payment window opens, and no mail is sent

#### Scenario: Paid by bank
- **WHEN** a payment quoting a hand-entered registration's variable symbol is ingested
- **THEN** it is matched and credited, and no receipt is mailed

#### Scenario: Not demoted at settlement
- **WHEN** seating settles while a hand-entered registration is seated and unpaid
- **THEN** it keeps its seat

#### Scenario: An address already registered here
- **WHEN** the organizer enters by hand an address belonging to a fencer who already holds a registration on this tournament
- **THEN** the entry is refused, naming that registration, and nothing is created

### Requirement: Participation condition
A registration MAY carry a **participation condition**: a set of its individual disciplines that the fencer attends only together. The system SHALL hold the condition as a set, so that any subset of the registration's individual disciplines can be expressed. Team disciplines SHALL NOT be part of it.

**The form offers it as one tick.** Where a submission selects at least two individual disciplines, the registration form SHALL offer a single tick stating that the fencer attends only if they get a place in every individual discipline selected. Ticked, the condition is every individual discipline selected; unticked, there is none. The tick SHALL be unticked by default. Where fewer than two individual disciplines are selected it SHALL NOT be offered, and a submission carrying a condition over fewer than two disciplines SHALL be refused. The tick's text SHALL state its consequence: while any of the disciplines is full, the fencer waits in the queue for all of them and holds no place in any.

**Placement.** A submission with a condition SHALL be placed as follows:
- where every discipline of the condition has a free place, those disciplines SHALL be seated together, and every other discipline of the submission SHALL then be placed against its own capacity;
- where any discipline of the condition has no free place, **every** individual placement of the submission SHALL be queued, including disciplines with free places and disciplines outside the condition. Such a registration holds no seat anywhere and owes nothing; a fencer waiting for all their disciplines does not block a place anyone else could take.
- once seating has settled, every placement is queued, as for any registration.

The confirmation and the fencer's registration detail SHALL state the condition, and where it is not met, which of its disciplines has no free place.

**Invariant.** At every moment a registration's condition SHALL be either wholly seated or wholly queued. No path — placement, promotion, return, demotion, amendment, hand entry — SHALL leave part of a condition seated and part queued.

**Amendment.** An amendment SHALL re-place the registration under its new selection and condition. Ticking the condition, or adding to it a discipline that has no free place, SHALL queue the whole registration; unticking it, or removing the full discipline from it, SHALL place what is free. The amendment form SHALL state, before submitting, when the amendment would move the registration into the queue. An amendment that would move into the queue a registration holding credit SHALL be refused with a reason directing the fencer to the organizer: a fencer's own edit SHALL NOT put money in the queue.

Every registration existing before the condition was introduced SHALL have none.

#### Scenario: Condition met
- **WHEN** a fencer ticks the condition on Longsword and Sabre and both have free places
- **THEN** both are seated and billed

#### Scenario: Condition not met
- **WHEN** a fencer ticks the condition on Longsword and Sabre, Longsword has a free place and Sabre is full
- **THEN** both placements are queued, no seat is taken in Longsword, nothing is owed, and the confirmation states that Sabre is full

#### Scenario: No condition, as today
- **WHEN** a fencer selects the same two disciplines without the tick
- **THEN** Longsword is seated and Sabre queued

#### Scenario: Tick not offered for one discipline
- **WHEN** a fencer selects one individual discipline
- **THEN** the tick is not offered

#### Scenario: A general condition over a subset
- **WHEN** a registration's condition is Longsword and Sabre, it also enters Rapier, and all three have free places
- **THEN** Longsword and Sabre are seated together and Rapier is seated on its own

#### Scenario: Outside disciplines wait with an unmet condition
- **WHEN** that registration's condition cannot be met because Sabre is full while Rapier has a free place
- **THEN** Rapier is queued too, and the registration holds no seat

#### Scenario: Amendment ticking the condition warns first
- **WHEN** a fencer seated in Longsword and queued in Sabre opens an amendment and ticks the condition
- **THEN** the form states that the registration will move into the queue before it is submitted

#### Scenario: Amendment refused where money would enter the queue
- **WHEN** a fencer who has paid for Longsword ticks the condition while Sabre is full
- **THEN** the amendment is refused and the fencer is directed to the organizer

#### Scenario: Existing registrations unchanged
- **WHEN** the condition is introduced on a deployment holding registrations
- **THEN** none of them carries a condition and none is re-placed

### Requirement: An organizer may cancel a registration
An organizer with console access SHALL be able to cancel a live registration of a
published tournament, on the fencer list, in either mode. The cancellation SHALL do to the
registration exactly what the fencer's own cancellation does, through the same path: the
registration becomes cancelled, every seat and queue place it held is freed, no clock of
its runs on, and where money had been credited the refund state is recorded as it is when
the fencer cancels. The organizer settles any refund outside Squire.

It SHALL be confirmed before it is made and SHALL NOT be reversible. A seat freed by it
may already be taken by the time anyone thinks better of it. A person cancelled in error
registers again, or is entered again by the organizer.

Nobody SHALL be promoted by it. A freed seat waits for the organizer's promotion from the
queue, as it does after the fencer's own cancellation.

On an automatic tournament the fencer SHALL be told by mail that the organizer has
cancelled their registration, naming the tournament and what the registration held, with
the organizer's note where one was given, and, where money had been credited, that a
refund is the organizer's to settle. The mail follows the rule every message about a seat
follows: a registration entered by hand is sent nothing, and so is one with no address.

On a manual tournament **no mail SHALL be sent**, whatever the registration's origin or
address, in keeping with Squire running nothing against such a tournament. The
confirmation SHALL then say nothing about mail and SHALL NOT offer a note for the fencer.

The cancellation SHALL take effect whether or not a mail is sent.

#### Scenario: The seat is freed
- **WHEN** the organizer cancels a reserved registration seated in a full discipline of capacity 32
- **THEN** the registration reads cancelled, the discipline holds 31, and nobody from the queue is seated by it

#### Scenario: The clocks stop
- **WHEN** the organizer cancels a reservation whose payment window has two days to run
- **THEN** no reminder and no expiry notice is sent for it afterwards

#### Scenario: Money credited is marked for refund
- **WHEN** the organizer cancels a paid registration while refunds are possible
- **THEN** its refund state reads pending, exactly as if the fencer had cancelled it, and no money is moved by Squire

#### Scenario: The fencer is told
- **WHEN** the organizer cancels a registration made in the application, adding the note "duplicate entry"
- **THEN** the fencer receives one mail naming the tournament, what was cancelled and the note

#### Scenario: A hand-entered seat is not mailed
- **WHEN** the organizer cancels a registration they entered by hand
- **THEN** it is cancelled and no mail is sent

#### Scenario: A manual tournament mails nobody
- **WHEN** on a manual tournament the organizer cancels one registration issued from the imported list and one they entered by hand, both carrying an address
- **THEN** both are cancelled and no mail is sent

#### Scenario: A manual tournament's confirmation promises no mail
- **WHEN** the organizer opens the cancellation of a registration on a manual tournament
- **THEN** the confirmation states what the cancellation does to the seat and the money, says nothing about mail, and offers no note

#### Scenario: Not undone
- **WHEN** the organizer has cancelled a registration
- **THEN** no console action offers to restore it

### Requirement: Registering with a discount code
A registration submission, by an account or a guest, SHALL be able to name a discount code. A code that `discount-codes` holds unusable SHALL refuse the submission with nothing created, so that the fencer never receives a total higher than the one they submitted for and decides what to do with the form still filled in.

A code named on a tournament that offers none SHALL be refused alike.

#### Scenario: Registered with a code
- **WHEN** a fencer submits a selection priced at 1500 Kč with a valid −200 Kč code
- **THEN** the registration is created at 1300 Kč, carrying the code

#### Scenario: A guest redeems a code
- **WHEN** a guest submits a valid code
- **THEN** it prices exactly as on an account's registration

#### Scenario: Code ran out while the form stood open
- **WHEN** a fencer submits a code that has meanwhile reached its limit
- **THEN** the submission is refused, no registration exists, and the form keeps its contents

### Requirement: A code can be added by amending
While the amendment window is open, a fencer's own amendment SHALL be able to add a code to a registration carrying none. The amendment SHALL NOT remove or replace a code. An organizer's correction from the console SHALL leave the code as it stands.

A code added to a registration already holding credit SHALL reprice it like any amendment, so that what was paid above the new total stands as an overpayment, stated and resolved as any other.

#### Scenario: Forgotten code added
- **WHEN** a fencer who has not paid amends their registration adding a valid −200 Kč code
- **THEN** the total falls by 200 Kč and the amended registration carries the code

#### Scenario: Added after paying
- **WHEN** a fencer who has paid 1500 Kč adds a −200 Kč code
- **THEN** the registration stays paid and its balance states an overpayment of 200 Kč

#### Scenario: A code cannot be swapped
- **WHEN** an amendment names a code on a registration already carrying a different one
- **THEN** the amendment is refused and the registration keeps its code

#### Scenario: Window closed
- **WHEN** the amendment window has closed
- **THEN** no code can be added

### Requirement: The preview prices a code
A price preview naming a code SHALL return the total the same selection would be registered at with that code, and SHALL return, apart from the discount breakdown, the code's name, its effect and what it deducted, per configured currency for a fixed effect and as a single figure for a percentage. The breakdown of automatic discounts SHALL be unchanged by it. An unusable code SHALL be refused as `discount-codes` fixes.

The preview a fencer sees while amending SHALL price the code their registration already carries whether or not it is still available.

#### Scenario: Preview matches registration with a code
- **WHEN** a preview naming a code is followed by a registration of the same selection and code on the same date
- **THEN** the totals are equal in every configured currency

#### Scenario: The holder's own preview
- **WHEN** a fencer holding a code that has since run out previews an amendment
- **THEN** the preview prices their code rather than refusing it

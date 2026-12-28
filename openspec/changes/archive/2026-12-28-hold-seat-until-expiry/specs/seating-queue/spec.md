## MODIFIED Requirements

### Requirement: The substitute queue holds no money
A substitute placement SHALL owe nothing. Substitute placements SHALL NOT be priced, SHALL NOT be billed, and SHALL NOT be offered payment instructions, whatever else the registration carrying them holds. Money SHALL be requested for a queued placement only when the organizer promotes it.

This is what keeps the queue free of money that would otherwise need refunding for a seat that never existed. It is a property of the **placement**, not of the registration: a registration may hold a seated placement it owes for and a queued placement it does not, and the money follows the placement in each case.

Four consequences follow and SHALL hold:

- Queue length and queue position SHALL be counted from substitute placements on **live** registrations — those that are reserved, paid or not, whether or not their payment window has passed. A registration that has paid for a seated placement SHALL still be counted, at the place its queue moment gives it, for a placement it holds in the queue. Leaving it out would drop a paid fencer out of the queue they are waiting in and hand their position to somebody else.
- A registration holding a substitute placement SHALL NOT expire on a lapsed payment window; it is demoted instead, as `registration` fixes. Money owed for a seat SHALL NOT cost the fencer a queue place they never owed for.
- Money arriving on a registration sitting entirely in the queue SHALL NOT be credited to it **while it sits there**. Where the tournament lets paying substitutes take free places (`tournament-admin`), such a registration MAY be told what it would owe — its claim — and a payment of it SHALL seat the registration before it is credited, as **A paying substitute takes free places** fixes; the money is never credited to a registration that holds no seat. It SHALL be held for the organizer's decision, as `payments` fixes under **Payments arriving on a queued registration**, and a registration sitting entirely in the queue SHALL NOT read as paid whatever it has been credited, as `payment-ledger` fixes. Money it already held when it was moved there — a forfeited deposit — stays recorded against it and counts on promotion.
- Returning a placement to the queue SHALL be refused once the registration has been paid. Demoting a seat that has been paid for would leave money in the queue, and the organizer's route for a paid registration is cancellation, which carries the existing refund handling.

#### Scenario: Queued registration owes nothing
- **WHEN** a fencer's registration is entirely substitute placements
- **THEN** its total is zero, no payment instructions are available to it, and no reminder is sent

#### Scenario: Queued placement on a billed registration still owes nothing
- **WHEN** a registration holds one seated placement and one queued placement
- **THEN** its total covers the seated placement alone, and the queued placement adds nothing to what is owed

#### Scenario: Money requested on promotion
- **WHEN** the organizer promotes a queued registration
- **THEN** its total is computed for the promoted placements, a payment window opens, and payment instructions are sent

#### Scenario: A paid fencer keeps their queue position
- **WHEN** a fencer who has paid for a seated placement also holds a queued placement, and a second fencer registered later holds a queued placement in the same discipline
- **THEN** the paid fencer is counted in that discipline's queue length and ranks ahead of the later fencer by queue moment

#### Scenario: Paid registration cannot be returned to the queue
- **WHEN** the organizer attempts to return a paid registration to the queue
- **THEN** the action is refused with a message directing them to cancellation, and the registration keeps its seat

#### Scenario: Money sent from the queue is not credited
- **WHEN** a transaction carrying the VS of a registration sitting entirely in the queue arrives
- **THEN** it is not credited, the registration stays unpaid and in the queue, and the transaction awaits the organizer's decision

### Requirement: The team waitlist in the Queue phase
While the tournament's team disciplines feature is on, the Queue phase SHALL carry one tab per team discipline, after the individual disciplines' tabs, in the tournament's discipline order, counted as seated teams and waitlisted teams.

Each tab SHALL list the discipline's teams on live registrations — those that are reserved, paid or not, whether or not their payment window has passed: seated teams above a line at the discipline's capacity, waitlisted teams below it in waitlist order. A row SHALL state the team's name, its entering fencer, its member count against the discipline's minimum and maximum, and the money of the entering fencer's registration as an individual seated row states it; a waitlisted row SHALL state its position and its moment, as a queued individual placement does. The tab SHALL state the discipline's free slots.

The organizer SHALL be able to **admit** a waitlisted team while the discipline has a free slot. Admission SHALL seat the team, bill its fee to the entering fencer's registration as the difference it adds, open a payment window where the registration's clocks run and not otherwise, and notify the entering fencer — naming the team and the discipline and stating what is now due — unless the registration is one Squire sends nothing to. It SHALL be refused when the discipline has no free slot or the registration cannot hold a place. An admission not paid for SHALL be taken back alone when its window lapses, as **Organizer promotion from the queue** fixes for every promotion.

The organizer SHALL be able to **return** a seated team to the waitlist while the entering fencer's registration is unpaid, freeing its slot, repricing the registration, and keeping the team's moment. It SHALL be refused on a paid registration, directing the organizer to cancellation.

Each action SHALL be offered on a row only where it would be carried out, and a refusal SHALL be reported in words, as on the individual rosters.

Admitting a team SHALL be an organizer's action only: no rule and no payment SHALL admit a team.

**A team whose entering registration has expired or been cancelled SHALL be listed below the waitlist**, beneath a line of its own that names what stands below it, faded, and read-only, as the Teams view lists it (`team-disciplines`, Organizer's teams view). Its row SHALL state the team's name, its entering fencer and its member count. In place of the money it SHALL state why the team is gone, expired or cancelled, the day that happened, and any credited money the registration still holds. It SHALL carry neither arrow, state no position and take no place: the tab's counts and the discipline's free slots SHALL be what they would be without it. Below the line the rows SHALL be ordered by that day, the most recent first. Where no team of the discipline has lapsed, no line SHALL be drawn.

#### Scenario: A waitlisted team admitted
- **WHEN** a team discipline of capacity 8 holds 7 seated teams and the organizer admits the first waitlisted team
- **THEN** it is seated, its fee is billed to the entering fencer's registration, a payment window opens, and the entering fencer is told the team has a place and what is due

#### Scenario: No slot, no arrow
- **WHEN** the team discipline holds 8 seated teams
- **THEN** no waitlisted team carries the admit arrow

#### Scenario: A paid seat is safe from an unpaid team admission
- **WHEN** a fencer who paid for Longsword has their team admitted and does not pay the team fee before the window lapses
- **THEN** the team returns to the end of the waitlist and the Longsword seat stays, paid

#### Scenario: Returning a team
- **WHEN** the organizer returns a seated team whose entering fencer has not paid
- **THEN** the team is waitlisted at its previous place, its slot is freed, and the registration no longer owes its fee

#### Scenario: A dead registration's team is listed apart
- **WHEN** a team's entering registration has expired
- **THEN** the team is listed below the waitlist beneath its own line, faded, stating that it expired and on which day, with no arrow and no position

#### Scenario: A lapsed team frees what it held
- **WHEN** a discipline of capacity 8 held 8 seated teams and one of their registrations expires
- **THEN** the tab states one free slot and counts 7 seated teams, and the lapsed team stands below the waitlist without being counted

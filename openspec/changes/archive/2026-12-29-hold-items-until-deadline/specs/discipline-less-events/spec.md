## MODIFIED Requirements

### Requirement: An items-only registration is priced and owed in full
An items-only registration — one holding items and neither a discipline placement nor a team — SHALL be priced from its items, through the same pricing evaluation as any registration, with discounts applied as configured. It SHALL NOT read as queued. It SHALL receive the ordinary confirmation mail with payment instructions, and with payments off the ordinary confirmation without them. A registration that waits in the queue SHALL still owe nothing for its items until it is admitted.

An items-only registration SHALL owe its whole total, and no deposit SHALL be asked of it. When it owes SHALL follow the stored payment mode:

- **immediate payment** and **reservation with deposit** — at registration, under the ordinary payment window from that moment. When the window lapses unpaid the registration SHALL expire, including after seating has settled.
- **reservation without deposit** — by the seating deadline, with no payment window until then. A registration still unpaid once the whole of that day has passed where the event is held SHALL expire and release its items, since it has no queue to be moved to. The grace for a late payment SHALL be measured from that expiry. The organizer settling seating earlier SHALL NOT bring the day forward. An items-only registration made after the seating deadline SHALL hold the ordinary payment window.

The confirmation and the reminder SHALL name the date that applies and state that the place is released then, and SHALL NOT mention a queue. The stored payment mode SHALL NOT be rewritten, and SHALL apply as `registration` fixes to registrations carrying disciplines once the record is a tournament.

#### Scenario: Items are billed
- **WHEN** a fencer registers for a 500 Kč seminar on an event with payments on
- **THEN** the total is 500 Kč, the first mail carries payment instructions and says nothing of a queue, and the payment window is open

#### Scenario: Preview matches
- **WHEN** a preview is requested for items on an event and the same selection is then registered
- **THEN** the totals are equal in every configured currency

#### Scenario: A queued registration still owes nothing for its items
- **WHEN** a tournament registration holding one item waits wholly in the queue
- **THEN** its total is zero until it is admitted, as before

#### Scenario: Reservation mode stored on an event
- **WHEN** an event storing the `reservation` payment mode takes an items-only registration
- **THEN** no payment window opens, the items stay held past the ordinary window, and the full total is owed by the seating deadline

#### Scenario: Reserved items unpaid at the deadline
- **WHEN** the seating deadline has passed and an items-only registration reserved without a deposit is unpaid
- **THEN** it expires, its items are free for others, and the fencer is notified

#### Scenario: Items registered after the deadline
- **WHEN** a fencer registers for a seminar on an event storing the `reservation` mode after its seating deadline
- **THEN** the full total is owed within the ordinary payment window

#### Scenario: Deposit mode stored on an event
- **WHEN** an event storing the `deposit` payment mode takes an items-only registration
- **THEN** no deposit is asked and the whole total is owed

#### Scenario: An unpaid registration expires
- **WHEN** an items-only registration's window lapses without payment
- **THEN** it expires and is not left reserved

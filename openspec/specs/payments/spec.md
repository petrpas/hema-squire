# payments Specification

## Purpose
Match bank payments to reservations by variable symbol, with idempotent ingestion, amount tolerance, manual matching rules, reminders, and foreign-transfer handling.

## Requirements

### Requirement: Payment identity via variable symbol
Each reservation SHALL receive a variable symbol that is unique across the whole deployment, not merely within its tournament. Money SHALL be credited exclusively on a variable symbol — one quoted by the payer, or one an organizer supplied by confirming a proposal — and SHALL NOT be credited on a payer name, a payment message or an amount. A resolution reached by name SHALL be a proposal awaiting a human, never a credit: it SHALL move no money, change no balance, settle no registration and send no mail until a person confirms it (`name-assisted-matching`). A payer name SHALL NOT be treated as naming the fencer being paid for — one person commonly pays for another — so it SHALL NOT be read as an identity except where the payment names no one else at all.

A newly issued VS SHALL take the structured form `YYNNnnn`: two digits of the tournament's VS year, two digits of the tournament's series within that year, and three digits of registration sequence within that tournament. The value SHALL be seven digits with a leading nonzero digit, so that it survives banks that strip leading zeros and fits both the ten-digit domestic limit and the SPAYD variable-symbol field. Sequence allocation SHALL be per tournament and SHALL be correct when two registrations are created concurrently. Allocation SHALL fail with a clear error when a tournament exhausts its sequence rather than wrapping, truncating, or issuing a value that overruns into the series digits.

**The prefix is documentation, not routing.** Matching SHALL resolve a registration by looking up the complete VS value in a deployment-wide index, and SHALL take the tournament from the registration it resolved. It SHALL NOT parse the year or series digits to decide which tournament a transaction belongs to, because a payer who mistypes one digit would otherwise have their payment reconciled against a different event.

A VS issued before the structured format SHALL continue to match unchanged, and no already-issued VS SHALL ever be rewritten to the new format.

When a transaction's VS resolves to a registration belonging to a **different** tournament than the one being processed — the normal case when two tournaments share one bank account and each ingests the whole statement — the transaction SHALL be recorded as belonging to that other tournament and SHALL be excluded from this tournament's unmatched and flagged queues. It SHALL NOT mark any registration paid, SHALL NOT send any email, and SHALL NOT alter any registration state. The organizer SHALL be told how many transactions were set aside this way, so that a quiet queue is distinguishable from a queue that silently swallowed someone's payment.

#### Scenario: Third party pays for a fencer
- **WHEN** a transaction from a different sender carries a registration's VS
- **THEN** it matches that registration regardless of the sender's name

#### Scenario: Structured VS issued
- **WHEN** a fencer registers for the fifth tournament created for 2026 and is the third registration to it
- **THEN** the issued VS is 2605003

#### Scenario: Sequence is per tournament
- **WHEN** the first registration is created for each of two different tournaments in the same year
- **THEN** both carry sequence 001 and they differ only in their series digits

#### Scenario: Concurrent registrations get distinct symbols
- **WHEN** two fencers register for the same tournament at the same moment
- **THEN** each receives a different VS and neither registration fails

#### Scenario: Sequence exhaustion refused
- **WHEN** a tournament that has issued 999 variable symbols attempts to issue another
- **THEN** the registration is refused with a clear error and no eight-digit or overrunning value is issued

#### Scenario: Sibling tournament's payment is set aside, not queued
- **WHEN** a tournament ingests a statement containing a transaction whose VS belongs to another tournament's registration
- **THEN** the transaction is recorded as belonging to that other tournament, is absent from this tournament's unmatched queue, and no registration is marked paid and no email is sent

#### Scenario: Sibling payment matched by its own tournament
- **WHEN** the tournament that owns that registration ingests its own copy of the same transaction
- **THEN** the transaction matches normally and the registration is marked paid

#### Scenario: Set-aside count reported
- **WHEN** an ingestion sets transactions aside as belonging to other tournaments
- **THEN** the result reports how many were set aside, distinctly from matched, flagged, and unmatched counts

#### Scenario: Mistyped prefix does not route to a sibling
- **WHEN** a transaction carries a VS whose series digits name a different tournament but whose complete value matches no registration
- **THEN** the transaction enters the unmatched queue and no tournament is selected from its prefix

#### Scenario: Legacy variable symbol still matches
- **WHEN** a transaction carries a VS issued before the structured format
- **THEN** it resolves to its registration and matches exactly as it did before

#### Scenario: A name resolves but does not credit
- **WHEN** a payment carrying no variable symbol resolves by name to exactly one fencer
- **THEN** it is held as a proposal, no money is credited, no balance moves, no registration is settled, and no mail is sent

#### Scenario: Confirming a proposal is what credits
- **WHEN** the organizer confirms such a proposal
- **THEN** the payment is credited to that fencer's registration exactly as a payment quoting its variable symbol would be

#### Scenario: The payer is not the fencer
- **WHEN** a payment from one person carries a message naming a different fencer, both of whom are on the roster
- **THEN** the fencer named in the message is the one proposed, and the payer is not

### Requirement: Bank transaction ingestion
The system SHALL ingest transactions via the Fio bank REST API on a schedule and via manual statement import. A manually imported statement SHALL be accepted whatever bank produced it, as a CSV or XLSX table, rather than only in the Fio export format. Ingestion SHALL be idempotent: each transaction is processed at most once, including where the statement carries no identifier of the bank's own.

#### Scenario: Overlapping statement re-import
- **WHEN** the organizer imports a statement overlapping already-ingested transactions
- **THEN** no transaction is matched or counted twice

#### Scenario: A statement from another bank
- **WHEN** the organizer imports a statement from a bank other than Fio
- **THEN** its credits are ingested as transactions and matched by the same rules as any other

### Requirement: Amount tolerance
A VS-matched transaction SHALL be credited to the registration its VS identifies, **in the currency the transaction is denominated in**, and that currency's state SHALL then be decided from the **total credited to it in that same currency** rather than from that transaction alone. Several transfers carrying one VS in the same currency — an installment, a correction after an underpayment, a transfer a bank has split, or a payment covering an amendment surcharge — SHALL therefore settle a registration between them.

The amount due in a currency SHALL be that currency's total less the amount already credited to the registration in that same currency, so that a registration amended upward after payment is owed the difference and one amended downward carries an overpayment rather than appearing settled. **No conversion SHALL occur at any point in the payment path,** and no exchange ratio SHALL be consulted. A transaction in a currency the tournament does not price in SHALL be flagged with a distinct not-accepted reason rather than compared as if the amounts were commensurable, and SHALL NOT be credited.

Once credited, the registration SHALL be marked paid when the amount still due in that currency falls within the tournament's configured tolerance (default ±5 %) of zero, absorbing bank fees and payer rounding — it is no longer required to absorb any difference between an organizer's recorded ratio and a payer's bank's rate, because neither reaches the comparison. A registration still owing more than the tolerance allows in that currency SHALL remain reserved with its credited amount recorded, and its transaction SHALL be recorded as a partial payment rather than flagged — there is nothing for the organizer to resolve about money that is simply not all there yet. A registration credited beyond the tolerance in the other direction SHALL be treated as overpaid in that currency and routed to refund tracking.

Amounts credited to a registration SHALL be recorded per currency, and SHALL NOT be summed across currencies — doing so would require an exchange ratio the payment path does not use. A registration SHALL be settled when the amount credited in **either** currency covers that currency's total within tolerance; a registration part-paid in each of two currencies SHALL be flagged for the organizer rather than aggregated. Reverting a manual payment link SHALL remove exactly the amount that link credited, from the currency it credited.

#### Scenario: Local-currency payment matched against the local total
- **WHEN** a CZK transaction carrying a registration's VS arrives against a registration whose local total is 1500 Kč
- **THEN** it is compared against 1500 and no exchange ratio is consulted

#### Scenario: Local-currency payment slightly short
- **WHEN** a payment in the tournament's local currency arrives 3 % below the amount due in that currency with the correct VS
- **THEN** the registration is marked paid

#### Scenario: EUR payment matched against the stored EUR total
- **WHEN** a CZK tournament with EUR payments enabled receives a 60 EUR transaction carrying the VS of a reservation whose EUR total is 60
- **THEN** it is compared against the stored EUR total with no conversion, falls within tolerance, and the registration is marked paid

#### Scenario: Two half-payments in the same currency settle one registration
- **WHEN** two CZK transactions of 900 and 850 carrying the same VS are ingested against a reservation whose local total is 1750
- **THEN** both are credited to the local counter, the amount still due in that currency reaches zero, and the registration is marked paid

#### Scenario: Half-payments arriving in separate statements
- **WHEN** the first half-payment is ingested in one statement and the second in a later one, in the same currency
- **THEN** the registration is marked paid on ingestion of the second, without organizer action

#### Scenario: Unpriced currency flagged with its own reason
- **WHEN** a VS-matched transaction arrives in a currency the tournament does not price in
- **THEN** the transaction is flagged with a not-accepted reason, is not compared numerically against any total, and nothing is credited to the registration

#### Scenario: EUR payment to a tournament pricing only locally
- **WHEN** a EUR transaction arrives against a CZK-only tournament
- **THEN** it is flagged as not accepted rather than converted and compared

#### Scenario: Amount far off is a partial payment, not a flag
- **WHEN** a payment with a correct VS arrives 40 % below the amount due in its own currency
- **THEN** it is credited to that currency's counter, the reservation stays reserved with the balance recorded, and the transaction is recorded as a partial payment rather than flagged

#### Scenario: Overpayment flagged
- **WHEN** a payment with a correct VS credits a registration more than the tolerance beyond its total in that currency
- **THEN** the excess is recorded and the registration is routed to refund tracking

#### Scenario: Ratio change does not affect reconciliation
- **WHEN** the organizer changes the recorded exchange ratio and a payment then arrives for an existing reservation
- **THEN** the comparison is unaffected, because the ratio is not read by matching

#### Scenario: Credited amount recorded in its own currency
- **WHEN** a transaction is matched to a registration
- **THEN** the amount credited in that transaction's currency increases by the transaction's amount, the other currency's credited amount is unchanged, and the audit entry records the amount and its currency

#### Scenario: Credits not summed across currencies
- **WHEN** a registration owing 1500 Kč or 60 € receives 750 Kč and then 30 €
- **THEN** neither currency's credit covers its own total, the payments are not combined, and the registration is flagged for the organizer

#### Scenario: Either currency settles the registration
- **WHEN** a registration owing 1500 Kč or 60 € is credited 60 € across one or more transactions
- **THEN** it is marked paid, and no local-currency balance is treated as outstanding

#### Scenario: Reverted link removes its credit
- **WHEN** the organizer removes a manual payment link that had credited a registration
- **THEN** the amount credited in that link's currency returns to what it was before the link was applied

### Requirement: Partial payments
A payment that credits a registration less than it owes SHALL leave the reservation reserved, with the credited amount recorded and the remaining balance derivable from it. The fencer SHALL be told what is still outstanding, with its currency, rather than being left to work the difference out from a total and a payment they may not have recorded.

A partial payment SHALL NOT change the reservation's payment window. A reservation holding a partial payment SHALL expire on its original schedule like any other.

**In deposit mode this is refined rather than reversed.** The deposit is a threshold the organizer published, not an arbitrary amount the fencer chose, so it cannot be used to renew a hold by paying in dribbles. When the credited amount reaches the tournament's deposit, the payment window SHALL be closed rather than extended: the reservation keeps its seat with no window running, and the balance is owed by the seating deadline instead. Reaching the deposit SHALL be recorded under a distinct audit event. A credit that falls short of the deposit SHALL leave the payment window running unchanged.

Because that expiry leaves the organizer holding money for a reservation that no longer exists, a reservation expiring with a credited amount SHALL be recorded under a distinct audit event, SHALL be presented to the organizer separately from ordinary expiries, and its expiry notice to the fencer SHALL state that the payment is held by the organizer who will be in contact. The notice SHALL NOT imply the money is lost, and SHALL NOT promise a seat.

A deposit SHALL NOT be refunded when the balance never arrives. A registration moved to the substitute queue at the seating deadline keeps its credited amount recorded against it, so that a later promotion counts what was already paid; but the organizer SHALL be under no obligation to return it, and the forfeit terms SHALL be stated in the tournament's registration instructions.

#### Scenario: Partial payment leaves the reservation reserved
- **WHEN** a transaction credits 900 against a reservation owing 1750
- **THEN** the reservation stays reserved, 900 is recorded against it, and 850 is outstanding

#### Scenario: Fencer told the outstanding balance
- **WHEN** a partial payment is credited to a reservation
- **THEN** the fencer is notified of the amount still outstanding with its currency

#### Scenario: Partial payment does not extend the window
- **WHEN** a partial payment is credited on day 4 of a 5-day payment window
- **THEN** the reservation still expires at the end of day 5

#### Scenario: Deposit reached closes the payment window
- **WHEN** a deposit-mode reservation owing 1750 with a 500 deposit is credited 500 on day 2 of a 5-day window
- **THEN** the payment window closes, the reservation does not expire on day 5, 1250 remains outstanding until the seating deadline, and reaching the deposit is recorded

#### Scenario: Credit short of the deposit does not close the window
- **WHEN** the same reservation is credited 300 against a 500 deposit
- **THEN** the payment window keeps running and the reservation expires on schedule if nothing further arrives

#### Scenario: Deposit not refunded on demotion
- **WHEN** a deposit-mode registration reaches the seating deadline with its deposit paid and its balance unpaid
- **THEN** it is moved to the substitute queue, the credited deposit stays recorded against it, and no refund is initiated

#### Scenario: Expiry holding money is recorded distinctly
- **WHEN** a reservation carrying a partial payment expires
- **THEN** a distinct audit event records that it expired holding a credited amount, and the organizer sees it separately from ordinary expiries

#### Scenario: Expiry notice explains the held payment
- **WHEN** a reservation carrying a partial payment expires
- **THEN** the fencer's expiry notice states that the payment is held by the organizer who will be in contact, without implying the money is lost or promising a seat

#### Scenario: Remaining balance arriving in grace settles it
- **WHEN** the rest of the amount arrives within the tournament's expiry grace period and the discipline still has a free place
- **THEN** the reservation is reinstated, the credited amounts together settle the total, and the registration is marked paid

### Requirement: Payments arriving after expiry
A VS-matched payment SHALL NOT be left permanently unresolved because the reservation it names is no longer reserved. Every such transaction SHALL reach one of three outcomes: reinstated and paid, resolved by an explicit organizer action, or routed to refund.

A payment whose VS resolves to an **expired** reservation SHALL reinstate that reservation and proceed to the normal amount comparison when both conditions hold: the transaction's statement date is no later than the day on which the tournament's expiry grace period after the reservation's expiry instant ends, and every seated discipline on the registration still has a free place. That day SHALL be read in the tournament's own time zone, and the whole of it is in time, since a statement gives a payment a day and no hour. When the system read the transaction SHALL NOT matter.

The grace period SHALL be 48 hours and SHALL NOT be an organizer parameter, as fixed by `tournament-admin`; matching SHALL nevertheless read it from the tournament rather than from a constant, so that a tournament carrying a different stored value is matched against that value and the period can be offered again without a migration. Reinstatement SHALL be recorded in the audit trail under its own event kind, distinct from a clean match, so a reinstated registration is never indistinguishable from one paid on time. Reinstatement SHALL NOT seat a fencer ahead of a waiting substitute: where a discipline has since filled, the payment SHALL NOT reinstate, whatever its timing.

A payment that does not qualify — outside the grace period, or into a discipline that has filled — SHALL remain flagged, with a reason distinguishing the two cases, and the organizer SHALL have two explicit actions on the flagged transaction: reinstate the registration, offered only where capacity allows and applying the same effect as automatic reinstatement; and mark the payment for refund, recording the amount against the fencer for manual settlement. Both actions SHALL be audited and SHALL leave the transaction resolved rather than flagged.

**The organizer's reinstatement SHALL follow its credit with the same amount comparison as automatic reinstatement**, against the same tolerance. It SHALL NOT treat the registration as paid because a person chose to reinstate it.

**A reinstatement whose credit leaves more than tolerance outstanding** — automatic or by the organizer — SHALL leave the registration reserved and owing. It SHALL open a fresh payment window of the tournament's configured length from the moment of reinstatement, since the window it had has already closed. The fencer SHALL be sent one message that says the reservation was reinstated, states the amount received and the amount still due, and carries the payment instructions with a QR code for the remainder. That message SHALL NOT state that participation is confirmed.

A payment whose VS resolves to a **cancelled** registration SHALL always be routed to the refund path and SHALL never reinstate the registration, regardless of when it arrived.

The fencer SHALL be notified of the outcome in both directions: that the reservation was reinstated and the payment accepted, or that the payment arrived after the reservation had expired and the organizer will be in contact. A fencer whose payment arrives late SHALL NOT be left with the expiry notice as the last word from the system.

#### Scenario: Payment inside the grace period reinstates
- **WHEN** a transaction carrying the VS of a reservation that expired 12 hours ago arrives, the grace period is 48 hours, and the discipline still has a free place
- **THEN** the reservation is reinstated, the amount is compared as usual, the registration becomes paid, and the reinstatement is recorded in the audit trail under its own event kind

#### Scenario: Payment in time by the bank's date but read late
- **WHEN** a reservation expired on 13 March at 9:00, the grace period is 48 hours, a payment carrying its VS is dated 13 March by the bank, the system reads it on 17 March, and the discipline still has a free place
- **THEN** the reservation is reinstated

#### Scenario: The last day of the grace counts whole
- **WHEN** the grace period of an expired reservation ends on 15 March at 9:00 where the tournament is held, and the discipline still has a free place
- **THEN** a payment the bank dates 15 March reinstates the reservation, and one it dates 16 March does not

#### Scenario: Payment outside the grace period stays flagged with organizer actions
- **WHEN** a transaction carrying a reservation's VS arrives 5 days after that reservation expired and the grace period is 48 hours
- **THEN** the transaction is flagged with a reason naming the elapsed grace, and the organizer is offered the reinstate and mark-for-refund actions on it

#### Scenario: Grace does not displace a substitute
- **WHEN** a payment arrives within the grace period but the reservation's discipline has filled since the expiry
- **THEN** the reservation is not reinstated, the transaction is flagged with a capacity reason, and no waiting substitute loses their place

#### Scenario: Organizer reinstates a late payment
- **WHEN** the organizer applies the reinstate action to a flagged post-expiry payment that covers the total, and whose discipline has a free place
- **THEN** the registration becomes reserved and then paid, the action is audited, and the transaction is no longer flagged

#### Scenario: Organizer reinstates a payment that falls short
- **WHEN** the organizer reinstates a registration totalling 1800 Kč on a flagged payment of 500 Kč
- **THEN** the registration is reserved and owes 1300 Kč under a fresh payment window, and the fencer is told it was reinstated, that 500 Kč was received and 1300 Kč is still due, with a QR code for 1300 Kč and no statement that participation is confirmed

#### Scenario: Automatic reinstatement on a partial payment
- **WHEN** a payment of 500 Kč arrives within grace on an expired registration totalling 1800 Kč with a seat free
- **THEN** the reservation is reinstated under a fresh payment window, and the fencer receives the single reinstatement message stating 500 Kč received and 1300 Kč still due, not the plain partial-payment message

#### Scenario: Organizer marks a late payment for refund
- **WHEN** the organizer applies the mark-for-refund action to a flagged post-expiry payment
- **THEN** the amount is recorded against the fencer for manual settlement, the refund state becomes pending, the action is audited, and the transaction is no longer flagged

#### Scenario: Payment on a cancelled registration never reinstates
- **WHEN** a transaction carrying the VS of a cancelled registration arrives one hour after the cancellation
- **THEN** the registration stays cancelled and the payment is routed to the refund path

#### Scenario: Fencer told their late payment arrived
- **WHEN** a payment is received for a reservation that had already expired and cannot be reinstated
- **THEN** the fencer is notified that the payment arrived after expiry and that the organizer will be in contact

#### Scenario: Fencer told of a reinstatement
- **WHEN** a reservation is reinstated by a payment within the grace period
- **THEN** the fencer is notified that the reservation was reinstated and the payment accepted

### Requirement: Automatic matching outcome
WHEN a transaction settles a reservation within tolerance, the system SHALL mark the registration paid, confirm its capacity, send a payment confirmation email, update the public participant list, and record the match in the audit trail. Transactions with an unknown or missing VS SHALL enter an unmatched queue.

Each matching pass SHALL evaluate newly ingested transactions **and** re-evaluate transactions that remain flagged, so that a transaction flagged before the rest of its payment arrived is resolved when that payment lands. A transaction the organizer has explicitly resolved — manually linked, marked for refund, or recorded as belonging to another tournament — SHALL NOT be re-evaluated, and no automatic pass SHALL override an organizer's decision. The system SHALL record when each transaction was last evaluated, so that a transaction leaving the queue between passes is explicable.

#### Scenario: Clean match
- **WHEN** a scheduled Fio poll ingests a transaction with a known VS and a valid amount
- **THEN** the reservation becomes paid and the fencer appears on the public list without organizer action

#### Scenario: Flagged transaction resolved by a later pass
- **WHEN** a transaction flagged as overpaid is re-evaluated after an amendment raised the registration's total
- **THEN** it is reconsidered and settles the registration without organizer action

#### Scenario: Organizer decision not overridden
- **WHEN** a matching pass runs over a transaction the organizer marked for refund
- **THEN** the transaction is left exactly as the organizer left it

### Requirement: Manual matching
The organizer SHALL be able to link an unmatched transaction to one or more registrations in the Payments phase. The link SHALL persist as a rule (surviving reruns and re-ingestion) and SHALL support one payer covering multiple registrations.

A link covering several registrations SHALL **distribute** the transaction's amount across them, crediting each registration the amount it is due and never more than the transaction holds. It SHALL NOT credit the full transaction amount to every registration it covers, which would record money that never arrived and present every covered registration as overpaid.

**A link SHALL account for the whole transaction.** It SHALL credit each registration it covers what that registration owes in the transaction's currency, in the order the registrations are named, and the last registration able to take money SHALL be credited everything that remains. Where that leaves it credited beyond tolerance it SHALL read as overpaid and be routed to refund tracking, exactly as a transaction quoting its variable symbol would. What a link credits SHALL always add up to the transaction's amount, so that no part of a payment is matched without standing in the journal. This SHALL hold of a link covering one registration as of one covering several.

A registration is able to take money where it is reserved and does not already read as settled. **A link that would credit nothing SHALL NOT resolve the transaction** — where no registration it covers is able to take money, or the transaction is in a currency the tournament does not take. Creating such a link SHALL be refused with a stated reason and the transaction SHALL remain among the uncredited. A link already recorded that finds nothing payable when it is applied again SHALL leave its transaction uncredited rather than matched.

Each amount the link credits SHALL be a credit journal entry naming that link as what decided it, so that withdrawing the link reverses exactly the entries it wrote rather than an amount computed against today's balances. The rule SHALL NOT carry those amounts in its own payload: a credit belongs in the journal every other credit is in, where it is subject to the same reversal rule and the same idempotence guarantee.

Withdrawing a link SHALL reverse every live credit it wrote, unconditionally. It SHALL NOT decline to reverse a credit on account of what has become of the registration since — an expired or amended registration holds that money no less, and leaving the credit standing while the link that explains it is withdrawn strands an amount nothing can account for.

#### Scenario: One transfer covers two fencers
- **WHEN** the organizer links a single transaction to two registrations
- **THEN** both registrations read as paid and the link is recorded as a removable rule

#### Scenario: Amount distributed, not multiplied
- **WHEN** the organizer links a transaction of 3500 to two registrations each owing 1750
- **THEN** each registration is credited 1750, both read as paid, and neither is recorded as overpaid

#### Scenario: The remainder goes to the last registration
- **WHEN** the organizer links a transaction of 2600 to two registrations each owing 1000
- **THEN** the first is credited 1000, the second 1600, both read as paid, the second is routed to refund tracking, and the link's credits add up to 2600

#### Scenario: A one-registration link keeps the overpayment
- **WHEN** the organizer links a transaction of 1200 to one registration owing 1000
- **THEN** it is credited 1200 and routed to refund tracking

#### Scenario: A link to nothing payable is refused
- **WHEN** the organizer links a transaction to a registration that already reads as paid
- **THEN** the link is refused stating that nothing it names can take the payment, nothing is credited, and the transaction stays among the uncredited

#### Scenario: Removing a distributed link reverts every registration
- **WHEN** the organizer removes a link that had covered three registrations
- **THEN** each of the three has exactly the amount that link credited reversed, and none retains a partial credit

#### Scenario: Withdrawal reaches a registration that has since expired
- **WHEN** the organizer withdraws a link covering a registration that expired after the link was applied
- **THEN** that registration's credit is reversed like every other, and no amount is left standing without the link that explains it

### Requirement: Multi-registration payments
When a transaction's text carries several distinct issued variable symbols, the system SHALL treat it as a payment covering all of those registrations rather than as an unmatched transaction. Amounts due SHALL be summed **in the transaction's own currency** — each registration's outstanding balance in that currency, never a conversion of its balance in the other. Where that sum matches the transaction within tolerance, the system SHALL mark them all paid and SHALL record the coverage as a payment link rule of the same kind the organizer creates manually — removable, replayable, and reverting every registration it touched when removed. The rule SHALL record that it was created automatically, so the organizer can see why several registrations were settled at once.

Where the sum does not match within tolerance, the transaction SHALL be presented in the manual matching interface with the detected variable symbols already filled in, rather than as a bare unmatched row. The system SHALL NOT search for a subset of the detected symbols whose amounts happen to sum correctly, which would be a guess about the payer's intent.

#### Scenario: Club transfer settles six registrations
- **WHEN** one transaction carries six issued variable symbols and its amount matches the sum of those six registrations' amounts due within tolerance
- **THEN** all six are marked paid and a removable payment link rule records the coverage

#### Scenario: Auto-created link reverts like a manual one
- **WHEN** the organizer removes an automatically created multi-registration link
- **THEN** every registration it covered has its credit removed and returns to its previous state

#### Scenario: Auto-created link is distinguishable
- **WHEN** the organizer inspects a multi-registration link created by the system
- **THEN** it is identifiable as automatically created rather than manually built

#### Scenario: Mismatched sum becomes a pre-filled candidate
- **WHEN** a transaction carries three issued variable symbols but its amount does not match their combined amounts due within tolerance
- **THEN** the transaction stays unmatched and the manual matching interface opens with those three symbols pre-filled

#### Scenario: No subset guessing
- **WHEN** a transaction carries six variable symbols and its amount matches the sum of only five of them
- **THEN** the system does not settle those five automatically and presents all six as a candidate

### Requirement: Reminders and expiry notices
The system SHALL send an automatic reminder email, including the payment QR, to an unpaid reservation, a notification when a reservation expires, and a notification when a registration is moved to the substitute queue for non-payment, as `registration` fixes under **Demotion is announced**. Reminder emails SHALL carry the same payment content as the original confirmation, including the EUR amount and EUR QR when the tournament has EUR payments enabled on a non-EUR local currency, with one exception. **Once a registration holds credit, its reminder SHALL state the outstanding balance, and each QR code SHALL encode the outstanding balance of its own currency** rather than the total, so that following the reminder never overpays. Each of these events SHALL be audited.

What a reminder states about when money is due SHALL follow the payment mode as the confirmation does (`registration`, Confirmation email with QR payment). It SHALL name the date the payment window closes where one is running, and the seating deadline where the seat is held without one. It SHALL NOT state an expiry or a release of the place where neither will happen.

The reminder SHALL be sent once, the configured number of days before the obligation the reservation is under falls due — before the payment window closes where one is running, and before the seating deadline where the seat is held without a payment window. A reservation that owes nothing SHALL NOT be reminded.

A registration sitting entirely in the substitute queue owes nothing and SHALL NOT be reminded, in any mode.

#### Scenario: Reminder sent
- **WHEN** a reservation reaches the configured reminder day unpaid
- **THEN** the fencer receives a reminder with the original payment instructions and QR

#### Scenario: Reminder carries the EUR option
- **WHEN** a reminder goes out on a CZK tournament with EUR payments enabled
- **THEN** it carries both the CZK and EUR amounts with their respective QR codes

#### Scenario: Reminder before a payment window closes
- **WHEN** a reservation with a 5-day payment window and a reminder day of 3 reaches day 3 unpaid
- **THEN** a reminder is sent once, naming the amount and the date the window closes

#### Scenario: Reminder before the seating deadline
- **WHEN** a reservation-mode registration holds a seat with no payment window and the seating deadline is the configured number of days away
- **THEN** a reminder is sent once, naming the amount and the seating deadline, and stating that an unpaid seat is moved to the substitute queue that day rather than that it expires

#### Scenario: Queued registration not reminded
- **WHEN** a registration sits entirely in the substitute queue as the seating deadline approaches
- **THEN** no reminder is sent, because nothing is owed

#### Scenario: Deposit paid, balance outstanding
- **WHEN** a deposit-mode registration totalling 1800 Kč has paid its 500 Kč deposit and the seating deadline approaches
- **THEN** a reminder is sent naming the outstanding 1300 Kč and the seating deadline, and its QR code encodes 1300 Kč

#### Scenario: Demotion notified
- **WHEN** a registration is moved to the substitute queue at seating settlement for owing money
- **THEN** the fencer is notified of the move, and the notice is audited

### Requirement: Foreign transfers without a VS field
Payment instructions for foreign payers SHALL request the VS in the payment message, and ingestion SHALL capture every text-bearing field the bank provides — the message, the payer's own reference or user identification, any comment or specification field, and the specific symbol — so that matching can search all of them. Matching SHALL NOT restrict its search to the message field alone.

A VS SHALL be recognized in two ways. A token explicitly labelled as a variable symbol SHALL be matched on the number, wherever in those fields it appears. A **bare numeric token** carrying no label SHALL be matched automatically only when it both resolves to an issued VS and the transaction covers that registration's outstanding balance within tolerance; a bare token that resolves to an issued VS but whose amount does not agree SHALL be offered to the organizer as a pre-filled candidate rather than matched or credited. Fields that hold structured identifiers rather than payer text — the payer's name and account number — SHALL NOT be searched for bare tokens.

Where the tournament accepts EUR, the foreign payer SHALL be given a EUR amount and a EUR QR code in the EPC format against the tournament's configured IBAN and account holder, as fixed by **A payment code's format follows its currency**. The VS travels in that code's remittance text, labelled, so matching finds it in the message like any other labelled VS. Foreign payments that still fail to match SHALL be resolved manually; the system MAY suggest candidates by name and amount, but only a human confirms the match.

#### Scenario: SEPA payment with VS in the message
- **WHEN** a SEPA transaction carries the VS in its message text
- **THEN** it matches automatically like a domestic VS payment

#### Scenario: Labelled VS outside the message field
- **WHEN** a transaction carries a labelled VS in its user-identification field and its message is empty
- **THEN** the VS is found and the transaction matches

#### Scenario: Bare number with the right amount matches
- **WHEN** a transaction's text carries the bare number 2605003 with no label, that VS is issued, and the amount covers that registration's outstanding within tolerance
- **THEN** the registration is marked paid without organizer action

#### Scenario: Bare number with an unrelated amount becomes a candidate
- **WHEN** a transaction's text carries a bare number matching an issued VS but its amount does not cover that registration's outstanding within tolerance
- **THEN** the transaction is not matched and not credited, and the organizer is offered it as a pre-filled candidate

#### Scenario: Payer name not scanned for bare tokens
- **WHEN** a transaction's payer name or account number contains a digit sequence that happens to match an issued VS
- **THEN** it is not treated as a variable symbol

#### Scenario: Foreign payer receives a EUR amount
- **WHEN** a fencer registers for a CZK tournament that has EUR payments enabled
- **THEN** the payment instructions state a EUR amount and offer a EUR QR code in the EPC format against the same IBAN

### Requirement: A payment code's format follows its currency
Every payment QR code SHALL be encoded in the format the banks of its currency's payers read. A code denominated in **EUR** SHALL be an **EPC QR code** (the European Payments Council's SEPA credit transfer code, version `002`, UTF-8): service tag `BCD`, identification `SCT`, no BIC, the account holder as beneficiary name, the tournament's IBAN, the amount as `EUR` followed by the amount with a dot and at most two decimals, no purpose and no structured reference, and as remittance text the payment message — the VS labelled as `VS` followed by the tournament's display name — cut to the 140 characters the format allows. A code denominated in any other currency SHALL be a SPAYD string, as before. This SHALL hold for every code Squire produces — confirmation, amendment, reminder, promotion and the in-app payment instructions — and for a EUR-only tournament's single code as much as for the second code of a local + EUR one.

No EUR code SHALL be produced without an account holder: the EPC format requires a beneficiary name, and a code without one is refused by the payer's bank. Where no holder is recorded, the payment instructions SHALL still state the EUR amount, the IBAN and the VS in text, and SHALL carry no EUR code rather than one that fails.

#### Scenario: A EUR code is an EPC code
- **WHEN** a CZK + EUR tournament held by "TJ Šerm Praha" with VS 2601004 confirms a reservation totalling 1500 Kč and 60 €
- **THEN** the CZK code is a SPAYD string with `CC:CZK`, and the EUR code is an EPC code beginning `BCD`, version `002`, naming "TJ Šerm Praha", the IBAN and `EUR60`, with remittance text beginning `VS2601004`

#### Scenario: EUR-only tournament
- **WHEN** a tournament whose only currency is EUR sends payment instructions
- **THEN** its one code is an EPC code

#### Scenario: Remittance text fits the format
- **WHEN** a tournament's display name would make the payment message longer than 140 characters
- **THEN** the remittance text is cut to 140 characters and still begins with the labelled VS

#### Scenario: A paid EPC transfer matches by its VS
- **WHEN** a SEPA transfer made from the EUR code arrives with its remittance text in the message field
- **THEN** the labelled VS is found and the transaction matches as any labelled VS does

#### Scenario: No holder, no EUR code
- **WHEN** a published tournament taking EUR has no account holder recorded
- **THEN** its payment instructions state the EUR amount, the IBAN and the VS, and carry no EUR code

### Requirement: Reconciliation applies only where payments are enabled
Every behaviour this capability fixes — transaction ingestion, automatic and manual matching, partial payments, multi-registration payments, the amount tolerance, reminders, expiry notices and the handling of payments arriving after expiry — SHALL apply only to a tournament whose payments setting is on, as fixed by **The payments setting suspends the payment machinery** above. A tournament with the feature off has no money in flight for Squire to reconcile.

Ingestion SHALL NOT attribute a transaction to a payments-off tournament, and a request to reconcile, match, link or ingest against one SHALL be refused with a clear reason rather than accepted and silently doing nothing — an organizer uploading a statement against the wrong tournament must learn that, not watch it disappear.

Everything already reconciled SHALL be retained when the feature is turned off: credited payments, ingested transactions, payment events, issued variable symbols and the recorded tolerance. Turning the feature back on SHALL resume reconciliation with all of them present and with no replay, reissue or renumbering of anything already settled.

#### Scenario: No ingestion against a payments-off tournament
- **WHEN** an organizer uploads a bank statement against a tournament whose payments feature is off
- **THEN** the request is refused with a reason naming the payments feature, and no transaction is stored against that tournament

#### Scenario: Manual linking refused
- **WHEN** a request tries to link a transaction to a registration of a payments-off tournament
- **THEN** it is refused rather than accepted with no effect

#### Scenario: Reconciled money survives the feature being turned off
- **WHEN** an organizer turns payments off on a tournament holding credited payments and ingested transactions
- **THEN** every payment, transaction and payment event is retained unchanged, and no registration's paid state is altered

#### Scenario: Reconciliation resumes on the same data
- **WHEN** that organizer turns payments back on
- **THEN** the Payments phase shows the same transactions, the same credited payments and the same tolerance as before, with nothing replayed and no variable symbol reissued

### Requirement: The payments setting suspends the payment machinery
Whether Squire handles payment processing for a tournament SHALL be a stored setting of that tournament, standing beside its mode (`tournament-mode`) as the second thing about a tournament that changes what Squire does rather than what it shows. It SHALL NOT be counted among the features fixed by `tournament-features`, every one of which governs Setup's controls alone; this one suspends machinery.

WHEN it is off, the tournament SHALL:

- require no bank account to be published, whatever it charges, as fixed by `tournament-admin`;
- offer none of the payment and reservation parameters in Setup — the payment mode, the deposit, the payment window, the reminder day, the seating deadline, the bank account and the variable-symbol statement;
- request no money at registration: no payment window opens, no due date is set, and no variable symbol is put to work;
- send no payment instructions, QR code, reminder, expiry notice or surcharge mail;
- expire no reservation for non-payment;
- reconcile no bank transactions, poll no bank feed and accept no statement.

Prices SHALL be unaffected. Disciplines and extra items SHALL keep their prices in the tournament's currency, discounts SHALL still apply, and the total SHALL still be computed and presented to the fencer — as a statement of what the tournament costs, settled outside Squire, rather than as a demand with a deadline.

Turning payments off SHALL retain every stored payment value: the bank account, the payment mode, the deposit, the window, credited payments, ingested transactions, payment events and issued variable symbols. Turning payments back on SHALL resume with all of them present. Registrations taken while payments were off carry no due date, so SHALL NOT expire retroactively when payments are turned on; they SHALL remain reserved until the organizer acts on them.

#### Scenario: Priced tournament publishes without an account
- **WHEN** an organizer publishes a tournament with priced disciplines, payments off and no bank account recorded
- **THEN** publication succeeds and no missing bank account is reported

#### Scenario: Registration takes no money
- **WHEN** a fencer registers for a payments-off tournament with a total of 1200 Kč
- **THEN** the registration is seated, no payment window opens, no due date is set, and the confirmation email states the total with no account block and no QR code

#### Scenario: Nothing expires
- **WHEN** the scheduler runs against a payments-off tournament holding registrations older than any payment window
- **THEN** no reservation expires, no reminder is sent, and no expiry notice is sent

#### Scenario: No payments phase
- **WHEN** the organizer opens the console for a tournament whose payments Squire does not handle
- **THEN** the Payments phase is offered holding whether each registration is settled and, while the tournament has discount codes, who holds them, and nothing else, and no transaction can be reconciled against the tournament

#### Scenario: Prices survive
- **WHEN** an organizer turns payments off on a tournament pricing in CZK with two discounts
- **THEN** the discipline and extra-item prices, the currency and both discounts are unchanged, and the registration form still shows the computed total

#### Scenario: Payments turned back on
- **WHEN** an organizer turns payments back on
- **THEN** the bank account, payment mode, deposit and payment window hold the values they held before, and the Payments phase is offered again

#### Scenario: Registrations taken while payments were off do not expire
- **WHEN** a tournament that took registrations with payments off turns payments on
- **THEN** those registrations remain reserved, none expires on account of a window that never opened, and the organizer decides what to do with them

### Requirement: An organizer may mark a registration settled by hand
An organizer with console access SHALL be able to mark a registration settled by hand, and to unmark it, on **every** tournament — whether or not Squire handles its payments. The mark means one thing in both places: this registration is settled and no money passed through Squire.

Where Squire handles no payments, that is the organizer's word that they collected the money themselves, and it is the only way a registration reads as paid there. Where Squire handles the payments, it is a waiver — a free place, a comped entrant, a guest instructor — and it stands beside, not in place of, the money that reaches such a tournament by transaction and by record.

The mark SHALL record the verdict and **SHALL NOT record an amount**. The registration reads as paid; what has been credited to it SHALL be left exactly as it was. A mark that wrote the outstanding amount into the credit journal would put money into every sum of what a tournament received that nobody ever paid.

A hand-settled registration SHALL therefore read as paid while what it is owed remains what it always was. Every surface presenting both SHALL state that the balance is waived rather than owed, because a reader who takes the outstanding figure for an error would be misreading the one thing that is true: the fencer owes the organizer nothing, and Squire received nothing.

The mark SHALL be recorded as an entry in the waiver journal — who granted it, when, and why — and SHALL NOT be stored on the registration, nor inferred from a paid state with empty credits. Whether a registration is waived SHALL be read from the latest live entry, so that a mark set, cleared and set again leaves every reason it was ever given readable rather than only the last.

**The reason SHALL be required where Squire handles the payments** and SHALL be optional where it does not. Where a live ledger is being read, a paid row holding nothing beside rows holding credits is a puzzle a reader will otherwise try to solve as a fault, and one short phrase answers it. Where no ledger exists, every row is that row.

Both marking and unmarking SHALL name the organizer who acted, so that a roster stating that someone has paid can always state who said so and when.

Marking SHALL succeed on a registration that carries no variable symbol. A tournament whose organizer keeps the roster mints none — Squire never told any payer a number to quote — and those are among the registrations most likely to be settled by hand, so what a registration is stated as SHALL treat the symbol as absent rather than as required.

The mark SHALL answer a yes-or-no question and SHALL NOT express partial settlement. A registration part-settled by money collected outside the feed is recorded as a payment, not marked.

A bank transaction landing afterwards on a hand-settled registration SHALL NOT be credited silently. It SHALL be flagged for the organizer as a transaction whose registration is no longer reserved, stating that the registration was settled by hand, so that a person decides whether it is further money or the same money arriving twice.

#### Scenario: The organizer marks a fencer settled where Squire collects nothing
- **WHEN** the organizer of a tournament that handles its own payments marks a registration paid, giving no reason
- **THEN** the registration reads as paid, what has been credited stays at nothing, and the waiver entry names the organizer

#### Scenario: A waiver on a collecting tournament
- **WHEN** the organizer of a tournament whose payments Squire handles marks a registration settled with the reason *volná účast*
- **THEN** the registration reads as paid and waived, no credit entry is written, no total of received money moves, and the reason is held on the waiver entry

#### Scenario: A reason is required where Squire collects
- **WHEN** an organizer marks a registration settled on a tournament whose payments Squire handles and gives no reason
- **THEN** the mark is refused, stating that a reason is required, and no entry is written

#### Scenario: Unmarking returns it
- **WHEN** the organizer unmarks a registration they had marked
- **THEN** it no longer reads as paid, the entry records who revoked it and when, and both the marking and the unmarking stand in the record

#### Scenario: An earlier reason is not overwritten
- **WHEN** a registration is waived with one reason, unmarked, and waived again with another
- **THEN** both reasons remain readable and the registration reads as waived under the second

#### Scenario: What Squire received is not invented
- **WHEN** a hand-settled registration is read
- **THEN** the amount credited against it is unchanged by the mark, and what the registration is owed is presented as waived rather than as a debt

#### Scenario: A registration with no variable symbol
- **WHEN** the organizer marks a registration that was never given a variable symbol
- **THEN** the mark succeeds and the registration is stated with no symbol, rather than the response failing after the mark was written

#### Scenario: A statement arriving afterwards does not double it
- **WHEN** a bank transaction quoting a hand-settled registration's variable symbol is ingested
- **THEN** it is flagged rather than credited, stating that the registration was settled by hand, and the organizer resolves it

#### Scenario: Switching afterwards is not specially handled
- **WHEN** a tournament holding hand-settled registrations is switched to having Squire handle the payments
- **THEN** the switch applies as any other does, the marks are neither cleared nor counted, and the registrations keep the state a person gave them

### Requirement: An organizer may record a payment Squire never saw
WHERE Squire handles a tournament's payments, an organizer with console access SHALL be able to record a payment that arrived outside the bank feed — cash at the desk, a transfer to another account, a card terminal — against one registration. The record SHALL carry the amount, the currency it arrived in, the date the organizer says it arrived, how it arrived, a free note, and the organizer who recorded it.

The amount SHALL be credited to the registration exactly as a bank transaction's amount is credited: to the lane of the currency it names, never converted and never summed across lanes. Every consequence of a credit SHALL follow identically — the settle test against the same tolerance, the deposit threshold and the payment window it closes, the payment event, the overpayment's refund state, and the confirmation or partial-payment mail the fencer receives. A fencer SHALL NOT be able to tell from what Squire sends them which route their money took.

A recorded payment SHALL be a record of its own and SHALL NOT be written into the tournament's bank transactions. That list is what an organizer reads against their bank account and what intake deduplicates against; a row no bank sent would falsify it for every reader.

The organizer SHALL be able to remove a recorded payment, and removal SHALL subtract exactly the amount that payment credited — not a figure derived from today's balance — and SHALL return the registration to the state that amount had settled. Both the recording and the removal SHALL be payment events naming the organizer who acted. A recorded payment SHALL NOT be editable: a correction is a removal and a new record, so that what was credited and what reversed it are both readable afterwards.

Recording SHALL be refused on a tournament whose payments Squire does not handle, with a stated reason. There Squire tracks no amounts at all, and a tournament that needs them tracked wants Squire handling its payments.

The amount SHALL be more than zero and SHALL NOT exceed the ceiling one price is held to: 10 000 in CZK, 1 000 in EUR. A larger figure SHALL be refused with a stated reason and nothing credited. A sum above it is entered as several payments.

#### Scenario: Cash at the desk settles a reservation
- **WHEN** the organizer records a cash payment for the full amount a reservation owes
- **THEN** the registration becomes paid, its credited amount rises by that amount, the fencer receives the same confirmation a bank credit would have sent, and the action is recorded against the organizer

#### Scenario: A recorded payment can be partial
- **WHEN** the organizer records 500 against a registration owing 1750
- **THEN** 500 is credited, the registration stays reserved owing 1250, and the fencer receives the partial-payment notice

#### Scenario: A recorded payment reaches the deposit
- **WHEN** the organizer records an amount that brings a deposit-mode registration's credit to the published deposit
- **THEN** the payment window closes exactly as it does when a bank transaction reaches it

#### Scenario: Removal reverses exactly what was credited
- **WHEN** the organizer removes a recorded payment of 1750 from a registration whose total was later amended upward
- **THEN** 1750 is subtracted, not the amended balance, and the registration is no longer paid

#### Scenario: It is not a bank transaction
- **WHEN** the organizer records a payment and then opens the tournament's transaction list
- **THEN** the list holds only transactions a statement carried, and the recorded payment is not among them

#### Scenario: Refused where Squire collects nothing
- **WHEN** an organizer attempts to record a payment on a tournament whose payments Squire does not handle
- **THEN** the attempt is refused with a stated reason and nothing is credited

#### Scenario: One payment is held to the price ceiling
- **WHEN** an organizer records 10 000.01 CZK, or 1 000.01 EUR, against a registration
- **THEN** the attempt is refused as too large and nothing is credited

### Requirement: A registration has one outstanding balance
A registration SHALL state one outstanding balance and the currency it is in,
never one figure per currency lane.

The balance SHALL be derived, at every reading, from the registration's total in
a lane less the sum of its live credits in that lane. It SHALL NOT be stored,
and neither SHALL the credited figure it is computed from.

A tournament pricing in two currencies quotes two prices for one place, not two
halves of a debt: crediting either lane settles the registration, after which
the untouched lane still holds its full price while nothing is owed in it. That
untouched figure is not a balance and SHALL NOT be presented as one. Presented
beside the real balance it reads as a conversion of it, and a fencer who has
paid in full is shown a demand.

The balance SHALL be stated in the lane the money arrived in, and in the local
currency where no money has arrived, that being the price the tournament quotes
first. Nothing SHALL be converted between the lanes to produce it.

**The tolerance decides whether the registration reads as settled, and SHALL NOT
decide this figure.** A settled registration credited short of its total SHALL
state how short. A euro transfer the payer's bank converted lands twenty or
forty crowns under the local price; the tolerance accepts it as payment and the
registration reads as paid, and what reached the account is still less than what
was quoted. Reading that back as zero tells the organizer their books balance
when they do not, and leaves the difference recorded nowhere.

**The figure is negative where money is over, and SHALL be presented as an
overpayment rather than as that sign.** A minus sign in a column read for what
is missing carries the whole meaning and names none of it: a reader scanning
for shortfalls stops at every one and works out that this one means the
opposite. What is stored is unchanged — the balance is the total less what was
credited, and over-credit makes it negative — and only how it reads changes
(owner decision, 2026-09-10).

Whether a shortfall is worth chasing is the organizer's to decide, and the
table SHALL put them in a position to decide it.

A registration settled by hand SHALL read as owing nothing whatever its
credits hold, since no money was ever meant to pass.

#### Scenario: Paid in the local currency on a tournament that also takes EUR
- **WHEN** a registration owing 1100 Kč or 45 € is credited 1100 Kč
- **THEN** its balance is zero, and 45 € is not stated as outstanding beside it

#### Scenario: Paid in EUR
- **WHEN** a registration owing 1100 Kč or 45 € is credited 45 €
- **THEN** its balance is zero, and 1100 Kč is not stated as outstanding beside it

#### Scenario: A converted transfer that fell short within tolerance
- **WHEN** a registration owing 750 Kč is credited 708,85 Kč, which the tolerance accepts, and reads as paid
- **THEN** it is paid and its balance reads 41,15 Kč, so that what did not arrive is not lost from view

#### Scenario: A surcharge is read against the credits that stand
- **WHEN** a paid registration is amended upward so that 300 is owed
- **THEN** its balance reads 300, arrived at from the new total against the same credits

#### Scenario: Part-paid in one lane only
- **WHEN** a registration owing 1100 Kč or 45 € is credited 600 Kč
- **THEN** its balance reads 500 Kč, in the lane the money came in

#### Scenario: A waiver owes nothing
- **WHEN** a registration is settled by hand
- **THEN** its balance is not the total it would otherwise owe

#### Scenario: A reversal is reflected without a figure being adjusted
- **WHEN** a credit of 600 Kč against a registration owing 1100 Kč is reversed
- **THEN** its balance reads 1100 Kč again, because the reversed entry stops being counted

### Requirement: A credit can say where it came from
Every amount credited to a registration SHALL be attributable, after the fact, to either a bank transaction Squire ingested or a payment an organizer recorded. The credit entry itself SHALL carry that attribution, so the question is answered by reading the credit rather than by asking each source table in turn which one holds it.

What a registration has been credited SHALL be the sum of both kinds together, so that what it is owed, whether its deposit is met, and whether it expired holding money are each answered once and from one figure. A reader needing only what arrived in the bank account SHALL be able to obtain it by narrowing that sum to the credits carried by transactions, and SHALL NOT be silently handed the larger figure in its place.

#### Scenario: Both kinds on one registration
- **WHEN** a registration is credited 1000 by a bank transaction and 750 by a recorded payment
- **THEN** it is credited 1750 in total, owes nothing further, and each of the two entries names the payment that carried it

#### Scenario: What arrived in the account is still answerable
- **WHEN** a reader asks what a tournament received through its bank account
- **THEN** the answer sums the credits carried by ingested transactions alone and excludes what was recorded by hand

#### Scenario: The decision behind a credit is answerable too
- **WHEN** a reader asks why a registration was credited by a given transaction
- **THEN** the entry states whether an automatic match, a payment link, a reinstatement or a refund hold decided it

### Requirement: Payments arriving on a queued registration
A payment whose VS resolves to a registration sitting entirely in the substitute queue SHALL NOT be credited to it, by an automatic pass or by a bare token, **except where it seats the registration first**, as `seating-queue` fixes under **A paying substitute takes free places** for a tournament that lets paying substitutes take free places. The queue holds no money, and a registration credited there would read as a fencer who paid for a place they do not hold. The transaction SHALL be flagged with a reason of its own, distinct from every expiry reason, naming that the registration is queued. Where the tournament lets paying substitutes take free places, the reason SHALL further distinguish a payment that matched the claim but found a discipline full — which the next passes may seat — from one whose amount is not the claim, which only the organizer resolves.

The fencer SHALL be notified that the payment arrived, that they are waiting in the queue and hold no place, and that the organizer will be in contact. The notice SHALL NOT promise a place and SHALL NOT imply the money is lost.

The organizer SHALL resolve such a transaction in one of two ways:
- by **promoting** the fencer, which re-evaluates the transaction at once, as `seating-queue` fixes, so that it is credited against the placement the fencer now owes for; or
- by **marking it for refund**, the existing action on a flagged transaction, recording the amount against the fencer for manual settlement.

A matching pass SHALL keep re-evaluating such a transaction, as it re-evaluates every flagged one, so that a transaction whose registration has since been promoted by any path is credited by the next pass even where the promotion did not reach it.

A registration holding a seated placement beside a queued one is not sitting entirely in the queue: money arriving on it SHALL be matched against what its seated placements owe, as today.

#### Scenario: Payment on a queued registration held
- **WHEN** a transaction carrying the VS of a registration demoted at settlement arrives
- **THEN** it is flagged with the queued reason, nothing is credited, and the fencer is told the payment arrived and the organizer will be in contact

#### Scenario: Promotion credits the held payment
- **WHEN** the organizer promotes that fencer into a free place
- **THEN** the flagged transaction is credited against the place, and it leaves the flagged list

#### Scenario: Refund instead of a place
- **WHEN** the organizer marks the held transaction for refund
- **THEN** the amount is recorded against the fencer for manual settlement and the registration stays in the queue

#### Scenario: A mixed registration is paid as usual
- **WHEN** a transaction arrives for a registration holding one unpaid seat and one queued placement
- **THEN** it is matched against what the seat owes, exactly as any other payment

#### Scenario: Seated by payment where the tournament allows it
- **WHEN** paying substitutes may take places and a payment matching a waiting registration's claim arrives while its disciplines have free places
- **THEN** the registration is seated and the payment credited, and nothing is flagged

#### Scenario: A wrong amount is held for the organizer
- **WHEN** paying substitutes may take places and a payment on a waiting registration does not match its claim
- **THEN** it is held with a reason naming the amount, and no later pass seats it by itself

### Requirement: The deposit asked never exceeds what is owed
In `deposit` mode, the deposit a fencer is asked for SHALL be the lesser of the configured deposit and the registration's total, per currency, wherever it is stated: in mail, in the payment instructions and in the QR code. A registration that pays its whole total SHALL settle as any other, the deposit threshold having no further part in it.

#### Scenario: A code below the deposit
- **WHEN** a code brings a registration's total to 300 Kč on a tournament with a 500 Kč deposit
- **THEN** the fencer is asked for 300 Kč, and the QR code states 300 Kč

### Requirement: A paid registration is under no payment window
A reserved registration that reads as settled SHALL carry no payment window. Whatever settled it — a credit, a waiver, a tolerance widened over money already received, a discount code, an amendment downward — the window it was registered or promoted under SHALL be closed, as the deposit threshold already closes it in `deposit` mode. The scheduler SHALL close the window of every reserved, settled registration on each pass of the tournament's tick, so that no route to settlement needs to remember to do it.

A registration that is no longer reserved SHALL keep the window it had. An expired registration's window is what the grace period of **Payments arriving after expiry** is measured from.

#### Scenario: Paying closes the window
- **WHEN** a reservation whose window closes on the 10th is credited its full total on the 5th and the tick then runs
- **THEN** it reads as paid and carries no payment window

#### Scenario: A waiver closes the window
- **WHEN** the organizer waives a reservation still under its window and the tick then runs
- **THEN** it reads as paid and carries no payment window

#### Scenario: An expired registration keeps its window
- **WHEN** an expired registration is credited money and the tick runs
- **THEN** its window is unchanged, and a later payment's grace is still measured from it

### Requirement: Losing the paid reading opens a fresh payment window
A registration that read as settled and no longer does SHALL be put under a fresh payment window, measured from the moment it lost the reading and clamped to the tournament as a promotion's window is (`seating-queue`). It SHALL NOT be judged by the window it was registered under, which has usually passed: a fencer who paid SHALL NOT lose their place within one tick over something an organizer did.

This SHALL hold for every action that can take the reading away, and one rule SHALL decide the window for all of them: an amendment raising the total beyond tolerance, the reversal of a credited transaction, the removal of a payment link, the removal of a recorded payment, the revocation of a waiver, and a change to the tournament's settings — the amount tolerance among them — after which a registration no longer reads as settled. No window SHALL open where the registration's clocks do not run, where the payments feature is off, or where the registration sits entirely in the substitute queue.

Losing the reading SHALL NOT send the fencer a message of its own. Where the action has a message of its own — an amendment's surcharge notice — that message is sent as it is today. The registration's reminder SHALL be re-armed, so that the ordinary reminder is sent before the fresh window closes even where one was sent under the old window.

#### Scenario: A credit reversed after the window
- **WHEN** the organizer reverses the transaction that settled a registration whose original window closed a week ago, and the tick then runs
- **THEN** the registration reads as reserved under a fresh payment window and does not expire

#### Scenario: Correcting a recorded payment
- **WHEN** the organizer removes the recorded payment that settled a registration after its window, the tick runs, and the organizer then records the corrected amount
- **THEN** the registration is reserved between the two steps, the second record is accepted, and the registration reads as paid again

#### Scenario: Revoking a waiver after the window
- **WHEN** the organizer revokes the waiver of a registration whose original window has passed, and the tick then runs
- **THEN** the registration reads as reserved under a fresh payment window and does not expire

#### Scenario: Removing a payment link after the window
- **WHEN** the organizer removes the payment link whose credit settled a registration after its window, and the tick then runs
- **THEN** the registration reads as reserved under a fresh payment window and does not expire

#### Scenario: Tightening the tolerance
- **WHEN** a registration owing 1000 Kč was credited 970 Kč under a 5 % tolerance after its window, and the organizer sets the tolerance to 2 %
- **THEN** the change is saved, the registration owes 30 Kč under a fresh payment window, and the tick does not expire it

#### Scenario: No mail when the reading is lost
- **WHEN** a registration loses its paid reading by any of these actions other than an amendment
- **THEN** the fencer is sent nothing at that moment, and is reminded before the fresh window closes

#### Scenario: A dormant registration gets no window
- **WHEN** a registration whose clocks do not run loses its paid reading
- **THEN** no payment window opens on it

### Requirement: EUR payments cannot be withdrawn from under EUR money
A tournament update after which a registration holding live EUR credit would have no EUR lane — EUR payments switched off on a tournament pricing in another local currency — SHALL be refused, stating how many registrations hold such credit, and nothing in the update SHALL be saved. EUR credit outside any lane would leave a fencer who paid in euros owing in full, with nothing to settle against the money they sent.

The organizer SHALL be able to switch EUR off once no registration holds live EUR credit — once that credit has been reversed or removed.

#### Scenario: Switching EUR off with euro payers
- **WHEN** the organizer of a CZK tournament with EUR payments on switches EUR off while two registrations hold live EUR credit
- **THEN** the update is refused stating that two registrations hold EUR payments, EUR payments stay on, and both registrations still read as paid

#### Scenario: Switching EUR off with no euro money
- **WHEN** the organizer switches EUR off on a tournament where no registration holds live EUR credit
- **THEN** the update is saved

### Requirement: A bare token is judged against the same tolerance
Whether a transaction carrying a bare variable symbol covers the registration's outstanding balance SHALL be judged against the tolerance every other comparison uses: the tournament's percentage of the registration's total in the transaction's currency, not of what is still owed. A payment SHALL NOT be held to a narrower window because its symbol was written without a label.

#### Scenario: A top-up quoting a bare symbol
- **WHEN** a registration totalling 1000 Kč has paid 500 Kč, the tolerance is 5 %, and a transaction of 470 Kč carries its symbol as a bare number
- **THEN** it is credited, the registration reads as paid, and it is not left as a candidate

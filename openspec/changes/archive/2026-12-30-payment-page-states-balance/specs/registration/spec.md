## MODIFIED Requirements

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

## MODIFIED Requirements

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


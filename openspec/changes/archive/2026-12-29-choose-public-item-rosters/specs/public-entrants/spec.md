## ADDED Requirements

### Requirement: The organizer chooses which side events are listed
Each seminar and each other side event SHALL carry the organizer's choice of whether its
attendees are listed publicly. The choice SHALL be made in Setup, on the item's own row,
and SHALL be stated there as what the public sees. A new item SHALL be listed until the
organizer decides otherwise, and an item from before the choice existed SHALL be listed.
The choice SHALL NOT be offered on an afterparty or on goods, which are listed nowhere
whatever is stored for them. It MAY be changed at any time, published tournament or not,
and SHALL take effect at once.

Where a side event is not listed, no public answer SHALL state who attends it: it has no
roster, its roster's address names no screen (`routing`), and its attendees are not among
an event's counted fencers and clubs nor its familiar entrants (`public-browsing`). How
many attend it is not hidden: its fill SHALL be stated beside its capacity wherever a
listed side event's is (`public-browsing`, `fencer-home`), since a number names nobody. A fencer who also holds a place at a listed side
event or in a discipline SHALL be listed there as before, and that row SHALL NOT mention
the unlisted one.

The choice governs the public listing and nothing else. The item SHALL still be presented
on the public detail, offered on the registration form with its free places, priced and
counted against its capacity (`item-capacity`), and stated to the fencer who holds it. The
organizer's Fencers and Export phases SHALL state its attendees as they do any item's.

The JSON export SHALL carry the choice, and the document version SHALL be raised. A
document from before it SHALL load with every item listed.

#### Scenario: Hiding who sleeps in the dormitory
- **WHEN** the organizer turns the public listing off on "Společná ubytovna" and saves
- **THEN** the public entrants no longer offer its roster, and the Export tab of its category still lists everybody staying there

#### Scenario: A new seminar is listed
- **WHEN** the organizer adds a seminar and leaves the choice as it stands
- **THEN** its roster is public

#### Scenario: The choice is offered only where it decides something
- **WHEN** the organizer sets an item's category to afterparty, rental, merch or other goods
- **THEN** the row offers no choice of public listing

#### Scenario: An old address of a hidden roster
- **WHEN** a visitor follows a link to the roster of a side event that has since been taken off the public listing
- **THEN** the address names no screen, and nobody is named

#### Scenario: The item is still sold
- **WHEN** a fencer opens the registration form of a tournament whose dormitory is not listed and has 3 of 20 places free
- **THEN** the dormitory is offered with its price and 3 of 20 free

#### Scenario: The number is public, the names are not
- **WHEN** a visitor opens the detail of a tournament whose unlisted dormitory of capacity 10 holds 7
- **THEN** the dormitory's row states 7/10, leads to no roster, and nobody is named

#### Scenario: Listing it again
- **WHEN** the organizer turns the public listing back on
- **THEN** the roster is offered again with everybody holding a place

#### Scenario: Export round trip
- **WHEN** a tournament with an unlisted side event is exported and restored
- **THEN** the side event is still unlisted

#### Scenario: An older document
- **WHEN** a document of the previous version is restored
- **THEN** its side events are listed

## MODIFIED Requirements

### Requirement: Side events have rosters, the afterparty does not
After the disciplines, the band SHALL offer one roster for each seminar and each other
side event the tournament offers whose attendees the organizer lists publicly (The
organizer chooses which side events are listed), in the order they were offered, labelled
by the event's name. A side event whose attendees are not listed SHALL have no roster. The afterparty SHALL have no roster: who goes to the party is not the
tournament's to publish. Goods (rentals, merchandise, other items) are not events and
SHALL have none. On a record with no discipline (`discipline-less-events`) the side
events' rosters are the whole band.

A side event's roster SHALL list the fencers holding a place at it, under the same columns,
order, Paid rules and fading as an individual roster, and under the same restriction
to live registrations whose row the organizer has not removed. A side event keeps no
queue (`item-capacity`), so its roster SHALL list no queue. Where its item has a capacity,
the roster SHALL draw the capacity line under its last listed row, with nothing listed
below it, wherever a discipline's roster of the same record would draw its line. That
line SHALL be labelled with the capacity it marks (`kapacita 20` / `capacity 20`), not
as a plain capacity line: with nothing below it, a plain line under twelve rows would
read as twelve places. The roster's answer SHALL carry that capacity where it draws the
line, and none otherwise. Where its item has no capacity, the roster SHALL draw no line.

A side event's roster SHALL have an address of its own, apart from the disciplines', so
that a side event can never be read as a discipline (`routing`).

#### Scenario: A seminar is listed
- **WHEN** two fencers have taken a place at the uncapped Liechtenauer seminar, one of them paid
- **THEN** its roster lists the paid one first and the other faded, with no line

#### Scenario: A capped seminar draws its line
- **WHEN** an automatic record's seminar of capacity 20 has 20 places taken
- **THEN** its roster lists the 20 and draws the line labelled `kapacita 20` under the last of them, with nothing below it

#### Scenario: A capped seminar not yet full
- **WHEN** an automatic record's seminar of capacity 20 has 12 places taken
- **THEN** its roster lists the 12 and draws the line labelled `kapacita 20` under the twelfth

#### Scenario: A held record draws no line
- **WHEN** a visitor opens the roster of a capped seminar on a record dated last month
- **THEN** its entrants are listed and no line is drawn

#### Scenario: No afterparty roster
- **WHEN** a tournament offers a seminar, a castle tour and an afterparty
- **THEN** the band offers rosters for the seminar and the tour after the disciplines, and none for the afterparty

#### Scenario: An unlisted side event has no roster
- **WHEN** a tournament offers a listed seminar and a shared dormitory, an other side event the organizer does not list
- **THEN** the band offers the seminar's roster after the disciplines and none for the dormitory

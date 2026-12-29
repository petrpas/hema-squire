## MODIFIED Requirements

### Requirement: A list entry states its public aggregates
Each entry of the tournament list SHALL carry three facts that do not depend on the caller, present alike for an anonymous and an authenticated request:

- `registration_closes_on`: the last day registration is open, resolved as the detail page resolves it (the set closing date, else the tournament's date), and absent where the tournament keeps no window here.
- `entrant_count`: the number of distinct seated fencers across the tournament's disciplines. A fencer seated in two disciplines SHALL count once; a fencer only queued, a cancelled registration, and an entry the organizer took off the public table SHALL NOT count.
- `club_count`: the number of distinct clubs among those fencers, clubs compared after normalization (case and diacritics folded, whitespace collapsed and trimmed), an empty club counting as none.

In a team discipline the seated fencers SHALL be the live members of its seated teams, as their rosters name them, each with the club and nationality the roster states for that member; a waitlisted team's members, and the members of a team whose entering registration is cancelled or taken off the public table, SHALL NOT count. A member has no account, so a member SHALL count as the same fencer as another entrant where both are bound to the same hemaratings profile, or, where either is bound to none, where their names are equal after the same folding as clubs. Two different profiles are two fencers whatever their names. A fencer seated alone and on a team, or on two teams, SHALL count once.

On an event (`discipline-less-events`), which has no discipline to be seated in, the fencers counted SHALL instead be those listed on its side-event rosters (`public-entrants`, Side events have rosters, the afterparty does not): live registrations holding a place at a seminar or other program item, that the organizer lists publicly (`public-entrants`, The organizer chooses which side events are listed), whose row the organizer has not taken off the public table. A fencer holding places at two such items SHALL count once. Registrations holding only an afterparty, goods or an unlisted item SHALL NOT count. A tournament's figures SHALL NOT include side-event attendees.

An event's entry SHALL also carry `program_meters`: one meter for each seminar, afterparty or other program item the event offers that has a capacity, in the order the items were offered, whether or not its attendees are listed publicly, each stating the item's name, the number of fencers holding a place at it by a live registration whose row the organizer has not taken off the public table, and its capacity. For an item with a roster that is the number its roster lists. An uncapped item and goods SHALL have no meter. A tournament's entry SHALL carry `program_meters` empty.

These are aggregates and name nobody. The fencer and club counts disclose nothing the public rosters do not; a meter of an item without a roster discloses its fill and nothing else. The list SHALL compute them for all its entries together, not with a query per entry.

#### Scenario: A fencer in two disciplines
- **WHEN** a tournament has one fencer seated in both its longsword and its sabre discipline, and two others seated in one each
- **THEN** its entry states three fencers

#### Scenario: A team-only tournament counts its members
- **WHEN** a tournament's only discipline is a team discipline, with one seated team of three members from two clubs and one waitlisted team
- **THEN** its entry states three fencers and two clubs

#### Scenario: A fencer alone and on a team counts once
- **WHEN** a fencer bound to hemaratings profile 7 is seated in the individual discipline and a team roster lists a member bound to profile 7
- **THEN** that fencer counts once

#### Scenario: Clubs compared loosely
- **WHEN** the three fencers name their clubs `Šermířský klub Brno`, `sermirsky klub brno ` and an empty club
- **THEN** the entry states one club

#### Scenario: The queue does not count
- **WHEN** a discipline is full with two fencers waiting
- **THEN** the waiting fencers are not in the entry's fencer count

#### Scenario: An event counts its program
- **WHEN** an event holds three live registrations, two for its seminar and one for the afterparty alone
- **THEN** its entry states two fencers

#### Scenario: A fencer at two program items
- **WHEN** one fencer holds a place at both an event's seminar and its castle tour
- **THEN** they count once

#### Scenario: A tournament ignores its seminar
- **WHEN** a tournament has two fencers seated in its discipline and a third registered for its seminar alone
- **THEN** its entry states two fencers and carries no program meter

#### Scenario: Event meters
- **WHEN** an event offers a seminar of capacity 20 holding 12, an uncapped workshop, an afterparty of capacity 50 holding 30, and a T-shirt of capacity 40
- **THEN** its entry carries two program meters, the seminar's stating 12 of 20 and the afterparty's stating 30 of 50

#### Scenario: Aggregates are not personal
- **WHEN** an anonymous visitor and a registered fencer read the same tournament's entry
- **THEN** the closing date, the fencer count, the club count and the program meters are identical

#### Scenario: Closing date matches the detail
- **WHEN** a tournament with no explicit closing date is listed
- **THEN** its entry's closing date is the tournament's date, the same day its detail states

#### Scenario: An unlisted item is metered but its fencers are not counted
- **WHEN** an event offers a listed seminar of capacity 20 holding 12 and an unlisted dormitory of capacity 30 holding 8 fencers, 3 of whom take nothing else
- **THEN** its entry states twelve fencers, and carries two program meters, 12 of 20 and 8 of 30

#### Scenario: An unlisted item names no acquaintance
- **WHEN** a signed-in fencer's only clubmate at an event holds a place at its unlisted dormitory alone
- **THEN** the entry's `familiar` does not count or name that clubmate

## MODIFIED Requirements

### Requirement: The card lists capacities, not fill
A tournament's card SHALL list its disciplines in their order, each with its name and capacity. The capacity SHALL be counted in fencers for an individual discipline and in teams for a team discipline. It SHALL NOT list the tournament's items.

An event's card (spec `discipline-less-events`) SHALL instead list each publicly listed seminar or other program item (`public-entrants`, The organizer chooses which side events are listed) that has a capacity, in the order the items were offered, each with its name and capacity counted in places. These are the items whose roster a row can lead to, fewer than the event's list entry meters (spec `public-browsing`). An uncapped item, an unlisted item, an afterparty and goods SHALL NOT be listed; an unlisted item has no roster for its row to lead to. An event with no capped program item SHALL list nothing.

Each listed discipline or item SHALL be one row: its name at the left and, at the row's right edge, its capacity as a link to its roster on the public detail (`/t/{slug}/entrants/{discipline}`, `/t/{slug}/entrants/events/{item}`). The row SHALL be a section whose accessory is that link, since Discord sets a section's accessory at its right edge and no spacing in its proportional text could (owner, 2026-12-02). The tournament's date and city stay one line, `6.2.2027 · Praha`.

A count of one SHALL take the singular ("1 team"), and every other count the plural.

#### Scenario: Individual and team disciplines
- **WHEN** a tournament offers longsword with capacity 48 and longsword teams with capacity 8
- **THEN** its card lists "Longsword" with "48 fencers" and "Longsword teams" with "8 teams", in that order

#### Scenario: A tournament's items stay off its card
- **WHEN** a tournament with one discipline also offers a capped seminar and a rental
- **THEN** its card lists the discipline and neither item

#### Scenario: A row is the name left, the capacity linked right
- **WHEN** a tournament offers "Sabre Open" with capacity 24
- **THEN** its card has a row whose text reads "Sabre Open" and whose link, at the row's right, reads "24 fencers" and leads to that discipline's roster

#### Scenario: An event lists capped program items
- **WHEN** an event offers a seminar of capacity 20, an uncapped workshop and an afterparty of capacity 50
- **THEN** its card lists the seminar with "20 places" and nothing else

#### Scenario: An unlisted item stays off the card
- **WHEN** an event offers a listed seminar of capacity 20 and an unlisted dormitory of capacity 30
- **THEN** its card lists the seminar with "20 places" and not the dormitory

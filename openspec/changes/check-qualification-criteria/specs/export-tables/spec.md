## MODIFIED Requirements

### Requirement: A discipline tab states whose ratings are not fetched
A discipline tab, individual or team, SHALL state in its rail card, beside the
ratings refresh, when the ratings it shows were last fetched. It SHALL also
state how many of its fighters are bound to a HEMA Ratings identifier that no
snapshot has asked for the discipline's category (`hr-integration`, A snapshot
records the categories it asked).

These count as missing:

- a fighter bound after the latest snapshot, such as a team member matched or
  typed in since
- every bound fighter of a discipline whose category the latest snapshot did
  not read

Where none is missing, the card SHALL state the moment alone. Where no snapshot
was ever taken, it SHALL say so in place of the moment.

The statement SHALL NOT fetch anything. Fetching stays the refresh's, which an
organizer starts.

A fighter whose fetched page holds no rating in the discipline's category is
not missing. HEMA Ratings was asked and has no rating for them, and the rating
cell stays empty.

#### Scenario: No snapshot yet
- **WHEN** the organizer opens a team tab whose 56 bound fighters have never had a snapshot taken
- **THEN** the card states that ratings have not been fetched yet and that 56 fighters wait for them, beside the refresh

#### Scenario: Members bound after the snapshot
- **WHEN** a snapshot was taken on 10 November and three team members were matched to profiles since
- **THEN** the card states the 10 November fetch and that 3 fighters have no fetched rating

#### Scenario: Everything fetched
- **WHEN** every bound fighter of the tab was in the latest snapshot
- **THEN** the card states only when the ratings were fetched

#### Scenario: Unrated in the category is not missing
- **WHEN** a fighter was in the latest snapshot but holds no sabre rating on HEMA Ratings
- **THEN** the fighter is not counted as missing and their rating cell is empty

#### Scenario: A discipline added after the snapshot
- **WHEN** a rapier discipline with 12 bound fighters is added after a snapshot that read longsword only
- **THEN** the rapier tab states that 12 fighters have no fetched rating, even though each of them was in that snapshot for longsword

## ADDED Requirements

### Requirement: An inactive fencer's rank reads as inactive
Where a fencer's fetched page states a rating in the discipline's category but
no rank, the discipline tab's rank cell SHALL read "neakt." ("inactive" in
English) on the screen. HEMA Ratings withholds the rank of a fencer who has not
competed for 24 months. An empty cell would say the fencer is unrated, which
they are not.

A rating the organizer typed for a fencer with no fetched rating SHALL leave
the rank cell empty, since nothing was fetched to be inactive.

The seeding order SHALL be unaffected, since it orders by rating. The
clipboard copy, the spreadsheet export and the roster print SHALL carry an
empty rank as before.

#### Scenario: Inactive shown
- **WHEN** a fencer's sabre page states a rating of 1471.9 and "Inactive" in place of a rank
- **THEN** the sabre tab's rank cell reads "neakt." and the rating cell reads 1471.9

#### Scenario: Copy carries the empty rank
- **WHEN** the organizer copies that tab
- **THEN** the fencer's rank is empty in the copied rows

#### Scenario: Unrated is still empty
- **WHEN** a fencer's page holds no sabre rating at all
- **THEN** the sabre tab's rating and rank cells are both empty

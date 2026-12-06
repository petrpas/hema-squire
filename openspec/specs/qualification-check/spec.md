# qualification-check Specification

## Purpose
How the console checks each row of an individual discipline against the
HEMA Ratings conditions it states (`qualification-criteria`), using only the
ratings the organizer's full refresh fetched: the judgement, the marking on
the Export discipline tabs and in Fronta, the organizer's per-row acceptance
as a manual edit, and the rail card's counts. The judgement never leaves the
screen: it does not reach a copy, an export or a fencer. Free-text conditions
are stated but never checked.

## Requirements
### Requirement: A row is judged against its discipline's conditions as of now
For every row of an individual discipline whose HEMA Ratings conditions are in
force (`qualification-criteria`), the console SHALL judge whether the row
meets them.

**The figures judged** SHALL be the rating and rank the discipline's tab
states for the row. A rating the organizer has typed (`export-tables`, The
rating is the organizer's to correct) is therefore the one judged. The rank is
always the one HEMA Ratings states.

**A missing figure** SHALL read as follows:

- A fencer with no HEMA Ratings profile, a fencer whose fetched page holds no
  rating in the discipline's category, and a fencer whose profile page no
  longer exists all read as rating 0 and rank infinite. They are amateurs.
- A fencer whose fetched page states a rating in the category but no rank
  reads as rank infinite, with their rating as stated. HEMA Ratings withholds
  the rank of a fencer who has not competed for 24 months.

**A row is waiting**, and SHALL NOT be judged, when its fencer is bound to a
HEMA Ratings profile and no snapshot has yet asked that fencer for the
discipline's category (`hr-integration`, A snapshot records the categories it
asked). Its figures exist and have not been read, and reading them as an
amateur's would pass a strong fencer into a lower tier.

**The judgement** SHALL be one of three: the row meets every condition; the
row fails, with the conditions it fails; or the row is waiting.

The judgement SHALL be made each time the tab is read. Nothing SHALL be stored
or frozen at registration, so a refresh of ratings or a typed rating changes it
at once.

Free-text conditions and team disciplines SHALL NOT be judged.

No registration SHALL be refused, moved, re-priced or mailed because of a
judgement.

#### Scenario: A strong fencer in the lower tier
- **WHEN** Basic states "HEMA Rating below 1400" and a fencer rated 1452.7 is entered in it
- **THEN** the row fails that condition

#### Scenario: No profile reads as an amateur
- **WHEN** a fencer without a HEMA Ratings profile is entered in Basic ("HEMA Rating below 1400") and in Elite ("HEMA Rating at least 1400")
- **THEN** the Basic row meets its condition and the Elite row fails its condition

#### Scenario: An inactive fencer is unranked but keeps the rating
- **WHEN** a fencer whose page states a sabre rating of 1471.9 and no rank is entered in a sabre Basic stating "HEMA Rank outside the top 300" and "HEMA Rating below 1400"
- **THEN** the rank condition is met and the rating condition fails

#### Scenario: A typed rating is the one judged
- **WHEN** the organizer types 1350 over a fetched rating of 1452.7 on a Basic row stating "HEMA Rating below 1400"
- **THEN** the row meets the condition

#### Scenario: Registered after the last refresh
- **WHEN** a fencer bound to a profile registers after the latest snapshot was taken
- **THEN** the row is waiting and is not judged, until a refresh fetches them

#### Scenario: A refresh changes the judgement
- **WHEN** a waiting fencer's refresh brings a rating of 1500 to a Basic row stating "HEMA Rating below 1400"
- **THEN** the row fails the condition on the next read, and the registration itself is unchanged

#### Scenario: Free text is not judged
- **WHEN** a discipline states only the free-text condition "bez medaile na turnaji o 30 a více lidech"
- **THEN** no row of it is judged and none is marked

### Requirement: A failed condition is marked where its figure is shown
On an Export phase discipline tab (`export-tables`), a row that fails a rating
condition SHALL show its rating cell in the alert ink. A row that fails a rank
condition SHALL show its rank cell in the alert ink. A row that fails both
SHALL show both.

The alert ink is the stamp colour applied to the text and never as a fill
(`design-system`). The marked cell's hint SHALL name the conditions it fails,
in the words of the discipline's sentence.

A typed rating that fails SHALL carry both the manual-edit mark and the alert
ink.

A row that meets its conditions, and a waiting row, SHALL NOT be marked.

The queue view (`seating-queue`) SHALL mark the same rows. A failed rating
condition there marks the rating cell. A failed rank condition marks the
fencer's name cell instead, since that view has no rank column, and the hint
names the condition.

#### Scenario: Rating failure marks the rating cell
- **WHEN** a Basic row stating "HEMA Rating below 1400" holds a rating of 1452.7
- **THEN** the rating cell is in the alert ink and its hint reads "HEMA Rating pod 1400"

#### Scenario: Rank failure marks the rank cell
- **WHEN** an Elite row stating "HEMA Rank in the top 300" holds rank 412
- **THEN** the rank cell is in the alert ink and the rating cell is not

#### Scenario: A waiting row is left alone
- **WHEN** a row is waiting for its ratings
- **THEN** neither its rating nor its rank cell is marked

#### Scenario: Marked in the queue view
- **WHEN** the organizer opens Fronta for an Elite discipline whose queued fencer holds rank 412 against "HEMA Rank in the top 300"
- **THEN** that fencer's name cell is in the alert ink, with a hint naming the rank condition

### Requirement: The organizer may accept a marked row
A marked row SHALL offer a control accepting it, on the discipline tab and in
the queue view alike. Accepting SHALL create a rule (`edit-rules`) keyed to
the row and the discipline. It SHALL be recorded in the Export phase whichever
view it was made from, and the Export phase's manual-edits log SHALL show it
with the discipline named, beside the typed ratings.

An accepted row that still fails SHALL read in faded ink with the manual-edit
mark in place of the alert ink. Its hint SHALL state the failed conditions and
that they were accepted.

Removing the acceptance from the manual-edits log SHALL restore the alert ink
wherever the row still fails.

An acceptance SHALL stand across ratings refreshes and changes to the
conditions: it accepts the row in that discipline, not a figure. A substitution
of the row's fencer (`fencer-substitution`) SHALL end it, as it ends a typed
rating, because the acceptance was of the fencer replaced.

#### Scenario: Accepting a marked row
- **WHEN** the organizer accepts the Basic row rated 1452.7
- **THEN** its rating cell reads in faded ink with the manual-edit mark, the manual-edits log holds the acceptance naming Basic, and the row is no longer counted as outside the conditions

#### Scenario: Removing the acceptance
- **WHEN** the organizer removes that acceptance from the manual-edits log
- **THEN** the rating cell is in the alert ink again

#### Scenario: Substitution ends the acceptance
- **WHEN** the accepted fencer's seat is handed to a substitute whose rating also fails the condition
- **THEN** the row is marked in the alert ink, not as accepted

#### Scenario: A row that meets offers nothing to accept
- **WHEN** a row meets its discipline's conditions
- **THEN** no accept control is offered on it

### Requirement: The rail card states the conditions and who misses them
A discipline tab whose discipline holds conditions in force SHALL state the
following in its rail card, beneath the ratings statement:

- the discipline's qualification sentence (`qualification-criteria`)
- how many rows fail and are not accepted, where any do
- how many are accepted, where any are
- that the free-text conditions are not checked, where the discipline holds
  any

The counts SHALL be over the tab's rows as listed, unfiltered by the
active-only switch, the queue included.

The waiting rows are already counted by the ratings statement (`export-tables`,
A discipline tab states whose ratings are not fetched). That statement SHALL
add that the conditions are not checked for them, where the discipline holds
HEMA Ratings conditions.

A tab whose discipline holds no conditions in force SHALL show no such block.

#### Scenario: Counts on the card
- **WHEN** Basic holds 40 rows, of which 3 fail and 1 of those is accepted
- **THEN** the card states "Kvalifikace: HEMA Rating pod 1400", "2 mimo kritéria" and "1 přijato"

#### Scenario: The switch does not move the count
- **WHEN** the organizer switches the tab to active only
- **THEN** the counts on the card are unchanged

#### Scenario: Free text acknowledged as unchecked
- **WHEN** Basic also holds a free-text condition
- **THEN** the card states that free-text conditions are not checked

#### Scenario: Waiting rows named as unchecked
- **WHEN** 3 bound fencers of Basic have not been fetched
- **THEN** the ratings statement counts the 3 and says that the conditions are not checked for them

### Requirement: The judgement stays on the screen
The alert ink, the accepted mark, and the rail card's qualification block are
the screen's.

The clipboard copy, the spreadsheet export and the roster print of a
discipline tab SHALL carry the values they carried before this capability,
with no mark, no judgement and no extra column. These tables are consumed
downstream (`export-tables`).

#### Scenario: Copy carries values only
- **WHEN** the organizer copies a Basic tab holding a marked row
- **THEN** the copied rows are the same as they would be without any conditions


## MODIFIED Requirements

### Requirement: The organizer chooses a variant on the Plan tab
The `plan` tab SHALL present the planner's variants side by side. Each states, per
discipline, k and the pool sizes.
- **With a schedule planned,** each variant also states:
  - per day, the last end time;
  - per segment with items, its planned start and length, its slack, and its
    shortfall or surplus against "Rezerva úseku";
  - the slack deviation;
  - idle time between segments, where a window leaves some;
  - the exclusion-set load;
  - the bracket collisions;
  - the reserve pistes it uses, each with its segment.
- **A discipline that takes over** states its source in place of k.

**The default.** The first variant SHALL be marked as the default.

**Choosing.** Choosing a variant makes it the working version. Each variant carries its
own choice in the work. Asking for variants is an action of the tab's operations panel
(`floor-console`, A tab's operations stand in a panel on the right).

**When there are none.** Where the planner returns no variant, the tab SHALL show the
planner's explanation in place of the variants.

**Without a schedule.** With "Plánovat rozvrh" off, the tab SHALL show none of the
following:
- the sensitivity;
- the "Obsazení" section;
- place pins.

#### Scenario: Choosing a variant
- **WHEN** the organizer chooses the second variant
- **THEN** it becomes the working version, and the `schedule` tab draws it

#### Scenario: Choosing pool counts only
- **WHEN** "Plánovat rozvrh" is off and the organizer chooses a variant
- **THEN** it becomes the working version, stating k and pool sizes per discipline, with no times

#### Scenario: Slack is stated per segment
- **WHEN** a variant plans Eliminace SA at 4 h on 3 h 50 of content
- **THEN** the variant states Eliminace SA with 10 minutes of slack, 13 short of the target

### Requirement: Decisions are pinned and unpinned
The organizer SHALL be able to pin these decisions:
- a discipline's k;
- with a schedule planned, an activity's piste and start, within a segment that lists
  its item.

The order of a day's work is not pinned. It is the skeleton's (`floor-day-skeleton`).

Each pin is listed with what it fixes and can be removed.

**Pins from gates.** Gates elsewhere in the floor add pins of their own. For example,
closing a discipline's check-in pins its N (`floor-checkin`), and announcing a draw pins
its pools (`floor-pools`). A pin a gate added SHALL be marked with its gate. It can only
be removed by reopening that gate.

**Existing day pins.** A day pin stored before the rework of floor Setup SHALL become
the discipline's listing in that day's skeleton, and the pin is removed.

**Existing sequence pins.** A sequence pin stored before this change SHALL become that
day's segment order (`floor-setup`, Days are the tournament's working windows), and
the pin is removed.

#### Scenario: A pinned k holds
- **WHEN** the organizer pins Longsword Open to k = 4 and asks for variants
- **THEN** every variant gives Longsword Open four pools

#### Scenario: A gate's pin is not removed from the Plan tab
- **WHEN** a pin was added by closing Sabre's check-in
- **THEN** the Plan tab lists it as the check-in gate's, and offers to reopen check-in instead of a remove control

#### Scenario: No sequence pin is offered
- **WHEN** the organizer opens the pin form on the `plan` tab
- **THEN** it offers a k pin and a place pin, and no sequence of disciplines

### Requirement: Publishing is a gate with its obstacles listed
The `plan` tab SHALL offer "Publikovat plán" only for the working version.

**Obstacles.** Before confirming, it SHALL list what prevents publication, in the manner
of the office `PUBLISH` tab:
- a discipline without a format;
- with a schedule planned:
  - what the skeleton names incomplete (`floor-day-skeleton`): an item listed in no
    segment, or an item listed only before what it follows;
  - an exclusion-set shortage.

Publication SHALL be refused while an obstacle stands.

**After publication.** Once published, the floor console's default tab becomes `today`.

#### Scenario: An obstacle blocks publication
- **WHEN** the working version has an exclusion-set shortage in Longsword Open
- **THEN** "Publikovat plán" lists the shortage, and publication is refused

#### Scenario: An unlisted item blocks publication
- **WHEN** Rapier's finals are listed in no segment
- **THEN** "Publikovat plán" lists "Rapier — finále" as unlisted, and publication is refused

### Requirement: Re-planning is asked for and never automatic
The floor console SHALL never change the working or published plan on its own.

**What starts it.** "Přeplánovat" SHALL build a new working version from the current
state. It is an action of the `plan` tab's operations panel. The current state is:
- the existing pins;
- every activity that has started, frozen where it stands;
- every segment that has started, frozen at its start;
- Setup as it now stands, skeleton included.

Reserve pistes follow the same rule as in a first plan (`floor-planner`). A piste that
no segment lists stays free. To bring it into a plan, the organizer lists it in a
segment in Setup and re-plans.

**Showing it.** The new version is shown with its difference against the published
version. It reaches the floor only when published.

**Slip.** Slip between the published plan and the activities' actual progress SHALL be
shown on the `schedule` tab once activities report progress (`floor-pools`,
`floor-bracket`).

#### Scenario: Re-planning freezes the past
- **WHEN** the organizer re-plans at 11:00
- **THEN** every activity that started before 11:00 keeps its piste and start in the new working version, and so does the start of its segment

#### Scenario: A free piste joins by Setup
- **WHEN** piste 6 is listed by no segment, and the organizer lists it as regular in Eliminace SA and re-plans
- **THEN** the new working version may place Eliminace SA's remaining activities on piste 6

### Requirement: Rozvrh draws piste × time
With a schedule planned, the `schedule` tab ("Rozvrh") SHALL draw the plan for one
chosen day as piste × time. It is the whole of the tab's work, at the full width, with
no operations panel.

**What is drawn.**
- **The version.** It draws the published version where there is one, otherwise the
  working version.
- **The other version.** Where both exist, a choice at the head of the work switches to
  the working version, with its changes marked against the published one.
- **The day.** Where the plan spans more than one day, a choice of day stands at the
  head of the work, and the first day is chosen until another is.
- **Each activity.** Each activity is labelled with its discipline and pool number or
  round.
- **Segments.** A band above the grid names each segment and spans its planned time. A
  split segment names its lanes beside their pistes.
- **Ceremonies.** A segment without items is drawn across every piste row, with its
  name.
- **Slack and idle time.** Planned slack is drawn as an empty, outlined span at the
  segment's end, labelled "rezerva". Idle time between segments is labelled "volno".

**Until a plan exists.** The tab states in one line that no plan has been made.

**Time and pistes.** Times are wall-clock times in the tournament's timezone. The tab
draws every piste that a segment of that day lists. Pistes used only as reserve that
day are marked as reserve.

**Fresh on arrival.** The tab SHALL read the plan again each time it is opened, so a
version chosen or published on `plan` is what it draws.

**Drawing.** The grid SHALL be static markup, with no animation, and SHALL obey the
`design-system` prohibitions. An activity whose times do not fall on the grid's columns
is placed on whole columns, its start rounded down and its end up.

#### Scenario: The tab shows the day chosen
- **WHEN** the organizer chooses Sunday on the `schedule` tab
- **THEN** only Sunday's activities and segments are drawn, on the pistes Sunday's segments list

#### Scenario: A published plan is drawn on arrival
- **WHEN** the organizer publishes on `plan` and then follows the rail to `schedule`
- **THEN** the published version is drawn, and no operations panel stands beside it

#### Scenario: A ceremony spans the pistes
- **WHEN** Vyhlášení šavle is planned 15:40–16:25
- **THEN** a span named Vyhlášení šavle crosses every piste row from 15:40 to 16:25

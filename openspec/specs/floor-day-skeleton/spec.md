# floor-day-skeleton Specification

## Purpose
TBD - created by archiving change add-day-skeleton. Update Purpose after archive.
## Requirements
### Requirement: A day is an ordered sequence of segments
With "Plánovat rozvrh" on, each day SHALL hold its skeleton: an ordered sequence of
segments (úseky).

**What a segment carries:**
- **A name,** typed by the organizer, such as "Zahájení", "Skupiny", "Oběd" or
  "Vyhlášení šavle".
- **A duration,** either:
  - fixed ("pevně 1 h"); or
  - a range with a minimum, a maximum, or both. A missing minimum is zero. A missing
    maximum is bounded only by the day's end.
- **A window, optional:** an earliest start and a latest end. The whole segment SHALL
  lie inside it. "Oběd 1 h kdekoli mezi 11:00 a 16:00" is a fixed hour with the window
  11:00–16:00.
- **Pistes,** regular and reserve, unless the segment is split into lanes (A segment
  may split into parallel lanes).
- **Items,** zero or more (Items are listed in segments, and the last listing is the
  deadline).

**Segments without items.** A segment without items is a ceremony or a break. No
fencing runs in it. It takes no pistes.

**Order.** The segments of a day SHALL run one after another, in the order the
organizer gives. The planner SHALL NOT reorder them. A window constrains a segment
within the order. It never moves the segment.

**Time between segments.** A segment starts when the one before it ends, or at its
window's earliest start if that is later. The time between is idle, and the plan
states it as such.

**The day's frame.** The first segment starts no earlier than the day's start. The last
segment SHALL end no later than the day's end, which is a hard ceiling (owner decision
2026-11-21: venue rental).

#### Scenario: A window holds lunch
- **WHEN** Oběd is fixed at 1 h with the window 11:00–16:00, and the segment before it ends at 12:40
- **THEN** Oběd runs 12:40–13:40

#### Scenario: A window leaves idle time
- **WHEN** Oběd has the window 11:00–16:00, and the segment before it ends at 10:30
- **THEN** Oběd starts at 11:00, and the plan states 30 minutes idle before it

#### Scenario: Order is not changed
- **WHEN** Vyhlášení šavle is listed after Eliminace LS
- **THEN** every variant places Vyhlášení šavle after Eliminace LS, even where the other order would end the day sooner

### Requirement: A segment may split into parallel lanes
A segment SHALL be either undivided or split into two or more lanes (dráhy). Lanes run
side by side and start together.

**What a lane carries:**
- a name;
- its pistes, regular and reserve;
- its items.

The segment keeps its duration and its window. A lane has neither.

**One level.** A lane SHALL NOT split further, and SHALL NOT hold a sequence of its own.

**Disjoint pistes.** No piste SHALL belong to two lanes of one segment, as regular or
as reserve.

**Ending.** A split segment's content ends when its longest lane's content ends. A
shorter lane's pistes stand idle until the segment ends.

#### Scenario: A lane per weapon
- **WHEN** Eliminace is split into "Šavle" on pistes A–D with Sabre elimination and finals, and "Dlouhý meč" on E–F with Longsword pools
- **THEN** Sabre's bouts are placed only on A–D, Longsword's pools only on E–F, and the segment ends when the later of the two ends plus its slack

#### Scenario: Overlapping lanes are refused
- **WHEN** the organizer saves a segment whose two lanes both list piste E
- **THEN** the save is refused, naming piste E and both lanes

### Requirement: Items are listed in segments, and the last listing is the deadline
Each discipline with a format SHALL have these items:
- **Skupiny:** its pools. A discipline that takes over another's pools has none.
- **Eliminace:** every elimination round before the final.
- **Finále:** the final, and the third-place bout where the format has one.

**Listing.** An item MAY be listed in any number of segments or lanes, on any day.

**The deadline rule.** An item MAY run in every segment or lane that lists it. It
SHALL end within the last segment, in day and skeleton order, that lists it. No
marker states this. The position of the last listing is the deadline.

**Optional placement.** Before its last listing, an item takes only time the segment
already has: its minimum, or the end of what must finish there. It never lengthens the
segment. What does not fit carries over to the next segment that lists the item.

**No straddling.** Every activity SHALL start and end within one segment.

**Days.** A discipline is held on every day whose skeleton lists one of its items.

#### Scenario: Pools spread over two segments
- **WHEN** Longsword pools are listed in Skupiny and in Eliminace SA, and Skupiny has room for three of its five pools
- **THEN** three pools run in Skupiny, the other two in Eliminace SA, and none crosses into Oběd

#### Scenario: Optional pools do not lengthen a segment
- **WHEN** Skupiny is 2–3 h, Sabre's pools end after 1 h 40, and Longsword pools are also listed in a later segment
- **THEN** Skupiny ends at its 2 h minimum plus its slack, with as many Longsword pools as fit in that time

#### Scenario: Finals on another day
- **WHEN** Sabre's pools and elimination are listed on Saturday and its finals in Sunday's last segment
- **THEN** Sabre's final and third-place bout are placed on Sunday, and Sabre is held on both days

### Requirement: A day's default skeleton follows its frame
A day that has no stored skeleton SHALL be offered a default, in this order:

| Segment | Length | Items |
|---|---|---|
| Kontrola zbraní a registrace | fixed 45 min, or 60 min where more than 40 persons fence that day | none |
| Zahájení turnaje | fixed 30 min | none |
| Skupiny | no bounds | every discipline's pools |
| Oběd | fixed 60 min, window 11:00–16:00 | none |
| Eliminace a finále | no bounds | every discipline's elimination and finals |
| Vyhlášení | fixed 30 min | none |
| Závěr turnaje | fixed 30 min | none |

Every piste is regular in each segment with items.

**Weapon check by headcount.** "Kontrola zbraní a registrace" SHALL be fixed at 45 minutes
where at most 40 persons fence that day, and at 60 minutes where more do (owner decision
2026-11-28: weapon check is the notorious slow start of the day). "Zahájení turnaje"
follows it at 30 minutes, and late checks are finished during it. The plan does not model
that overlap.
- **Who fences that day:** the persons of the disciplines whose items the offered day
  ticks. They are the disciplines' entrants on the floor roster and a team discipline's
  team members, without withdrawn entries. Each person is counted once, however many
  disciplines they enter, as check-in ticks them.
- **A day offered without items** counts nobody, so it is offered 45 minutes.
- **When it is counted:** when the default is offered. Once a skeleton is stored, its
  length is the organizer's and no later entry or withdrawal changes it.

**Several days.** On a multi-day tournament every day without a stored skeleton is
offered the same frame. Items are ticked only where no day has a stored skeleton, and
then on the first day only. Elsewhere, Skupiny and Eliminace a finále are offered with
no items until the organizer ticks some. A default never moves a deadline away from a
stored day.

**An offer.** The offer is a default to edit and save, not a stored skeleton. It is
stored when variants are first asked for.

**What it never touches.** A stored skeleton SHALL NOT be replaced by the default.

#### Scenario: The default skeleton
- **WHEN** a one-day tournament with pistes A–D opens the Plan tab with no skeleton stored
- **THEN** the seven segments are offered in order, Skupiny holding every discipline's pools and Eliminace a finále every elimination and finals, on A–D

#### Scenario: Several days start from the first
- **WHEN** a two-day tournament with no skeleton stored opens the Plan tab
- **THEN** both days are offered the seven segments, and only Saturday's Skupiny and Eliminace a finále have items ticked

#### Scenario: A stored skeleton is kept
- **WHEN** Saturday has a stored skeleton and Sunday has none
- **THEN** Saturday shows its stored segments, and Sunday is offered the seven segments with no items ticked

#### Scenario: A small day checks in 45 minutes
- **WHEN** a one-day tournament with 38 persons on its floor roster opens the Plan tab with no skeleton stored
- **THEN** "Kontrola zbraní a registrace" is offered fixed at 45 minutes, followed by "Zahájení turnaje" at 30

#### Scenario: A large day checks in 60 minutes
- **WHEN** a one-day tournament with 41 persons on its floor roster opens the Plan tab with no skeleton stored
- **THEN** "Kontrola zbraní a registrace" is offered fixed at 60 minutes

#### Scenario: A person in two disciplines is counted once
- **WHEN** 30 persons fence Longsword and 15 fence Sabre, 6 of them both
- **THEN** the day counts 39 persons and is offered 45 minutes

#### Scenario: The later days of a fresh tournament
- **WHEN** a two-day tournament with 60 persons and no skeleton stored opens the Plan tab
- **THEN** Saturday, whose items are ticked, is offered 60 minutes, and Sunday, offered with no items, 45 minutes

#### Scenario: A stored length is kept
- **WHEN** Saturday's skeleton was stored with "Kontrola zbraní a registrace" at 45 minutes, and the roster has since grown to 50 persons
- **THEN** the Plan tab still shows 45 minutes

### Requirement: The skeleton is validated where it is saved
The skeleton SHALL be saved from the Plan tab (`floor-plan`, The skeleton is edited on
the Plan tab). Saving a day's skeleton SHALL be refused, with the reason stated at the
field, for:
- a segment whose fixed duration or minimum is not a positive whole number of minutes,
  or whose minimum exceeds its maximum;
- a window whose earliest start is not before its latest end, or that lies outside
  the day;
- a window shorter than the segment's fixed duration or minimum;
- a segment with neither items nor pistes whose duration has neither a fixed value nor
  a minimum;
- a segment with items but without a regular piste in it or in each of its lanes;
- lanes that share a piste;
- a lane in a segment with a single lane.

**A fencing segment with nothing ticked yet.** A segment with pistes but no items is
kept with its pistes and takes only its minimum, zero where it has none. It is not a
ceremony, and needs no length.

**What is incomplete.** Each of the following SHALL be incomplete:
- a discipline item listed in no segment;
- an item whose last listing comes before the first listing of the item it follows.
  Eliminace follows Skupiny, or the source's Skupiny for a discipline that takes over,
  and Finále follows Eliminace;
- a lane with items but no regular piste.

**Where incompleteness counts.** It counts for the `plan` badge, not the `setup`
badge. The Plan tab names each incomplete point in Kostra's context box and marks the
segment it concerns on the timeline. Asking for variants and publishing are refused
while one stands.

#### Scenario: An item never listed
- **WHEN** Rapier's finals are listed in no segment
- **THEN** the `plan` tab carries a badge, the `setup` tab does not, and Kostra's context box names "Rapier — finále"

#### Scenario: An elimination before its pools
- **WHEN** Sabre's elimination is listed only in a segment that precedes every segment listing Sabre's pools
- **THEN** the Plan tab names Sabre's elimination as unable to follow its pools, and asking for variants is refused


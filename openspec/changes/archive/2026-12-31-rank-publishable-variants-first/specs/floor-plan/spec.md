## MODIFIED Requirements

### Requirement: The organizer chooses a variant on the Plan tab
The `plan` tab SHALL present the planner's variants, each in its tab after Kostra (A
variant is drawn on the skeleton's timeline). Each states, per discipline, k and the
pool sizes.
- **With a schedule planned,** each variant also states:
  - per day, the last end time;
  - per segment, its planned start and end. A segment with items also states its
    slack and its shortfall or surplus against "Rezerva úseku";
  - the slack deviation;
  - idle time between segments, where a window leaves some;
  - the exclusion-set load;
  - the bracket collisions;
  - the reserve pistes it uses, each with its segment.
- **A discipline that takes over** states its source in place of k.

**The default.** The first variant SHALL be marked as the default, unless it has a shortage
(`floor-planner`). Variants with a shortage come last, so then none can be published, and
none is marked.

**A variant that cannot be published.** A variant with a shortage SHALL say on its tab
"nejde publikovat". It can still be chosen as the working version.

**Choosing.** Choosing a variant makes it the working version. It is done by the shown
variant's button, "Zvolit jako pracovní", at the head of the tab row (Publishing is a
gate with its obstacles listed).

**When there are none.** Where the planner returns no variant, the tab SHALL show the
planner's explanation in place of the variant tabs. A segment that overruns its fixed length
reads with that length and the minutes it needs: "Eliminace SB má pevnou délku 30 min,
potřebuje 130 min."

**Without a schedule.** With "Plánovat rozvrh" off, the tab SHALL show none of the
following:
- Kostra and the timeline;
- the sensitivity;
- the "Obsazení" section;
- place pins.

Variants then list k and pool sizes per discipline, with no segments.

#### Scenario: Choosing a variant
- **WHEN** the organizer opens the tab of the second variant and chooses it
- **THEN** it becomes the working version, its tab carries the stamp "pracovní", and the `schedule` tab draws it

#### Scenario: Choosing pool counts only
- **WHEN** "Plánovat rozvrh" is off and the organizer chooses a variant
- **THEN** it becomes the working version, stating k and pool sizes per discipline, with no times

#### Scenario: Slack is stated per segment
- **WHEN** a variant plans Eliminace SA at 4 h on 3 h 50 of content
- **THEN** Eliminace SA's lane ends in 10 minutes of slack, and its figures state 13 short of the target

#### Scenario: A fixed length too short
- **WHEN** no variant exists because Eliminace SB is fixed at 30 minutes and needs 130
- **THEN** the tab reads "Eliminace SB má pevnou délku 30 min, potřebuje 130 min." and does not mention a maximum

#### Scenario: The default can be published
- **WHEN** the planner returns a variant ending at 19:23 without a shortage and one ending at 18:48 with one
- **THEN** the variant ending at 19:23 is Varianta 1 and marked "výchozí", and the other is Varianta 2 and reads "nejde publikovat"

#### Scenario: No variant can be published
- **WHEN** every variant has a shortage
- **THEN** each tab reads "nejde publikovat", and none is marked "výchozí"

### Requirement: A variant is drawn on the skeleton's timeline
After variants are asked for, each variant SHALL be a tab after Kostra: "Varianta 1",
"Varianta 2", and so on, in the planner's order. The first is marked "výchozí" where it
can be published (The organizer chooses a variant on the Plan tab). Each tab states under
its label each day's end and each discipline's k. The working version's tab carries the
stamp "pracovní".

**The working version stays.** Where the working version is none of the variants asked
for, it keeps a tab of its own, "Pracovní", after the variants, until another variant
is chosen.

**The timeline.** A variant's tab draws the same timeline at the variant's planned times:
- each lane holds a block per discipline and item, naming the discipline, its pistes,
  the item with its count, its bouts and its times;
- **an item split across segments** states its count as "N ze M": in pools the pools
  here of the discipline's pools, in an elimination its rounds here of its rounds. Its
  blocks are marked alike and point to the segment holding the rest. Selecting one
  marks the others;
- **slack:** where a lane ends before its segment, the rest is drawn as slack with its
  minutes;
- **idle time** before a segment, where a window leaves some, is drawn and stated in
  minutes;
- the day's end stands after the last segment.

**The detail is read only** (A segment's detail).

**The context box** (The variant's context box).

**Stale variants.** After the skeleton is edited, the variant tabs SHALL stay, marked in
words as computed from an earlier skeleton, with the time it was stored. Their choice
stays available. The mark clears when variants are asked for again.

#### Scenario: Pools split between two segments
- **WHEN** a variant places three of Sabre Open's six pools in Skupiny and three in Eliminace
- **THEN** both blocks read "skupiny 3 ze 6", the first points to Eliminace and the second to Skupiny, and selecting either marks both

#### Scenario: An edit marks the variants stale
- **WHEN** the organizer changes Vyhlášení to 45 minutes after asking for variants
- **THEN** the variant tabs stay, marked as computed from an earlier skeleton, until variants are asked for again

### Requirement: Publishing is a gate with its obstacles listed
A variant's tab SHALL carry one button at the head of the tab row, whose face follows
the shown variant (owner, 2026-11-22):
- **Not the working version:** "Zvolit jako pracovní".
- **The working version, differing from the published one or with none published:**
  "Publikovat plán".
- **The working version, the same as the published one:** "Publikováno", with the
  version number, and no action.

So the plan published is always the one shown. Kostra's tab carries no such button.

**Obstacles.** Before confirming publication, it SHALL list what prevents publication,
in the manner of the office `PUBLISH` tab:
- a discipline without a format;
- with a schedule planned:
  - what the skeleton names incomplete (`floor-day-skeleton`): an item listed in no
    segment, or an item listed only before what it follows;
  - an exclusion-set shortage, naming the pair of disciplines. It is counted by the
    planner's rule (`floor-planner`), so a variant is refused for it if and only if its
    tab reads "nejde publikovat".

Publication SHALL be refused while an obstacle stands.

**After publication.** Once published, the floor console's default tab becomes `today`.

#### Scenario: The button follows the variant
- **WHEN** Varianta 1 is the working version and unpublished, and the organizer switches from Varianta 2's tab to Varianta 1's
- **THEN** the button reads "Zvolit jako pracovní" on Varianta 2 and "Publikovat plán" on Varianta 1

#### Scenario: An obstacle blocks publication
- **WHEN** the working version has an exclusion-set shortage in Longsword Open
- **THEN** "Publikovat plán" lists the shortage, and publication is refused

#### Scenario: An unlisted item blocks publication
- **WHEN** Rapier's finals are listed in no segment
- **THEN** "Publikovat plán" lists "Rapier — finále" as unlisted, and publication is refused

# floor-plan Specification

## Purpose
TBD - created by archiving change add-floor-planner. Update Purpose after archive.

## Requirements

### Requirement: A plan is a stored version
A tournament's plan SHALL be stored as versions. Each version records:
- its activities: discipline, kind, pool number or round, piste, start, end;
- its metrics;
- the moment it was made, and by whom.

**How versions relate.** A tournament SHALL have at most one working version and at most
one published version. Publishing makes the working version the published one.

**Old versions.** Earlier published versions SHALL be kept, read-only, as history.

#### Scenario: Publishing replaces the published version
- **WHEN** the organizer publishes a working version while version 3 is published
- **THEN** the new version is published, and version 3 is kept as history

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

### Requirement: Decisions are pinned and unpinned
The organizer SHALL be able to pin these decisions:
- a discipline's k;
- with a schedule planned, an activity's piste and start, within a segment that lists
  its item.

The order of a day's work is not pinned. It is the skeleton's (`floor-day-skeleton`).

**Where a k is pinned.** With a schedule planned, a discipline's k SHALL be pinned on
the Kostra tab, in its context box (Kostra's context box checks the skeleton), and
nowhere else (owner, 2026-11-22). It is a constraint before planning, as the skeleton
is, and it is part of Kostra's draft:
- changing it makes the draft differ from what is stored;
- "Uložit kostru" and "Navrhnout varianty" store it together with every day's skeleton;
- where the save is refused, neither the skeleton nor the pin is stored.

Without a schedule there is no Kostra tab, and the k is pinned in the variant's context
box, stored at once: a row per discipline with the same "Počet skupin" choice as in
Kostra, and no separate choice of discipline.

**What the organizer reads.** The UI SHALL call pins "pevná omezení plánovače" (owner,
2026-11-22), never "piny" or "připnout": the box listing them is titled "Pevná omezení
plánovače", a pinned k reads as a fixed pool count, and a variant the planner cannot
make names the "pevné omezení" that prevents it.

**Place pins** are not set by hand. They come from gates.

Each pin is listed with what it fixes. A pin set by hand can be removed where it is set.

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

#### Scenario: A k pinned in Kostra waits for the save
- **WHEN** the organizer sets Longsword Open's pool count to 4 in Kostra and leaves the tab
- **THEN** the leave dialog is shown, and Longsword Open's k is pinned only if the organizer chooses "uložit a odejít"

#### Scenario: A refused save stores no pin
- **WHEN** the organizer sets Longsword Open's pool count to 4, gives Oběd a window outside the day, and asks for variants
- **THEN** nothing is stored: neither the skeleton nor the pin

#### Scenario: No sequence pin is offered
- **WHEN** the organizer fixes planner constraints on the `plan` tab
- **THEN** a discipline's pool count can be fixed, and no sequence of disciplines and no place

#### Scenario: No k is pinned on a variant with a schedule
- **WHEN** "Plánovat rozvrh" is on and the organizer opens a variant tab
- **THEN** neither its segment detail nor its context box offers to pin or unpin a k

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

### Requirement: The working plan is compared with the published one
Where both a working and a published version exist, the floor console SHALL state their
difference:
- activities moved (to another piste or start), with the old and new placement;
- activities added;
- activities removed.

The `schedule` tab, showing the working version, SHALL mark the moved, added and removed activities without colour
beyond the design tokens. When a schedule hangs printed on the wall, "what changed
since the version on the wall" is the output that matters most.

**Not listed on Plan.** The `plan` tab SHALL NOT list the difference (owner,
2026-11-22): a list of activity moves did not serve, and Rozvrh is where the difference
is seen. The difference stays in the plan's state for Rozvrh.

#### Scenario: A moved pool is stated
- **WHEN** re-planning moves Sabre pool 3 from piste 2 at 10:40 to piste 5 at 10:20
- **THEN** the difference holds that pool with both placements, and the `plan` tab lists no difference

#### Scenario: The change is marked on Rozvrh
- **WHEN** the organizer opens `schedule` and switches it to the working version after that re-plan
- **THEN** Sabre pool 3 is drawn on piste 5 marked as moved, and its old placement is marked as removed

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

**Showing it.** The new version is shown on Rozvrh with its difference against the
published version. It reaches the floor only when published.

#### Scenario: Re-planning freezes the past
- **WHEN** the organizer re-plans at 11:00
- **THEN** every activity that started before 11:00 keeps its piste and start in the new working version, and so does the start of its segment

#### Scenario: A free piste joins by Setup
- **WHEN** piste 6 is listed by no segment, and the organizer lists it as regular in Eliminace SA and re-plans
- **THEN** the new working version may place Eliminace SA's remaining activities on piste 6

### Requirement: The plan's preferences are edited on the Plan tab
The `plan` tab SHALL hold the plan's preferences behind "Preference" at the head of the
tab row, in a dialog with one save:

| Kind | Preference | Default |
|---|---|---|
| preference | pool size: "větší skupiny" or "menší skupiny" | větší skupiny |
| preference | draw weight of club separation | 10 |
| preference | draw weight of nationality spread | 3 |

Each preference's kind is stated beside it in words, as in floor Setup.

**What a change does.** The pool-size preference orders the variants
(`floor-planner`). Changing it re-orders them the next time variants are asked for, and
never changes the working or published version by itself. The draw weights are read by
the draw (`floor-draw`). A draw already announced keeps the weights it was drawn with.

**Where else they are edited.** No other tab offers a field for them.

#### Scenario: The preference re-orders the variants
- **WHEN** the organizer switches the preference to "menší skupiny" and asks for variants
- **THEN** the variant with smaller pools comes first among otherwise equal variants, and the working version is unchanged

#### Scenario: Weights are not on the pools tab
- **WHEN** the organizer opens the `pools` tab
- **THEN** it offers no field for a draw weight, and the draw uses the weights saved on the `plan` tab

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

### Requirement: The Plan tab's work is a row of tabs over one day's timeline
With a schedule planned, the `plan` tab's work SHALL be:
1. **A row of tabs.** "Kostra" first, then one tab per variant (A variant is drawn on
   the skeleton's timeline).
2. **The day.** A switcher of the tournament's days, in date order, and that day's
   timeline (The day is drawn as a timeline).
3. **Under the timeline,** side by side: the selected segment's detail, at most as wide
   as three lane cards, and a context box taking the rest, whose content follows the tab.

**Days.** The switcher offers the days floor Setup states, and nothing to add or remove
one (owner, 2026-11-22: the organizer knows the days ahead and does not change them
here). The first day is shown until another is chosen. The chosen day and the selected
segment are kept when the organizer switches between Kostra and a variant.

**The Kostra tab** states under its label whether the skeleton is a draft ("koncept ·
neuloženo") or stored ("uloženo" with the time). Before any variant has been asked for,
the place of the variant tabs says in one line that there are none yet.

**The tab row's actions.** The plan's preferences, "Uložit kostru", "Navrhnout varianty"
(later "Navrhnout znovu") with the line "uloží kostru a navrhne varianty", and on a variant tab
its choose-or-publish button (Publishing is a gate with its obstacles listed) stand at
the head of the tab row, not in an operations panel (`floor-console`).

**A narrow screen.** Below the canonical breakpoint (`responsive-layout`), the timeline
scrolls sideways, and the detail and the context box stand under it, the detail first.

#### Scenario: Before the first ask
- **WHEN** the organizer opens `plan` on a tournament with no variants asked for
- **THEN** the Kostra tab is shown, marked "koncept · neuloženo", and the place of the variant tabs says that there are no variants yet

#### Scenario: The day and the segment are kept
- **WHEN** the organizer selects Skupiny on Sunday in Kostra and opens Varianta 2
- **THEN** Varianta 2 shows Sunday with Skupiny selected

### Requirement: The day is drawn as a timeline
The day SHALL be drawn with time running left to right, from the day's start to its end,
with an hour scale.

**Segments.** Each segment is a column, in the skeleton's order, headed by its number
and name. A fencing segment is drawn as its lanes, one row each, in order. A segment
with neither items nor pistes is one block across every row, and states its length.
Where it is too narrow for its name, the name is written vertically.

**Windows.** A segment's window is drawn under the scale as a bracket from its earliest
start to its latest end, labelled with the segment and the times.

**Selecting.** Clicking a segment selects it, marks it on the timeline and shows its
detail (A segment's detail). One segment is selected at a time; the first is selected
until another is chosen.

**Colours.** Each discipline is drawn in a pastel pair of the design tokens, assigned in
the order of the disciplines, with a legend. A block also names its discipline in words,
so no colour carries meaning alone. Blocks spanning several disciplines, such as finals
on one piste, are drawn on paper with each discipline named in a small label of its
pair.

**Drawing.** The timeline SHALL be static markup and obeys the `design-system`
prohibitions.

#### Scenario: A lunch window is drawn
- **WHEN** Oběd has the window 11:00–14:00
- **THEN** a bracket under the scale runs from 11:00 to 14:00, labelled "oběd 11–14"

### Requirement: The skeleton is edited on the Kostra tab
The Kostra tab SHALL hold the tournament's skeleton (`floor-day-skeleton`). No other tab
offers a field for it.

**On the timeline.** Each lane block names its lane, its disciplines, its items and its
pistes. A segment can be dragged to another place in the order; a mark between two
segments inserts a new one there; a "+" after the last adds one at the end; an empty
row under a segment's lanes adds a lane.

**In the detail.** The selected segment's detail edits:
- **its name;**
- **its length,** one of: "pevná" with minutes; "od–do" with a minimum, a maximum or
  both; "určí plánovač", which is a range with neither;
- **its window,** earliest start and latest end, each optional;
- **its lanes,** each a card with:
  - its name, and a control to remove it;
  - each piste as a button that cycles "ne" → "běžně" → "rezerva" → "ne", each state
    drawn differently and named in the button's accessible name;
  - its disciplines, each with three toggles: skupiny, eliminace, finále. A discipline
    that takes over another's pools offers no skupiny. "+ disciplína" adds a discipline
    to the lane;
- **"Přidat dráhu",** which splits the segment or adds a lane.

**A ceremony's half hour.** A new segment is a ceremony of a fixed 30 minutes. A fixed length
of 30 minutes SHALL give way to "určí plánovač" when the segment gets its first piste or
item. Any other entered length stays. A segment that loses its last piste and item, and has
neither a fixed length, a minimum nor a maximum, SHALL be fixed at 30 minutes again.

The detail also moves the segment earlier or later and removes it. These do what
dragging does, and work from the keyboard.

**Kostra draws the skeleton, not the day.** Kostra SHALL NOT simulate how the day runs
(owner, 2026-11-22):
- a segment with a window stands in its window: centred where the window is wider than
  its determined length, else from its earliest start, or ending at its latest end
  where it has only that;
- the segments between two such segments, or between one and the day's start or end,
  fill that gap in order;
- a segment of determined length (fixed, or a maximum) takes that length, the part of a
  range beyond its minimum drawn lighter;
- a segment the planner sizes (no fixed length and no maximum) shares what the gap has
  left, and is never drawn shorter than 30 minutes or its minimum.

Each segment's head states its entered length, not a time. Where entered lengths do not
fit a gap, the blocks overrun it as entered; the planner, not Kostra, settles the times.

**A draft until saved.** Edits are a draft. It is stored two ways (owner, 2026-11-22):
- **"Uložit kostru"** at the head of the tab row stores every day's skeleton and plans
  nothing. It is offered only while there is a draft. The variants shown are then marked
  stale.
- **"Navrhnout varianty"** SHALL save every day's skeleton first, then plan from what was
  saved.
- **Refused.** Where either save is refused, nothing is stored and nothing is planned.
  Each reason is stated at its field in the detail, marks its segment on the timeline,
  and marks the day that holds it. This holds for every refusal, an empty name and a
  length out of range included. The reason says what is wrong with the value.
- **Leaving.** Leaving the tab with a draft unsaved is confirmed, as in floor Setup. The
  dialog offers "uložit a odejít" beside discarding: it saves, and leaves only where the
  save is stored.
- **Refused while leaving.** The dialog SHALL stay open, say that the skeleton was not
  saved, and list each reason, naming its segment where it concerns one. It offers
  "opravit" and "zahodit a odejít". "Opravit" closes the dialog and opens the Kostra tab
  at the first segment with a reason, by day and then by order.
- **Failed while leaving.** Where the save fails without a reason at a field, the dialog
  SHALL stay open, say that saving failed, and offer the same choices again.
- **The dialog's controls.** On a wide screen, cancelling stands at the left and the ways
  to leave stand together at the right, apart from each other, each label on one line.

**Before anything is stored.** The default skeleton is shown as the draft, and the first
"Navrhnout varianty" stores it.

#### Scenario: Asking saves the skeleton
- **WHEN** the organizer changes Skupiny to at most 2 h and asks for variants
- **THEN** the skeleton is stored with Skupiny at most 2 h, and the variants are planned from it

#### Scenario: Saving without planning
- **WHEN** the organizer renames Skupiny and chooses "Uložit kostru"
- **THEN** the skeleton is stored with the new name, no variant is computed, and the Kostra tab reads "uloženo"

#### Scenario: Saving on the way out
- **WHEN** the organizer edits the skeleton, opens Data, and chooses "uložit a odejít" in the dialog
- **THEN** the skeleton is stored and Data opens

#### Scenario: A refused save on the way out
- **WHEN** the organizer clears the name of úsek 1, selects úsek 3, opens Data, and chooses "uložit a odejít"
- **THEN** nothing is stored, Plan stays, and the dialog stays open saying that the skeleton was not saved and that úsek 1 needs its name

#### Scenario: Going to the error
- **WHEN** the dialog names úsek 1 as refused while a variant is shown, and the organizer chooses "opravit"
- **THEN** the dialog closes, the Kostra tab shows úsek 1 in the detail, and the reason stands at its name

#### Scenario: Discarding after a refusal
- **WHEN** the dialog lists the reasons and the organizer chooses "zahodit a odejít"
- **THEN** Data opens and the stored skeleton is unchanged

#### Scenario: Saving fails on the way out
- **WHEN** the organizer chooses "uložit a odejít" and the server cannot be reached
- **THEN** the dialog stays open, says that saving failed, and offers to save and leave again

#### Scenario: A length out of range is marked
- **WHEN** the organizer sets the length of úsek 1 to 0 minutes and chooses "Uložit kostru"
- **THEN** nothing is stored, úsek 1 is marked on the timeline, and its length states in the detail that the value is out of range

#### Scenario: A refused save plans nothing
- **WHEN** the organizer gives Oběd a window 18:30–19:30 on a day ending at 19:00 and asks for variants
- **THEN** nothing is stored, no variant is computed, Oběd is marked on the timeline, and its window states in the detail that it lies outside the day

#### Scenario: A piste cycles through its states
- **WHEN** the organizer clicks piste C of Dráha 1 three times, starting from "ne"
- **THEN** piste C reads "běžně", then "rezerva", then "ne"

#### Scenario: A window holds its segment in place
- **WHEN** Zahájení is fixed at 30 minutes, Skupiny has no length, and Oběd is fixed at 60 minutes in the window 12:00–13:00, on a day from 09:00
- **THEN** Kostra draws Zahájení 09:00–09:30, Skupiny filling 09:30–12:00, and Oběd 12:00–13:00

#### Scenario: A wide window centres its segment
- **WHEN** Oběd is fixed at 60 minutes in the window 11:00–16:00
- **THEN** Kostra draws Oběd 13:00–14:00

#### Scenario: A segment the planner sizes keeps half an hour
- **WHEN** a segment with no length stands in a gap of ten minutes
- **THEN** Kostra draws it 30 minutes long

#### Scenario: An edited length shows at once
- **WHEN** variants planned Zahájení at its fixed 60 minutes, and the organizer changes it to 30
- **THEN** Kostra draws Zahájení 30 minutes long, and every segment after it 30 minutes earlier

#### Scenario: A new segment is given fencing
- **WHEN** the organizer inserts a segment and ticks Sabre's elimination in it
- **THEN** its length reads "určí plánovač"

#### Scenario: An entered length survives the fencing
- **WHEN** the organizer inserts a segment, sets it to a fixed 120 minutes and ticks Sabre's elimination in it
- **THEN** its length stays fixed at 120 minutes

#### Scenario: A segment becomes a ceremony again
- **WHEN** a segment the planner sizes has one item and no piste, and the organizer unticks the item
- **THEN** its length is fixed at 30 minutes, and saving the skeleton is not refused for a missing length

### Requirement: Kostra's context box checks the skeleton
On the Kostra tab, the context box SHALL check the whole tournament's skeleton:
- **Where each item is listed:** a table of disciplines × skupiny, eliminace and finále,
  each cell naming the days and segment numbers that list it, or "chybí" where none does.
  A cell reads in words (owner, 2026-11-22): "úsek 3", or "úseky 3, 5" where several
  list it; on a tournament of more than one day each day leads its numbers, "den 1,
  úsek 3; den 2, úseky 1, 2". No abbreviation such as "D1 · 3".
  A last column, "Počet skupin", holds each discipline's k pin as part of the draft
  (Decisions are pinned and unpinned): "plánovač" where none is pinned, else the pinned
  number, which the organizer can change or set back to "plánovač".
- **What stands against it:** each refusal of the draft and each incomplete point
  (`floor-day-skeleton`, The skeleton is validated where it is saved), in words, each
  naming its segment.

It states nothing beyond these (owner, 2026-11-22). Gate pins are not shown here.

#### Scenario: An item listed nowhere
- **WHEN** Team Sabre Open's finals are listed in no segment
- **THEN** its finále cell reads "chybí", and the list says that Team Sabre Open has no finals in any segment

#### Scenario: A cell in words
- **WHEN** Team Sabre Open's pools are listed in segment 3 of a one-day tournament
- **THEN** its skupiny cell reads "úsek 3"

#### Scenario: Pinning a pool count in Kostra
- **WHEN** the organizer sets Team Sabre Open's "Počet skupin" from "plánovač" to 3 and asks for variants
- **THEN** Team Sabre Open's k is pinned to 3, and every variant gives it three pools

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

### Requirement: A segment's detail
The selected segment's detail SHALL be laid out alike on Kostra and on a variant tab, so
the organizer reads the same places in both.

**On a variant tab it is read only.**
- It says so, and offers "upravit v kostře", which opens Kostra at the same segment.
- Length and window are stated as entered and as planned: "120–180 min → 140 min",
  "bez omezení → 10:00–12:20".
- Pistes and items are shown as on Kostra, not as controls. Pistes not in the lane are
  drawn faded.
- **Each lane card** ends with the planner's result per discipline: pool sizes, bouts,
  times and slack. It offers no pin (owner, 2026-11-22); a k is pinned in Kostra.
- **An item split** links to the segment holding the rest: "skupiny 3 ze 6 · zbylé 3 v
  úseku 4".
- **Piste load:** each piste of the segment with the share of the segment's span it is
  in use.
- **Load by referee,** with officials planned, a second box drawn the same way: each
  official seated in the segment, by name, with the share of the segment's span they
  are seated, the most loaded first. A reserve official's row is marked reserve. The
  aggregate rows for the referees and the main referees as a whole are gone: with every
  piste staffed by name and led by a main referee, they say nothing the names do not
  (owner, 2026-11-22).

#### Scenario: The referees' load
- **WHEN** the organizer opens Skupiny's detail with officials planned
- **THEN** it shows the pistes' load and the load by referee, and no rows for the referees or the main referees as a whole

#### Scenario: Each referee's load
- **WHEN** Skupiny spans 100 minutes and Jan Novák is seated on blocks totalling 55 minutes of it
- **THEN** the load-by-referee box lists "Jan Novák" at 55 %

#### Scenario: Read only, with the way back
- **WHEN** the organizer opens Skupiny on Varianta 1 and chooses "upravit v kostře"
- **THEN** the Kostra tab opens with Skupiny selected and its fields editable

#### Scenario: A pin from the detail
- **WHEN** the organizer opens Skupiny's detail on Varianta 1
- **THEN** each discipline's result states its pools, bouts, times and slack, and offers no pin

### Requirement: The variant's context box
On a variant tab, the context box SHALL show:
- **With a segment selected:** that segment across every variant, a row per variant
  with the segment's planned times, each discipline's count in it as "N ze M" with a
  mark where its k is pinned, and the day's end. The shown variant's row is marked.
- **With the variant's figures** under it, or alone where no segment is selected:
  - each day's end, the slack deviation, the exclusion-set load and any shortage, the
    bracket collisions, the reserve pistes used;
  - the referees (Referees that are not there are shown unasked), the reserve
    referees called, each with discipline, day and times, the highest individual load,
    and the wave each fencing referee fences in;
  - the sensitivity (`floor-planner`), on the working version's tab;
  - "Pevná omezení plánovače": with a schedule planned, only the pins gates added,
    each with what it fixes and its gate, and no box where there are none; without a
    schedule, a row per discipline with its "Počet skupin" (Decisions are pinned and
    unpinned), then the pins gates added.

#### Scenario: A segment compared across variants
- **WHEN** the organizer selects Skupiny on Varianta 1, with four variants
- **THEN** the context box lists four rows with Skupiny's times and pool counts in each variant and the day's end, Varianta 1's row marked

#### Scenario: A reserve called is listed
- **WHEN** Varianta 2 seats Petr Dvořák as a Sabre reserve on Saturday 10:00–11:30
- **THEN** its figures list "Petr Dvořák · šavle · sobota 10:00–11:30" among the reserve referees called

#### Scenario: A gate's pin stays on the variant
- **WHEN** closing Sabre's check-in has pinned its N, and the organizer opens the working version's tab
- **THEN** its context box lists Sabre's N with the check-in gate under "Pevná omezení plánovače", and offers no form and no removal

#### Scenario: Without a schedule, one row per discipline
- **WHEN** "Plánovat rozvrh" is off and the organizer opens a variant with two disciplines
- **THEN** "Pevná omezení plánovače" lists both disciplines, each with its "Počet skupin" choice on its own row, and no choice of discipline

### Requirement: Referees that are not there are shown unasked
Where referees limit the plan, the Plan tab SHALL show it without a click (owner,
2026-11-21: the point is to find out that referees are not there).
- **Too few referees.** The planner staffs every placement by name; where no variant
  can be staffed, none is offered and the planner's explanation names the discipline,
  the moment and the place, main or side, that could not be filled (The organizer
  chooses a variant, When there are none). Where no variant would exist with referees not
  counted either, the explanation SHALL NOT mention referees.
- **Referees as the limit.** Where the sensitivity names referees or main referees as
  the day's limit, the variant's figures say so in words.
- **Reserves called.** A variant that calls a reserve referee says so on its tab and in
  the segments concerned on the timeline.
- **Officials not planned.** With "Plánovat rozhodčí" off, the variants state that
  referee availability is not checked.

Each variant's metrics carry, per day, the referees available and the main referees
among them.

#### Scenario: Main referees short
- **WHEN** a variant runs five pistes in Skupiny on a day with nine pistes and five main referees
- **THEN** its figures state that the main referees limit the day

#### Scenario: No variant for want of a main referee
- **WHEN** every combination of k leaves a Rapier block on Sunday at 13:40 without a free main referee within the day
- **THEN** no variant is offered, and the explanation reads "chybí hlavní rozhodčí pro rapír, neděle od 13:40"

#### Scenario: Referees unchecked
- **WHEN** "Plánovat rozhodčí" is off and variants are asked for
- **THEN** the variants state that referee availability is not checked

#### Scenario: Referees are not the obstacle
- **WHEN** no variant exists because Eliminace SB is fixed at 30 minutes, and none would exist with "Plánovat rozhodčí" off
- **THEN** the explanation names Eliminace SB's fixed length and does not mention a missing referee

### Requirement: The finals referees' rest and the finals pistes are stated
With officials planned, a variant's figures SHALL state, for each finals referee and
each discipline they are "finálový" for, the minutes they referee before that
discipline's final and the pause before it: "Eva · šavle: 95 min před finále, pauza
70 min".

**Finals off a finals piste.** The figures SHALL also state each discipline whose
finals the variant places off a finals piste, with the segment (`floor-planner`, Finals
go on finals pistes).

#### Scenario: Finals off a finals piste
- **WHEN** a variant places Rapier's finals in Finále, whose Rapier lane holds no finals piste
- **THEN** the figures state that Rapier's finals in Finále are not on a finals piste

#### Scenario: A finals referee's rest
- **WHEN** Eva is "finálový" for Sabre, referees 95 minutes before Sabre's final at 17:00, and their last block before it ends at 15:50
- **THEN** the figures read "Eva · šavle: 95 min před finále, pauza 70 min"

### Requirement: A variant that cannot keep teammates apart says so
Where a variant gives a team discipline fewer pools than its largest lineup has members, the
variant's figures SHALL state a warning: the discipline, the number of pools, the members of
the largest lineup, and the most of one team who will share a pool. The warning stands as long
as the variant does and cannot be dismissed. It is not an obstacle to publication.

#### Scenario: Two pools for teams of three
- **WHEN** the organizer opens a variant with two pools for Longsword Teams, whose largest team fields three
- **THEN** its figures warn that teammates cannot be kept apart in Longsword Teams, with at most two of one team in a pool, and "Publikovat plán" is not blocked by it

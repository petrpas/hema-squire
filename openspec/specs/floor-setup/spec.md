# floor-setup Specification

## Purpose
TBD - created by archiving change add-floor-console. Update Purpose after archive.
## Requirements
### Requirement: Days are the tournament's working windows
With "Plánovat rozvrh" on, floor Setup's `schedule` tab SHALL hold the tournament's
days as a table. Each row has these columns:
- a date;
- a start time (od);
- an end time (do), the day's hard ceiling.

**The skeleton is not here.** Each day's skeleton (`floor-day-skeleton`) SHALL be edited
on the Plan tab (`floor-plan`, The skeleton is edited on the Plan tab). The Rozvrh tab
offers no field and no dialog for it.

**Saving keeps skeletons.** Saving the days SHALL keep the skeleton of every day kept,
by date. A day removed takes its skeleton along. A day added has none until the Plan
tab stores one.

**Disciplines held that day.** These are derived from the items the day's skeleton
lists. They are not edited separately. A discipline MAY be held on more than one day.

**One-day tournaments.** With "Vícedenní turnaj" off, the table has exactly one row
and offers no "add day".

**How a day is added.** The heading "Turnajové dny" SHALL carry an `[i]` marker
reading "Přidání dalšího dne je možné jen pro vícedenní turnaj." "Přidat den" is offered
once "Vícedenní turnaj" is ticked and saved on Rozsah.

**How times are read.** Times are wall-clock times in the tournament's timezone
(`day-boundaries`).

**What is refused.** The following SHALL be refused:
- a day whose start is not before its end;
- two days on one date;
- a kept day whose new start or end leaves a stored segment's window outside it. The
  refusal names the segment.

**What is incomplete.** No day stated. What the skeleton leaves incomplete is the Plan
tab's to name (`floor-day-skeleton`).

**The default.** A tournament that has stated no day SHALL be offered one day, on the
tournament's date, from 09:00 to 19:00. The offer is a default to save, not a stored
day.

#### Scenario: The default day
- **WHEN** a tournament held on 2027-03-06 opens floor Setup for the first time
- **THEN** one day is offered: 2027-03-06, 09:00–19:00, and the Rozvrh tab offers no skeleton

#### Scenario: How to add a day is stated
- **WHEN** "Vícedenní turnaj" is off and the organizer opens the `[i]` beside "Turnajové dny"
- **THEN** it reads "Přidání dalšího dne je možné jen pro vícedenní turnaj."

#### Scenario: Saving days keeps a skeleton
- **WHEN** Saturday has a stored skeleton and the organizer changes Saturday's end to 20:00 and saves
- **THEN** Saturday ends at 20:00 and keeps its segments

#### Scenario: A break outside the day is refused
- **WHEN** Saturday's skeleton has Oběd with the window 11:00–16:00, and the organizer saves Saturday as 09:00–15:00
- **THEN** the save is refused, naming Oběd's window as outside the day

#### Scenario: Ticking a discipline moves it
- **WHEN** Sabre's items are ticked in Sunday's skeleton on the Plan tab and unticked in Saturday's
- **THEN** Sabre is held on Sunday and no longer on Saturday

#### Scenario: A discipline without a day is incomplete
- **WHEN** a two-day tournament lists none of Rapier's items in either day's skeleton
- **THEN** the Plan tab names Rapier's items, and the `setup` tab carries no badge for it

#### Scenario: A discipline over two days
- **WHEN** Sabre's pools are listed in Saturday's skeleton and its finals in Sunday's
- **THEN** Sabre is held on both days, and nothing is refused

#### Scenario: A stored day becomes a skeleton
- **WHEN** a day stored before the skeleton existed is opened
- **THEN** it has the skeleton its migration gave it, edited on the Plan tab, and Setup shows its date, start and end only

#### Scenario: A backwards day is refused
- **WHEN** the organizer saves a day from 18:00 to 09:00
- **THEN** the save is refused and the day's end states why

### Requirement: Pistes and their availability
With "Plánovat rozvrh" on, floor Setup's `pistes` tab SHALL hold the pistes. Each piste
has a name.

**Where a piste is used.** Which disciplines a piste serves, and when, is decided by the
segments and lanes that list it (`floor-day-skeleton`). This is read on the Plan tab. A
piste has no days and no disciplines of its own.

**Setup shows nothing the plan derives.** The Planše tab SHALL state only what the
organizer sets: the name, the finals tick and the order. It SHALL NOT show which
segments use a piste, nor which pistes are free (owner decision 2026-11-22: Setup feeds
the Plan tab, in a waterfall).

**Free pistes.** A piste that no segment lists SHALL never be planned on. It stays
free for use on the spot.

**Removing a piste** that a segment lists SHALL be refused, naming the segments.

**Names.** Piste names SHALL be unique within the tournament.

**Order.** The order in which pistes are listed is their display order.

**Finals pistes.** A piste MAY be ticked "Finálová", whatever the discipline. A final
and a third-place bout are placed only on a finals piste (`floor-planner`, Finals go
on finals pistes). The tick is off for a new piste.

**The column "Finálová"** SHALL carry an `[i]` marker in its header, reading "Pokud
existují, finále se plánuje pouze na finálové planše."

#### Scenario: A reserve piste is held back
- **WHEN** a segment lists pistes 1–4 as regular and piste 5 as reserve, and its Longsword Open fits on pistes 1–4
- **THEN** the plan uses pistes 1–4 for Longsword Open and leaves piste 5 empty

#### Scenario: A free piste is stated
- **WHEN** piste 6 is listed by no segment
- **THEN** no plan places an activity on it, and it shows as free on the Plan tab's skeleton, where no lane lists it, not on the Planše tab

#### Scenario: Where a piste is used is stated
- **WHEN** piste E is regular in the lane "Dlouhý meč" of Eliminace and reserve in Eliminace LS
- **THEN** the Plan tab's skeleton states both in those segments, and the Planše tab shows piste E's name, finals tick and order only, and no segment beside it

#### Scenario: A finals piste is marked
- **WHEN** the organizer ticks "Finálová" beside piste A and saves
- **THEN** piste A is a finals piste for every discipline, and the Planše tab shows the tick

#### Scenario: Finálová explains itself
- **WHEN** the organizer hovers or focuses the `[i]` beside "Finálová"
- **THEN** a static box says what the tick means, and no running text is added to the page

### Requirement: Every discipline has a format
Floor Setup's `formats` tab SHALL hold one format per discipline. The format refers to
the discipline by the discipline's id (`floor-roster`), never by its slug.

**What a format carries:**
- **Pool size range:** a minimum and a maximum. Default 5–7. The minimum is at least 3
  and the maximum at most 10, the largest pool the bout-order tables cover.
- **Advancing count:** a choice between "všichni" and a fixed number. It SHALL always
  be set, and its default is "všichni" (owner decision 2026-11-16).
- **Bracket kind:** single elimination. No other kind is offered in this change.
- **Third-place bout:** yes or no. Default yes.
- **Referees per bout**, asked only with "Plánovat rozhodčí" on, for pools and for the
  elimination:
  - Each stage reads "1 hlavní + [n] vedlejší". The one main referee is stated, not
    asked. Only n, the side referees, is a field, from 0 to 8.
  - What is stored is the total, 1 + n. Each defaults to 1, that is n = 0.
  - No other official role is asked for (owner decisions 2026-11-17, 2026-11-22).
- **Point targets**, each optional:
  - a pool bout;
  - an individual discipline's elimination bout;
  - a team discipline's team bout.

  A team discipline asks for points per bout as "Počet bodů na střet v eliminaci", and
  states the match total beside it: "Počet bodů na střet v eliminaci: [5], celkem do
  45 bodů". The total is the points times k², where k is the discipline's minimum team
  size. In a 3-on-3 match, that is nine bouts. An individual discipline is not asked
  for team points, and a team discipline is not asked for an elimination bout target.
- **Take-over:** "Převzít skupinové výsledky z" (see A discipline may take over another
  discipline's pool results).
- **Lengths in minutes**, asked only with "Plánovat rozvrh" on. The organizer may change
  them, and their defaults are starting values:
  - a pool bout, default 4;
  - an elimination bout, default 7 (owner decision 2026-11-28; it was 6). The default
    is a format's that was never saved, and a saved format keeps its length;
  - "Pauza mezi skupinami", the pause a piste keeps after each pool, default 10.

  A team discipline also states a team match, default 25.

**How it is laid out.** The format's text SHALL be set in the body font size: the note
on a team discipline's stages, the elimination's contents and the point targets'
labels. The point fields are as narrow as a two-digit number needs. Where both are
shown, "Rozhodčí na zápas" and "Očekávané trvání zápasů (minuty)" SHALL stand side by
side in one row. On a narrow screen they stack.

**What is refused.** The following SHALL be refused:
- a minimum pool size above the maximum;
- an advancing count below 2 or above 128;
- a length that is not a positive whole number of minutes;
- a referee count below 1;
- a point target that is not a positive whole number.

**What "incomplete" means.** A discipline with no saved format is incomplete. It counts
as a waiting condition for the `setup` badge, and it is what the planner refuses to
plan.

**Formats of team disciplines.** A team discipline's pools are individual pools of its
teams' members, unless it takes over. Its elimination is a team elimination (owner
decision 2026-11-16). Floor Setup states this beside a team discipline's format and
offers no other choice.

#### Scenario: The advancing count is always stated
- **WHEN** the organizer opens a discipline's format that was never saved
- **THEN** the advancing count reads "všichni", the third-place bout reads yes, and both are saved with the format

#### Scenario: A new format's elimination bout
- **WHEN** the organizer opens a discipline's format that was never saved, with "Plánovat rozvrh" on
- **THEN** the elimination bout reads 7 minutes, the pool bout 4 and "Pauza mezi skupinami" 10

#### Scenario: A saved format keeps its length
- **WHEN** a discipline's format was saved with an elimination bout of 6 minutes
- **THEN** it still reads 6, and the planner plans its elimination bouts at 6 minutes

#### Scenario: Referees differ by stage
- **WHEN** "Plánovat rozhodčí" is on, and for Sabre the organizer states 0 side referees for pools and 1 side referee for the elimination
- **THEN** the format saves one referee for pools and two for the elimination, and Sabre's pool blocks are staffed by a main referee, and its elimination blocks by a main referee and a side referee

#### Scenario: The main referee is stated, not asked
- **WHEN** the organizer opens Sabre's referees per bout
- **THEN** each stage reads "1 hlavní +", a field for the side referees, and "vedlejší", and no field asks for the main referees

#### Scenario: Team points state their total
- **WHEN** a team discipline with team sizes 3–5 states 5 points per bout
- **THEN** the format reads "Počet bodů na střet v eliminaci: 5, celkem do 45 bodů"

#### Scenario: A team discipline's format names both stages
- **WHEN** the organizer opens the format of a team discipline that takes over nothing
- **THEN** it states individual pools of the members followed by a team elimination, and asks for the team match length

#### Scenario: A bracket too large
- **WHEN** the organizer states that the first 150 advance
- **THEN** the format is refused, stating that at most 128 can

### Requirement: Officials and their availability
With "Plánovat rozhodčí" on, floor Setup's `officials` tab SHALL hold the tournament's
officials. Every official is a referee. Each official has:
- **"Šermuje jako"**, an optional link to a person on the floor roster, by person key.
  It is asked only with "Šermující rozhodčí" on (Scope decides what is planned), and
  then it is the row's first field.
- **A name.** While a link names a person, the name field is greyed out and shows
  that person's name, which is the name used, even while the link itself is hidden.
  Without a link, the name is typed.
- **Disciplines.** Each discipline has a role: "ne", "vedlejší", "hlavní" or
  "finálový". Roles are edited in a dialog, one row per discipline.
  - "Hlavní" may hold a block's main place in that discipline (`floor-officials`, The
    main place takes a main referee). "Vedlejší" holds only its side places.
  - "Finálový" is "hlavní" and more: the official is taken first for that discipline's
    final and third-place bout (`floor-planner`, Finals referees are taken first and
    spared).
  - Beside the role is a **"rezerva"** tick, available with "vedlejší" or "hlavní"
    only. A reserve "hlavní" may still lead a piste.
  - The row names each served discipline with its role, and marks reserve.
  - There is no person-wide "Hlavní rozhodčí" (owner decision 2026-11-22).
- **Days available.** These are asked only with "Vícedenní turnaj" on. On a one-day
  tournament every official is available on the day.

**Row actions.** Editing the disciplines and removing the official SHALL be small icon
buttons at the row's end, as a piste's row actions are. Each is named on hover and for
a screen reader.

**What is refused.** The following SHALL be refused, naming the discipline:
- "finálový" with reserve;
- finals without main.

**A new official** SHALL serve every discipline as "hlavní", not reserve.

**Reserve officials.** An official who serves a discipline as reserve SHALL be assigned
to that discipline only where no regular official can fill the role (`floor-officials`).

**Officials who also fence.** With "Šermující rozhodčí" on, an official who also fences
SHALL be linked to their roster person, not entered twice. The planner and the
officials assignment read the link to keep that person off a piste while they fence
(`floor-officials`). The link also gives the official's club for club conflicts.

**With "Šermující rozhodčí" off,** no link is read:
- no official is kept off a piste for fencing;
- no official has a club;
- a stored link is kept, hidden, and shown again when the tick is turned back on.

**Links that are no longer valid.** A link whose person has left the floor roster SHALL
be stated as such beside the official. The official keeps the last name the link gave.
The link SHALL NOT be dropped silently.

#### Scenario: Choosing the fencer greys out the name
- **WHEN** "Šermující rozhodčí" is on and the organizer chooses Jan Novák in "Šermuje jako"
- **THEN** the name field is greyed out and reads Jan Novák, and the roster and the official refer to the one person key

#### Scenario: No fencing referees, no link asked
- **WHEN** "Šermující rozhodčí" is off
- **THEN** the Rozhodčí tab asks no "Šermuje jako", every name is typed, and the planner keeps no official off a piste for fencing

#### Scenario: A hidden link survives
- **WHEN** Jan Novák is linked, and the organizer turns "Šermující rozhodčí" off and on again
- **THEN** the link to Jan Novák is shown again as it was

#### Scenario: A link whose person left is stated
- **WHEN** the linked person's registration is cancelled
- **THEN** the official keeps the name Jan Novák and their disciplines, and the row states that the link no longer finds a person

#### Scenario: A new referee is a main referee
- **WHEN** the organizer adds an official
- **THEN** every discipline reads "hlavní" without reserve, and the organizer may change each

#### Scenario: Main in one discipline, side in another
- **WHEN** Eva is "hlavní" for Longsword Open and "vedlejší" for Sabre Open
- **THEN** Eva may hold the main place on Longsword blocks, and only side places on Sabre blocks

#### Scenario: Reserve is per discipline
- **WHEN** Eva serves Longsword Open as "hlavní" and Sabre Open as "hlavní" with "rezerva"
- **THEN** Eva is assigned in Sabre only where no regular Sabre referee can fill the role, and there she may hold the main place

#### Scenario: Finals and reserve do not mix
- **WHEN** the organizer chooses "finálový" for a discipline
- **THEN** its "rezerva" tick is unavailable, and a request carrying both is refused naming the discipline

#### Scenario: Finals referee is per discipline
- **WHEN** Eva is "finálový" for Longsword Open and "hlavní" for Sabre Open
- **THEN** Eva is taken first for Longsword Open's final and third-place bout, and as any regular main referee in Sabre Open

### Requirement: Parameters have a default and one editor
Floor Setup's `params` tab SHALL hold these parameters:

| Kind | Parameter | Default |
|---|---|---|
| preference | "Rezerva úseku": the slack planned into each segment with fencing, as a percentage of its content | 10 % |
| estimate constant | minimum rest between a person's activities, minutes | 10 |
| preference | "Střídat rozhodčí ve skupinách": each pool staffed anew from the free referees, the one free the longest first | ne |

**Rotation is shown with the officials.** "Střídat rozhodčí ve skupinách" SHALL be shown
only with "Plánovat rozhodčí" on (Scope decides what is planned). Otherwise it is hidden,
its stored value is kept, and the planner reads none of it. It is on or off and never refused
(owner decision 2026-11-28: a parameter, not a scope choice). On, each pool is staffed
anew from the free referees (`floor-planner`, Referees are seated while activities are
placed), and the elimination does not rotate. Off, a piste keeps its referees through its
run of pools.

**Each parameter is explained.** Under each parameter, the tab SHALL show one line in
plain words saying what it does to the plan:
- **"Rezerva úseku":** "Časová rezerva úseku nad očekávanou dobu všech jeho zápasů."
- **The minimum rest:** "Nejkratší doba, kterou šermíř dostane mezi skupinami a
  eliminací, mezi dvěma disciplínami a před finále. Mezi koly eliminace dostane
  polovinu." It states each place the planner applies it (`floor-planner`), and no
  other.
- **"Střídat rozhodčí ve skupinách":** "Po každé skupině nastoupí na planš volný
  rozhodčí, který nejdéle odpočívá."

**Where finals are placed.** No parameter decides it. The skeleton does, by where each
discipline's Finále is listed (`floor-day-skeleton`).

**Rules that are not choices.** A rule that is not a choice SHALL NOT be shown as a
parameter. Pool sizes within a discipline differ by at most one, always
(`floor-planner`), and nothing in Setup states it as a setting.

**The plan's own preferences.** The pool-size preference and the draw weights are the
`plan` tab's (`floor-plan`). Floor Setup offers no field for them.

**Where parameters are edited.** Every parameter SHALL have its default. Each SHALL be
editable in one place only: those above in floor Setup, and the plan's preferences on
the `plan` tab. No other step panel offers a field for one.

**How kinds are labelled.** The kind of each parameter SHALL be stated beside it in
words: "pravidlo", "preference" or "odhad".

**What is refused.** "Rezerva úseku" SHALL be a whole number from 0 to 100.

#### Scenario: A weight is not edited from a step
- **WHEN** the organizer is on the `pools` tab
- **THEN** no field there edits a draw weight, and the weights are read from the `plan` tab's preferences

#### Scenario: Finals default to the elimination's own order
- **WHEN** the organizer opens Parametry for the first time
- **THEN** "Rezerva úseku" reads 10 % and the minimum rest reads 10, and no finals parameter is offered

#### Scenario: Each parameter says what it does
- **WHEN** the organizer opens Parametry
- **THEN** a line under "Rezerva úseku" and a line under the minimum rest each say in words what the parameter does

#### Scenario: The minimum rest says where it applies
- **WHEN** the organizer reads the line under the minimum rest
- **THEN** it says that a fencer gets it between pools and elimination, between two disciplines and before the finals, and half of it between elimination rounds

#### Scenario: Rotation starts off
- **WHEN** "Plánovat rozhodčí" is on and the organizer opens Parametry for the first time
- **THEN** "Střídat rozhodčí ve skupinách" reads off, is labelled "preference", and a line under it says in words what it does

#### Scenario: Rotation is not offered without officials
- **WHEN** "Střídat rozhodčí ve skupinách" was saved on, and the organizer turns "Plánovat rozhodčí" off and opens Parametry
- **THEN** no rotation parameter is shown, and when "Plánovat rozhodčí" is turned on again it reads on

### Requirement: Floor Setup saves as office Setup does
Floor Setup SHALL follow the office Setup's saving rules (`setup-navigation`):
- one save control per tab;
- row tables and dialogs are drafts until the tab is saved;
- leaving the console's Setup with unsaved changes is confirmed.

Each save SHALL be refused with field-level messages rather than partially stored. A
dialog's choices are part of its tab's draft. Closing the dialog keeps them in the
draft and saves nothing.

#### Scenario: Leaving with unsaved pistes
- **WHEN** the organizer has added a piste without saving and follows the rail to `data`
- **THEN** the console asks for confirmation before leaving

#### Scenario: A dialog does not save
- **WHEN** the organizer ticks Sabre in an official's disciplines dialog and closes it
- **THEN** the official's row names Sabre, Rozhodčí carries the unsaved marker, and nothing is stored until Rozhodčí is saved

#### Scenario: A changed day does not save by itself
- **WHEN** the organizer changes Saturday's start to 08:00 and switches to the Planše tab
- **THEN** Rozvrh carries the unsaved marker, and nothing is stored until Rozvrh is saved

### Requirement: Floor Setup has its own tabs
Floor Setup SHALL lay its sections out as small tabs across the top of the work area, as
office Setup does (`setup-navigation`). The tabs are, in this order:

| Tab | Label | Shown |
|---|---|---|
| `scope` | Rozsah | always |
| `schedule` | Rozvrh | with "Plánovat rozvrh" |
| `formats` | Disciplíny | always |
| `officials` | Rozhodčí | with "Plánovat rozhodčí" |
| `pistes` | Planše | with "Plánovat rozvrh" |
| `params` | Parametry | with "Plánovat rozvrh" |

Labels start with a capital letter, and the rest of the label is lowercase.

**Where it opens.** Floor Setup SHALL open on the first tab that holds something
incomplete, and on `scope` when nothing is incomplete.

**Markers.** A tab holding something incomplete SHALL carry the per-tab marker office
Setup uses. A tab holding unsaved edits SHALL carry the unsaved marker.

**Drafts.** Switching between Setup's tabs SHALL NOT discard and SHALL NOT save a
draft.

#### Scenario: Unsaved edits survive a tab switch
- **WHEN** the organizer changes a pool range on Disciplíny, switches to Planše, and comes back
- **THEN** the changed range is still in the field, unsaved, and Disciplíny carries the unsaved marker

#### Scenario: Setup opens where something is missing
- **WHEN** a discipline has no saved format and everything else is complete
- **THEN** floor Setup opens on Disciplíny

### Requirement: Scope decides what is planned
The `scope` tab SHALL hold four ticks, nested by what they depend on:

```
Plánovat rozvrh [i]
  Vícedenní turnaj
  Plánovat rozhodčí
    Šermující rozhodčí [i]
```

- **"Plánovat rozvrh"**, default on. Off means the floor plans no schedule. The planner
  plans only the pool structure (`floor-planner`), and the Rozvrh, Planše and Parametry
  tabs are not shown.
- **"Vícedenní turnaj"**, under "Plánovat rozvrh" and available only with it on.
  Default off. Off means the tournament has exactly one day.
- **"Plánovat rozhodčí"**, under "Plánovat rozvrh", default off. It is available only
  with "Plánovat rozvrh" on. Without the schedule it is greyed out and reads off,
  because officials are assigned to the schedule's blocks (`floor-officials`). Off
  means:
  - the Rozhodčí tab is not shown;
  - formats ask for no referee counts;
  - the planner counts no officials;
  - no assignment is made.
- **"Šermující rozhodčí"**, under "Plánovat rozhodčí", default off. It is available
  only with "Plánovat rozhodčí" on, and otherwise it is greyed out and reads off. On
  means some officials also fence, and "Šermuje jako" is asked (Officials and their
  availability). Off means no official's fencing or club is read.

**Hints.** What a tick means SHALL be said in an `[i]` marker beside its label, never
as running text in the page.
- **The marker beside "Plánovat rozvrh"** reads "Bez rozvrhu se plánuje jen složení
  skupin."
- **The marker beside "Šermující rozhodčí"** reads "Turnaj obsahuje rozhodčí, kteří sami
  soutěží."

Each hint is one short sentence (owner decision 2026-11-22).

**Hiding keeps what is stored.** A tick turned off SHALL hide what it governs and SHALL
NOT delete it. Turning the tick back on shows it again as it was. While a tick is off,
nothing it hides counts as incomplete, and the planner reads none of it.

**Turning off a tick with dependants.** Turning "Plánovat rozvrh" off SHALL turn off
the ticks nested under it. Turning "Plánovat rozhodčí" off SHALL turn off "Šermující
rozhodčí". A save carrying a nested tick on while its parent is off is refused.

**Leaving several days.** Turning "Vícedenní turnaj" off SHALL be refused while more
than one day is stated. The refusal says to remove the other days first.

#### Scenario: No schedule, only pools
- **WHEN** the organizer turns "Plánovat rozvrh" off
- **THEN** Setup offers Rozsah and Disciplíny only, "Plánovat rozhodčí" and "Šermující rozhodčí" are greyed out, and the `plan` tab plans pool counts without times

#### Scenario: Officials hidden, not deleted
- **WHEN** the organizer has stated six officials and turns "Plánovat rozhodčí" off and on again
- **THEN** the six officials are listed again as they were

#### Scenario: Fencing referees follow the officials
- **WHEN** "Šermující rozhodčí" is on and the organizer turns "Plánovat rozhodčí" off
- **THEN** "Šermující rozhodčí" reads off and is greyed out

#### Scenario: A fresh tournament has no fencing referees
- **WHEN** the organizer turns "Plánovat rozhodčí" on for the first time
- **THEN** "Šermující rozhodčí" is available and reads off

#### Scenario: Hints are behind a marker
- **WHEN** the organizer opens Rozsah
- **THEN** no hint stands as running text, and the hints are read from the `[i]` beside "Plánovat rozvrh" and beside "Šermující rozhodčí"

#### Scenario: Two days cannot become one by a tick
- **WHEN** two days are stated and the organizer turns "Vícedenní turnaj" off
- **THEN** the change is refused, saying to remove the second day first

### Requirement: A discipline may take over another discipline's pool results
A discipline's format SHALL offer "Převzít skupinové výsledky z". It names another
discipline of the same weapon, or none. The default is none.

**What it means.** A discipline that takes over (the target) fences no pools of its
own. Its elimination is seeded from the source's closed overall pool ranking
(`floor-bracket`).
- A team target ranks its teams by their members' places in the source's ranking.
- An individual target ranks its fencers by their places in a team source's member
  pools.

**What is offered.** The choice SHALL list only disciplines other than this one:
- of the same weapon, compared without regard to case;
- that do not take over themselves.

**What is refused.** The following SHALL be refused:
- naming a source that itself takes over;
- a source that another discipline's take-over makes impossible, such as two
  disciplines naming each other.

**Order in the skeleton.** With the schedule planned, a target whose elimination is
last listed before the first listing of its source's pools SHALL be incomplete
(`floor-day-skeleton`). The Plan tab names it.

**What the format then asks.** A target's format asks for no pool range, no
pool-bout points and no pause between pools. It states the source in their place.

#### Scenario: Team takes over the individual pools
- **WHEN** Longsword Teams takes over the pool results of Longsword Open
- **THEN** Longsword Teams has no pools, and its format states "Skupiny převzaty z Longsword Open"

#### Scenario: Only the same weapon is offered
- **WHEN** a tournament has Longsword Open, Longsword Women and Sabre Open
- **THEN** Longsword Women is offered Longsword Open as a source, and Sabre Open is not offered

#### Scenario: A target listed before its source is incomplete
- **WHEN** Longsword Teams takes over Longsword Open, and its elimination is listed only on Saturday while Longsword Open's pools are listed only on Sunday
- **THEN** the Plan tab names Longsword Teams' elimination as unable to follow its pools


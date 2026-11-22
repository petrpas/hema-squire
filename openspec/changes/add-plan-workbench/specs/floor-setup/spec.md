## MODIFIED Requirements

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

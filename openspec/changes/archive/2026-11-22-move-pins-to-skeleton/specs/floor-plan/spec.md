## MODIFIED Requirements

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

## Why

Nothing stops a fencer from entering disciplines no one may fence together.
The registration form happily takes Longsword Men and Longsword Women on one
registration, and Basic and Elite of one weapon where the organizer means them
as alternatives. Today the organizer finds such entries by reading the roster
and writes to the fencer.

`tiers.md` and `add-qualification-criteria` left this for a change of its own
("mutually exclusive disciplines are a separate change, for later"). The owner
explored it on 2026-12-06 and decided the shape below.

Exclusivity is a rule of the fencer's registration form only. The organizer
may enter anyone into anything.

## What Changes

- **A tournament states which pairs of its individual disciplines a fencer
  may not enter together.** The relation is pairwise (a matrix), not groups.
  Groups cannot say "Basic excludes Open and Women, while Open and Women
  combine". Team disciplines are outside it, since the fencer who enters a
  team need not fence in it.
- **The default is a seed, not a rule** (owner, option a). When an individual
  discipline is created, it is written as exclusive with every individual
  discipline of the same weapon and material whose gender is the opposite one
  (Men × Women). Nothing else is seeded. Tiers of one classification combine
  by default (owner). A later edit to a discipline's classification seeds
  nothing and clears nothing.
- **Setup › Disciplíny** gains a line under the table stating the exclusive
  pairs and a control that opens a dialog. The dialog holds a triangular
  matrix of the individual disciplines (one checkbox where there are two),
  where a tick means "may be entered at the same time". The line is offered only on an automatic tournament with at least
  two individual disciplines. For each exclusive pair that registrations
  already hold, the dialog states how many hold it, and changes none of them.
- **The registration form greys a discipline that cannot join the
  selection.** The row cannot be ticked and states "Nelze současně s: X."
  - Nothing is presented up front on the public detail (owner: greying is
    enough for now).
  - The row does not mention the organizer (owner).
- **A submission may not create an exclusive pair.** This applies to the
  in-app and guest registration and to the fencer's own amendment. A pair the
  registration already holds may stay. So an exception the organizer granted
  survives the fencer's later amendments, and an exclusivity set mid-way
  through registration locks no one out of amending. The server refuses the
  submission and names the pairs.
- **The organizer is never bound.** The console's discipline amendment, hand
  entry, import and issuing ignore exclusivity. This is how an exception is
  granted (owner).
- **Export v26** carries the exclusive pairs. An older document restores with
  the pairs the seed would write, as the migration writes them for existing
  tournaments.

### Non-goals

- **An exception by code** (the "FrantaJeJednička" case). It is parked by the
  owner. If ever built, it is a property of the existing discount codes, not
  a new kind of code.
- **"At most N disciplines".** It was raised and not taken up.
- **Defaults derived from the schedule** (time overlaps), and "Open, or Basic
  if Open is full" preferences.
- **Marking held exclusive pairs on the console's rosters.** The dialog's
  count is the only statement.

## Capabilities

### New Capabilities

- `discipline-exclusivity`:
  - which pairs of individual disciplines a fencer may not enter together, and
    how the organizer states them
  - the seed written when a discipline is created
  - how the registration form presents an excluded discipline
  - which submissions are refused, and that the organizer is never bound

### Modified Capabilities

- `data-export`: the canonical document carries the exclusive pairs, and its
  version is raised to 26. An older document restores with the seeded pairs.

## Impact

- **Migration**: one new table, `discipline_exclusions`, holding one row per
  exclusive pair. Existing tournaments are backfilled with the seed. No
  registration is touched.
- **Backend**:
  - new module `exclusivity.py` (seed rule, submission check, held-pair counts)
  - model `DisciplineExclusion`
  - `add_discipline` seeds
  - `update_discipline` drops a discipline's pairs when it becomes a team one
  - a new `PUT /api/tournaments/{slug}/discipline-exclusions`
  - the pairs on the console and public tournament payloads, and the
    held-pair counts on the console's
  - the check in `create_registration` and `amend_registration`
  - export v26 and restore
  - `tournament_delete`
- **Frontend**:
  - new `exclusivity.ts` (seed-rule mirror, conflict lookup)
  - new `setup/ExclusivityLine.tsx` and `setup/ExclusivityDialog.tsx`
  - the section draft and save in `DisciplinesSection`
  - greying and the reason line in the form's discipline rows
  - the refusal message
  - `cs`/`en` strings
- **Unchanged**: placement, pricing, the participation condition, mail,
  discount codes, the console's rosters and exports.

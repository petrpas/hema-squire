## Why

The check-in desk cannot be worked from. The owner's review (2026-12-30) and a look at the
running screen on TTT 2027 (18 teams, 67 fencers, one discipline) found:

- **One sheet for everything.** 67 persons in one list, then 18 lineup cards below it.
- **Two ticks that look alike.** One means "arrived", the other "in the lineup", and nothing
  says which one to use.
- **A trap.** "Odhlásit" in a team member's row withdraws the whole team.
- **A count without a unit.** "Přítomno 0 z 18" counts teams beside a list of 67 persons.
- **An order nobody can search by.** The list goes by first name, and "Ágnes" stands after "Zdeněk".
- **Entries in no order**, run together with the team, the payment and a button in one cell.
- **Not Squire's look.** Browser-blue ticks, a browser search field, bold names, framed text
  buttons at a different place in every row, and cards in the panel stretched over nothing.

The owner then settled what the tab is for: **check-in is a filter of who goes in. It edits
nothing.** Every correction belongs on Data.

This is a floor change. Nothing in the office changes.

## What Changes

- **"Všichni" answers who came.** It lists every fencer of the tournament, and the arrival
  tick stands there and nowhere else.
- **A discipline's tab answers who enters it.** Whoever came is taken to fence in everything
  they entered, unless the organizer withdraws them on that discipline's tab.
- **Whoever has not come is in italics** in all their disciplines, and no withdrawal is
  offered for them.
- **A team discipline is listed by teams**, each with its fencers beneath it. The withdrawal
  there is the team's, on the team's row only.
- **Check-in edits nothing.** The lineup cards and the substitute field leave the tab.
- **A team is edited on Data**, in a window opened by "Upravit" on the team's row: its name
  and its lineup, with a substitute picked from the floor or named as new. Data can form a team today but cannot change one, so without
  this a substitute could no longer be fielded.
- **Names read "Adam Gibson" and are ordered by "Gibson"**, in Czech alphabetical order.
  Clicking the column's heading orders by first name, and clicking again by surname.
- **Counts name their unit.** Every tab states its fencers, and a team discipline also its teams.
- **The close gate stands on its discipline's tab** and no longer under "Všichni".
- **A closed discipline shows who is in it**, so someone who came late is seen not to be.
- **A filter, "Jen nepřítomní"**, on "Všichni" shows who is still missing.
- **Row actions are icons in a column of their own**, on Prezence and on Data's sheets.
- **Ticks, the search field, weights and the panel's cards follow the design system.** The
  tick's colour is set once for the whole application, so no screen falls back to browser blue.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `floor-checkin`: the split between arrival and entering a discipline, where a withdrawal is
  offered, the order of names, the counts, and that the desk edits nothing.
- `floor-data`: a team's name and lineup are edited here, and row actions are icons.
- `floor-console`: what Prezence's panel holds, and where the lineup is edited. This delta is
  written over the requirement as `drop-floor-results-publication` leaves it, so that change
  is archived first.

## Impact

- Backend: `app/floor/checkin.py` (`desk`, lineup rules), `datasheet.py`, `sheet_api.py`,
  `api.py`, `schemas.py`. No table and no migration.
- **BREAKING** (floor's own API, used by this console alone): `PUT …/checkin/lineups/{team}`
  and `POST …/checkin/locals` are replaced by one lineup write under `…/sheet`.
- Frontend: `floor/checkin/`, `floor/data/`, `floorApi.ts`, `index.css`, cs/en texts.
- One application-wide style rule for the colour of ticks and radio buttons. It touches
  office screens only where one was still browser blue.

## Context

See proposal.md for the motivation. What shapes the approach:

- `checkin.desk()` answers persons, disciplines and teams in one read, polled every 15
  seconds. The frontend derives every list from it.
- A team entry's `entry_key` is the team's key, so any withdrawal through it is the team's.
- `desk()` builds persons from lineups, so a member outside the lineup is missing from `persons`.
- After a discipline closes, `desk()` still answers live arrivals. Nothing in it says who is
  in the snapshot.
- Data already corrects names, clubs, HR IDs, ratings and ranks and adds entrants and teams.
  It cannot change an existing team's lineup; only the desk can.
- A name is one string, given name first. Nothing in the floor or the roster port knows a surname.
- The tick's colour is set in six places by selector. Every tick outside them is browser blue.

## Goals / Non-Goals

**Goals:**
- One question per tab, one meaning per control, one place per action.
- Reuse the office's table, row action and form styles; add no new visual pattern.

**Non-Goals:**
- No change to what arrival, withdrawal, close or reopen store.
- No tick for a whole team. It would mark people arrived whom nobody saw.
- No stored surname, and no change to how other tabs order names.
- A withdrawn team keeps its fencers: they cannot join another team's lineup.

## Decisions

### D1: Arrival is the person's, entering is the entry's
Nothing new is stored: `FloorArrival` is per person and `FloorWithdrawal` per entry already.
Only the screen mixed them. The rule "not arrived, no withdrawal offered" is the desk's
alone. The endpoint does not enforce it, because Data uses the same one to remove an entrant
known to be off before the day.

### D2: What the desk answer gains
- `DeskEntryOut.fielded`: false for a team member outside the lineup. `desk()` builds entries
  for members and lineup together, which returns the missing persons.
- `DeskEntryOut.enters`: while open, arrived, fielded and not withdrawn; once closed, in the
  snapshot, as the entrant or among a frozen team's members. The italics read this one field,
  so a late arrival and a team short at the close need no rule in the frontend.
- `DeskTeamOut.paid`.
- `DeskDisciplineOut.persons_entered` and `persons_arrived`, counted on the server: the
  distinct persons in the lineups of teams not withdrawn, or an individual discipline's own
  `entered` and `present`.

Entries are sorted by the index of their discipline in `roster.disciplines`, Setup's order.

### D3: The lineup is written once, on Data
`PUT /sheet/{discipline}/teams/{team}` takes the team's name and its whole lineup as
`addTeam` takes them: a person's key, or a new person with an optional HR ID. `datasheet` binds a
new person by HR ID as it does for an added team, checks bounds and other lineups, and creates
persons and lineup in one transaction. It replaces the desk's two calls, which left a stray
person behind when the second was refused. `checkin.lineup_errors`, `add_local`,
`PUT /checkin/lineups` and `POST /checkin/locals` go when the desk is rebuilt. The route
registry (`api_v1/registry.py`) classifies the new route as `FLOOR`.

Alternatives:
- **Leave the lineup out of this change.** Rejected: a substitute could not be fielded.
- **Correct the absent member's name into the substitute's.** Rejected: name and HR ID are a
  person's and apply in every discipline they entered.

An office team's corrected name is a `FloorSheetEdit` under the team's key, so no table
changes. A lineup equal to the office's members stores nothing, and the team follows the
office's roster again.

`EditTeam.tsx` in `floor/data/` keeps a draft that may pass outside the bounds, so a swap
works where a team's minimum equals its maximum. It uses no ticks. A new person is named in
`RosterMemberDialog`, as in `AddEntrant`.

### D4: Two lists over one answer
`CheckinTab` stays a thin orchestrator holding the read, the search, the order and the filter:

| File in `floor/checkin/` | What it holds |
|---|---|
| `EverybodyList.tsx` | "Všichni", with the only tick |
| `EntrantList.tsx` | an individual discipline |
| `TeamList.tsx` | a team discipline, one `tbody` per team |
| `NameHeading.tsx` | the heading that switches the order |
| `deskModel.ts` | pure: order, team grouping, search, filter, paid text |
| `DisciplineGate.tsx` | counts and the gate |

`PersonRow.tsx` and `LineupEditor.tsx` are deleted.

### D5: The surname is derived in the frontend
`deskModel.ts` splits the name and sorts with `Intl.Collator("cs")`, as `admin/useSort.ts`
does. Python has no Czech collation without a new dependency, and the present `casefold()`
sort is what puts "Ágnes" last. The split follows `fencingtime_export.split_name`, which the
floor may not import.

`admin/SortHeader` was not reused: its second click reverses the direction, while here it
changes the key. `NameHeading` takes its `.sort-header` style, states the order in words
("Jméno, podle příjmení") and sets `aria-sort="ascending"`.

### D6: No confirmation on a withdrawal
It acts at once, as today and as on Data. The undo stands in the same place.

### D7: Look
- **Ticks.** One rule at the root of `index.css`, `accent-color: var(--stamp)` for checkboxes
  and radio buttons, replaces the six. The desk's tick is 18px in a label that fills its
  cell, and 44px on a coarse pointer.
- **Row actions.** `.col-actions`, `.row-actions`, `.row-action` with `IconUserX` and
  `IconArrowBackUp`, as in `RowActionsCell`. Data's two sheets take the same, with
  `IconPencil` for a team's edit window. The names "Odebrat", "Vrátit" and "Upravit" stay as hint and accessible name.
- **Search.** The `.form-field` input. The filter is a `.checkbox-line`.
- **Weights.** Names are 400, team names 500. A row heading (`th`) otherwise takes the
  browser's bold, which the prohibitions rule out.
- **Panel.** `.floor-gate` loses its `flex: 1 1 14rem`, written for a row and stretching cards
  in the panel's column. Counts are label and figure, the figure in `--font-data`.

### Boundary
No new import crosses the floor boundary in the backend. In the frontend, `floor/checkin`
imports `../../Modal`, `../../nameSearch` and `../../api` (`ApiError`), and `floor/data`
imports `../../Modal` and `../../RosterMemberDialog`. Only `nameSearch` is new to its directory.

## Risks / Trade-offs

- [A Hungarian name written surname first, such as "Pózmán Ádám", is ordered by "Ádám"] →
  Ordering by first name and the search both find it. Correcting the name on Data corrects
  the order.
- [The desk opens at the discipline last chosen, where there is no tick (`floor-console`,
  kept across the console)] → The line above the list says where arrivals are ticked and links
  there.
- [A substitute takes two tabs: Data, then the tick on Prezence] → Accepted. It follows from
  the owner's decision that check-in edits nothing.
- [A registration cancelled in the office after the close leaves the live roster and so the
  desk's list, while the snapshot keeps it] → As today. N and Data read the snapshot.
- [The root colour rule reaches office screens] → It only replaces browser blue, which the
  prohibitions already rule out. Office screens with ticks are looked at once.

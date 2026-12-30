## 1. The desk answer

- [x] 1.1 In `checkin.desk()`, build a team's entries for its members and lineup together, with `fielded`; verify with a test that a member outside the lineup is still among `persons`
- [x] 1.2 Add `enters` to `DeskEntryOut`; verify with tests that it follows arrival and withdrawal while open, and that after the close a late arrival stays out and the frozen entrants stay in
- [x] 1.3 Sort each person's entries in the order of `roster.disciplines`; verify with a test of a person holding an individual and a team entry where the team discipline comes first
- [x] 1.4 Add `paid` to `DeskTeamOut`, and `persons_entered` and `persons_arrived` to `DeskDisciplineOut`; verify with a test that teams and fencers are counted apart and a withdrawn team is left out of both

## 2. The lineup on Data

- [x] 2.1 Add `PUT /sheet/{discipline}/teams/{team}` over `datasheet.edit_team`, which corrects the name, binds by HR ID, checks bounds and other lineups, and writes in one transaction; verified by tests for a substitute, a rename, a person in another lineup, a floor-formed team, a closed discipline, and that a refusal changes nothing
- [x] 2.2 Remove `PUT /checkin/lineups`, `POST /checkin/locals` and their schemas, drop their tests, and remove both addresses from `api_v1/registry.py` and `tests/test_tenant_isolation.py`, once 3.6 has deleted `LineupEditor.tsx`; verify that nothing in `backend/` or `frontend/` still names them
- [x] 2.3 Verify the backend: `pytest tests/floor/test_floor_checkin.py tests/floor/test_floor_datasheet.py tests/floor/test_floor_boundary.py tests/test_tenant_isolation.py`, `ruff check .` and `basedpyright` pass
- [x] 2.4 Write `floor/data/EditTeam.tsx`, opened by "Upravit" on the team's row; verified by tests that a lineup outside its bounds cannot be saved, that a swap sends one team, that abandoning sends nothing, and that a refusal keeps the window open
- [x] 2.5 Draw the row actions of `SheetTable.tsx` and `TeamSheetTable.tsx` as icons keeping their names; verify the existing Data tests find them by accessible name

## 3. The desk

- [x] 3.1 Bring the new fields into `floorApi.ts` and the test fixtures; verify `npm run typecheck` passes
- [x] 3.2 Write `deskModel.ts`; verify with unit tests on the spec's scenarios: both orders, Czech letters, "von Muster", a one-word name, "pek vac", a fencer bringing the team, paid in part, the filter keeping a row just ticked
- [x] 3.3 Write `EverybodyList.tsx` and `NameHeading.tsx`; verify with tests that a tick calls `arrive` once, that no withdrawal is offered, and that the heading switches the order and says so
- [x] 3.4 Write `EntrantList.tsx`; verify with tests that an arrived entrant offers the withdrawal, an absent one does not, a withdrawn one offers the undo, a closed discipline offers neither, and no row has a tick
- [x] 3.5 Write `TeamList.tsx`; verify with tests that only a team's row offers the withdrawal, that a team with nobody arrived is listed without it, and the 3 / 4 state
- [x] 3.6 Rebuild `CheckinTab.tsx` over the three lists with search, filter, the line explaining the italics and its link; delete `PersonRow.tsx` and `LineupEditor.tsx`; verify with tests for one and for two disciplines
- [x] 3.7 State counts with units in the panel and in the close confirmation, with the gate at its discipline only; verify with tests for "Všichni", an individual, a team and a closed discipline
- [x] 3.8 Write the cs and en texts with their plural forms and remove those no longer used; verify by searching for each removed key

## 4. Look

- [x] 4.1 Replace the six `accent-color` rules by one at the root of `index.css`; verify in the browser that no tick on floor Setup, office Setup, payments and the export panel is blue
- [x] 4.2 Style the desk per design D7 and drop the unused `.floor-gates`, `.floor-entries`, `.floor-arrived`, `.floor-withdrawn`, `.floor-search` and `.floor-lineup` rules; verify that no component still names them and no hex value or weight of 600 or more was added
- [x] 4.3 Lay out the narrow desk: the club under the name, targets of 44px; verify at 390px that the page does not scroll sideways

## 5. The whole

- [x] 5.1 Replace the "TBD" purpose of `openspec/specs/floor-checkin/spec.md` by one sentence; verify `openspec validate rework-floor-checkin --strict` passes
- [x] 5.2 Run `npm run typecheck`, `npm run check`, `npm test` and `npm run build` in `frontend/`, and `pytest tests/floor` in `backend/`; verify all pass
- [x] 5.3 Walk through in the browser on a team tournament and on one with two individual disciplines: tick, search, both orders, filter, withdraw and undo a fencer and a team, swap a substitute in on Data and tick them; verify each against the spec and leave the local data as it was found

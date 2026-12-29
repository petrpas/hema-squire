## 1. The choice is stored

- [x] 1.1 Add `public_roster` to `ExtraItem` with a migration after `b7e3a9c5d1f2` that sets existing rows to true; verify `uv run alembic upgrade head` and a downgrade both run
- [x] 1.2 Add the field (default true) to the console's `ExtraItemIn`/`ExtraItemOut` and set it in `update_extra_item`; verify with a test that an item saved as unlisted reads back unlisted, and stays so through a change of category and back
- [x] 1.3 Classify the column in `account_deletion.py` if its coverage check asks for it; verify `pytest tests -k account_deletion` passes
- [x] 1.4 Carry it in `export_json.py` as schema 28, an older document loading as listed; verify with a round-trip test and an older-document test in `test_export_json.py`

## 2. Public readers follow it

- [x] 2.1 Put the one rule in `entrants.py`, for a loaded item and as an SQL condition, and use it in `rosters`; verify in `test_entrants.py` that an unlisted side event has no roster while a listed one beside it does, and that the afterparty has none even with the flag true
- [x] 2.2 Use the SQL condition in `list_counts._program_entrants` and `metered_program_items`, and drop their import of `PUBLIC_EVENT_CATEGORIES`; verify in `test_list_aggregates.py` that an unlisted item reaches neither the counts nor `familiar`
- [x] 2.3 Verify in `test_link_preview.py` that an event's card leaves out an unlisted capped item
- [x] 2.4 Verify in `test_item_capacity.py` that an unlisted item still states its free places

## 3. Public API and MCP

- [x] 3.1 Add the described field to v1 `ExtraItemIn`, `ExtraItemPatch` and `ExtraItem`, saying it has an effect for `seminar` and `other_action` only; verify that a v1 patch of another field leaves an unlisted item unlisted
- [x] 3.2 Regenerate the snapshot with `uv run python ../scripts/api_v1_snapshot.py`; verify `pytest tests/api_v1 tests/mcp_server` passes

## 4. Setup and the public detail

- [x] 4.1 Add `public_roster` to the item types in `api.ts` and to the test fixtures that build items; verify `npm run typecheck` passes
- [x] 4.2 Move the item's detail line out of `ExtraItemsSection.tsx` into `setup/ExtraItemSubrow.tsx` with no change in behaviour; verify the existing Setup tests pass
- [x] 4.3 Add the checkbox with its hint for `seminar` and `other_action`, new items starting ticked, and include it in the row's dirty check and saved input; add the texts to `cs.json` and `en.json`; verify with a component test that it is offered for those two categories only and that unticking it saves the item as unlisted
- [x] 4.4 Make an event's Entrants tab in `TournamentDetail.tsx` depend on category and flag, and correct the comments naming the mirrored constant; verify with a test that an event whose only seminar is unlisted offers no Entrants tab

## 5. Checks

- [x] 5.1 Run `uv run ruff check .` and `uv run basedpyright` in `backend/`, and `npm run typecheck`, `npm run check`, `npm test` and `npm run build` in `frontend/`; verify all pass
- [x] 5.2 In the running app, untick a side event in Setup and verify that its roster disappears from the public entrants and its old address is not found, while registration still offers it

## 6. Fill is public whether or not the names are

- [x] 6.1 Meter every capped action category on an event's card, listed or not, and give the link preview its own query of listed items; verify in `test_list_aggregates.py` that an unlisted dormitory and an afterparty are metered and goods are not, and that `test_link_preview.py` still passes
- [x] 6.2 State `entered` in `item-availability` from the same count as the meters; verify that a row the organizer removed leaves `entered` but not `taken`
- [x] 6.3 Draw the count and meter in the detail's other actions, linked to the roster where there is one, and in the Setup preview without a link; verify with component tests for a listed, an unlisted, a full and an uncapped item
- [x] 6.4 Run the checks of 5.1 again and see the detail in the running app; verify all pass

## 1. The bouts' order

- [x] 1.1 Take the new order for 5, 6 and 7 into `engine/pool_order.py` (design D2); verify by the engine test that every pair meets once and that no fencer of a pool of 5 to 10 has two bouts running

## 2. The sheet

- [x] 2.1 Write `floor/typst/pool_sheet.typ` for 3 to 10 fencers after the owner's templates (design D1, D3, D4, D5); verify by a test that sizes 3 to 8 give one page and 9 and 10 two, with a long tournament name, a long discipline and long names
- [x] 2.2 Fill it from the pool's stored bouts (design D2); verify by a test that the bouts handed to the template equal the pool's bouts in order
- [x] 2.3 Add the endpoint for the whole discipline and move the single sheet onto the same function (design D6); verify by API tests that pages follow the pools' numbers, that it is refused before the announcement, and that without a schedule no piste or start is stated
- [x] 2.4 Remove the five old floor templates; ask the owner before removing `app/typst/templates/pools/` (the owner agreed to the five `pool_table_*.typ`)
- [x] 2.5 Open the discipline's PDF with the pools for the wall (design D8); verify by a test that they take one page before the sheets, two for 30 pools, and none before a single sheet
- [x] 2.6 Head the score columns with initials (design D9); verify by a test that no two in a pool are the same

## 3. The piste screen goes

- [x] 3.1 Remove `ring.py`, its routes, the `piste` arguments and `not_this_piste` (design D7), and its entries in `main.py`, `api_v1/registry.py` and `account_deletion.py`; verify that `tests/floor`, `test_tenant_isolation.py` and `test_tournament_delete.py` pass without their ring parts
- [x] 3.2 Drop `floor_ring_keys` in a migration; verify upgrade and downgrade by a migration test
- [x] 3.3 Remove `RingScreen`, `RingKeys`, the route, the client calls and the styles, and move the three shared texts (design D7); verify that no `floor.ring` or `floor-ring` is left in `frontend/src` and the locale parity test passes

## 4. The button

- [x] 4.1 Put "Vytisknout skupiny" into the panel for running, complete and closed pools; verify by component tests that it opens the discipline's PDF and is absent before the announcement

## 5. Finish

- [x] 5.1 Print pools of 5, 8 and 9 from the running app; verify by eye that nothing is cut and rows can be written in
- [x] 5.2 Run `uv run ruff check .`, `uv run basedpyright`, `uv run vulture` and `pytest tests/floor`; from `frontend/`, `npm run typecheck`, `npm run check` and the floor tests; verify all pass

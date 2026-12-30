## 1. Places and fencers apart

- [x] 1.1 Give `PoolConfig` each pool's wave in place of the wave sizes (design D2); verify `test_floor_draw_port.py` yields the same pools
- [x] 1.2 Add `snake`, `drawn` and `drawn_score` in a migration (design Migration Plan); verify by a migration test on an announced draw
- [x] 1.3 Number pools by the plan's ordinal, sorted as numbers (design D3); verify by a test with twelve pools that each number matches its activity

## 2. Swaps

- [x] 2.1 Swap two pools (design D4); verify by API tests that the snake, club and nationality parts are unchanged, number, wave, piste and start stay, and a barred member is refused by name
- [x] 2.2 Take swaps back (design D5); verify by a test that fencer and pool swaps are both undone after the plan's weights were changed
- [x] 2.3 Return club, nationality, team, `altered` and the score as drawn; verify by an API test of the pools view

## 3. The screen

- [x] 3.1 Add the mark tokens and the note in `CLAUDE.md`; verify contrast of at least 3:1 on `--paper-raised` and chroma below `--stamp` by a token test
- [x] 3.2 Build the tile, the pool with its head, and the grid with its list form for no schedule; verify by component tests of the grid's cells, of an empty cell and of the list
- [x] 3.3 Assign the marks as a pure function (design D7); verify by unit tests of order, of the unmarked most frequent nationality and of the nineteenth value
- [x] 3.4 Build the panel: score, highlight, "Aktivovat režim výměn", "Vrátit výměny", and the confirmation of "Rozlosovat znovu"; verify by component tests that swaps start off and that redrawing an altered draw asks first
- [x] 3.5 Pick and swap tiles and pools; verify by component tests that a first seed can be picked, a picked one reports `aria-pressed`, and a second pick in the same pool moves the selection
- [x] 3.6 Add the texts in Czech and English; verify the locale parity test passes

## 4. Finish

- [x] 4.1 Run the app on a discipline with two waves, on one without a schedule and on a phone width; verify the grid, the list and the drawer by eye
- [x] 4.2 Run `uv run ruff check .`, `uv run basedpyright` and `pytest tests/floor`; from `frontend/`, `npm run typecheck`, `npm run check` and the floor tests; verify all pass

## 5. After the first look

- [x] 5.1 Number pools by wave in the planner (design D11); verify by engine tests that thirteen pools on five pistes run 1–5, 6–10, 11–13, and that started and pinned pools keep their number
- [x] 5.2 Let first-row seeds be swapped and mark what is picked in the stamp's color; verify by an API test, a component test and by eye

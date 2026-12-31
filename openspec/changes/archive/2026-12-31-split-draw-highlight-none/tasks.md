## 1. The choice

- [x] 1.1 Replace `null` by `"none"` and `"detail"` in `useDrawChoices`, `DrawView` and `DrawPanel` (design D1), and offer "detail" second; verify by a component test that "nic" is preselected and that neither "nic" nor "detail" frames a tile
- [x] 1.2 Add the "detail" text in Czech and English; verify the locale parity test passes

## 2. The tile

- [x] 2.1 Leave out the team, nationality and club in "nic"; verify by component tests that a tile reads name and seed alone in an individual and in a team discipline, and gains its other lines in "detail" and with the club highlighted
- [x] 2.2 Give a tile that can be picked a height of at least 44px below 768px (design D4); verify by measuring it in the browser at 390px

## 3. Finish

- [x] 3.1 Run the app on a draw with two waves and on a team discipline; verify by eye all choices with swaps off and on, and that a picked tile keeps its size
- [x] 3.2 From `frontend/`, run `npm run typecheck`, `npm run check` and the floor tests; verify all pass

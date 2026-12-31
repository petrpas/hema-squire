## 1. Refusals reach their fields

- [x] 1.1 In `plan/useWorkbench.ts`, bring the field paths to one form (design D1). Verify with tests in `planTab.test.tsx`: a 422 at `days.0.segments.0.name` on saving, and one at `skeleton.days.0.segments.0.name` on asking, each mark the field, the segment and the day
- [x] 1.2 Add `floor.errors` texts for `too_short`, `too_long` and `out_of_range` to `cs.json` and `en.json`. Verify that the tests of 1.1 read the new text, not "Tato hodnota neprošla."

## 2. The save says how it ended

- [x] 2.1 Take the sentence for a refusal out of `SkeletonCheck.tsx` into a function of its own. Verify that the existing tests of Kostra's context box pass unchanged
- [x] 2.2 Make the workbench's save answer `stored`, `refused` with its reasons, or `failed` (design D2). Verify with a test that a stored save whose reload fails still answers `stored`
- [x] 2.3 Hold the chosen day and segment in `PlanTab` and hand the console a function that opens Kostra at the first refused segment (design D4). Verify that the selection is still kept between Kostra and the variants

## 3. The dialog

- [x] 3.1 Move the dialog to `floor/LeaveDialog.tsx` with the states of design D3, with its texts in both languages. Verify in `floorConsole.test.tsx`: a refused save keeps the dialog open with its reason; "opravit" shows the refused segment, also from a variant; "zahodit a odejít" leaves; a failed save can be tried again; Escape during a save does nothing
- [x] 3.2 Add the layout for three actions to `index.css` (design D6) and use it in `LeaveDialog` and `FioAuthorizationDialog`. Verify by screenshots in both languages at 1400px and 375px: no label wraps on the wide screen, and the buttons stack on the narrow one

## 4. The top bar asks

- [x] 4.1 Turn the pending tab into a pending leave and guard the header's links (design D5). Verify with tests: the logo and a stage link ask on Plan and on Setup, leaving goes to the link's address, a click with Ctrl is let through, and nothing asks without a draft
- [x] 4.2 Give `AccountMenu` the optional leave prop for signing out and for a tournament just created. Verify with a test that signing out waits for the dialog, and that the menu's existing tests pass unchanged

## 5. Finish

- [x] 5.1 From `frontend/`, run `npm run typecheck`, `npm run check`, and the tests of `src/floor`, the account menu and the payments dialogs; verify that all pass
- [x] 5.2 In a browser, on a copy of the database, leave Plan with an empty segment name by the rail and by the logo; verify that the dialog names the segment, "opravit" goes to it, and after the correction "uložit a odejít" leaves

## Why

Leaving the Plan tab with an unsaved skeleton does not work when the save is refused. The
organizer chooses "uložit a odejít", the dialog closes without a word, Plan stays, and the
next attempt opens the same dialog again. The reason is hard to find: some refusals mark
no field at all. The dialog's three buttons are also squeezed together, and the links in
the top bar leave without asking and drop the draft.

This change belongs to the floor context.

## What Changes

- **The leave dialog's layout.** Cancelling stands on the left. The two ways to leave stand
  together on the right, with space between them and each label on one line.
- **A refused save is told in the dialog.** The dialog stays open, says that the skeleton
  was not saved, and lists each reason with its segment. It offers "opravit" and "zahodit a
  odejít". "Opravit" opens Kostra at the first segment with an error.
- **A save that fails for another reason** (no connection, a server error) also keeps the
  dialog open, says so, and lets the organizer try again.
- **Every refusal marks its field.** An empty name or a length out of range is now marked at
  its field, its segment and its day, as the other refusals are, and says what is wrong.
- **The top bar asks too.** The logo, the stage links and the account menu ask about unsaved
  changes, as the rail does. This holds for Plan and for floor Setup.

Not included: the browser's back button, closing the browser tab, and the office console's
Setup, whose top bar has the same gap.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `floor-plan`: a refused or failed save from the leave dialog is told in the dialog, which
  offers to go to the error; a refusal of any kind is stated at its field.
- `floor-console`: a new requirement that the ways out in the top bar ask about unsaved
  changes, as the rail does.

## Impact

- **Frontend, floor:** `FloorConsole.tsx` (the guard and the dialog, which moves to its own
  file), `plan/PlanTab.tsx`, `plan/PlanDay.tsx`, `plan/useWorkbench.ts`,
  `plan/context/SkeletonCheck.tsx`.
- **Frontend, shared:** `AccountMenu.tsx` gains one optional prop. `index.css` gains the
  layout for dialogs with three actions, which `payments/FioAuthorizationDialog.tsx` also
  takes; that is a change of looks only.
- **Texts:** `cs.json` and `en.json`.
- **Backend:** no change to the API, the data or the validation.

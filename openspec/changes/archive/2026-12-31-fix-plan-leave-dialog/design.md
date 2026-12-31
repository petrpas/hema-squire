## Context

See proposal.md for the motivation. What shapes the approach:

- `FloorConsole` holds `dirty` and the pending tab. Plan hands it the skeleton's save as a
  function answering true or false, so the console cannot know why a save was refused.
- A refusal comes from two places, with two forms of path:

  | Source | Example | Path |
  |---|---|---|
  | `setup.save_draft` | a window with one end | `0.segments.0.window_end` |
  | the request model, on save | an empty name | `days.0.segments.0.name` |
  | the request model, on asking | an empty name | `skeleton.days.0.segments.0.name` |

  The Plan tab reads only the first form. The other two mark nothing and fall back to
  "Tato hodnota neprošla."
- The day and the segment shown are state inside `PlanDay`, out of reach of the dialog.
- The app runs on `BrowserRouter`. React Router's `useBlocker` needs a data router.

## Goals / Non-Goals

**Goals:**
- One guard in the floor console that every way out in its chrome goes through.
- One place that turns a refused skeleton save into reasons, used by the dialog and by
  Kostra's context box.

**Non-Goals:**
- Moving the app to a data router, and with it guarding the back button.
- A `beforeunload` prompt on closing the browser tab.
- The office console's guard.
- Changing where a refused "Uložit kostru" or "Navrhnout varianty" leaves the organizer.

## Decisions

### D1: The paths are made one form in the frontend
`useWorkbench` strips a leading `skeleton.` and then a leading `days.` from each field path
before keeping the errors. `k.<discipline>` is left as it is.

*Alternative:* have `save_draft` report `days.0.…`. That is the truer path, but asking still
adds `skeleton.`, so the frontend would have to strip a prefix anyway.

`floor.errors` gains texts for `too_short`, `too_long` and `out_of_range`, the codes the
request model gives. They name no bound, because `fieldErrors` does not read the nested
`params`.

### D2: The save answers with an outcome
The save returns one of:
- `stored`;
- `refused`, with the reasons as sentences;
- `failed`.

The sentences are built by one function taken out of `SkeletonCheck`, so the dialog and the
context box say the same thing. The outcome is `stored` once the PUT succeeds. If reading the
skeleton back then fails, that is not a refusal and does not hold the organizer on Plan.

### D3: The dialog is its own component with a state
`LeaveDialog.tsx` in `src/floor/` holds the state; `FloorConsole` only says what is pending.

```
  asked ──save──▶ saving ──stored──▶ leave
    ▲               │
    │               ├─refused─▶ reasons   [zahodit a odejít] [opravit]
    └──save again── └─failed──▶ asked, with a line saying it failed
```

While saving, the buttons are disabled and Escape does nothing, so a save finishing late
cannot navigate after the dialog was dismissed. In the refused state Escape closes the
dialog and stays on Plan.

Floor Setup keeps its two-button dialog and texts, drawn by the same component.

### D4: "Opravit" needs the day and segment held by the Plan tab
The chosen day and segment move from `PlanDay` to `PlanTab`, passed down as a value and a
setter. Plan hands the console a second function beside the save: it opens Kostra and picks
the first refused segment, by day and then by order. A refusal that names no segment (a pool
count) only opens Kostra.

### D5: The top bar is guarded where its clicks arrive
`pending` becomes a function that performs the leaving, not a tab. The header gets one
`onClickCapture`: while the tab is guarded, a plain left click on a link is prevented and its
address becomes the pending leave. React Router's `Link` does not navigate on a prevented
event, and the menu's own click handler still closes the menu. A click with a modifier key
opens a new browser tab, which loses nothing, and is let through.

Two ways out in the account menu are not links: signing out, and the move to a tournament
just created. `AccountMenu` gets an optional prop that receives the leaving function. Without
it the menu behaves as today, so its other users are untouched.

*Alternative:* wrap every `Link` in a guarded one. That touches each call site, and a link
added later would be missed.

### D6: Three actions get a layout of their own
A modifier on the dialog widens it to 32rem, and the leaving actions sit in a group at the
right end. `.modal-actions` gets a gap, and may wrap where a label is long. Below 480px the
group dissolves and all buttons stack at full width in the same order, as now. No color,
radius or shadow is added.

### Imports across the floor boundary
None are added. The backend's `app.floor` is not touched. The frontend's floor directory
goes on importing `Modal`, `AccountMenu` and `routes`, as today.

## Risks / Trade-offs

- **A link outside the header is not caught by D5.** → Setup and Plan hold no such link
  today. The guard function is there for one added later.
- **The gap on `.modal-actions` reaches every dialog.** → With two buttons spread to the
  edges it changes nothing until they would touch. The two other dialogs with three actions
  are checked by eye.
- **Moving the chosen day and segment up can lose the selection on switching to a variant.**
  → The spec requires it kept, and the state now lives above that switch.
- **`split-pool-results` is being implemented in the same files** (`FloorConsole.tsx`,
  `index.css`, both text files). → Start this change once that one is committed.

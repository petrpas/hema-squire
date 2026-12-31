## Context

`pools.reopen` and its two routes (`GET` and `POST …/floor/pools/{discipline}/reopen`) have
existed since `add-floor-pools`. Reopening deletes the bouts, the marks and the pin, and keeps
the pools with the draw's own state, so "Vrátit výměny" works afterwards. `poolsApi.reopen` and
`poolsApi.reopenPreview` are in the client, and nothing calls them.

Four things do not fit yet:
- the preview always answers `sheets` and `pools_pin`, and leaves out the marks and the
  itineraries;
- the refusal's reason, `results_recorded`, is the one that reopening closed pools uses, and its
  text speaks of the bracket;
- pools can be closed without any result, when every bout has a fencer marked "Nepokračuje".
  Reopening the draw then leaves `closed_at` and the frozen ranking behind;
- the text on `ranking` for reopening closed pools is "Znovu otevřít skupiny", so this action
  needs a name of its own.

No import crosses the floor boundary.

## Goals / Non-Goals

**Goals:**
- The server's reopening gets its place on the screen and keeps the rules it has.

**Non-Goals:**
- Changing what reopening check-in or reopening closed pools does.
- Erasing results.

## Decisions

**D1. The action is "Znovu otevřít los".** It undoes "Vyhlásit los" and stands on the same tab.
"Znovu otevřít skupiny" stays on `ranking`, where it undoes "Uzavřít skupiny". One name for both
would leave the organizer guessing which step is undone.

**D2. The gate is a component of its own,** `pools/DrawGate.tsx`, under `PrintSheets` in the
announced panel. It follows `checkin/DisciplineGate.tsx`: load the preview, show it in `Modal`,
confirm. The button is `secondary`, since it goes back a step.
`DisciplineGate` is not made generic: it also closes check-in and words its impact, and the two
would share little beyond the list.

**D3. Whether to offer it is read from the view.** The pools view already carries every bout, so
the gate shows the button when no bout has an outcome, and the line otherwise. The server still
decides: it refuses on confirming, and the view is read again after a refusal.
*Alternative:* always offer the button and list the refusing bouts in the dialog, as check-in
does. From the first result to the end of the day the button would lead only to a refusal, with
a list of up to every bout.

**D4. The preview lists what there is.** `reopen_preview` answers `sheets`, `pools_pin`,
`itineraries`, and `stopped` only where a mark exists. Its texts move from
`floor.checkin.invalidated` to the pools' texts, since check-in never lists `sheets` or
`pools_pin`.

**D5. Reopening refuses with its own reasons.** Recorded bouts refuse with `bouts_recorded`,
so the text can speak of pool bouts and `results_recorded` keeps meaning the bracket. The
preview's `refusals` stay as they are. Closed pools refuse with `pools_closed`, which has its
text. The organizer reopens them on `ranking` first, which also keeps the rule about the
elimination's results in one place.

**D6. The officials are left alone.** Their assignment is re-run when the draw is announced
again, as it is now. Re-running it on reopening would move people for the few minutes in
between.

## Risks / Trade-offs

- [Old printed sheets stay at the pistes after a new announcement] → the confirmation names
  them first. The sheets carry no version, and this change adds none.
- [After reopening, publishing a plan discards the draw, as with any draw not announced] → the
  publishing confirmation already says so.
- [After reopening, "Rozlosovat znovu" asks only where there are swaps, so one click replaces
  pools that had been announced] → accepted: reopening was itself confirmed, and redrawing is
  one of its purposes.
- [A result saved in the same instant as the reopening could be deleted with its bout] → the
  check and the delete run in one transaction a moment apart. The action is offered only before
  the first result, so the window is accepted.

## Why

The day skeleton (`add-day-skeleton`) is where a plan is decided. Today it is edited in
a dialog under floor Setup → Rozvrh, while its result is two tabs away, on Plan and
Rozvrh. An organizer iterates the two together: set a segment's bounds, ask for
variants, see where it lands, adjust. The owner wants that loop on one screen
(explore session 2026-11-21):
- the skeleton form on the Plan tab;
- beside it, after each run, each variant drawn as blocks aligned with the form;
- the form prefilled with a usual tournament day, so the organizer mostly edits.

This change belongs to the floor context only. It builds on `add-day-skeleton`, which
is archived first.

## What Changes

- **Setup keeps the frame.** Floor Setup → Rozvrh SHALL hold only the days: date,
  start, end. Its skeleton column and dialog go. Saving days keeps each kept day's
  skeleton.
- **The skeleton is edited on the Plan tab** (layout redrawn by the owner on 2026-11-22,
  `plan-ui/`, after the first inline form failed review).
  - A tab row: "Kostra", then one tab per variant. Plan's actions (Preference,
    Navrhnout varianty, the shown variant's choose-or-publish button) stand at its head;
    `plan` draws no operations panel.
  - A day switcher over the days Setup states, with nothing to add a day.
  - The day as a horizontal timeline: segments as columns in order, lanes as rows,
    windows as brackets under the scale. Segments are dragged, inserted, added.
  - The selected segment's detail under it: name, length ("pevná", "od–do", "určí
    plánovač"), window, and lane cards with pistes as buttons cycling ne → běžně →
    rezerva and per-discipline toggles skupiny / eliminace / finále.
  - Kostra draws the skeleton, not a simulated day: windowed segments stand in their
    windows, the rest fill the gaps, a segment the planner sizes at least 30 minutes.
  - A context box checks the skeleton: where each item is listed, and the refusals and
    incomplete points. Nothing else.
  - "Navrhnout varianty" saves the skeleton first, then plans. A refused save shows its
    reasons at the fields, and nothing is planned.
- **A richer default skeleton.** A day with no stored skeleton SHALL be offered:
  - Kontrola zbraní a registrace, fixed 60 min;
  - Zahájení turnaje, 30;
  - Skupiny, with every discipline's pools;
  - Oběd, 60 within 11:00–16:00;
  - Eliminace a finále, with every elimination and finals;
  - Vyhlášení, 30;
  - Závěr turnaje, 30.

  Every piste is regular. On a multi-day tournament each day gets the same frame, with
  the items ticked on the first day only.
- **Variants on the same timeline.**
  - Each variant is a tab stating each day's end and each discipline's k; the working
    version is stamped "pracovní" and keeps a "Pracovní" tab when no new variant matches it.
  - Its timeline draws a block per discipline and item in each lane, with "N ze M" where
    an item is split across segments, slack where a lane ends early, idle time.
  - The segment's detail is read only, with "upravit v kostře", entered → planned length
    and window, the result per lane, a pin of the discipline's k, and piste load.
  - The context box compares the selected segment across variants, then the variant's
    figures, referees, sensitivity, pins and difference from the published version.
  - One button per variant: "Zvolit jako pracovní", then "Publikovat plán", then
    "Publikováno".
- **Stale variants.** After the skeleton is edited, the variants shown stay visible but
  are marked as computed from an earlier skeleton until variants are asked for again.
- **The skeleton's incompleteness moves to Plan.** An item listed nowhere, an item out
  of order, or a lane without a regular piste badges the `plan` tab, not `setup`. The
  Plan tab shows the skeleton form even while it is incomplete. Asking for variants is
  refused with the reasons beside the rows.
- **Out of scope:** tabs for the working and published versions, and diff marks in the
  diagram (owner: "zatím bez difů"). The working version's difference stays where it
  is.

## Capabilities

### New Capabilities
- (none)

### Modified Capabilities
- `floor-setup`: the Days table holds the frame only. The skeleton column, its dialog
  and its scenarios go. A take-over out of order is named on Plan.
- `floor-day-skeleton`: the skeleton is edited and validated on the Plan tab. The
  default skeleton is the seven-segment day. Incompleteness badges `plan`.
- `floor-plan`: Kostra and variant tabs over one day timeline, a segment detail and a
  context box. "Navrhnout varianty" saves, then plans. Stale variants are marked. One
  choose-or-publish button per variant. Preferences behind a button.
- `floor-console`: Setup's waiting conditions no longer include the skeleton's. The
  `plan` badge includes them. `plan` draws no operations panel; its actions stand at
  the head of its tab row.

## Impact

- **Backend.**
  - `app/floor/api.py` and `setup.py`: days save and read without segments, and a
    kept day keeps its segments.
  - New endpoints: `GET/PUT /floor/plan/skeleton` (all days' segments), and variants
    asked with a skeleton body (save, then plan).
  - `skeleton.py`: the default skeleton.
  - `api.py` summary: the skeleton codes move from the `setup` badge to the `plan`
    badge.
  - `planning.build`: refuses on format and day codes only. Skeleton codes come back as
    field errors.
  - `engine/model.py` `Activity` and `PlanActivityOut` carry the activity's segment and
    lane (design D7).
  - Tests in `tests/floor`.
- **Frontend.**
  - `src/floor/setup/ScheduleTab.tsx` and `DayRow.tsx` reduce to the frame.
  - The skeleton editor moves from `src/floor/setup/schedule/` to `src/floor/plan/skeleton/`
    (reused, inline instead of a dialog).
  - New `src/floor/plan/timeline/`, `plan/detail/` and `plan/context/`: the tab row,
    day switch, timeline, segment detail and context box (design D5–D10).
  - The first layout's `workbench/` rows and the inline `SegmentRow` editor go.
  - `PlanTab.tsx` is rearranged.
- **No migration.** Stored skeletons stay as they are. Only the default for a day
  without one changes.

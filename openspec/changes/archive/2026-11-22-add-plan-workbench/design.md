## Context

`add-day-skeleton` (b96be41) put the day skeleton in floor Setup:
- `PUT /floor/setup/days` carries each day with its segments;
- the Rozvrh tab's `SkeletonDialog` edits them;
- `setup_missing` names what the skeleton leaves open, and that badges `setup`;
- `planning.build` refuses to plan while anything in `setup_missing` stands.

The Plan tab shows:
- the working version's difference;
- the variants, as cards with lists;
- Obsazení, pins and sensitivity;
- in the panel: asking, publishing, re-planning, pinning and preferences.

The owner wants the skeleton and its result on one screen (proposal). Decisions from
the explore session of 2026-11-21:
- asking saves, then plans;
- stale variants stay and are marked;
- the seven-segment default, items on the first day only;
- variants in tabs;
- no version tabs and no diff marks yet.

The first layout (rows aligned with the form) was replaced on 2026-11-22 by the owner's
`plan-ui/` design (D5–D10).

**Floor boundary.** Everything stays in `app.floor` and `src/floor`. No import crosses
the floor boundary: the new endpoints live in `app/floor/api.py` and use `setup`,
`skeleton` and `planning`, all floor modules.

## Goals / Non-Goals

**Goals:**
- One screen for the loop: edit the skeleton, ask, read the result, edit again.
- Floor Setup's Rozvrh tab reduced to the frame.
- A prefilled skeleton the organizer edits rather than builds.
- Each variant readable segment by segment, with the detail one click away.

**Non-Goals:**
- Tabs for the working and published versions, and diff marks in the diagram.
- Planning from an unsaved draft. Asking always stores first.
- Editing a variant's result by hand. Pins stay the way to fix a placement.
- Any change to how the planner engine plans. It only reports each activity's segment
  and lane (D7).

## Decisions

### D1. Two endpoints split days from skeletons

- **`PUT /floor/setup/days`** takes `{date, start, end}` per day. It stops accepting
  `segments`; an unknown key is refused as before. A kept day, by date, keeps its
  `floor_segments`. A removed day cascades them.
- **`GET /floor/plan/skeleton`** answers `{stored: bool, days: [{date, start, end,
  segments}]}`, with the default offered for a day without segments (D3).
- **`PUT /floor/plan/skeleton`** takes `[{date, segments}]` for days that exist. It
  validates with `skeleton.errors` and writes with `skeleton.write`.

**Rejected:** keeping one `days` endpoint and having the Plan tab send the frame back.
Two tabs would then write the same rows, and a stale frame from Plan could undo a Setup
edit.

### D2. Asking carries the skeleton

`POST /floor/plan/variants` accepts an optional body `{skeleton: [...]}`:
- with a body, it saves it as `PUT /floor/plan/skeleton` would, in the same
  transaction, and then plans;
- a refused save answers 422 with the field errors, and nothing is stored;
- without a body, it plans from what is stored, as now. Re-planning and the check-in
  impact use that path.

`planning.build` refuses on Setup's own codes only (`days`, `format:`, `take_over:`). A
skeleton code is not a refusal to build. It is answered as 409 `skeleton_incomplete`
with the codes, so the form can place them beside the rows. The engine is never run on
an incomplete skeleton.

**Why one call, not save then ask:** one click, one transaction. A refused save never
leaves variants from a skeleton that was not stored.

### D3. The default lives in `skeleton.py`

`skeleton.default_day(pistes, disciplines, takes_from, with_items: bool)` builds the
seven segments of `floor-day-skeleton`. `read_skeleton` calls it for each day without
segments:
- `with_items` is true only when no day of the tournament has a stored segment, and
  only for the first day;
- other days get the frame with Skupiny and Eliminace a finále carrying the pistes and
  no items.

**Empty fencing segments.** A segment whose lanes have pistes but no items is stored
with its lanes:
- `skeleton.write` keeps such lanes, rather than dropping them as it now does for a
  segment without items;
- the validation's `length_required` applies only with neither items nor pistes;
- `planning._segment` already drops lanes without items, so the engine sees a segment
  with no lanes and lower bound 0. It takes no time and records no slack.

Names are Czech literals, as the migration's "Turnaj" and "Přestávka" are. An English
UI shows the stored names, which are the organizer's to rename.

### D4. Badges follow the codes

`setup.setup_missing` keeps returning every code; planning and the publish gate read
it. `api.summary` splits it:
- `setup` is badged by `days`, `format:` and `take_over:`;
- `plan` is also badged by `item:`, `order:` and `pistes:`, beside its existing
  conditions.

Floor Setup's Rozvrh tab no longer shows skeleton codes.

### D5. The Plan tab's work, rearranged (redesign 2026-11-22)

The first layout (rows level with an inline form) failed review: lanes side by side
had no room for their tables ("tohle fakt nejde"). The owner had the screen drawn in
`plan-ui/` (HANDOFF.md, kostra.html, varianta.html), the visual reference for this
change. Its px positions and colours are not taken over (D9).

```
PlanTab
├─ PlanTabs            Kostra + Varianta 1…N (+ Pracovní); head actions:
│                      Preference, Navrhnout, the shown variant's button (D10)
├─ DaySwitch           one per day, marks a day with errors; no adding
├─ DayTimeline         (new, plan/timeline/) axis, columns, lane rows, windows
│  ├─ SkeletonColumn   Kostra: layout (D8), drag, insert, + dráha
│  └─ VariantColumn    variant: item blocks, N ze M, slack, idle
├─ SegmentDetail       (plan/detail/) head, length+window, lane cards
│  ├─ LaneCard         edit on Kostra; read only + result + pin on a variant
│  └─ PisteLoad        variant only
├─ ContextBox          SkeletonCheck on Kostra; SegmentAcross + VariantFigures
│                      (figures, referees, sensitivity, pins, WorkingDiff)
└─ AssignmentSection   unchanged, under, with its re-run and prints at its head
```

- **The draft** is held by `PlanTab` (was `Workbench`), with the leave guard, as before.
- **Selection** (day, segment, block) is state of `PlanTab`, kept across tabs.
- **Asking** is the head's "Navrhnout varianty"; the operations panel is not drawn for
  `plan` (floor-console delta). `VariantsAsk` moves from the panel into the head.
- **Stale** as before: a variant tab is stale while the draft differs from `askedFrom`.

The old `SkeletonForm`, `VariantRows` and `SegmentDetail` (row form + ScheduleGrid
slice) go. `SegmentRow`, `LaneEditor`, `PisteChoice` and `ItemTicks` are replaced by
the detail's `LaneCard`; `skeleton.ts` (draft helpers) stays.

**Rejected:** keeping the per-pool `ScheduleGrid` slice in the detail. Rozvrh draws
the day to the pool; the timeline draws it to the item, which is what the skeleton is
decided at.

### D6. One timeline, two fillings

`DayTimeline` lays the day out from a list of columns `{segmentId, start, end, lanes:
[{blocks}]}` and a scale fitted to the panel's width, with horizontal scroll below a
minimum minutes-per-pixel. Kostra and a variant only differ in how the columns are
built:
- **Kostra** builds them from the draft alone (D8).
- **A variant** builds them from `metrics.segments` and the activities. Each activity
  carries the index of its segment and lane (D7). Blocks group the activities of one
  lane by discipline and item (pools; elimination rounds; final and third place). A
  lane's end is its last activity; the rest to the segment's end is slack.

**"N ze M".** For pools, N is the pools in this segment, M the discipline's k. For an
elimination, rounds here of all rounds. Blocks of one item in several segments share a
key; selecting one marks all.

### D7. Activities name their segment and lane

The engine's `Activity` gains `segment: int | None` (the segment's id, as
`SegmentPlan.segment` names it) and `lane: int | None` (index within the segment), set
by `schedule` where it places the activity in a lane; `floor_plan_activities` stores
both (migration `floor_0012`, NULL in older versions) and `PlanActivityOut` carries them
as `segment_id` and `lane`. For an older version the frontend falls back to the
segment whose span holds the activity. The frontend never infers them from times, which a
window's idle time or a zero-length segment would make ambiguous. No other backend
change: piste load, lane ends and counts are derived in the frontend from activities.
The engine stays pure; the fields are plain ints on the frozen dataclass.

### D8. Kostra's layout

The first estimate simulated the day: each segment after the one before, at a planned
or entered length. It drew Oběd at 12:45 outside its 12:00–13:00 window, since a
simulation that only pushes later cannot honour a latest end. The owner ruled
(2026-11-22): Kostra does not simulate. `skeletonColumns(day)`:
- **anchors:** a segment with a window is centred in it where the window is wider than
  its determined length; else it starts at its earliest start, or ends at its latest
  end where only that is given;
- **gaps:** the segments between two anchors (or the day's start or end) are laid in
  order from the gap's start; a fixed length or a maximum is taken as is, and the
  segments without either share the remaining minutes equally, each at least 30 or its
  minimum;
- **no variant input:** planned lengths are not used, so an edit shows at once and
  nothing is marked "≈". The head states the entered length.

Overruns are drawn as they fall (blocks overlap the next anchor); judging them is the
planner's.

### D9. Colours from the existing pastel pairs

Disciplines take the four pastel pairs `--file-blue`, `--seal-green`, `--form-yellow`,
`--ledger-red` (each with its ink), in discipline order, repeating beyond four. They
are pastels and do not count as a second saturated colour (`design-system`), so no
carve-out is needed and `tokens.css` gains nothing. A block always names its discipline
in words, so a repeated colour is never the only cue. Night skin: the same tokens, which
it already redefines.

From `plan-ui/` the implementation takes the structure only: no `#FFFFFF` (cards are
`--paper-raised`), no weight 600 (500), no inline hex, the stamp as the app's existing
stamp. The piste button's three states: "ne" outlined faint, "běžně" filled ink,
"rezerva" dashed ink outline; the state is in its accessible name.

### D10. One button for choose and publish

`VariantAction` reads the shown variant against the working and published versions:
- not working → "Zvolit jako pracovní" (`POST choose`);
- working and differing from published, or none published → "Publikovat plán",
  opening the existing gate with its obstacles;
- the published version, with no working one → "Publikováno (verze n)", disabled.
  Publishing turns the working row into the published one, so the two are never both
  present for one plan; a stored version holds its creation time, not its
  publication's, hence the version number.

**The working version among new variants.** After a new ask, the working version may
match none of the variants. It then keeps a "Pracovní" tab after them, built from the
working version's stored plan, so it can still be published and compared. With no
working version, the published one keeps a "Publikovaná" tab the same way. Variants are
compared with stored versions by k per discipline and every activity's place.

## Risks / Trade-offs

- **[Two places write days]** Setup writes the frame, Plan writes skeletons. A Plan
  save naming a date Setup has since removed is refused as `unknown_day`. The form
  reloads after any save, so a stale day tab does not linger.
- **[Asking now writes]** An organizer exploring "what if" overwrites the stored
  skeleton. The working and published versions do not change until a variant is
  chosen or published, and the previous skeleton is not kept. → Stated in the panel
  beside "Navrhnout varianty": "uloží kostru a navrhne varianty".
- **[A long day on a narrow panel]** A 10-hour day at a readable scale is wider than a
  laptop panel. → The timeline scrolls sideways under a minimum scale; the selected
  segment is scrolled into view.
- **[Drag on a timeline]** Dragging is mouse-only. → The detail's earlier/later arrows
  do the same from the keyboard.
- **[An empty fencing segment hides a mistake]** A second day whose Skupiny has pistes
  and nothing ticked plans nothing, silently. → Items listed nowhere are still named
  incomplete, so a discipline forgotten everywhere is caught. One placed elsewhere is
  intended.

## Migration Plan

No data migration. Stored skeletons stay. A stored segment without items but with lanes
cannot exist yet, so D3's change to `write` affects new saves only. Deploy order: archive
`add-day-skeleton`, then this change.

## Open Questions

None. Diff marks are deferred by the owner. Settled from `plan-ui/` HANDOFF: finals are
the final and the third-place bout; their order on a piste is the planner's, changed
only by a place pin; finals listed in several segments may run in any of them.

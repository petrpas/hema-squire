## Why

`add-qualification-criteria` lets the organizer state each discipline's
conditions, but nothing checks a registration against them. A Master who
enters Longsword Basic shows up on the Basic roster exactly like everyone else.
The organizer has to hold every tier's thresholds in their head and read the
rating column row by row.

This is the second half of the owner's split (2026-12-06; draft
`openspec/tiers.md`). The console marks, on the rosters the organizer already
reads, every row whose HEMA Ratings figures do not meet its discipline's
conditions.

## What Changes

- **Evaluation, as of now.** Each row of an individual discipline that carries
  HEMA Ratings conditions is evaluated against the figures the row shows.
  - The figures are the replayed ones, so an organizer's typed rating is the
    one judged.
  - Nothing is stored or frozen at registration. A rating refresh can turn a
    row red or clear it.
  - Free-text conditions and team disciplines are never checked.
- **Unrated means amateur** (owner, 2026-12-04). A fencer is read as rating 0
  and rank +∞ in each of these cases:
  - they have no HEMA Ratings profile
  - their profile holds no rating in the category
  - their profile page is gone
- **Inactive means unranked** (owner, 2026-12-06). HEMA Ratings gives no rank
  to a fencer who has not competed for 24 months; its page reads "Inactive"
  and still states a rating. Such a fencer is read as rank +∞ with their
  rating kept.
  - The rank cell now reads "neakt." on screen instead of standing empty, for
    every tournament.
  - A real snapshot holds 16 such fencers among 40 sabre ratings.
- **Not fetched yet is waiting, not amateur.** A fencer bound to a profile
  whose category the latest snapshot did not ask for is "waiting". A waiting
  row is never marked, and the rail card counts it.
  - Fetching stays the organizer's full refresh. There is no partial fill and
    no automatic fetch. The owner wants every rating on a roster to come from
    the same moment (2026-12-06), so the `tiers.md` D5/D6 fill and scheduler
    pass are dropped.
- **A snapshot remembers which categories it asked for**, not only whom it
  asked. Without that, a discipline added after the last refresh would read
  every fencer as an amateur and pass them all.
- **Marking.** A failed rating condition puts the rating cell in the alert ink
  (`--stamp`, text not fill); a failed rank condition does the same to the rank
  cell. The cell's hint names the conditions failed. This applies:
  - on the Export phase's discipline tabs
  - in Fronta, which has no rank column, so a failed rank condition marks the
    name cell there
- **"Beru na vědomí"** (owner, 2026-12-06).
  - The organizer can accept a marked row. The acceptance is a manual edit in
    the log, like every other one.
  - The accepted row reads grey with the manual-edit mark and is no longer
    counted.
  - Removing the edit from the log brings the red back.
  - A substitution clears it, as it clears a typed rating.
- **The rail card's qualification block** states the discipline's sentence,
  "N mimo kritéria", "M přijato", and that free text is not checked. The
  waiting count is already there.
- **The marks stay on screen.** The clipboard, the spreadsheet export and the
  roster print carry values, never judgement.
- **The dialog of `add-qualification-criteria`** gains a note: HEMA Rank
  reaches active fencers only, and a rating condition reaches the inactive.
  That capability's wording "SHALL NOT refuse, move or mail" no longer says
  "flag".

## Capabilities

### New Capabilities
- `qualification-check`: covers how a registration is evaluated against its
  discipline's conditions:
  - which figures are judged, how missing and inactive figures read, and when
    a row is waiting
  - how the result is marked on the discipline tabs and in Fronta
  - how the organizer accepts a marked row
  - what the rail card states
  - that the marks never leave the screen

### Modified Capabilities
- `hr-integration`: a snapshot records the categories it asked for, and
  "asked" is answered per fighter and category.
- `export-tables`:
  - the missing count is per fighter and the discipline's category, so a
    discipline added after the snapshot counts its fighters as waiting
  - an inactive fencer's rank reads "neakt." on screen
- `qualification-criteria` (from `add-qualification-criteria`, which must be
  archived first):
  - the dialog states that rank reaches active fencers only
  - the statement sentence drops "flag"

## Impact

- **Migration**: one new column, `hr_rating_snapshots.codes` (JSON, nullable):
  the category keyword asked per taxonomy code. No backfill; a legacy snapshot
  answers from the codes it holds ratings for.
- **Backend**:
  - `hr_sync.take_snapshot` records `codes`
  - `SnapshotCoverage` answers per (hr_id, code)
  - `qualification.qualify(...)` is added
  - `sheet._rating_maps` marks inactive slugs on the row
  - a new rule kind, `qualification_accept`, with its handler and validation;
    a substitution clears it in `_reseed`
  - `export_api.export_table` attaches the per-row result and the counts to a
    discipline tab
- **Frontend**:
  - cell marking and the accept control in `RosterTable` and `QueueRoster`
  - "neakt." in the rank cell
  - the qualification block in the rail card (`TableOperations`)
  - the manual-edits log label for an acceptance
  - the dialog note (in `QualificationDialog`, from change 1)
  - `cs`/`en` strings
- **Unchanged**:
  - no HEMA Ratings request beyond the organizer's existing refresh
  - no scheduler change, no mail
  - seating, pricing and exports unchanged
- **Depends on** `add-qualification-criteria`, which is being implemented now,
  and on its archive.

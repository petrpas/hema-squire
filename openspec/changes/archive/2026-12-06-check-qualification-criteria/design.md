## Context

`add-qualification-criteria` (being implemented as this is written) stores each
discipline's conditions in `discipline_criteria`. It exposes the conditions in
force through `qualification.in_force(tournament, discipline)`. On the
frontend, its `qualification.ts` builds the sentence. This change judges rows
against those conditions and marks them.

What exists to build on:

- **`export_api.export_table`** builds a discipline tab:
  - `sheet.base_rows` (seeded from the latest snapshot), then `rules.replay`
    (typed ratings laid over the snapshot), then `exporttables.table_rows`
  - for a discipline tab it adds `ratings_fetched_at` and `ratings_missing`
    from `hr_sync.snapshot_coverage`
  - Fronta (`QueuePhase`) reads the same endpoint, so both views get whatever
    the endpoint attaches.
- **Row maps.** A row carries `ratings` and `ranks` keyed by discipline slug.
  `sheet._rating_maps` fills them from the latest snapshot. A slug the
  snapshot has nothing for is absent.
- **`SnapshotCoverage`** knows *whom* the latest snapshot asked
  (`hr_rating_snapshots.hr_ids`, or `rated` on a legacy snapshot). It does not
  know which categories it read.
- **The rating parser.** `parse_fighter_ratings` takes the rank as the first
  number in the "Rank (current)" cell. A fighter who has not competed for 24
  months has "Inactive" there, read on hemaratings.com on 2026-12-06. Such a
  fighter is stored with `rating` set and `rank` null. The local snapshot holds
  16 such rows among 40 sabre ratings, ratings up to 1471.9, one a former
  world 37th.
- **The manual-edits log.** A typed rating is a `rating_override` rule in phase
  `export`, with audit field `rating:<slug>`. `_reseed` drops corrections made
  before a `_substituted` marker.

The owner's decisions for this change (2026-12-06):

- Fetching is the full refresh only (A). There is no fill, because ratings on
  one roster must come from one moment.
- An inactive fencer counts as unranked (a). The dialog says rank reaches the
  active only.
- Tolerance is "Beru na vědomí" (b).
- Marking also appears in Fronta.

The decisions of 2026-12-04 stand: unrated means amateur, the state is as of
now, the marking is red on the rosters, and tolerance is the organizer's.

## Goals / Non-Goals

**Goals:**

- Every individual row against HEMA Ratings conditions reads one of: meets,
  fails (which conditions), accepted, or waiting.
- A failure is visible on the cell that fails, in both views. The organizer
  can accept it. The rail card counts what is left.
- There is no false pass from "not fetched yet", from a category added after
  the snapshot, or from an inactive fencer's missing rank where a rating
  condition can catch them.

**Non-Goals:**

- Any fetch beyond the organizer's existing full refresh, including partial
  fills and scheduler passes (`tiers.md` D5 and D6 are dropped).
- Judging free-text conditions or team disciplines.
- Telling the fencer. Refusing, moving, re-pricing or mailing anyone.
- Freezing a judgement at registration.
- A historical "best rank" for inactive fencers.
- Any mark in the clipboard, the spreadsheet or the print.

## Decisions

### D1. One pure judgement, made where the tab is built

```python
def qualify(row: Row, slug: str, conditions: Sequence[DisciplineCriterion],
            asked: bool) -> Judgement
# Judgement = Meets | Fails(failed: tuple[int, ...]) | Waiting
```

`qualify` lives in `app/qualification.py`, beside change 1's `validate` and
`in_force`. Its steps:

1. No `hr_*` condition among `conditions` → `Meets`. The caller does not attach
   a judgement in this case.
2. The row has an `hr_id` and `asked` is false → `Waiting`.
3. Otherwise:
   - `rating = row["ratings"].get(slug)`, read as 0 if absent or null
   - `rank = row["ranks"].get(slug)`, read as +∞ if absent or null
   - compare every `hr_*` condition with D2 of change 1:
     - rating: `reaches` means ≥ and `short_of` means <
     - rank: `reaches` means ≤ and `short_of` means >
   - collect the positions, in `conditions`, of the conditions that fail (the console holds the list in force without ids)

An inactive fencer needs no case of its own. A null rank is +∞ whether the
fencer is unrated or inactive, and an inactive fencer's rating stays as stated.
That is the owner's (a) by construction.

The figures are read **after** replay, so a typed rating is the one judged and
the rank never is. This is the "rank is the register's" reading of
`export-tables`.

`export_table` calls `qualify` for a discipline tab whose discipline has `hr_*`
conditions in force. It attaches the result to each row of the tab:

```
row["qualification"] = {"state": "meets"|"fails"|"waiting",
                        "failed": [position, ...],   # in the in-force list, which the console holds without ids
                        "accepted": bool}
```

It also attaches the counts `qualification_failing` (fails and not accepted)
and `qualification_accepted` to `ExportTableOut`. Both count over the tab's
rows as listed, unfiltered.

The judgement is made in one place on the backend, and the frontend does not
re-derive it. That is the same principle that keeps typed ratings replayed in
one place.

**Alternative rejected:** judging in the frontend from `ratings` and `ranks`.
Waiting needs the coverage, which only the backend has. Two judges would
drift.

### D2. The snapshot records the categories it read

`hr_rating_snapshots.codes`: JSON, nullable, `{taxonomy_code: keyword}`.
`take_snapshot` writes every code it read with the keyword it read it under.
Codes whose keyword is None are skipped, as today.

`SnapshotCoverage` gains a `codes` field and the method
`asked(hr_id, code, keyword) -> bool`:

- **No snapshot** → False.
- **Whom it asked:** `hr_id` must be in `asked`, or in `rated` on a snapshot
  without `hr_ids`, as today.
- **What it read:**
  - `codes` present: `codes.get(code) == keyword`. A changed override
    therefore reads as not asked.
  - `codes` null (legacy): `code` must be among the codes the snapshot holds
    any rating for (one `SELECT DISTINCT`).

`missing(hr_ids)` becomes `missing(hr_ids, code, keyword)`. The rail card's
count is then per category (spec `export-tables`), and `qualify`'s `asked` is
the same answer, so the two cannot disagree.

**Why this is not optional:** without it, a rapier discipline added after a
longsword-only snapshot finds every fencer "asked". Every one of them would
read as an amateur and pass a Basic tier, which is the exact false pass the
feature exists to catch. The same gap already shows today as an unexplained
empty rating cell.

### D3. "neakt." is display only

`sheet._rating_maps` also returns the slugs where the snapshot holds a rating
and no rank. The row carries them as `row["inactive"]: list[slug]`, seeded
alongside `ratings` and `ranks`, both in `base_rows` and in `_reseed`.

`RatingLookup` therefore returns three maps. Its call sites are `rules.replay`
and `sheet`.

The frontend's rank cell renders "neakt." through the grid's cell override,
where `slug ∈ inactive` and the rank is null. `rankColumn.value`, which the
clipboard copy uses, is unchanged. The Sheets export (`DISCIPLINE_COLUMNS`) and
the Typst roster print read their own fields, so they are unchanged too
(spec: Copy carries the empty rank).

This is decided on the **fetched** figures. A typed rating on an unrated fencer
leaves `inactive` empty, so the cell stays empty.

**Alternative rejected:** parsing "Inactive" explicitly and storing a flag.
"Rating present, rank absent" is the same fact with no schema change. A drift
in HEMA Ratings' wording cannot break it, and the parser's drift detection
already guards the rating.

### D4. Acceptance is a rule like a typed rating

The rule kind is `qualification_accept`, in phase `export` whichever view it
is made from. Its payload is `{"discipline": slug}`.

The handler adds `slug` to `row["qualification_accepted"]` and audits
`(target, f"qualification:{slug}", None, True)`. The manual-edits log renders
that audit field as "Kvalifikace přijata · <discipline>".

`validate`, in `create_rule`, checks that the discipline exists and is
individual. It does not check that the row currently fails: the judgement is
as of now, the UI offers the control only on a failing row, and a stale
acceptance is harmless.

**Substitution.** `_reseed` already rebuilds rating corrections from the audit
entries after the last `_substituted`. It rebuilds `qualification_accepted` the
same way, so an acceptance made before a substitution is dropped. The spec
says the acceptance was of the fencer replaced.

**Why a rule:** it lands in the existing log, shows the existing manual-edit
mark, and can be removed the existing way. It also survives refreshes because
replay lays it over every fresh seed. That is the mechanism the organizer
already knows from typed ratings.

### D5. How it looks

- **Fails, not accepted**: the cell text gets class `cell-alert`, which is
  `color: var(--stamp)` only. There is no fill, no weight change and no icon
  fill, per the CLAUDE.md prohibitions. The cell's `title` hint lists the failed
  conditions, using change 1's per-condition phrase helper (extracted from
  `qualificationSentence` if it is not already separate).
- **The accept control** is a Tabler outline `IconCheck` (stroke 1.5) button
  inside the marked cell, beside the value, titled "Beru na vědomí". On the
  rating cell it sits outside `EditableCell`'s click target, so accepting never
  opens the edit.
- **Accepted**: `cell-edited` (the manual-edit mark) in faded ink. The hint
  reads "<conditions> — přijato".
- **Typed and failing**: `cell-edited` and `cell-alert` together.
- **Fronta** (`queueColumns` has name, club and rating, but no rank): the
  rating cell is marked as above. A rank failure marks the name cell, with the
  same hint and accept control.
- **Rail card** (`TableOperations`): beneath the existing `ratingsState` line, a
  qualification block holds:
  - the sentence
  - "N mimo kritéria" and "M přijato", where non-zero
  - "Volný text se nekontroluje.", where the discipline holds free text

  `ratingsState` adds "— kritéria se u nich nekontrolují" to its missing count
  when the discipline holds `hr_*` conditions.

### D6. Fetching stays as it is

The owner chose A on 2026-12-06: "nechceme nekonzistentní ratingy pro různé
lidi z různého data". Fill snapshots, `fetched_at` per rating, `kind` on
snapshots, the scheduler pass and its settings, all from `tiers.md`, are not
built.

The cost is accepted: a fencer registered after the last refresh is waiting
until the organizer refreshes the whole tournament. The rail card says so
beside the refresh button.

## Risks / Trade-offs

- **[The organizer forgets to refresh, and waiting rows are never judged]:**
  → The rail card counts them and says the conditions are not checked for them,
  right beside the refresh button.
- **[An acceptance outlives a change of conditions]:** an organizer may accept
  a row and later tighten the tier.
  → This is accepted by design: the owner's tolerance is per fencer. The log
  lists every acceptance with who made it and when, and removing one is one
  click.
- **[Rank criteria pass every inactive fencer]:** by the owner's (a).
  → The dialog note (change 1's spec, amended here) steers organizers to a
  rating condition. On the roster, "neakt." shows why the rank was not held
  against them.
- **[Rank null for a reason other than inactivity]:** a parse oddity would also
  read as inactive and +∞.
  → The drift detection that already refuses a page set with no categories
  still applies. A single odd page shows "neakt." where a human can see it.
- **[`RatingLookup` widening ripples]:** a third map touches `rules.replay`,
  `sheet` and their tests.
  → It is mechanical. basedpyright catches any missed call site.
- **[Two changes edit `qualification.py` and `qualification.ts`]:** this change
  depends on change 1.
  → Apply it only after `add-qualification-criteria` is implemented and
  archived. Its `qualification-criteria` delta requires that capability to
  exist in `openspec/specs/`.

## Migration Plan

One Alembic revision on top of `add-qualification-criteria`'s head adds
`hr_rating_snapshots.codes` (JSON, nullable). There is no backfill: legacy
snapshots answer from the codes they hold ratings for (D2). The next refresh
writes the column. Rollback drops it.

## Open Questions

None from the owner. `openspec/tiers.md` is fully covered by the two changes
once this one is accepted and can be deleted then.

## Context

Today `engine/schedule.py` list-schedules each day as one run. It takes activities in
priority order:
- finals late;
- the sequence-pin position;
- round;
- take-over;
- longest tail.

It puts each one at the earliest start on the lowest eligible piste. The constraints are:
- breaks are fixed intervals inside `Day`;
- a piste is eligible through `Piste.regular/reserve`, which name disciplines;
- a discipline's day is `DisciplineFacts.day`;
- finals placement is the global `Params.finals`.

An overrun is measured per day. Reserve pistes open per day, in `variants.py`, by
re-running the day with `reserve_days`.

The owner wants the organizer to draw the day as an ordered skeleton of segments
(úseky), optionally split into lanes (dráhy). The planner fills it and plans slack at
about 10 % of each segment's content (explore 2026-11-21; decisions in the proposal and
in `floor-day-skeleton`).

**Floor boundary.** Everything here lives in `app.floor`. The change adds **no import
that crosses the floor boundary**:
- the engine stays standard-library only;
- `setup.py`, `planning.py` and `api.py` keep their current imports: `db`, `auth`,
  `errors`, `i18n`, `config`, and `app.floor.roster` for disciplines;
- the Alembic migration reads `disciplines` by table name only, as earlier floor
  migrations did.

## Goals / Non-Goals

**Goals:**
- A segment-ordered scheduler that names the segment that fails.
- Planned slack, and a slack deviation as a dominance axis.
- One storage shape for the undivided and the split segment.
- Stored days migrate to skeletons that reproduce today's plans.
- Rozvrh and the public Program show segments.

**Non-Goals:**
- The planner reordering segments, or choosing where an item goes beyond its
  listings.
- Durations or windows on lanes, nested lanes, or a sequence inside a lane.
- Referee availability per segment. Officials stay per day and discipline.
- Propagating slip through segments on `today`. That waits on progress reporting, as
  now.
- Exact optimisation. The scheduler stays greedy and deterministic.

## Decisions

### D1. Every segment has at least one lane

Storage and the engine model a segment as a list of lanes. An undivided segment has
exactly one lane, unnamed. A split segment has two or more, named. Pistes and items
hang on the lane.

```
floor_segments       (id, day_id → floor_days CASCADE, ordinal, name,
                      fixed_min NULL, min_min NULL, max_min NULL,
                      window_start TIME NULL, window_end TIME NULL)
floor_segment_lanes  (id, segment_id CASCADE, ordinal, name NULL)
floor_lane_pistes    (lane_id CASCADE, piste_id → floor_pistes, reserve BOOL)  PK(lane_id, piste_id)
floor_lane_items     (lane_id CASCADE, discipline_id → disciplines CASCADE,
                      item 'pools'|'elim'|'finals')                           PK(lane_id, discipline_id, item)
```

**Why not JSON on `floor_days`:** items name disciplines and lanes name pistes. With
foreign keys, deleting a discipline cascades out of the skeleton, and removing a
listed piste can be refused by a lookup. JSON would need both by hand and would drift.

**Alternative rejected:** pistes and items on the segment, with lanes as an optional
override. That gives two paths in every reader.

Engine model:

```python
Item = Literal["pools", "elim", "finals"]

@dataclass(frozen=True)
class Lane:
    pistes: tuple[int, ...]          # regular, display order
    reserve: tuple[int, ...] = ()
    items: frozenset[tuple[int, Item]] = frozenset()

@dataclass(frozen=True)
class Segment:
    id: int
    lanes: tuple[Lane, ...]          # () for a ceremony
    fixed: int | None = None
    min: int = 0
    max: int | None = None
    window: tuple[int, int] | None = None   # minutes from the day's midnight

@dataclass(frozen=True)
class Day:
    index: int
    start: int
    end: int
    segments: tuple[Segment, ...]
```

These go:
- `Break`;
- `Day.breaks`;
- `Piste.regular/reserve`, so `Piste` keeps only `id` and `ordinal`;
- `DisciplineFacts.day`;
- `SequencePin`;
- `Params.finals`.

`Params` gains `slack: int = 10`, in percent. `Choice.day` goes as well: a discipline
may span days, and an activity's day comes from its segment.

### D2. Bounds are computed once per day, before any variant

A backward pass over each day's segments yields `latest_end[i]`:

```
latest_end[n-1] = min(day.end, window_end[n-1])
latest_end[i]   = min(window_end[i], latest_end[i+1] - lower[i+1])
upper[i]        = min(fixed or max, …) applied at plan time as latest_end[i] - start[i]
```

The latest start that lets segment i+1 keep its window also bounds segment i. If any
`latest_end[i] - lower[i]` comes before the day's start or the earliest window start,
the skeleton cannot fit at all. That is reported before enumeration, naming the
segment, as the `overrun` reason with a segment subject.

### D3. The scheduler fills segment by segment

For each day, in order, and for each segment:

1. `start = max(previous planned end, window_start)`. If
   `start > latest_end - lower`, the window is missed: the variant is infeasible with
   reason `overrun`, the segment as subject, and the minutes late.
2. **Mandatory pass.** Each lane takes the pending activities of items whose deadline
   is this segment, within that lane. It places them with today's `_Floor`
   machinery:
   - the same priority, minus the finals and sequence keys;
   - `earliest()` restricted to the lane's pistes, and to `[start, ∞)`;
   - breaks are gone, so `fits()` checks piste busy spans, referees and the segment
     start only.
3. **Horizon.** `horizon = max(start + lower, end of mandatory content)`.
4. **Optional pass.** Each lane places pending activities of items listed here with a
   later deadline, in the same priority. An activity is kept only if it ends by the
   horizon. Otherwise it stays pending for its next listing. Precedence still holds: an
   elimination round is optional only after its pools are all placed.
5. **Content and planned end.** `content = max end − start` over all lanes. The planned
   length is `ceil(content × (1 + slack/100))`, clamped to `[lower, upper]`. If
   `content > upper`, the reserve retry (D4) applies, and failing that the segment
   overruns by `content − upper`.
6. **Recording.** The segment's planned span, slack, shortfall and surplus are
   recorded. Idle time before it is `start − previous end`.

A segment without lanes takes `lower` and moves on.

**Rest and shared persons** keep working across segment boundaries. The placed list is
global per day, as now.

**The referees cap** stays per day across all lanes running at once. `officials_fit`
already scans all placed activities.

**Why greedy segment by segment:** it keeps the planner explainable ("this segment is
too short") and deterministic, and reuses tested placement code. An exact solver would
find packings greedy misses, at the cost of determinism guarantees and a new
dependency.

### D4. Reserve pistes open per segment

Today `variants.py` retries a day with `reserve_days`. Now the retry is per segment:
- if a segment's content exceeds `upper` on regular pistes, it is re-run with every
  lane's reserve pistes added;
- the variant records `(piste, segment)` pairs.

The retry restores the `_Floor` state taken before the segment, which needs a cheap
snapshot: the placed list length and a copy of the busy dicts for the day.

**Rejected:** opening reserve in only the failing lane. That is equal in the common
case, and more state to explain.

### D5. Slack deviation and dominance

`Metrics` gains:
- `segments: tuple[SegmentPlan, ...]`, where `SegmentPlan` is `(day, segment id, start,
  end, content_end, shortfall, surplus, idle_before, bound)` and `bound` is one of
  `"max" | "window" | "day_end" | "min" | None`;
- `deviation: int`, which is 2 × Σshortfall + Σsurplus.

`variants.py` adds `deviation` to the dominance tuple after `last_end`. The ordering key
becomes `(last_end per day, deviation, pool preference, key)`.

Idle time between segments is not part of the deviation. It comes from the
organizer's windows, not the planner's choice. It is stated on the variant and drawn on
Rozvrh. This was not asked of the owner; see Open Questions.

### D6. The plan stores its segments

New table `floor_plan_segments`, with these columns:
- `plan_id` (CASCADE);
- `segment_id`, NULL after the segment is deleted;
- `day`, `name` (copied), `lanes` (JSON list of lane names, copied);
- `starts_at`, `ends_at`, `content_ends_at` (UTC, as activities are stored);
- `items`, a flag for whether the segment has items.

Rozvrh draws bands from it. The public Program reads names and starts from the
published version. The copies keep a published Program stable when the skeleton is
edited afterwards.

Re-planning freezes a segment that has a frozen activity. Its start becomes the start
stored for it in the published version.

### D7. Activity ids and items

Activity ids stay as they are: `LS:pool:3`, `LS:r2:1`, `LS:third`. Each maps to an
item:
- `pool` → `pools`;
- a bout whose round is below the last → `elim`;
- the last round and `third` → `finals`.

Place pins keep working unchanged. A place pin whose start falls outside every segment
listing its item breaks, and is named, as now.

### D8. Validation lives in `setup.py`; incompleteness in `setup_missing`

The save checks are those `floor-day-skeleton` lists, with error fields such as
`{day}.segments.{s}.lanes.{l}.pistes`.

`setup_missing` drops these codes:
- `day:{id}`;
- `piste:{id}`.

It adds these:
- `item:{discipline}:{item}`, for an item listed nowhere;
- `order:{discipline}:{item}`, for an item last listed before the first listing of
  its predecessor. Comparison is by (day index, segment ordinal).

The publish gate and the Setup markers read the same list.

### D9. Migration

One Alembic revision, data step in Python, per tournament:
- **Breaks to segments.** `floor_days.breaks` splits each day into stretches. Each
  stretch becomes a "Turnaj" segment with the stretch as its window.
  - A stretch followed by a break is fixed at its length. Its items all have a later
    deadline, and under 2a optional work gets only the time a segment already has.
    With no minimum it would get none.
  - The last stretch has no minimum, so the day's end still varies by variant.
  - Each break becomes a fixed "Přestávka" segment.
- **Lanes.** Disciplines are grouped by their set of serving pistes from
  `floor_piste_disciplines`. If the groups' pistes are pairwise disjoint, each group
  becomes a lane with its pistes, as regular or reserve. Otherwise the segment gets one
  lane with the union. That is a stated difference: a discipline may then use a piste
  it did not serve.
- **Items.** Each stretch lists every item of the day's disciplines, from
  `floor_discipline_days`.
  - `finals = "day"` moves the finals items into an appended "Finále" segment.
  - `finals = "tournament"` puts that segment on the last day only, with every
    discipline's finals.
- **Sequence pins.** On a day without breaks, a sequence pin splits the day into one
  segment per pinned discipline, in pin order, followed by the unpinned disciplines'
  segment if any. On a day with breaks the pin is dropped: per-discipline segments
  would stop work from carrying over a break. Either way the pin is deleted.
- **Stretches of no length.** A break that runs to the day's end leaves no stretch
  after it, so it makes no segment. The last stretch that does have length is the
  one without a minimum.
- **Clean-up.** The revision drops `floor_days.breaks`, `floor_piste_disciplines` and
  `floor_discipline_days`, and removes `finals` from `floor_settings.params`.

**Downgrade:** recreates the dropped columns and tables empty. A skeleton is not
folded back. This is stated in the revision.

**Equivalence check.** Before the old engine is removed, a test builds the old
`Problem` and the migrated one for a set of fixture tournaments:
- one day;
- with breaks;
- multi-day;
- finals `day` and `tournament`;
- a sequence pin;
- reserve pistes.

It asserts the same activities, or states the exact difference where the segment
barrier legitimately changes placement. That happens where an activity used to cross
from one stretch into a break-free stretch. Previously it could not cross a break
either, so the expected difference is none.

### D10. Frontend

- **Setup → Rozvrh.** The day row's skeleton cell opens `SkeletonDialog` (`Modal`).
  Files under `src/floor/setup/schedule/`, one component per file, each under ~300
  lines:
  - `SkeletonDialog`;
  - `SegmentRow`, with name, duration, window, up and down, split, and remove;
  - `LaneEditor`;
  - `ItemTicks`, the discipline × Skupiny/Eliminace/Finále grid;
  - `PisteChoice`, with ne / běžně / rezerva.
- **Setup → Planše.** Drops the disciplines dialog and states usage per piste.
- **Setup → Parametry.** Drops finals and adds "Rezerva úseku".
- **Plan.**
  - `VariantsSection` gains the per-segment slack table.
  - `SensitivitySection` gains critical lanes.
  - `PinForm` drops sequence.
- **Rozvrh.** `ScheduleGrid` gains a segment band row, ceremony spans across piste rows
  (`grid-row: 2 / -1`), and slack and idle spans. Columns keep the whole-column
  rounding of activities (the Rozvrh fix of 2026-11-21).
- **Public.** `src/floor/public/` Program lists the segments per day.

## Risks / Trade-offs

- **[Greedy optional fill leaves holes]** Optional pools placed by priority may leave
  a piste idle that a different order would fill. → Acceptable. The 2a rule caps the
  segment anyway, and what does not fit carries over to the next listing. Engine
  property tests assert no activity crosses a segment end, and that mandatory items
  never carry over.
- **[A tight window makes every variant infeasible]** → The pre-enumeration backward
  pass (D2) names the segment and window before any k is tried. The variant-level
  message names the segment's overrun.
- **[Slack hides real capacity]** A 10 % slack on a long elimination adds 20–30 min
  per segment, and a day near its end may become infeasible. → Deviation counts a
  shortfall, not infeasibility. Slack is clamped to `upper` first, and only content
  over `upper` fails.
- **[Migration diverges from today's plans]** → The D9 equivalence test runs before
  the old scheduler is deleted. A working version that exists stays stored as is.
- **[Multi-day disciplines touch other specs]** `floor-checkin` states "the change in
  its day's last end time". With a discipline on two days, that reads as the day of
  its pools. → No spec change now. Noted under Open Questions.
- **[Larger Setup surface]** The skeleton dialog is the most complex form in the floor.
  → The default skeleton (one "Turnaj" segment) plans as today, so an organizer who
  never opens the dialog loses nothing.

## Migration Plan

1. Ship the schema and data migration together with the new engine in one deploy. The
   old engine cannot read the new tables.
2. The `floor` branch is unpushed and has no production floor data. The migration
   matters for local and staging databases, and is tested on `tests/floor` fixtures.
3. Rollback is the Alembic downgrade plus the previous build. Skeletons are lost and
   days come back without breaks or discipline days. That is acceptable before the
   floor goes live.

## Owner Decisions (2026-11-21)

The questions this design left open were put to the owner, who confirmed each default:
- **Idle time between segments** is not counted in the slack deviation (D5).
- **The public Program** lists every segment, ceremonies included, with its planned
  start.
- **Default names** are "Turnaj" for the default segment and "Přestávka" for a
  migrated break.
- **`floor-checkin`'s "its day's last end time"**, for a discipline held on two days,
  is the day of its pools.

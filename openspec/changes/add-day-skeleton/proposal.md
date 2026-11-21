## Why

An organizer thinks of a tournament day as a program: opening at nine, pools, lunch
somewhere around noon, Sabre's elimination, Sabre's prize-giving, Longsword's
elimination, closing. Today's planner cannot be told any of that. It pours every
activity of a day into one list-scheduled run from the day's start. Breaks are fixed
intervals, the order of disciplines is a pin, and the finals placement is a single
global switch. When the run does not fit, all it can say is that the day overruns by
some minutes, not which part of the day is too short. It also plans no slack, so any
slip pushes everything after it. The owner wants the organizer to draw the day's
skeleton and the planner to fill it (explore session 2026-11-21).

This change belongs to the floor context only. It reads nothing new from the office.

## What Changes

- **Day skeleton.** Each day SHALL hold an ordered sequence of segments (úseky). A
  segment has:
  - a name;
  - a duration, either fixed or a min–max range (either bound optional);
  - an optional time window that the whole segment must lie inside;
  - the pistes it uses, regular and reserve;
  - the items allowed in it.

  A segment without items is a ceremony or a break, such as Zahájení, Oběd or
  Vyhlášení. The order is fixed. Windows only constrain it.
- **Lanes.** A segment MAY split into parallel lanes (dráhy), one level deep. Each lane
  has its own pistes, disjoint from the other lanes' (reserve included), and its own
  items. The duration and the window stay on the segment. The segment ends with its
  longest lane.
- **Items.** Each discipline has three items:
  - pools;
  - elimination, which is every round before the final;
  - finals, which is the final and the third-place bout.

  An item may be listed in several segments. It may run in any of them and SHALL end
  in the last one listed. Optional placement never lengthens a segment, and what does
  not fit carries over to the next segment that lists the item.
- **Planned slack.** The planner SHALL add slack to every segment with fencing: the
  segment is planned at its content times (1 + "Rezerva úseku"), clamped to its
  bounds, its successors' windows and the day's end. "Rezerva úseku" is a new
  tournament parameter, default 10 %. A segment's content is its longest lane.
- **Variants.** Each variant states how far its slack deviates from the target. That
  deviation becomes a dominance axis beside each day's last end. Missing slack weighs
  twice as much as surplus. Variants are ordered by day end, then deviation, then the
  pool-size preference.
- **Infeasibility names the segment.** The explanation states which segment exceeds
  its max or window, or which segment pushes past the day's end, and by how many
  minutes.
- **BREAKING (data):** removed and replaced by the skeleton:
  - a piste's served disciplines, regular and reserve, which become the segment's
    pistes;
  - a day's discipline list, which is derived from the items its segments list;
  - a day's breaks, which become segments without items;
  - the sequence pin, which becomes the segment order;
  - the "finals" parameter, which is decided by where the finals item is listed.

  The rule "one discipline, one day" goes too: a discipline's finals may be on another
  day than its pools.
- **Migration.** Every stored day SHALL become a skeleton that plans as today's day
  did:
  - one segment per stretch between breaks, listing every item of the day's
    disciplines on the pistes that served them;
  - each break becomes a fixed segment without items;
  - the finals parameter and the sequence pins become the item listings and the order.

  A plan that already exists stays as it is.
- **Display.**
  - **Rozvrh** draws segments as bands over the piste × time grid. It draws
    ceremonies across every piste, and planned slack as an empty band.
  - **Plan** states each variant's slack per segment and its critical lanes.
  - **The public Program** lists the day's segments with their planned times, beside
    each discipline's times.

## Capabilities

### New Capabilities
- `floor-day-skeleton`: the day's segments and lanes, how they are edited and
  validated in floor Setup, items and their deadline rule, and the "Rezerva úseku"
  parameter.

### Modified Capabilities
- `floor-setup`: the Days table loses its discipline list and breaks and gains the
  skeleton. Pistes lose their served disciplines. Parametry loses "finals" and gains
  "Rezerva úseku". What counts as incomplete changes.
- `floor-planner`: scheduling fills the skeleton segment by segment instead of one
  run per day. Reserve pistes open per segment. Planned slack is added. Dominance
  gains the slack deviation. Infeasibility names a segment. Sensitivity counts a
  piste more or fewer per segment or lane.
- `floor-plan`: the sequence pin is removed. Variants state slack and critical lanes.
  The publish obstacles become the skeleton's. Rozvrh draws segments and slack.
  Re-planning reads the skeleton.
- `floor-public`: the Program lists the day's segments with their times.

## Impact

- **Engine** (`app/floor/engine/`): the `model` gains `Segment`, `Lane` and `Item`.
  `Day.breaks`, `Piste.regular/reserve`, `DisciplineFacts.day`, `SequencePin` and
  `Params.finals` go. `schedule.py` is rewritten around segments. `variants.py` and
  `sensitivity.py` follow.
- **Storage** (`app/floor/models.py`, Alembic):
  - new tables `floor_segments`, `floor_segment_lanes` and `floor_segment_items`, or
    the skeleton held as validated JSON on `floor_days` (decided in design);
  - `floor_piste_disciplines` and `floor_discipline_days` are dropped after
    migration;
  - `floor_days.breaks` is dropped;
  - sequence pins are deleted.
- **Service and API** (`app/floor/setup.py`, `planning.py`, `api.py`, `schemas.py`):
  Setup read/save, the facts handed to the engine, the plan state, and the public
  program.
- **Frontend** (`src/floor/setup/`, `src/floor/plan/`, `src/floor/schedule/`,
  `src/floor/public/`): a skeleton editor on Setup → Rozvrh; the Planše and Parametry
  tabs simplified; variant metrics; grid bands; public Program.
- **Officials:** referee availability per day and discipline is unchanged. The
  referees cap still applies per day.
- **Tests:** `tests/floor` engine tests (Hypothesis) for the segment scheduler; Setup
  validation; migration of existing days.

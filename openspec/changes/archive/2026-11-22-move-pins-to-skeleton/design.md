## Context

Pins live in `floor_pins` (kind `k`, `n`, `place`; `gate` set where a gate added the
pin). A hand-set k pin is created today by `POST /floor/plan/pins`, from the toggle in
`LaneResult` (via `VariantDetail` and `PlanDay`) and from `PinForm` in
`VariantContext`, and stored at once. Kostra's draft is held by `useWorkbench`: it is
the days from `GET /floor/plan/skeleton`, compared as JSON for `dirty`, sent by
`PUT /floor/plan/skeleton` ("Uložit kostru") or inside `POST /floor/plan/variants`
("Navrhnout varianty"), both refused whole with field errors.

## Goals / Non-Goals

**Goals:** a hand-set k pin is edited in Kostra and stored with the skeleton, in one
transaction, with one refusal; the variants offer no k pin when a schedule is planned.

**Non-Goals:** gate pins (unchanged, still listed on the variant); setting a place pin
by hand; changing how the planner reads pins; the display of a place pin.

## Decisions

**D1. The skeleton body carries the k pins.** The save body becomes
`{days: [...], k: {"<discipline_id>": <k>}}`, for `PUT /floor/plan/skeleton` and for the
`skeleton` of `AskIn`. `k` lists every hand-set k pin the draft holds; a discipline not
in it has none. `GET /floor/plan/skeleton` returns the same `k` beside the days, so the
draft is whole and `dirty` stays one JSON comparison.
Alternative rejected: the frontend calling the pin endpoints around the skeleton save.
Two requests cannot be refused as one, and the spec says a refused save stores neither.

**D2. Stored by replacing, in the skeleton's transaction.** After the days validate, the
save checks each `k` entry (a discipline of the tournament, an integer ≥ 1; errors at
`k.<discipline_id>`), then deletes the tournament's k pins with `gate IS NULL` and
inserts one per entry. Any error refuses the whole body before anything is written. Gate
pins are never touched. The function sits beside `save_skeleton` in `app/floor/setup.py`
and reuses `planning.pin_errors` for the per-pin rule.

**D3. The pin endpoints stay.** `POST`/`DELETE /floor/plan/pins` remain for the
no-schedule case (spec: without a schedule there is no Kostra). There, changing a row's
choice to a number posts a pin (deleting the old one first), and back to "plánovač"
deletes it.

**D4. The column is a select.** "Počet skupin" is a `<select>` with "plánovač" and
1…16, or up to the current value where it is higher. Setup carries no entrant count per
discipline, so the bound is fixed rather than derived; a k the planner cannot meet is
named on asking ("Varianta neexistuje kvůli pevnému omezení…"). A discipline that takes
its pools over shows "—". The column reads the draft and writes it; it never calls the
API.

**D5. One box on the variant, "Pevná omezení plánovače".** `PinsSection.tsx` becomes
one component: with a schedule, the gate pins only, not drawn when there are none;
without one, a compact table, a row per discipline with the D4 select, then the gate
pins. `PinForm` and its full-width discipline select go. The D4 select is one component
shared by Kostra's column and this table. `LaneResult` loses `onPin`/`onUnpin` and
the toggle; the ● mark in `SegmentAcross` stays, reading `plan.pins` as before.

**D6. Wording.** cs strings stop saying pin: `pins.title` "Pevná omezení plánovače",
`across.pinNote` and `detail.pinned` speak of a fixed pool count, `infeasible.pin.*`
name the "pevné omezení". en follows ("Fixed planner constraints"). Code, API and
table names keep "pin". The officials' "připnuto" (parked Obsazení) is not touched.

**Floor boundary.** No import crosses it. All changes are inside `app/floor` and
`frontend/src/floor`.

## Risks / Trade-offs

- [The column offers a k the planner cannot meet, e.g. too many pools for a format] →
  the planner already refuses or reports an infeasible pin on asking. The select's
  upper bound only keeps the list short.
- [Hand-set k pins stored before this change] → they are read into the draft's `k` as
  they are. No migration.
- [A hand-set k pin on a discipline that is later removed] → the pin's discipline is
  gone from the draft's table; the next save drops it. Same as today's orphan pin.

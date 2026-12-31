## Context

`progress.py` holds two registries. `register` collects which activities have started, for
re-planning. `register_slip` collects minutes against the plan, and only `poolbouts._slip` fills
it. Two endpoints read it: `today` and the public program. `poolbouts.call_list` is read by the
pools view alone.

No import crosses the floor boundary.

## Goals / Non-Goals

**Goals:**
- No figure derived from when a result was typed in.

**Non-Goals:**
- Learning when a pool really starts. Somebody would have to report it from the piste.
- Re-planning. "Přeplánovat" is parked (`floor-console`, Parked features are not shown), and
  what it freezes stays as it is.

## Decisions

**D1. The slip goes whole.** Removed: `register_slip`, `slip` and `Slip` in `progress.py`,
`poolbouts._slip`, the field `slip` in the answers of `today` and the public program, and its
column and texts.
*Alternative:* compare the pool's last recorded bout with its planned end. It would still be off
by the time the paper lies on the table, and it would tell the public so.

**D2. The call list goes whole.** Removed: `poolbouts.call_list`, `call_list` in the pools view
and in `reopen_preview`, its section and texts. `_started` in `poolbouts.py` goes with it;
`_started_pools`, which re-planning uses, stays.

**D3. `recorded_at` stays.** Re-planning, closing the bracket and the CSV order read it.

## Risks / Trade-offs

- [Re-planning during the day does not know of a pool that is being fenced and not yet entered]
  → It is parked. Whoever unparks it has to solve this first; the requirement on progress says
  what the moments mean.

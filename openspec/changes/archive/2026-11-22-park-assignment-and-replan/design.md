## Context

`PlanTab.tsx` renders "Přeplánovat" in the tab row's actions when a plan is published,
and `AssignmentActions` + `AssignmentSection` under the day when officials are planned.
The owner wants both out of sight until the plan's process is finished end to end,
without rewriting `floor-officials` or `floor-plan`.

## Goals / Non-Goals

**Goals:** hide both in one place; bring them back by flipping that place.

**Non-Goals:** fixing "Přeplánovat"'s gaps (see proposal, Impact); changing the
assignment, its endpoints, the badge or the `schedule` tab.

## Decisions

**D1. One constant in `PlanTab.tsx`.** `const PARKED = { assignment: true, replan: true }`
next to the component, with a comment pointing at `floor-console`, Parked features are
not shown. The two render sites read it. A feature flag in settings or the backend was
considered and rejected: nobody but the owner toggles this, and a release is how it
comes back.

**D2. Code stays.** `AssignmentSection.tsx`, its test, `WorkingSection.tsx` and
`planApi.replan` are kept; the test renders the section directly, so it keeps guarding
the component while parked.

**D3. The badge stays.** The `plan` tab's badge for unfilled referee places is computed
server-side and is still true information: the `schedule` tab shows the empty place.
It is not filtered.

**Floor boundary.** No import crosses it: the change touches only `frontend/`.

## Risks / Trade-offs

- [The unfilled-places badge points at a section that is not there] → the place is
  still visible on `schedule`; accepted while parked.
- [Rozpisy cannot be printed] → accepted; officials planning is not in use yet.

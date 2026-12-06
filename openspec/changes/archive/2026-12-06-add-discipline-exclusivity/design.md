## Context

The registration form treats every individual discipline as independent. The
only existing link between disciplines is the participation condition
(`registration`, Participation condition): "only together", the opposite of
"never together", and like this change it concerns individual disciplines
only.

The organizer already has a way to put any discipline on anyone's
registration. The console's change to a registration's disciplines
(`discipline-amendment`) places a full discipline as a substitute, prices it,
and sends the surcharge notice when the fencer owes more. That way stays
unbound, and it is how an exception is granted. So this change needs no
exception machinery of its own.

The owner's decisions (explore session, 2026-12-06):

- a full pairwise matrix, edited in a dialog opened from Setup › Disciplíny
- the default seeds Men × Women of one weapon. It is a seed written at
  creation, not a live rule (option a, chosen over the recommended "rule plus
  stored departures")
- tiers of one classification combine by default
- exceptions by the organizer at the console. A code-based exception is parked
- the form only greys the row. Nothing goes on the public detail, and the row
  does not mention the organizer
- "at most N disciplines" was not taken up

Two consequences of option (a) were put to the owner and accepted with the
call to propose. They are D2's seed moment and the Migration Plan's backfill.

Code as it stands:

- Disciplines are saved one call at a time (`POST /disciplines`,
  `PATCH /disciplines/{slug}`, `DELETE`), driven by the disciplines section's
  `useSectionSaver`. Draft rows carry a stable `rowId` and an `originalSlug`.
- `Discipline` rows are constructed in exactly two places:
  `routers/tournaments.py:add_discipline` and `export_json` restore.
- Fencer submissions go through `create_registration` (in-app, guest,
  re-registration) and `amend_registration`. Both call `_resolve_selection`,
  which the price preview also calls.
- `TournamentFace.tsx` (909 lines) and `setup/DisciplinesSection.tsx` (463)
  are already past the ~300-line guideline. New code goes into new files.

## Goals / Non-Goals

**Goals**
- Store exclusive pairs of individual disciplines, seeded Men × Women at
  creation.
- Let the organizer edit them as a matrix, seeing which pairs registrations
  already hold.
- Grey the excluded row on the form, and refuse a fencer's submission that
  newly creates a pair.
- Leave every organizer path unbound, and keep an exception the organizer
  granted through the fencer's later amendments.
- Carry the pairs in export v26.

**Non-Goals**
- An exception by code. If it ever comes, it is a property of a discount code
  ("this code also lifts exclusivity"), so it keeps the one-code-per-
  registration rule and the codes' privacy and throttling.
- Group or cardinality constraints ("at most N"), and defaults from the
  schedule.
- Any console marking of a registration that holds an exclusive pair, beyond
  the dialog's count.
- A feature flag (D5).

## Decisions

### D1. Forbidden pairs are rows, keyed by the two discipline ids

```
discipline_exclusions
  id               pk
  discipline_a_id  fk → disciplines.id ON DELETE CASCADE
  discipline_b_id  fk → disciplines.id ON DELETE CASCADE
  CHECK (discipline_a_id < discipline_b_id)
  UNIQUE (discipline_a_id, discipline_b_id)
```

- **Only exclusive pairs are stored.** The default is "combine", so a typical
  tournament holds zero to three rows. Storing "allowed" pairs instead would
  hold N(N−1)/2 rows, and every new discipline would have to write N−1 of them.
- **The ordered-id CHECK makes the relation symmetric by construction.** A
  pair cannot be stored twice in two orders.
- **There is no `tournament_id` column.** A pair belongs to its disciplines,
  and both belong to one tournament. The only writers are D4's endpoint, the
  seed and the restore, and each takes the disciplines from the tournament it
  acts on. A redundant column would be a third fact to keep consistent.
- **Deletion is explicit as well as cascading.** `delete_discipline` and
  `tournament_delete` delete pairs explicitly, as they do for
  `DisciplineCriterion`. The FK cascade is the backstop on engines that
  enforce it.

Alternatives considered:
- **JSON on `Tournament`**, a list of slug pairs. A slug is editable until it
  freezes, so every slug rename would have to rewrite the JSON. Ids do not
  change.
- **Groups.** A group cannot express "Basic excludes Open and Women, while
  Open and Women combine". Overlapping groups that could express it are a
  matrix in another notation.

### D2. The seed: one predicate, written at creation only

```python
def opposed(a: Discipline, b: Discipline) -> bool:
    return (a.kind is b.kind is DisciplineKind.INDIVIDUAL
            and a.weapon == b.weapon and a.material == b.material
            and {a.gender, b.gender} == {"M", "W"})
```

- **Where the server writes it.** `add_discipline` calls
  `exclusivity.seed(session, tournament, new)` after the flush. It writes one
  pair for each existing discipline `opposed` to the new one. Every creation
  path that is not Setup's draft (API callers, tests, later tools) gets the
  seed without knowing about it.
- **What it does not do.** `update_discipline` never seeds, because a
  classification edit seeds nothing (owner, option a). It does delete a
  discipline's pairs when its kind becomes team. A team discipline switched
  to individual gets no seed: it is an edit, not a creation. This is rare,
  and the line under the table shows the result.
- **The seed moment in Setup.** A draft row is not created until the tab is
  saved, so the frontend mirrors `opposed` in `exclusivity.ts`. Two events
  set a draft row's pairs to its seed against every other row, saved or
  drafted:
  - adding the row
  - confirming its identity dialog while it is still unsaved

  Once the row is saved, nothing reseeds it. This is the "seed of the
  classification at first save" the owner accepted.
- **The two predicates cannot drift into a stored disagreement.** Whenever
  the pair draft differs from the loaded pairs, Setup sends the whole set (D4)
  after the discipline calls. That includes every tab that added an
  individual row. The server's seed is then overwritten by what the organizer
  saw. The server's own seed governs only paths without a draft.
- **Tests.** Both sides are tested over the same table of classifications:
  M/W, M/O, W/O, same gender, steel/plastic, custom weapon, and team.

### D3. Payloads

- **`TournamentOut` (console)** gains two fields:
  - `exclusive_pairs: list[tuple[str, str]]`, as discipline slugs in the
    tournament's discipline order
  - `pairs_held: list[{a, b, count}]`, for every pair of individual
    disciplines that live registrations hold both of, whether the pair is
    exclusive or not. It is one grouped self-join of `registration_disciplines`
    over registrations neither cancelled nor expired. The dialog needs counts
    for pairs the organizer is about to make exclusive, not only for stored
    ones.
- **`FencerTournamentOut` (public detail, the form's source)** gains
  `exclusive_pairs` only. Carrying the pairs is not stating them. The detail
  view renders nothing from them (owner), and the form uses them to grey rows.
  They reveal nothing the form would not show.

### D4. One endpoint replaces the whole set

`PUT /api/tournaments/{slug}/discipline-exclusions` takes
`{"pairs": [["LSM", "LSW"], ...]}` and replaces the tournament's pairs with
exactly those. It requires the same console access as the discipline
endpoints and returns the console `TournamentOut`, as `PATCH /features` does.

- **Validation.** It refuses with 422, storing nothing, when a pair:
  - names an unknown slug (`exclusion_unknown_discipline`)
  - names a team discipline (`exclusion_team_discipline`)
  - names one slug twice (`exclusion_same_discipline`)

  A pair repeated, in either order, is one pair.
- **Mode.** It is accepted on a manual tournament too. Setup does not offer
  the line there (spec), but the pairs persist across a mode switch, and
  refusing the write would make a switch back lose nothing while making this
  path special.

A whole-set PUT matches how the dialog works: it shows the whole relation and
confirms it at once. It also keeps the save to one call after the discipline
calls, which is when new rows have slugs.

Alternative: an `excludes: list[slug]` per `DisciplineIn`. The relation is
symmetric, so each pair would be stated twice across two PATCHes, and a pair
involving a row created in the same save would need ordering. Rejected.

### D5. Setup: a line, a dialog, a draft keyed by rowId, no feature flag

- **The draft.** `setup/exclusionDraft.ts` holds the draft as a set of
  `rowId` pairs, so a slug edit on an unsaved row does not orphan its pairs.
  - Loading maps the payload's slug pairs to rowIds through `originalSlug`.
  - Saving maps rowIds back to slugs: the saved slug for a created or updated
    row, `originalSlug` for an untouched one. It runs after deletes, updates
    and adds, and only when the draft differs from what was loaded.
  - Deleting a draft row drops its pairs.
  - Refetch reseeding follows the rows' rule: only while the section holds
    no pending change.
- **Where the code goes.** `DisciplinesSection` gets the draft hook and one
  `<ExclusivityLine>` beneath the table's add control (owner, 2026-12-06), and
  nothing else. The line and the
  dialog are their own files: `setup/ExclusivityLine.tsx` and
  `setup/ExclusivityDialog.tsx`.
- **The dialog.** It is a `Modal`. Shapes (owner, 2026-12-06):
  - two disciplines: one checkbox, "Dlouhý meč muži a Dlouhý meč ženy lze
    přihlásit současně", and no table
  - more: a centred table, with
    - rows `<th scope="row">` "Dlouhý meč muži", prefixed by its number
      beyond three disciplines
    - columns `<th scope="col">` headed by the discipline's name up to three
      disciplines, beyond that by its number
    - one checkbox per lower-triangle cell, `aria-label` "Dlouhý meč muži +
      Dlouhý meč ženy", the same words in a popup over it on hover and focus
      (the help hint's box, hung above)
    - a ticked, disabled checkbox on each diagonal cell

  Ticked means "may be entered at the same time". The Czech copy says
  "současně", never "spolu" (owner, 2026-12-06). The line beneath the table
  lists the pairs one per bullet, its edit control on a line of its own after
  the list; with no pair, the control stands beside the sentence. Beneath the table it lists the
  pairs the dialog holds as exclusive whose `pairs_held` count is nonzero:
  "Dlouhý meč muži + Dlouhý meč ženy: obě má 2 registrace; zůstanou, jak
  jsou." Draft rows have no count. The body scrolls horizontally on a narrow
  viewport, so the matrix never wraps.
- **No feature flag.** `tournament-features` gates whole surfaces such as
  the schedule, teams, the EXTRA tab and qualification. Exclusivity is one
  line, it is seeded whether or not anyone looks, and a flag would add a
  "hidden but in force" state for nothing. The line's own condition (an
  automatic tournament with ≥ 2 individual disciplines) already hides it
  where it means nothing.

### D6. The form greys from three inputs

`exclusivity.ts` exports
`blockers(slug, selected, pairs, held): string[]`. It returns the selected
slugs that form a pair with `slug` and that `held` does not already hold as a
pair. `held` is the set of individual disciplines of the registration being
amended, taken from `initial`, and empty for a new registration.

`TournamentFace` passes `disabled={!checked && blockers.length > 0}` to
`ChecklistRow` and renders one `ExclusionLine` with the blockers' names.
That is about six lines in the 909-line file, with the logic outside it. The
greyed name uses the faded-ink token, with no new colour.

The server's refusal (D7) arrives as 422
`{"exclusive_disciplines": [["a", "b"], ...]}`. The form states it inline,
naming each pair by discipline names from the detail it holds: "Dlouhý meč
muži a Dlouhý meč ženy nelze přihlásit současně." This happens only where the
pairs changed under an open form.

### D7. The check: new pairs only, on the fencer's two paths

```python
def refuse_new_pairs(tournament, selected: list[Discipline],
                     held: set[int]) -> None
    # offending = {(a, b) exclusive : a, b ∈ selected
    #                                 and not (a ∈ held and b ∈ held)}
```

- **Where it is called.**
  - `create_registration`, with `held = ∅`. That covers the in-app and guest
    registration, and the re-registration of a cancelled or expired
    registration, which is a new submission.
  - `amend_registration`, with `held` = the ids of the individual disciplines
    of `registration.entries`, seated or queued, before the amendment.
- **Where it runs.** In both, it runs after `_resolve_selection` and before
  anything is written. It sits beside `validate_options` and not inside
  `_resolve_selection`, because the price preview and the amendment placement
  preview share that function and are not refused (spec).
- **Not called anywhere else.** `handentry`, the console discipline amendment
  (`amendment.apply_amendment` with `notice=SURCHARGE_ONLY`), `issuing`, the
  importer and the restore never call it.

"Held" is per pair, not per discipline. A registration holding Rapier and
Sabre as an exception may keep both, and may also add Longsword unless
Longsword is exclusive with one of them. A pair dropped by one amendment is
not held at the next, so the exception is spent. That is the spec's "given up
is not taken up again", and the organizer can grant it again.

### D8. Export v26

`SCHEMA_VERSION` goes 25 → 26. The document gains
`exclusive_pairs: [["LSM", "LSW"], ...]` at tournament level.

- **Restore of a v26 document.** After the disciplines are created (slug →
  `Discipline`), the restore validates the pairs as D4 does and inserts them.
  A failure refuses the whole document.
- **Restore of an older document.** It calls `exclusivity.seed_all`, which
  applies `opposed` over every pair of individual disciplines. That is the
  backfill the migration ran for every existing tournament, so an old
  document restores to what its tournament holds today.

## Risks / Trade-offs

- **[A classification corrected after saving keeps a stale pair or lacks
  one.]** This is accepted by the owner (option a). The line under the table
  names every pair, so the state is in plain view, and the dialog fixes it in
  two clicks.
- **[The frontend's `opposed` drifts from the backend's.]** Setup always sends
  the whole set when its draft differs (D2), so what the organizer saw is what
  is stored. Both predicates are tested over one table of cases.
- **[A wide matrix.]** Ten individual disciplines make 45 cells. Beyond three
  the columns are numbered, not named, and the dialog body scrolls horizontally on a
  narrow viewport. Setup on a phone is the rare case.
- **[An open form, a pair made exclusive meanwhile.]** The server refuses and
  names the pair, and the form states it inline. No refetch is forced, which
  matches how "Discipline fills during the session" is handled.
- **[An old cached frontend submits an exclusive pair.]** It gets a 422 with
  a key it does not know and shows the generic error. The window is one
  deploy.
- **[An exception spent by the fencer's own amendment cannot be re-taken by
  them.]** This is intended (spec), and the organizer re-adds it at the
  console.

## Migration Plan

One Alembic revision:

1. Create `discipline_exclusions` (D1).
2. Backfill with one `INSERT … SELECT` over a self-join of `disciplines` on
   `tournament_id`, `weapon` and `material`. Both rows are `kind =
   'individual'`, one row has gender `M` and the other `W`, and each pair is
   inserted as `(min(id), max(id))`. No registration is read or written.

Rollback drops the table. Nothing else depends on it.

## Open Questions

None. The owner's answers of 2026-12-06 cover every choice above. D2's seed
moment and the Migration Plan's backfill were stated to the owner before the
change was proposed.

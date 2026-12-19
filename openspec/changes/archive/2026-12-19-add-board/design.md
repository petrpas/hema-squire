## Context

Squire has two modules. **Office** is the console at `/organizer/:slug/console/:phase` on
main, and holds registrations, payments and export. **Floor** is the tournament day. It
lives on the unpushed `floor` branch and already computes a final standing and publishes
it (`floor-results`, `floor-public`). Office's header already shows three stages, "Před
turnajem · Turnaj · Po turnaji" (`Console.tsx`, `STAGES`). Only the first is live on main.

The owner set Board's shape in the 2026-12-19 exploration:
- **Three layers per discipline.** L1 bouts, L2 pool standings, L3 final standing.
  - Each layer is either derived from the one above it or uploaded.
  - Uploading a lower layer makes the ones above it irrelevant.
  - L3 is what the web shows, and L1 is what HEMA Ratings takes.
- **Board stands on its own.** It depends on neither Office nor Floor. A tournament may
  have an empty Office (registration ran elsewhere) and full results.
- **This change builds L3 only**, with its sources, its manual edits and its
  publication. That is enough for the "notice board" use: an organizer with no software
  types or uploads the final standing and publishes it.

What exists to reuse:
- **The edit-rules engine.** `Rule` and `RuleJournalEntry` in `models.py`, and
  `rules.replay()`: a rule is replayed in creation order, soft-deleted rules drop out of
  replay, and lifecycle events are journaled append-only.
- **Table readers.** `importer.read_table()` reads CSV and XLSX, the two formats Office's
  import takes.
- **Country reading.** `hr_index.country_code()` turns any spelling of a country into
  ISO alpha-2. `hr_index.fold()` folds case and diacritics.
- **The fighters index and its search.** `HRIndex.search(query, nationality)`, with the
  console's `HRSearch.tsx`.
- **The public flag.** `entrants/NationalityCell.tsx` and `entrants/flags.ts`.
- **Floor's console shell, on the `floor` branch.** `floor/FloorRail.tsx` (the icon
  rail) and `floor/OperationsRail.tsx` (the "Operace · <tab>" panel).

## Goals / Non-Goals

**Goals:**
- An organizer can produce a final standing for each discipline:
  - from the Office roster, by picking places;
  - or from a table out of any program, with club and country never confused.
- They can correct it by hand, see every correction in the journal, and publish it per
  discipline.
- The public reads it on a Výsledky tab of the tournament's page.
- The model leaves room for L1/L2, other sources and the HR export without reshaping what
  this change stores.

**Non-Goals:**
- Bouts and pool standings.
- Computing a standing.
- The Board JSON format, FIE XML, Floor as a source, the HEMA Ratings export.
- A results section outside the tournament page.
- Fuzzy person matching, deduplication, automatic HR matching.
- An LLM in the table import.

## Decisions

### D1. Board's own package, sharing the rule tables

Backend code lives in `app/board/`: `sources.py`, `columns.py`, `standing.py` (replay),
`publication.py`, and a router `routers/board_api.py`. Nothing in `app/board/` imports
Office's registration or payment modules except the one function that takes the roster
snapshot (D3). That snapshot is the only place Board reads Office.

Board's rules are rows of `rules` with `phase = "board"`, and their lifecycle goes to
`rule_journal`. Office's `replay()` and its rules API exclude that phase, and Board's
replay reads only it.

- *Why share the tables:* account deletion already scrubs the journal, and the data
  export already carries the rules. The journal reader works unchanged. Separate tables
  would have to repeat all three.
- *Alternative:* `board_rules` and `board_rule_journal`. They would be cleaner to isolate,
  but would duplicate the GDPR and export paths. Rejected. The phase filter is one line
  in each replay and is pinned by a test.

### D2. Storage: sources are append-only, everything else is replay

```
board_sources                    one row per loaded source
  id, tournament_id, discipline_id, layer ('standing'; 'bouts' later)
  kind ('office' | 'table'), label (file name / "Soupiska")
  rows JSON  [{ref, place|null, name, club, nationality, hr_id, members?}]
  loaded_by, loaded_at, superseded_at

board_publication                one row per publication, append-only
  tournament_id, discipline_id, published_by, published_at,
  withdrawn_by, withdrawn_at
```

The current source of a discipline is its newest non-superseded row. A superseded row is
kept, and travels in the export, so that with the rule journal the history stays whole.
The console does not list it (owner decision 2026-12-19): it cannot be returned to, and a
list that offers nothing to do only raises the question why it is there.

A source's `rows` are frozen at load. Everything the organizer then sees is a function of
two things: `replay(current source rows of every discipline, board rules)`.

*Alternative:* materialize the standing into rows and mutate them. Rejected. Office
already works by replay, and replay is what makes "drop the ordering rules, keep the
person rules" a matter of soft-deleting a set of rules.

### D3. The Office roster is a snapshot, not a live view

"Převzít soupisku" copies the discipline's seated registrations into a source. For a
team discipline it copies its teams, with members. Queued, cancelled and expired entries
are left out. A row keeps the name, club and nationality Office displays, and the HR ID
where Office holds it confirmed. Each row starts unplaced.

Taking the roster again is a new source: it drops the ordering rules like any other.

*Why a snapshot:* Board must not change under the organizer's hands because Office
changed. And a live view would tie Board to Office's tables, which the owner ruled out.

### D4. Person key: the normalized full name

A row's key is its name with case and diacritics folded (`hr_index.fold`), whitespace
collapsed, and the words sorted. "Novák Jan" and "Jan Novák" are therefore one person,
so a table with the surname first does not orphan rules made on a roster.

The key is computed from the **source** name, never from the displayed name. A name
correction, or the HR name an HR ID brings, does not move the person.

**Person rules** (`board_person_field`) target the key and apply in every discipline
where a row carries it. Their fields are name, club, nationality and hr_id. A person rule
whose key is in no current source is **orphaned**. It stays live and is listed on Osoby
as having found nobody. The organizer deletes it, or it finds its person again with a
later source.

**Two rows of one source with the same key** are refused at load. The refusal names
them, so the organizer can tell them apart in the file (for example "ml."). Two people of
the same name in *different* disciplines are one person. That limit is accepted: no fuzzy
matching was the decision.

*Alternative considered:* key by name and club. Rejected, because a club correction is
exactly the kind of rule that must survive a new source.

### D5. The standing is an ordered list with "shares the place above"

Replay produces, per discipline, an ordered list of placed rows, each with a
`shares_place` flag, and a set of unplaced rows. Place numbers are derived by standard
competition ranking: 1, 2, 3, 3, 5.

A table source gives its order by its place column: equal numbers share. A dense
1, 2, 3, 3, 4 is read as order plus sharing and is displayed 1, 2, 3, 3, 5. The roster
source gives no places, so every row starts unplaced.

Ordering rules (`board_order`) target `<discipline slug>:<key>`:

| kind | effect |
|---|---|
| `place` `{position}` | takes the row out of the list and inserts it at the position (1-based), clearing its flag. The right → left pick is `place` at the end |
| `share` `{on}` | sets or clears `shares_place`. Refused on the first row |
| `unplace` | moves the row to the unplaced set |
| `add` `{name, club, nationality, hr_id?}` | a hand-added row, unplaced. Its key is computed like any other. Deleting the rule deletes the row |

Moving a row up or down is `place` at position ±1. The UI may collapse a burst of moves
on one row into one rule. Replay order is creation order, as in Office.

Whoever is unplaced is not in the results: it is not published and not counted.

### D6. A new source drops ordering rules in one journaled act

Loading a source for a discipline that already has one:
1. marks the old source superseded;
2. soft-deletes every live `board_order` rule targeting that discipline, each journaled
   `deleted` with the loading organizer as actor;
3. keeps every `board_person_field` rule.

All of it happens in one transaction. The confirmation before the load counts the
ordering rules that will be dropped. On a published discipline it also says the public
standing changes at once.

`add` rules are ordering rules: a hand-added fencer belongs to the standing it was added
to.

### D7. Column recognition by content, heading only as tiebreak

`columns.py` scores every column of the uploaded table against five roles on its
non-empty cells. It never calls an LLM.

| role | content test |
|---|---|
| `place` | ≥ 90 % integers in 1..n. Repeats allowed. Non-decreasing in row order |
| `nationality` | ≥ 70 % read as a country by `country_code()` (codes, English names, aliases) |
| `hr_id` | ≥ 90 % integers, not a place sequence |
| `name` | text, ≥ 90 % with two or more words, values mostly unique |
| `first_name` / `last_name` | two text columns of single words, no country codes, adjacent |
| `club` | the remaining text column with repeats among its values |

The assignment is greedy by score. Headings in Czech, English and German (`místo/place/
platz`, `klub/club/verein`, `země/národnost/country/nation`, …) only break ties and never
override content. A column of country codes headed "Klub" is therefore nationality.

The preview shows the first rows under the guessed roles. Each column has a select to
reassign it or set it to "ignorovat", and there is a toggle "příjmení je první". Loading
is refused without a name, or a first and last name. Without a place column the row order
is the order, and nobody shares. The organizer confirms the preview, and only then is the
source stored. The roles chosen are kept in the source row for the record.

Files are read by Office's `importer.read_table()`: CSV (delimiter sniffed) or XLSX. A
workbook is read from the sheet the organizer picks in the preview, which opens on the
workbook's active sheet; the preview names the sheets (`importer.workbook_sheets()`) and
is asked again for another one. The sheet read is kept with the roles, and named in the
source's label where there was a choice. Office's own import still reads the active sheet.
A Google Sheet is downloaded as either, as for Office's import.

### D8. Publication is live, per discipline, any time

Publishing a discipline inserts a `board_publication` row. Withdrawing stamps its
`withdrawn_*`. A discipline is published while it has a row without `withdrawn_at`. The
table is its own history: who published and withdrew, and when, without bending the rule
journal into an event log. No date gate: organizers test before the day.

The public reads the replayed standing **as it stands**. An edit after publication shows
at once, and the Pořadí tab says so on a published discipline. A snapshot at publication
would leave the organizer two versions to reason about.

### D9. The public tab

`GET /api/tournaments/{slug}/results` answers the published disciplines in the
tournament's discipline order. For each: rows of place, name, club, nationality, and for
a team its members as the source carried them. It is public, carries no payment or
registration state, and gives no unpublished discipline.

On the detail page the tab control becomes:
- Turnaj
- Přihlášení
- **Výsledky**, offered once any discipline is published
- Registrováno, when a registration is held
- Týmy

Výsledky stands where Register/Registered stood before it. A tournament with results is
held, so Register is never offered beside it. The page still opens on Turnaj.

Výsledky has addresses `/t/:slug/results` and `/t/:slug/results/:discipline`, like
Entrants, built by `routes.results()`. Each published discipline is a link inside the
tab.

The row reuses `NationalityCell`. The flag carve-out grows by name to this table
(`design-system`, `public-entrants`, CLAUDE.md).

### D10. Console shell taken from Floor, generalized

`FloorRail` and `OperationsRail` are moved from the `floor` branch into
`src/console/IconRail.tsx` and `src/console/OperationsPanel.tsx`. They become generic
over the tab type and take the title prefix as a prop. Board uses them now. When Floor
merges, it swaps its copies for these. It changes no behaviour.

The office header's stage control becomes links built from `routes.ts`:
- "Před turnajem" → `consolePath`;
- "Turnaj" stays disabled on main;
- "Po turnaji" → `boardPath`.

In Board, "Po turnaji" is current and "Před turnajem" leads back. A discipline-less event
shows "Po akci" disabled, and its Board address ends at not-found.

Board's tabs, in rail order:

| tab | work | Operace · panel |
|---|---|---|
| `sources` Zdroj dat pro výsledky | per discipline: the current source (kind, label, who, when, row count) | take the roster, upload a table |
| `standing` Pořadí (default) | the discipline strip, placed list left and unplaced list right; per row: up, down, shares, unplace | publish / withdraw, add a fencer, drop the hand order |
| `people` Detail osob a týmů | every person of the tournament: name, club, nationality, HR ID, disciplines; editable cells; orphaned rules | the journal of Board's rules |

"Drop the hand order" soft-deletes the discipline's ordering rules without a new source.
That is the undo for a bad afternoon of picking.

HR ID lookup on Osoby opens `HRSearch` filtered by the person's nationality. A pick
writes an `hr_id` person rule, and the HR canonical name becomes the displayed name, with
the source name kept beside it (as `hr-integration` Canonical naming does).

### D11. Export v27

`SCHEMA_VERSION` goes to 27. The document gains `board`:
- `sources`: every row, superseded ones included, with their discipline slug;
- `published`: discipline slugs.

Board's rules are already in `rules` (phase `board`).

Restore recreates them in order. A document before v27 restores with no Board. A
discipline slug the restored tournament lacks fails the restore, as other slug
references do.

## Risks / Trade-offs

- **[Same-name people across disciplines merge]** → Accepted per decision. Within one
  source the clash is refused (D4). Osoby shows a person's disciplines, so a wrong merge
  is visible.
- **[Content heuristics misread a column]** → The preview is mandatory, and every role
  can be reassigned. Tests pin the club/country case and a surname-first table.
- **[Live publication shows a half-edited standing]** → Stated on the tab. Withdrawing is
  one action. The owner chose live ("organizers are adults").
- **[Office replay leaking Board rules, or the reverse]** → One phase filter on each
  side, with a test that a Board rule changes nothing in Office's projection and that an
  Office rule changes nothing in Board's.
- **[Shell components diverge from Floor's copies before the merge]** → D10 moves them
  without behaviour change. The floor merge takes the shared files and deletes its own.
- **[Many small `place` rules from picking 60 fencers]** → Replay is linear and small. The
  journal is long but true. "Drop the hand order" resets it.

## Migration Plan

- One Alembic migration adds `board_sources` and `board_publication`. No data migration:
  no tournament has Board data.
- Rollback is the downgrade, which drops both tables, plus deleting the `rules` rows of
  phase `board`. Office is untouched either way.
- Deploy outside the windows of `deploy/upcoming-openings.sh`.

## Open Questions

- **Where Výsledky stands.** D9 puts it in the registration tab's place, after Přihlášení.
  The owner said "místo registrace". If the owner meant before Přihlášení, only the order
  in `fencer-home` changes.
- **Public team results.** Members are shown as the roster source carried them. A table
  source carries no members, so a team row from a table shows the team alone.

## 1. Storage and rule isolation

- [x] 1.1 Alembic migration: `board_sources` (tournament, discipline, layer, kind, label,
      rows JSON, roles JSON, loaded_by/at, superseded_at) and `board_publication`
      (tournament, discipline, published_by/at, withdrawn_by/at), with models in
      `models.py` (design D2)
- [x] 1.2 Office's `rules.replay()` and `rules_api` exclude phase `board`; Board's replay
      reads only it. Test both directions (spec `edit-rules`, Office and Board each replay
      their own rules)
- [x] 1.3 Confirm account deletion's journal scrubbing covers phase `board` rows unchanged;
      add a test only if it does not already hold by construction

## 2. Persons and replay (`app/board/standing.py`)

- [x] 2.1 Person key: fold, collapse whitespace, sort words (design D4). Tests: surname
      first vs. given name first, diacritics, case
- [x] 2.2 Replay: current sources of every discipline + live phase-`board` rules →
      per discipline an ordered placed list with `shares_place` and an unplaced set, and a
      tournament-wide person list with per-field values, source disagreement and orphaned
      person rules (design D5, spec `board-standing`)
- [x] 2.3 Rule kinds `board_person_field` (name, club, nationality, hr_id; hr_id brings the
      HR canonical name, source name kept) and `board_order` (`place`, `share`, `unplace`,
      `add`), with validation (no `share` on the first row, `place` within bounds)
- [x] 2.4 Competition-ranking place numbers (1, 2, 3, 3, 5), and dense input read as order
      plus sharing
- [x] 2.5 Hypothesis property: any sequence of ordering rules leaves every row of the
      discipline exactly once, either placed or unplaced

## 3. Sources (`app/board/sources.py`, `app/board/columns.py`)

- [x] 3.1 Office roster snapshot: seated individual entries with the office's displayed
      name/club/nationality and confirmed HR ID; seated teams with members; queued,
      cancelled and expired left out; all unplaced. The only Board function that reads
      Office (design D3)
- [x] 3.2 Column recognition by content (design D7 table), headings as tiebreak only.
      Tests: club/country swapped under their headings, first+last name pair, a table with
      no place column, an HR ID column next to a place column
- [x] 3.3 Reading CSV/XLSX through `importer.read_table()`; the
      preview endpoint returns proposed roles and first rows without storing anything
- [x] 3.4 Load endpoint: takes confirmed roles and the surname-first switch, refuses a
      table with no name and two rows of one person key (naming both rows)
- [x] 3.5 Loading over an existing source: supersede, soft-delete the discipline's
      `board_order` rules journaled with the loader as actor, keep person rules, in one
      transaction; a dry-run answer counts the rules to drop and says whether the
      discipline is published (design D6)
- [x] 3.6 Sheet choice for a workbook: the preview names the sheets and opens on the
      active one, is asked again for another; the load reads the chosen sheet, keeps it
      with the roles and names it in the label; an unknown sheet is refused. Test: a
      two-sheet workbook previewed and loaded from its second sheet
- [x] 3.7 A whole number an XLSX holds as a float ("2.0") reads as a place and as an HR ID,
      in recognition and in the load; read in `columns`, not in `importer`, whose strings
      the bank statements fingerprint. Test: places out of row order give the order

## 4. Publication and the public answer

- [x] 4.1 Publish/withdraw endpoints per discipline, appending to and stamping
      `board_publication`; publishing with no placed row refused (spec
      `board-publication`)
- [x] 4.2 `GET /api/tournaments/{slug}/results`: published disciplines in discipline
      order, placed rows only, team members where the source has them, nothing about
      registrations or payments; the detail payload states whether any result is
      published
- [x] 4.3 Tests: unpublished discipline absent, unplaced row absent, an edit after
      publication visible at once, a withdrawn discipline absent

## 5. Export v27

- [x] 5.1 `export_json.py`: `SCHEMA_VERSION = 27`, `board.sources` (superseded included)
      and `board.published` history; restore recreates them; v26 and older restore with no
      Board (spec `data-export`, Board survives an export)
- [x] 5.2 Round-trip test with two sources, a published discipline and person corrections

## 6. Console shell

- [x] 6.1 Move `FloorRail.tsx` and `OperationsRail.tsx` from the `floor` branch into
      `src/console/IconRail.tsx` and `src/console/OperationsPanel.tsx`, generic over the
      tab type with the title as a prop, behaviour unchanged (design D10)
- [x] 6.2 `routes.ts`: `boardPath(slug, tab?)` and `results(slug, discipline?)`; route
      table in `App.tsx` for `/organizer/:slug/board/:tab?` and
      `/t/:slug/results/:discipline?`
- [x] 6.3 Stage control in `Console.tsx` and Board as links: "Před turnajem" →
      `consolePath`, "Po turnaji" → `boardPath`, "Turnaj" disabled, "Po akci" disabled on
      a discipline-less event (spec `board-console`)
- [x] 6.4 `src/board/BoardConsole.tsx`: top bar, rail Zdroje · Pořadí · Osoby, default
      Pořadí, unknown tab → Pořadí, discipline strip kept across tabs, narrow-screen
      drawer for the panel; refusal and not-found as the office console

## 7. Board tabs

- [x] 7.1 Zdroje: the current source per discipline, a replaced one kept but not listed; panel actions "Převzít
      soupisku" (empty roster stated) and "Nahrát tabulku"
- [x] 7.2 Import preview (a `Modal`): first rows under proposed roles, a role select per
      column with "ignorovat", "příjmení je první", refusal reasons; the replace
      confirmation stating rules dropped and the public effect
- [x] 7.3 Pořadí: placed list left, unplaced right (alphabetical); pick right → left,
      up/down, share, unplace in the row; panel: publish/withdraw, add a fencer, drop the
      hand order with its count; the line stating a published discipline is public
- [x] 7.4 Osoby: one row per person with disciplines, editable name/club/nationality,
      HR ID lookup through `HRSearch` filtered by nationality, both values where sources
      disagree, orphaned corrections listed; panel: Board's journal, newest first
- [x] 7.5 Czech and English strings for every Board label and message

## 8. Public Výsledky tab

- [x] 8.1 `src/results/ResultsTab.tsx`: discipline links in discipline order, standing
      table (place, name, club, flag via `NationalityCell`), team rows with members
- [x] 8.2 `TournamentDetail.tsx`: tab "Výsledky" in the registration tab's place when any
      result is published; the page still opens on Turnaj; results address opens the tab;
      leaving it returns the URL to `/t/:slug` (spec `fencer-home`)
- [x] 8.3 Unpublished or unknown discipline under `/t/:slug/results/…` ends at not-found
      (spec `routing`)

## 9. Design-system carve-out

- [x] 9.1 CLAUDE.md: the flag carve-out names the public results beside the entrants
      roster, still exempt from nothing else
- [x] 9.2 Check that Board's console states nationality as text and draws no flag

## 10. Checks and proof

- [x] 10.1 Backend: `uv run ruff check .`, `uv run basedpyright`, `pytest tests/board -q`
      and the touched Office suites (rules, export)
- [x] 10.2 Frontend: `npm run typecheck`, `npm run check`, `npm test`
- [x] 10.3 In the browser, on a local tournament: take a roster, pick a standing with a
      shared third, correct a nationality, upload a corrected table and see the
      correction survive and the picks dropped, publish, read `/t/<slug>/results/<d>` as a
      visitor, withdraw
- [x] 10.4 Narrow screen: Board's rail and panel drawer, the public Výsledky table at
      390 px

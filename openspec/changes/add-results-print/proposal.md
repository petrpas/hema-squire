## Why

After the day, organizers post the final standing twice: as a printed sheet on the
venue's notice board and as an image on social media. Board holds that standing
(`board-standing`), but the only way to get it onto paper or an image today is to copy
it by hand into another tool. The office already typesets discipline rosters this way
(`roster-print`). Results need the same treatment, in the layout organizers already use
for their elimination results.

## What Changes

- Pořadí's operations panel on Board gets an export card for the chosen discipline. It
  offers **PDF** and **PNG** of the discipline's standing and an English tick, the same
  way the Export phase's rail card offers a roster.
- Both formats are typeset by Typst from one new template in the layout of the
  organizer's existing results sheet:
  - a heading of three parts: tournament name on the left, "Final Standings" ("Konečné pořadí") in the
    centre, discipline name on the right;
  - four columns: No., Fencer, Nat., Club;
  - one rule, under the header row; no frame.
- The **PDF** is paged A4 with a fixed **35 rows per page**. The **PNG** is one tall
  image of **at most 50 rows**. A longer standing splits into as few images as hold it,
  of equal size (71 rows → 36 + 35, not 50 + 21). One click downloads them as separate
  files. Every page and every image opens with the heading and the header row.
- Only placed rows print, numbered by their place, so shared places read 3, 3, 5. The
  unplaced list never prints. A discipline can be printed whether or not it is
  published, as long as it has at least one placed row.
- A team discipline prints from its own template: no columns and no header row. Each
  team is its place and name, with its members' names beneath in smaller type, and no
  nationality or club. It holds 16 teams to an A4 page and at most 20 to an image.
- The rows placed 1 to 4 print their place and name in bold, and the public Výsledky
  tab draws them strong the same way.
- Pořadí's "Stáhnout výsledky" becomes "Zrušit publikaci" ("Unpublish"), drawn in red as
  a destructive action (owner, 2026-12-19).
- Headers follow the console's language, or English where the tick is on, as rosters
  do. Names print as written.

## Capabilities

### New Capabilities
- `results-print`: typesetting a Board standing to PDF and PNG: which rows print and how
  they are numbered, the columns and the three-part heading, A4 paging at 35 rows, PNG
  images of at most 50 rows split evenly, the team template, language, file naming, and when
  printing is offered.

### Modified Capabilities
- `board-console`: Pořadí's operations panel also holds the results export for the
  chosen discipline.
- `board-publication`: the public standing draws places 1 to 4 strong, place and name;
  "Stáhnout výsledky" becomes "Zrušit publikaci", drawn as a destructive action.

## Impact

- **Backend:** a new Typst template `backend/app/typst/templates/results.typ`. The
  shared compile step leaves `rosterprint.py` and becomes a helper both printouts call.
  Two new Board endpoints answer the files, built from the replayed standing on the
  server rather than from rows the client sends: the PDF as a file, the PNG images as a
  JSON list, so one click can download several. Both are guarded as Board is
  (`_board_access`).
- **Frontend:** a new `ResultsPrintCard` in `frontend/src/board/`, placed in
  `StandingTab`'s panel. It reuses `HintedAction` and the blob download the Export phase
  uses. New strings in `cs.json` and `en.json`, and new catalogue keys for the headers
  and the heading word.
- **No** model, migration or export-format change. No new dependency: `typst` and the
  GFS Neohellenic fonts are already carried.

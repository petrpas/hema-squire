## Context

See proposal.md for why. What shapes the approach:

- `store.load` replays the whole tournament at once: every discipline's standing is already
  in hand when one is asked for.
- `public_results` flattens the same standings, but only the published ones, and carries a
  `country` beside the raw nationality for the flag.
- `ResultsPrintCard` receives one discipline and is titled "Export: Longsword".
- `openpyxl` is declared and used for reading imports; nothing writes a workbook yet.
- Every console route must be listed in `app/api_v1/registry.py`; Board's are withheld.

## Goals / Non-Goals

**Goals:**
- One place decides which rows and values both files hold, so they cannot disagree.
- The server builds the files, from the replayed board, never from rows the client sends.

**Non-Goals:**
- A general export framework, or reuse for the office's Export tab.
- Styling the workbook beyond what makes it readable.

## Decisions

**D1: One module, one gathered value, two writers.** `app/board/resultsfile.py` turns the
tournament, the replayed board and the published ids into typed models (in `schemas.py`),
and has one function writing them as XLSX. The JSON is those models serialized. The
workbook is written from the same models, so row selection and nationality are decided
once. *Alternative:* extending `public_results` with an "unpublished too" flag. Rejected:
its gate is the public's, and a flag there is one mistake away from publishing a draft
standing.

**D2: Tournament-level routes.** `POST /board/results.xlsx` with the existing
`ResultsPrintIn` body (the English tick), and `GET /board/results.json`, which takes
nothing. They have one segment after `/board`, so they cannot be read as
`/board/{discipline}/results.pdf`. The XLSX is a POST for the same reason the PDF is:
`requestBlob` posts a body and returns a Blob. The frontend fetches the JSON with
`request` and saves it with two-space indentation; the server sets the download name too,
for whoever calls it directly.

**D3: A nationality is the code, else as written.** Same rule as the public CSV and the
printouts. `printout._nationality` already does it; it becomes a shared public function
instead of a third copy. Members' nationalities go through it as well.

**D4: The JSON is not the canonical export.** The tournament's canonical document
(`data-export`) restores a tournament and carries Board's sources and rules. This one
states the outcome for a reader who knows nothing of Squire. `format` and `version` tell
the two apart and leave room to change the shape.

**D5: Weapon, gender and material come from the CSV's own mapping.** `resultscsv` already
turns them into its public words. The helpers are shared, so the two files cannot name one
weapon differently.

**D6: Formula text is stored as text.** `openpyxl` turns a string starting with `=` into a
formula. The writer sets such a cell's type to string explicitly. The CSV's leading
apostrophe is not used: XLSX has real cell types, and the apostrophe would show up in the
value. Control characters that XML forbids make `openpyxl` raise, so they are stripped from
text first; one pasted into a club must not cost the organizer the whole file.

**D7: Sheet names.** `[ ] : * ? / \` become `-`, leading and trailing apostrophes and spaces
go, the rest is cut to 31 characters. An empty result falls back to the discipline's slug.
A collision, compared without case, gets ` (2)`, ` (3)`, with the base cut further so the
suffix fits. The fencers' sheet of D8 is named ` – Šermíři` or ` – Fencers` after the base,
which is cut so that the word always survives. `History` is reserved by Excel and is treated as already taken.

**D8: A team discipline has two sheets.** The first keeps "one row, one place": a team a
row, its members joined into one cell as the printout lists them. The second is flat, a
member a row with the team's place and name repeated, like the office's team worksheet
(`data-export`), so it sorts and filters (owner, 2026-12-28). It has no HR ID column:
Board's sources carry a member's name, club and nationality only. *Alternative:* one flat
sheet alone. Rejected: the standing itself would then have to be read out of repeated rows.

**D9: The workbook's look.** Bold header, frozen first row, column widths fitted to the
longest value within a cap. No fills, no table style.

**D10: The card.** The new pair stands in `ResultsPrintCard`, under a small label "Všechny
disciplíny" below the PDF and PNG. The card takes one more prop, whether anything is placed
anywhere, from `BoardConsole`, which holds the whole board. The English tick stays on top;
it reaches XLSX too, and JSON's hint says its field names do not change. Icons are
`IconFileTypeXls` and `IconJson` from the set in use, drawn as outlines like their
neighbours.

## Risks / Trade-offs

- [A file with unpublished standings leaves the organizer's hands] → The JSON says
  `published` per discipline, and the hints say unpublished disciplines are included. The
  PDF already prints unpublished standings, so this is no new exposure.
- [Someone builds on the JSON and its shape changes] → `version` is raised on any change
  that would break a reader.
- [The card's title names one discipline while two actions cover all] → The label of D10,
  and hints that say "all disciplines".
- [`add-ftx4-board-source` changes the same `board-console` requirement and is not archived
  yet] → This change's delta is written on top of that one's text. Archive
  `add-ftx4-board-source` first; the other order would drop this change's line.

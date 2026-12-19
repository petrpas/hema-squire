## Context

Board (`board-console`, `board-standing`) holds each discipline's standing as rules
replayed over a source: placed rows in order, with standard competition places and
person corrections applied. `store.load(session, tournament)` returns that replayed
state; `public_results` in `routers/board_api.py` already reads placed rows from it.

The office prints discipline rosters with Typst (`roster-print`): `app/rosterprint.py`
compiles `app/typst/templates/discipline_roster.typ` with the vendored GFS Neohellenic
fonts. It passes the rows as JSON in `sys.inputs`, sets PDF on A4 and PNG on one tall
page, and offers the file through `requestBlob` and `saveBlob` on the frontend. The
roster's rows come from the client, because the Export tab's filters (active only,
seeding order) are client state.

The owner's reference is the NaDuel! 26 "SA – Elim Results" sheet: a bold heading, four
columns, one rule under the header, no frame, about 37 rows on an A4 page.

Owner decisions, 2026-12-19:
- 35 rows per PDF page.
- The PNG holds at most 50 rows. A longer standing splits into as few images as hold it,
  of equal size: 71 rows are 36 + 35, not 50 + 21. The images arrive as separate
  downloads from one click, not as a ZIP.
- Language follows rosters: the console's language, or English with the tick.
- A team discipline prints from its own template (owner's review): no columns and no
  header row, each team its place and name with its members' names beneath in smaller
  type, no nationality or club. 16 teams to an A4 page, at most 20 to an image.
- Printing is offered whenever at least one row is placed, published or not.
- The heading reads tournament ⟷ Final Standings ⟷ discipline ("Konečné pořadí" in Czech); the owner chose it over "Results", since the sheet holds the final standing only.
- The card stands in Pořadí's operations panel.

## Goals / Non-Goals

**Goals:**
- One template serves both formats. The PDF pages it at 35 rows. The PNG is one image
  up to 50 rows, and above that as few equal images as hold them.
- The printout states exactly what Pořadí shows as placed, with corrections applied.
- No name or club can become Typst source, and the output does not depend on host fonts.

**Non-Goals:**
- Printing the unplaced, HR IDs, a team's or its members' clubs and nationalities, sources or anything about
  registration or payment.
- A printout of several disciplines in one file.
- Pool tables, brackets or bout lists. Board has no layer for them yet.
- Remembering the English tick across visits. The Export phase does not either.
- A ZIP of the images.

## Decisions

### D1. The server builds the rows from the replayed standing
The endpoints read the discipline's placed rows from `store.load` and format them
themselves. Rosters are the opposite: their client sends rows (roster-print D1). That
choice was right there, because rosters print client-side filters. Pořadí has no
filter: what it shows as placed is the server's replayed standing.
- *Alternative:* send rows from the client as rosters do. Rejected. It would need a
  width check and would let a stale tab print a standing the server no longer holds.

Two endpoints, both taking the body `{"english": bool}`:
- `POST /api/tournaments/{slug}/board/{discipline}/results.pdf` answers the PDF. It is
  POST so the frontend's existing `requestBlob` serves it unchanged.
- `POST /api/tournaments/{slug}/board/{discipline}/results.png` answers JSON
  `{"files": [{"filename": str, "data": <base64>}]}`, one entry per image (D7).

Both are guarded by `_board_access`, so who may print is who may open Board, and an
event with no disciplines answers 404. An unknown discipline answers 404. A discipline
with no placed row answers 409 `nothing_placed`, the code publishing already uses.

### D2. One compile helper, two printouts
The Typst call (`typst.compile` with the fonts directory, `ignore_system_fonts` and the
PNG's 200 ppi) leaves `rosterprint.py` for a small `app/typstprint.py`:
`compile_pages(template: Path, fmt, inputs: dict) -> list[bytes]`. It returns every page
the binding produced: one entry for a PDF, one per page for a PNG.
`rosterprint.render` keeps its signature and takes the first entry, as it does today.
The results printout lives beside Board as `app/board/printout.py`.
- *Alternative:* add a "results" template key to `rosterprint.render`. Rejected. Its
  parameters (`last_in`, `team_starts`) mean nothing to results, and Board would import
  an office module.

### D3. Python splits the rows, the template sets each part
`printout.py` decides how the rows divide, so both counts are set in one place:
- `PDF_ROWS_PER_PAGE = 35`: consecutive parts of 35, the last holding the rest.
- `PNG_MAX_ROWS = 50`: `k = ceil(n / 50)` parts. Each holds `n // k` rows, and the first
  `n % k` parts hold one more. So 50 is one part, 71 is 36 + 35, 101 is 34 + 34 + 33.
  An image never holds more than 50 rows, and two images never differ by more than
  one row.

A team discipline uses `PDF_TEAMS_PER_PAGE = 16` and `PNG_MAX_TEAMS = 20` in the same
two rules. The function `split(rows, fmt, team) -> list[list[row]]` is pure and tested
on its own.

**Three template files.** `results_page.typ` holds what both printouts share: the page,
the font, the heading, one page per part and the size the PDF is fitted to. It exports
`results-document(input, body)`, where `body(rows)` sets one part's rows.
`results.typ` passes the four-column table. `team_results.typ` passes the team list.

`results.typ` receives `{left, centre, right, headers, top_place, parts, paper}`. Each part is set
as the heading, then a table whose first row is the header row. A `pagebreak()`
separates parts. On `paper: "a4"` the page is A4. On `paper: "long"` it is the rosters'
48em wide with `height: auto`, so each part becomes a page exactly as tall as itself,
and the binding answers one PNG per page. The header repeats per part, not by
`table.header(repeat: true)`, because the heading must repeat too, and because a part
boundary is a count, not wherever Typst runs out of page.

**Heading.** The heading is `grid(columns: (1fr, auto, 1fr))` with left, centre and
right alignment, bold at 1.4 times the rows' size, capped at 19pt. Without the cap, 16
teams fitted at 18pt raised the heading to 25pt and wrapped the discipline's name. A
long tournament name wraps within its third and does not push into the centre.

**Team list.** `team_results.typ` sets a strokeless two-column table: the place
right-aligned in 2.5em, then the team's name. Where the team has members, a second row
holds an empty cell and the members at 0.8em, with a tighter top inset so they read as
the team's own line. Every team's name is bold (owner's review), not only the top four's
as in the individual table; its place and its members are not. No header row.

**Team PNG width** (owner's review: 16 teams left the 48em image mostly empty on the
right). `results-document` takes an optional `png-width` function, called in context
before the parts are set. The team template answers its widest line (the team's name
or its members, plus the place gutter) or its heading, whichever is wider, plus the
margins, clamped to 26em–48em. The heading's need is twice its wider side, plus its
centre, plus 4em of room, because its thirds are equal. An individual PNG keeps 48em,
since its four columns use it.

**Table.** Columns `(2.5em, 1fr, 3em, 1.3fr)`, aligned right, left, centre, left. The
stroke is only `bottom: 1pt` on row 0. A results PNG has the same width as a roster PNG
of the same tournament.

### D4. What each cell states
- **No.:** `entry.place` as an integer string. Shared places come out of `standing`
  already numbered 3, 3, 5. A part never renumbers: the second image of 71 starts at
  the 37th row's place.
- **Fencer:** `entry.name`, the displayed name (HR name where set).
- **Nat.:** `country_code(entry.nationality)` from `hr_index`, else the nationality as
  written, else empty.
- **Club:** `entry.club` or empty.
- **Team row:** `team_row` gives place, the team's name, and its members' names
  joined by ", ", or "" where the source carried none. Nothing else: no club or
  nationality, the team's or a member's.

**The top four** (owner, 2026-12-19). Places 1 to 4 print No. and Fencer in bold.
`printout.TOP_PLACES` passes the 4 to the template as `top_place`. The template bolds a
row whose place is at most that, so two sharing fourth are both bold. On the public
tab, `ResultsTab` draws the same place and name as `<strong>`, which the design system
sets at 500. The web's emphasis is that weight, because 600+ is prohibited. A team
name is already 500 on the public tab, so there only its place changes.

### D5. Language and file names
Catalogue keys `board.print.results`, `board.print.no`, `board.print.fencer`,
`board.print.nat` and `board.print.club`, in Czech and English. Locale is `"en"` when
the body says English, else `fencer.language`, exactly as `export_roster` decides.

File names, the same in either language:
- the PDF: `<tournament slug>-<discipline slug>-results.pdf`;
- a single PNG: `<tournament slug>-<discipline slug>-results.png`;
- several PNGs: `…-results-1.png`, `…-results-2.png`, numbered in standing order.

### D6. The card
`frontend/src/board/ResultsPrintCard.tsx` is a `rail-card` titled for the discipline.
It holds:
- the English tick, offered only where `offersEnglishTick(language)` holds, kept in
  component state and off on every visit;
- PDF and PNG as icon buttons in `HintedAction`, the Export phase's look;
- a line stating the outcome, and a refusal line.

The buttons are disabled while their format is being typeset (no spinner, per the
design prohibitions) and when `discipline.placed` is empty. `StandingTab` places the
card between `PublishCard` and `AddFencerCard`. The PDF goes through `requestBlob`,
which `api.ts` now exports, and `saveBlob` from `export/roster.ts`. The API calls live
in `boardApi.ts`.

### D7. Several images, one click, separate downloads
The PNG endpoint compiles once and answers every image in one JSON response. The card
decodes each `data` into a `Blob` of type `image/png` and hands it to `saveBlob` in
order, one after another. Where there is more than one, the card states how many were
downloaded ("Staženo 2 obrázky"). If the browser has blocked the second download,
the organizer sees the count and can allow it.

Chrome asks once per site whether it may download several files. Once allowed, later
clicks download all images without asking.
- *Alternative:* a ZIP. The owner rejected it: on a phone a ZIP must be unpacked before
  its images can be posted.
- *Alternative:* one request per image (`?part=k`). Rejected. The client would have to
  know the split rule, or ask for the count first, and Typst would compile once per
  image.
- *Alternative:* `multipart/mixed`. Rejected. `fetch` has no reader for it in the
  browser, so the client would parse it by hand.

Base64 adds a third to the size. A 50-row PNG at 200 ppi is a few hundred kilobytes, so
the response stays under a few megabytes even at several images.

## Risks / Trade-offs

- **[A page too empty or too full]** Set at one fixed size, a full page of 35 rows
  left its foot empty (the owner's review, 2026-12-19), and a page whose clubs wrap
  onto two lines overflowed onto a page without a heading. → The template sets the
  whole PDF in one size: the largest between 7pt and 18pt, found by bisection to a
  tenth of a point, at which every part fits its page. The heading, header and rows
  scale together, with insets in em. Full pages are filled, and a short last page
  keeps the others' size. A PNG part is set at 12pt, as rosters are, because its page
  is as tall as it needs. 350 rows typeset in under a second.
- **[A blocked second download]** A browser that refuses several downloads saves only
  the first image. → The card states how many images were sent. Chrome's own prompt
  lets the organizer allow the rest once for the site.
- **[Nationality codes]** A nationality Squire cannot identify prints as written and
  may be wider than the column. → It wraps in its cell. A correction on Osoby fixes it
  at the source.
- **[The printout dates]** A PDF printed before the last correction is stale. → That is
  the organizer's call. Nothing marks the file, as with rosters.

## Migration Plan

No data change. Deploy as any frontend and backend change. Rollback is reverting the
commit.

## Open Questions

None. The owner settled every open question on 2026-12-19.

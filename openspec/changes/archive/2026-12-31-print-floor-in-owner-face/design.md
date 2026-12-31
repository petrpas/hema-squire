## Context

The office decides the face in `typstprint.face_for(tournament)`, at each download, and carries
both faces in `app/typst/fonts`. The floor's `sheets.py` already compiles against that directory
by path with system fonts ignored, so Crimson Pro is available to it. What is missing is the
choice: `pool_sheet.typ`, `table.typ` and the four `elimination_*.typ` name GFS Neohellenic.
`pool_roster.typ` and `layout.typ` name no face and follow the document that imports them.

Trial with the present templates, only the face swapped:

| Print | GFS Neohellenic | Crimson Pro |
|---|---|---|
| Pool sheets of 3 to 10, long names | 1 page, 2 from nine up | the same |
| List of 30 pools for the wall | 2 pages | the same |
| Bracket of 16, over one page in 60 headings | 29 | 32 |
| Bracket of 32, over one page in 60 headings | 29 | 32 |

The bracket runs over because its heading wraps. With the heading fitted to one line, brackets of
8, 16 and 32 kept to one page and 64 to two, in both faces, with the longest headings tried.

Import crossing the floor boundary: `app.typstprint` (new), in `app/floor/adapters/office.py`
only. The boundary's rules do not change.

## Goals / Non-Goals

**Goals:**
- One rule for the face, the office's.
- A new floor print cannot forget the face unnoticed.

**Non-Goals:**
- Sizes, columns and wording of the prints, apart from the bracket's heading.
- Names in the bracket that are longer than their line. They run over it in both faces today.
- The templates nothing calls: `pools_seed.typ`, and `pool_results.typ`, which
  `print-pool-ranking` rewrites.
- PNG of the bracket, which the spec names and the floor does not offer.

## Decisions

**D1. The adapter hands the face over.** `adapters/office.py` exports `face_for` and the type
`PrintFace` from `typstprint`. `pools_api.py` asks for the face where it already has the
tournament.
*Alternative:* read `settings.house_font_owners` in the floor, which the boundary allows. The rule
would then exist twice and could drift.

**D2. `face` is a required keyword of every print function** in `sheets.py`, typed `PrintFace`. A
caller that leaves it out fails the type check, and a misspelt face cannot reach Typst, which would
fall back to its own with only a warning.

**D3. It reaches the templates as `sys.inputs.face`.** All templates read it the same way,
including the bracket's, which have no JSON input.
*Alternative:* a field in the JSON, as in the office. The pool sheets' JSON is a list of pools and
has no place for it.

**D4. The bracket's heading uses `fit` from `layout.typ`**, as the pool sheet's does. The filled
bracket is compiled in a temporary directory, so `layout.typ` is copied there beside it. Tournament
and discipline stand together in the middle with a fixed gap, no longer pushed to the edges.
*Alternative:* move the bracket to JSON input like the other prints. Cleaner, but it rewrites four
templates for one line.

**D5. `number-width: "tabular"` stands beside the font** in the same `set text` of every template,
as the office's templates have it. Measured at 100 pt, Crimson Pro's digits are 33 to 57 pt wide by
default and all 52.7 pt with it. GFS Neohellenic's are 53.5 pt either way.
*Alternative:* only in the columns of numbers. Times, places and seeds stand in most of the prints,
and a new column would be forgotten.

## Risks / Trade-offs

- [A very long bracket heading gets small] → The point targets make it long, mostly at team
  disciplines. It stays complete, and the bracket stays on one page.
- [`read-sheet-photo` reads photos of sheets in two faces] → Its code in the corner does not depend
  on the face. Its trial on real sheets should include both.

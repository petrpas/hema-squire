## Context

The Czech HEMA ladder (`zegkljan/hemaladder`, its data in `zegkljan/hemaladder-data-cz`)
is a static site rebuilt from a git repository its maintainer edits by hand. Results reach
him by mail, as free text, under instructions on the ladder's site. He keys every
tournament by its HEMA Ratings event ID, every fencer by HR ID (negative IDs he assigns
himself where there is none), maps competitions to his own closed set of divisions
(`ls`, `ls-n`, `sab`, `r`, `rad`, `sb`, `m`, `ss`, `sm`, `b`) and categories (`mo`, `w`),
and records only fencers of Czech clubs or Czech fencers without a club, with the total
field size beside them.

Squire already reads a tournament's published results through
`GET /api/tournaments/{slug}/results` (`public_results` in
`backend/app/routers/board_api.py`): published disciplines, placed rows, with place, name,
club, nationality, its alpha-2 country and HR ID.

## Goals / Non-Goals

**Goals:**
- One file a person or a script can take a tournament's results from, at a stable address.
- Nothing in it that the public results page does not already show.

**Non-Goals:**
- The ladder's `tournaments.json` shape, its division mapping, its "Czech only" rule, an
  HR event ID, a tournament country or a championship flag. These are the ladder's rules
  and would bind Squire to one consumer's format (owner decision 2026-12-20).
- Any screen linking to the address (owner decision: not yet).
- Team members as rows, and team rows carrying HR IDs.

## Decisions

**D1. Neutral CSV, not the ladder's JSON.** Alternatives were a `tournaments.json`
fragment the maintainer could paste unchanged, or a human page at
`/t/{slug}/results-hemaladder`. Both make Squire responsible for another project's
classification. Its trap shows how fragile that is: the ladder's `sb` is sabre and its
`sab` sword & buckler, where Squire's `SB` is sword & buckler. The neutral CSV states
Squire's own facts once, and the consumer translates them under rules it owns.

**D2. One file per tournament, address under `/api`.** `/api/tournaments/{slug}/results.csv`
sits beside the JSON it renders and needs no Caddy change. A per-discipline file would
make a ladder fetch N addresses for one tournament. The discipline is a column.

**D3. Built from `public_results`.** The CSV is the JSON's rows, flattened. The gate
(`require_public_or_console`), the published-only and placed-only rules and the shown
name are inherited, never restated, so the two cannot drift. Only tournament fields
(`date`, `city`) and discipline classification (`weapon`, `gender`, `material`) are read
beside it.

**D4. Classification as Squire states it.** `weapon` is the stored weapon (a taxonomy code
or a custom weapon as written). `gender` and `material` are written as the taxonomy's
words (`Open`/`Men`/`Women`, `Steel`/`Plastic`), not its stored codes, where open and
steel are the empty string, so an empty cell never has to be read as a value.

**D5. Nationality as alpha-2 where it can be.** The column holds `country` (the alpha-2
code the flag is drawn from) where it resolves. Otherwise it holds the nationality as
written, so nothing the page states is lost. Uppercase, as ISO writes it.

**D6. Semicolon, UTF-8 with BOM (owner decision).** A Czech Excel splits on `;` and needs
the BOM to read UTF-8. Python's `csv` module handles both quoting and line endings (`\r\n`).
A script consumer strips the BOM with `utf-8-sig`.

**D7. Formula cells neutralised.** Names and clubs come from uploaded tables and hand
entry, and the file is public. A text cell starting with `=`, `+`, `-`, `@`, tab or CR gets
a leading `'`, as OWASP's CSV-injection guidance advises. This alters the rare cell such a
consumer reads, which is the price of not handing a spreadsheet an executable cell.
Numeric cells (`place`, `hr_id`) are never touched.

**D8. Team rows.** A team discipline's placed row is its team, with the team's name and
club as the JSON carries them, and an empty `hr_id`. Members are left out (owner
decision), as the ladder is individual and a member row would double-count a place.

**D9. Empty result is a header.** A readable tournament with nothing published answers
200 with the header row. A consumer polling the address before publication gets a
well-formed empty table, not an error to special-case. An unreadable one answers 404, as
the JSON does.

**D10. Response headers.** `text/csv; charset=utf-8` and
`Content-Disposition: attachment; filename="{slug}-results.csv"`, so a browser saves it
under a name that says what it is.

## Risks / Trade-offs

- [The maintainer still translates by hand] → It is a table with HR IDs, exact places and
  the field size as a row count, against free-text mail today. An importer on his side is
  his to write, and the CSV's column names are the contract it would read.
- [Column set becomes a contract nobody can see] → It is stated in `board-publication`.
  Adding a column at the end is safe. Renaming or reordering one is a breaking change and
  needs its own decision.
- [A `'` prefix on a name such as "-Anonymous-"] → Accepted (D7).
- [Team rows mixed into an individual ladder's input] → `discipline` and the team's name
  make them recognisable. A consumer that wants only individuals drops a discipline.

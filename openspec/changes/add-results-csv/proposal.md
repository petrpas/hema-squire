## Why

The Czech HEMA ladder (zegkljan/hemaladder, data in zegkljan/hemaladder-data-cz) is
kept by hand: organizers mail its maintainer the results, and he types them into his
`tournaments.json`. Squire already holds a published standing with places, clubs,
nationalities and HR IDs, but offers it only as a page, a printout and an
undocumented JSON. A plain table of a tournament's published results, at a stable
address, lets the maintainer — and any other ladder, club or spreadsheet — take the
results without anyone retyping them.

## What Changes

- A new public address, `GET /api/tournaments/{slug}/results.csv`, answers one CSV of
  the tournament's published results: one row per placed entry, across its published
  disciplines in the tournament's discipline order.
- The CSV is **neutral**: it states what Squire knows (tournament, date, city,
  discipline, its weapon/gender/material codes, place, name, club, nationality, HR ID,
  the discipline's public results address) and nothing more. Squire does not map
  disciplines to any ladder's divisions, filter by country, or state a HEMA Ratings
  event ID, a country or a championship flag — those are the consumer's rules.
- Semicolon-separated, UTF-8 with a byte-order mark, so it opens in columns in a Czech
  Excel.
- A team discipline gives one row per team, named by the team; its members get no rows.
- It is reached only by its address. No screen links to it yet.
- It is read under the same gate as the public results: published disciplines only,
  placed rows only, nothing about registrations or payments.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `board-publication`: a new requirement — the published results are also served as one
  CSV per tournament, with its columns, its row order, its encoding and its gate.

## Impact

- Backend: a new route beside `GET /results` in `backend/app/routers/board_api.py`,
  built from the same `public_results` read; a small CSV writer.
- No model, migration, export-format or frontend change. No Caddy change: the address
  is under `/api/*`, which is already proxied.
- Tests under `backend/tests/` for the board publication.

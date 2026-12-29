## Why

Only a discipline's tab prints to PDF and PNG. Seminars, afterparties and borrowed equipment have export tabs too, and an organizer wants those lists on paper just as much: at the seminar's door, at the rental desk. There is also no way to print the whole tournament at once. And where an entry or a seminar is free, its table says "Paid: No" on every row, which reads as a debt nobody has.

## What Changes

- Every item category tab (Rentals, Merch, Other items, Seminars, Afterparty, Other programme) offers PDF and PNG in its rail card, like a discipline. The list prints No., Name, Nat., Club, Items and Paid, in the tab's order and under its active-only switch.
- Seminars print as one list per seminar: separate tables in one PDF, a numbered sequence of images as PNG. On screen the Seminars tab stays one table for now.
- A table that lists only free things has no paid column. This holds on screen, in the copy and in the printouts. The Google worksheet keeps the column and leaves it empty. The tables are:
  - a discipline with a zero entry fee
  - an item category whose items all cost zero
  - the Fencers table where nothing the tournament offers costs anything
- The active-only switch does not reach a free table: it lists everyone and offers no switch, in print and in the Fencing Time file too. On priced tables the switch works as before.
- The **Export all** card offers one PDF with every table, each starting on a new page: Fencers, the disciplines, the item categories, the Summary, and the Revenue only with **Include finances** ticked. It follows the active-only switch, the seeding order and the English tick.

Not in this change:

- PDF and PNG on the Fencers, Summary and Revenue tabs alone. They print only in the PDF of everything.
- Splitting the Seminars tab on screen, in the copy or in the spreadsheet. That comes later.
- Splitting other categories. Afterparty and Other programme print as one list with an items column.
- What active means. It is still a settled registration.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `roster-print`: item categories print; a free table prints without Paid; new requirements for one list per seminar and for the PDF of every table.
- `export-tables`: new rule for when a table has no paid column; the active-only switch skips free tables; the rail card offers PDF and PNG on item categories.
- `data-export`: a free table's worksheet keeps Paid with empty cells; the Export all card gains the PDF action.
- `fencing-time-export`: a free discipline's event lists everyone seated.
- `export-revenue`: Include finances also governs whether the PDF of every table carries the Revenue.

## Impact

- **Backend**: `exporttables.py` (which tables are free), `routers/export_api.py` (roster route for categories, new route for the whole PDF), `rosterprint.py` and the Typst templates, `sheets_export.py`, `fencingtime_export.py`, `schemas.py`, `locales/*.json`.
- **Frontend**: `export/` (columns, roster, table operations, the export tables), `ExportPanel.tsx`, `api.ts`, `i18n/*.json`.
- **Public API v1 and MCP**: the roster operation also takes an item category or one seminar, and export tables state whether they are free and which seminars they hold. Both are compatible additions. The PDF of every table is not offered in v1.
- **Existing spreadsheets**: on the next export, the "no" that earlier exports wrote on a free table is emptied. Anything else staff typed there stays, except on a team discipline, whose Paid is rewritten on every export already.
- No database migration, no new dependency.

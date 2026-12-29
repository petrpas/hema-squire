## Context

See proposal.md for the motivation. What shapes the approach:

- The printed roster is composed in the browser. The tab's own ordering code (`rosterOrder`, `teamOrder`) makes the rows, the console posts them as formatted cells, and the server only adds title and headers and typesets (`rosterprint.py`). This keeps the printout from drifting from the screen.
- The active-only switch, the seeding order and the English tick live only in the console.
- `sheets_export.py` already composes the Summary and the Revenue on the server, labelled in either language, for the worksheets.
- v1's roster operation forwards to the console route, and v1 may change only compatibly (`public-api`).

## Goals / Non-Goals

**Goals:**

- One implementation of each table's rows, whether it prints alone or in the PDF of everything.
- One answer to "is this table free", given by the server and read by every surface.

**Non-Goals:**

- Moving the seeding order or the capacity line to the server.
- Print layouts the organizer can configure.

## Decisions

### D1: The server says whether a table is free

`exporttables.Tab` gains `free: bool`, computed in `tabs()` from the prices `export-tables` names. It travels on `ExportTabOut`, so the band and the table both carry it, and v1's `ExportTab` and `ExportTable` gain it as a new output field. The console builds columns from `tab.free`; `sheets_export` reads the same flag to write empty Paid cells.

The seminars tab also carries `lists`, one entry per seminar in the order the Summary counts them: item id, name and `free`. The heading of its answer column is the server's to compose. The console splits the rows by the `item_id` each selection already carries, since two seminars may share a name.

A null `fee` is undecided and not free. The Fencers table is free where no price is undecided and `setup.charges_money` answers no; that function already covers both currencies, early prices and the legacy flat fees.

*Alternative: hide the column when every row reads "no".* Rejected: an unpaid but priced discipline would lose the column just when it matters, and the columns would change with the data.

### D2: Clients always send the paid cell; the server drops it

The roster route keeps its present row widths: 7 cells for an individual discipline, 8 for a team one. A category row has 6: No., Name, Nat., Club, Items, Paid. A seminar's row has the same 6, its Items cell holding the answer and quantity; the server drops that cell where the seminar has neither. For a free table the server drops the last cell and header before typesetting.

This keeps v1 compatible. A script that sends 7 cells for a free discipline works as before, and no client has to know the rule to avoid a refusal. The console's print rows therefore keep Paid regardless of `tab.free`; only the screen and the copy leave it out themselves.

*Alternative: expect a narrower row for a free table.* Rejected: it would refuse requests v1 accepts today.

### D3: The roster body names a discipline or a category

`ExportRosterIn` and v1's `RosterIn` gain an optional `category`, and `discipline` becomes optional. Exactly one must be given, otherwise 422. The seminar category also needs `item`, the seminar's id, so one call always typesets one list; `item` is refused with any other category. A category the tournament does not offer answers 404 `unknown_export_table`, like an unknown discipline. The route and the v1 operation keep their names. The MCP tool names its output file from whichever was given.

The minimum row width drops from 7 to 6, with the exact width still checked in the route. The 200-character cell limit rises to 2000, because one items cell can join several items with their options.

### D4: The console posts every table; the server adds Summary and Revenue

`POST /{slug}/export/tables.pdf` takes `english`, `summary`, `finances` and `tables`, a list of `kind`, `key`, `item`, `rows`, `line_after` and `team_starts`. The console reads each tab's rows with the existing table read and runs them through the same function that prints one tab, with the current switches. A seminar's table names its `item`. The server puts the tables in the band's order, refuses an unknown or repeated one with 404 or 422, and appends the Summary, where `summary` is set, and the Revenue, where `finances` is, composed from the code that writes their worksheets.

The Fencers rows have 7 cells: No., Name, Nat., Club, HRID, Disciplines, Paid.

*Alternative: compose everything on the server.* It would be a single request and could go to v1. Rejected: the seeding order and the capacity line would need a second implementation in Python, and the PDF could then disagree with the screen.

The reads are separate requests, so an edit landing between them can appear in one table and not in another. That is acceptable for a printout and is gone on the next download.

### D5: One template for one table or all of them

`export_tables.typ` replaces `discipline_roster.typ` and `team_roster.typ`. It takes a list of tables and starts a new page before each but the first, so a tab printed alone is the same document with one table in it. It has three layouts:

- a framed list, whose columns are named by the caller, each name carrying its width and alignment
- the team list
- a figures table for the Summary and Revenue blocks

The server drops a column by leaving out its name, heading and cells. The existing rosters look the same as before.

An empty list is its title and header row, closed by the heavy rule.

*Alternative: typeset each table and merge the PDFs.* Rejected: it needs a PDF library as a new dependency and embeds the fonts once per table.

### D6: Summary and Revenue are split into blocks before they become a grid

`summary_grid` and `revenue_grid` flatten their blocks into one sheet with blank rows. Each is split into a function that returns the blocks and one that flattens them, so the template gets blocks and the worksheet's grid does not change. Amounts print as the worksheet's figures, with the currency in the title, for example `Na Duel! 2026 — Příjmy (CZK)`. The reconciliation's EUR lines already name their currency.

### D7: The whole PDF is withheld from v1

The route is registered as `Withheld`. It is only useful to a client that composes every table, and v1 already offers each roster and all the data.

### D8: The Seminars tab uses both routes

The PDF of the Seminars tab is the tables route with the seminars alone, `summary` and `finances` off. The PNGs are one roster call per seminar, saved one after another under the names the spec gives, as Board already saves a split results PNG. If one call fails, nothing is saved and the card states the failure.

*Alternative: a ZIP of the images.* Rejected: they are meant for posting, and Board's split PNG already downloads as separate files. The browser may ask once whether the site may download several files.

### D9: A free worksheet empties only Squire's own "no"

The merge keeps any cell that is not blank, so an empty value alone would leave an old "Ne" standing. On a free table, a Paid cell matching the export's word for no in any locale counts as blank. "Ano" is kept, since Squire writes it only for a settled registration and staff may have typed it. Pricing the table later fills the empty cells by the existing rule.

### D10: The switch skips free tables

The console narrows a table by `active && !tab.free`, and a seminar's printed list by its own `free`. The switch's state is not reset on a free tab, so it still holds on the next one. `fencingtime_export` applies the same condition per discipline, from the same price check.

*Alternative: count anyone who owes nothing as active.* Rejected by the owner: a registration waiting in the queue is priced at zero, so queued fencers would appear among the active.

## Risks / Trade-offs

- **A free seminar cannot be narrowed to those who paid for the tournament.** Accepted by the owner; the Fencers tab still answers who has paid.
- **With the switch on, a mixed Seminars tab prints more people than it shows.** The free seminar's list holds everyone while the tab on screen is narrowed. It ends when the seminars are split on screen too.
- **Moving the templates could shift the established look.** → Render the existing rosters before and after the move and compare the PNGs.
- **A large tournament makes a large request.** Each table keeps the 1000-row limit, and the list of tables is capped at 100.

## Migration Plan

Deploy as usual; there is no data to migrate. An older console tab left open keeps working, since the roster body it sends is still valid.

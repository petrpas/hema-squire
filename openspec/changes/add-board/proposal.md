## Why

Squire takes a tournament up to its first day. After that the results live in another
program, a spreadsheet or on paper, and no public page says who won. Squire should publish
results on the tournament's own page, and later send them to HEMA Ratings. That must work
whatever ran the day: Floor, another application, or nothing at all.

This change brings in the third module, working name **Board**, after Office (before the
tournament) and Floor (the day). Board depends on neither. Floor will become one of its
sources later. The owner decided its scope in the 2026-12-19 exploration. This first change
makes Board a results board: a final standing per discipline, corrected by hand, journaled,
and published. Bouts, the computation of a standing from bouts, FIE files and the HEMA
Ratings export follow as their own changes.

## What Changes

- **A Board console.** The header's "Po turnaji" stage leads to
  `/organizer/:slug/board/:tab`. Like Floor, the console has an icon rail on the left and
  an "Operace · <tab>" panel on the right. Its tabs are Zdroje, Pořadí (the default) and
  Osoby. A discipline-less event has no Board.
- **Sources of a final standing, per discipline.**
  - The Office roster: the discipline's seated registrations, or its teams on a team
    discipline, taken as a snapshot. Everyone starts unplaced, in alphabetical order.
  - An uploaded table (CSV or XLSX, as Office's import takes them). Its columns are recognised by their
    content (place, name or first and last name, club, nationality, HR ID). A column of
    country codes is never read as a club, whatever its heading. A preview lets the
    organizer reassign a column and say that the surname comes first. Without a place
    column, the row order gives the places.
  - Loading a new source drops the discipline's ordering rules and keeps the person rules.
- **The standing is edited by hand.**
  - The organizer picks fencers right → left, from the alphabetical unplaced list into the
    next place.
  - Fencers move up and down, and one can share a place with the previous row.
  - A fencer can be taken out of the standing (back to the unplaced list), and one can be
    added by hand.
  - Whoever is not placed is not in the results.
- **Persons belong to the tournament.**
  - A person is identified by their normalized full name.
  - Corrections of club, nationality and name, and an HR ID looked up by hand, apply in
    every discipline and survive a new source.
  - A correction whose person is no longer in any source stays listed as having found
    nobody.
  - There is no deduplication and no automatic HR matching.
- **Every manual change is a rule** under `edit-rules`: replayed in creation order and
  journaled. Board's rules are replayed by Board alone.
- **Publication per discipline**, at any time, and it can be withdrawn. The public sees
  the standing as it stands, and every edit shows at once.
- **A public "Výsledky" tab** on the tournament's detail page. It stands where the
  registration tab stands, once any discipline is published, and has addresses
  `/t/:slug/results/:discipline`. The page still opens on "Turnaj". Nationality is drawn
  as a flag.
- **The flag carve-out is extended by name** to the public results, in `design-system`,
  `public-entrants` and CLAUDE.md. It is still exempt from nothing else.
- **The tournament export carries Board** (schema v27): sources and publication. Board's
  rules travel with the other rules.

Not in scope: bouts (L1), pool standings (L2) and computing a standing from them, the
JSON source, FIE XML, the HEMA Ratings export, Floor as a source, and a top-level results
section.

## Capabilities

### New Capabilities
- `board-console`: Board's console. Its address, the stage control that leads to it,
  the rail of tabs, the operations panel, who may open it, and which tournaments have it.
- `board-sources`: Where a discipline's final standing comes from. The Office roster
  snapshot, the uploaded table with column recognition and its preview, and what loading
  a new source does to the rules already standing.
- `board-standing`: Persons and standings. The person key, person rules and ordering
  rules, shared places, the unplaced list, the right → left picker, and the journal.
- `board-publication`: Publishing and withdrawing a discipline's standing, and the
  public Výsledky tab with its addresses.

### Modified Capabilities
- `fencer-home`: the detail page's tab control gains the Výsledky tab, in the
  registration tab's place, offered once any discipline's results are published.
- `routing`: the URL table gains the Board console's and the Výsledky tab's addresses.
- `public-entrants`: the flag no longer stops at the entrants roster. The public results
  draw it under the same rules.
- `design-system`: the national flag carve-out names the public results beside the
  entrants roster.
- `data-export`: the document carries Board's sources and publication state (v27).
- `edit-rules`: a rule belongs to Office or to Board, and each replays only its own.

## Impact

**Backend**:
- New `app/board/` package (sources, column recognition, replay, publication) and a
  router.
- New tables for sources and publication. Board's rules use the `rules` and
  `rule_journal` tables under phase `board`.
- Office replay excludes that phase.
- `export_json.py` moves to v27.
- Alembic migration.

**Frontend**:
- New `src/board/` (console, the three tabs, the import preview).
- The icon rail and the operations panel are taken from the `floor` branch
  (`floor/FloorRail.tsx`, `floor/OperationsRail.tsx`) into shared components, so that
  Floor adopts them when it merges.
- The stage control in `Console.tsx` becomes links.
- `TournamentDetail.tsx` gains the Výsledky tab, from a new `src/results/` that reuses
  `entrants/NationalityCell.tsx`.
- `routes.ts` gains `boardPath` and `results`.

**Docs**: the flag carve-out in CLAUDE.md.

**Floor branch** (later, not here): `floor-results` and `floor-public` give up their
own publication to Board.

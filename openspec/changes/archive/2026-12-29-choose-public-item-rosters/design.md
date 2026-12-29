## Context

`entrants.PUBLIC_EVENT_CATEGORIES` (seminar, other_action) alone decides which items have a public roster. It is read in four places: `entrants.rosters`, and in `list_counts` by `_program_entrants` (an event's counts and `familiar`) and `metered_program_items` (the list's meters and the link preview). The frontend mirrors it as `ROSTERED` in `TournamentDetail.tsx` to decide whether an event has an Entrants tab. See proposal.md for the motivation.

## Goals / Non-Goals

**Goals:**
- One backend definition of "this item has a public roster", used by every public reader, so a hidden item cannot leak through a figure somebody forgot.

**Non-Goals:**
- Listing the afterparty. The owner decided on 2026-10-11 that it is never published; this change leaves that standing.
- Letting an individual fencer opt out of a roster.
- Hiding the item itself, its price or its free places.
- Hiding disciplines.
- Telling the fencer on the registration form whether an item is listed.

## Decisions

### D1: A flag on the item, not a new category
`extra_items.public_roster`, boolean, not null. A new `accommodation` category would settle this one case, but categories also drive discount scopes, export worksheets and the v1 enums, and the next private item would need another. The flag answers for any item.

### D2: Listed by default
The migration sets existing rows to true and a new item starts true. Nothing public today changes by deploying. The alternative, off for `other_action`, is safer for a dormitory but silently drops the castle tour's roster. The checkbox stands on the item's row, where the organizer sees it while adding the item.

### D3: Stored as set, applied only where the category is rostered
The flag is stored for every item, whatever its category, and read together with the category. Forcing it to false for the afterparty and goods, as `max_qty` is forced to 1, would make an item re-filed as a seminar come out hidden with nobody having hidden it. Kept as set, a dormitory moved to another category and back also stays hidden. The v1 description says the field has an effect for `seminar` and `other_action` only.

### D4: One predicate in two forms
`entrants.py` holds the rule for a loaded item, `has_public_roster(item)`, and beside it the same rule as an SQL condition for `list_counts`. `PUBLIC_EVENT_CATEGORIES` stops being imported elsewhere. The link preview and `familiar` follow without a change of their own, since they read `list_counts`.

The link preview keeps to listed items: each of its rows is a link to a roster, and an unlisted item has none.

### D4a: Fill is counted apart from the roster
The owner decided on 2026-12-29 that fill is always public and only names are the organizer's to hide. `program_meters` therefore covers every capped action category, whatever the flag, and the preview has its own query. The afterparty is metered on the same ground: it is a side event whose attendees are never listed. One function counts an item's entrants, live registrations less those off the public table, for both the list's meters and `item-availability`, whose new `entered` the detail draws. `taken` and `free` stay as they are, for they decide whether a place can be bought.

### D5: The frontend reads the flag, not a derived answer
`ExtraItemOut` already travels in the public detail, so `public_roster` arrives with it and `TournamentDetail` tests category and flag. That the attendees are unlisted is no secret. `EntrantsTab` needs no change: it draws the rosters it is given and answers an unknown address as not found.

### D6: The checkbox stands in the item's second line
It joins when, where and remark in the row's detail line, shown for `seminar` and `other_action`, with a `HelpHint` naming accommodation as the example. A column in the main table would be empty for most categories. `ExtraItemsSection.tsx` is already 595 lines against a limit of about 300, so the detail line moves to its own `ExtraItemSubrow.tsx`, as `DisciplineSubrow` is.

## Risks / Trade-offs

- [An organizer adds a dormitory and does not notice the checkbox] → It is on the row being filled in, and its hint names accommodation. Turning it off later takes effect at once, though what was already seen cannot be recalled.
- [An event's fencer count drops when an item is unlisted] → Intended: the count is of listed people, as an afterparty-only registration already does not count.
- [A console tab loaded before the deploy saves an item without the field, and the default lists it again] → Only possible for an item hidden from another, newer tab in the meantime; accepted.

## Migration Plan

One migration after `b7e3a9c5d1f2`: add the column with a server default of true, then drop the server default. Downgrade drops the column. JSON documents before schema 28 load with every item listed.

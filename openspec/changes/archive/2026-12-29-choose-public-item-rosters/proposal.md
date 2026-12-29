## Why

Every seminar and every "other side event" gets a public roster naming who attends it. That suits a seminar, but not a shared dormitory: who sleeps where is nobody else's business, and today the organizer can keep it private only by filing the dormitory under a category it does not belong to.

## What Changes

- Each seminar and other side event carries the organizer's choice of whether its attendees are listed publicly, a checkbox on the item's row in Setup. It is on by default, so what is public today stays public until the organizer turns it off.
- An unlisted side event has no public roster, and its attendees reach no public figure derived from rosters: an event's fencer and club counts, the familiar entrants shown to a signed-in fencer, and the link preview's rows, which lead to rosters.
- Its fill stays public, since a number names nobody. An event's card meters every capped side event, the afterparty included, listed or not. A tournament's card keeps metering its disciplines alone.
- The tournament detail states the count and draws the meter for every capped side event as it does for disciplines.
- The item itself stays public and on sale: shown on the detail, offered in registration with its free places, counted against its capacity, and complete in the organizer's console and exports.
- The afterparty and goods keep having no roster, and are offered no choice.
- The JSON export carries the choice, and the public API and the organizer MCP can read and set it.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `public-entrants`: the organizer chooses per side event whether it has a public roster.
- `public-browsing`: an event's entrant and club counts cover listed side events only, and the familiar entrants follow; its program meters cover every capped side event.
- `fencer-home`: the detail's other actions carry counts and meters, and an event's card meters every capped side event.
- `link-previews`: an event's card lists only capped side events that have a public roster.

## Impact

- Backend: `ExtraItem` gains a column (one migration), the console and v1 schemas gain a field, `entrants.py` and `list_counts.py` filter by it, `export_json.py` goes to schema 28, and the item availability answer gains the public count.
- Frontend: a checkbox in `ExtraItemsSection`, meters in the detail's other actions, the Entrants tab's offer on an event, texts in Czech and English.
- Public API: one optional input and one output field on extra items, a compatible change; the v1 snapshot is regenerated.

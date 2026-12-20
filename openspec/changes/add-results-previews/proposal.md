## Why

A club wants its results in its own Discord. Today the results link `/t/{slug}/results/{discipline}` unfolds into the tournament's card: name, date and capacities, but not a single place. The owner wants three things. Pasting the link should be enough. A query should narrow the card to the club's own people, showing the podium, then "…", then our fencer, then "…" (owner, 2026-12-20). And the result should be a Discord component card, which the tournament card already is (`link-previews`).

## What Changes

- **A results card.** A link-preview crawler asking for `/t/{slug}/results/{discipline}` gets that discipline's standing as a card, and one asking for `/t/{slug}/results` gets every published discipline on one card. Every other path below `/t/{slug}` keeps the tournament's card.
- **What the card shows.**
  - Each row is the place, the nationality as a flag, the name and the club.
  - Without a filter, the card lists the standing from the top until Discord's limits stop it.
- **Filtering by the query.**
  - `?club=` keeps the rows whose club contains the text, ignoring case and diacritics. It may be repeated, and each one widens the match.
  - On a team discipline, `?team=` matches the team's name, and `?club=` matches the club of any of its members. The two widen each other.
  - Every row placed 3 or better is always shown, however many rows share those places.
  - Where rows are left out between two shown rows, a line reads `…`.
- **The card states when it was built**, as `As of 20.12.2026 18:30 CET`. A standing can still change after it is published, and Discord keeps a card as it was crawled.
- **Results not published.** A discipline whose results are not published, and a tournament with no published discipline, get a card of one sentence: the results are not available yet, and the link can be pasted again later.
- **Flags on the card.** A flag is drawn as Discord's unicode flag emoji, the one place a flag is an emoji. Russia gets no flag and reads `rus`, lowercase.
- **The button.** It always leads to the full, unfiltered results.
- **Routing.** The deployment routes crawlers on `/t/{slug}/results[/{discipline}]` to a results card endpoint and passes the query through. **BREAKING** for the rule in `link-previews` that every path below a tournament gets the tournament's card.
- **The flag carve-out** (CLAUDE.md, `design-system`, `public-entrants`) is extended by name to the results card.

## Capabilities

### New Capabilities
- `results-previews`: the link-preview card for a tournament's published results. It covers the addresses, the club and team filters, the podium-plus-filter row selection with `…` gaps, the time stamp, the not-yet-published card, flags as emoji and Russia as `rus`, the button, Discord's limits and escaping.

### Modified Capabilities
- `link-previews`: paths under `/t/{slug}/results` no longer get the tournament's card. The crawler list and the 404 rule apply to the results card too.
- `design-system`: the flag carve-out names the Discord results card, where a flag is a unicode emoji.
- `public-entrants`: the flag reaches one more output, the results card, as an emoji, with Russia as `rus`.

## Impact

- `deploy/Caddyfile`: a results matcher in front of the existing preview handle that keeps the query.
- `backend/app/linkpreview.py`: the escaping, date and limit helpers are shared. The results card goes into a new module beside it.
- `backend/app/routers/link_preview.py`: new endpoint `GET /api/tournaments/{slug}/results-preview[/{discipline}]`.
- The card reads Board's standing (`app.board.store.load`, `published_ids`) and the alpha-2 country reading the entrants roster uses.
- `CLAUDE.md`: the carve-out paragraph names the card.
- No migration, no export version bump and no frontend change.

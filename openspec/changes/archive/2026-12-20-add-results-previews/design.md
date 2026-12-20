## Context

`add-link-previews` taught the deployment to send link-preview crawlers on `/t/*` to `GET /api/tournaments/{slug}/preview`. The Caddy handle rewrites the whole path, so every address below a tournament unfolds into the tournament's card (`backend/app/linkpreview.py`). Board (`add-board`) publishes standings per discipline, and the public reads them through `public_results` in `routers/board_api.py`. Its output (`ResultsOut`) is exactly what the Výsledky tab may show: placed rows, published disciplines, and the alpha-2 `country` already read from the nationality.

The owner wants a results link pasted into a club's Discord to show the results, narrowed by a query to the club's own people (exploration 2026-12-20, memory `results-preview-owner-decisions`).

## Goals / Non-Goals

**Goals:**
- A component-embed card for `/t/{slug}/results/{discipline}` and `/t/{slug}/results`.
- `club`/`team` substring filters in the query, with podium + filter + `…` gaps.
- The card says when it was taken. An unpublished discipline says only "not yet".
- Discord's 3000-byte / 40-component limits, and markdown and HTML escaping, held as on the tournament card.

**Non-Goals:**
- Any frontend change. `?club` is not read by the Výsledky tab, and the button drops it.
- A bot, webhook or live-updating message.
- An image on the results card.
- A UI that builds the filtered link. The user edits the query by hand.
- Filtering by HR club ID. Board keeps club as free text.

## Decisions

**D1. A second Caddy handle, in front of the existing one.** It matches `^/t/([^/]+)/results(?:/([^/]+))?/?$` and the same User-Agent list. It rewrites to `/api/tournaments/{slug}/results-preview` or `…/results-preview/{discipline}` and appends `?{query}`. Two matchers (with and without the discipline) avoid an empty placeholder in the target. The UA list is shared through a Caddy snippet or named matcher, so the two lists cannot drift.

*Alternative:* one handle that passes the original path in a query parameter to a single endpoint that parses it. This was rejected because it moves path parsing into Python for no gain.

*To verify on the real Caddy:* whether a rewrite that spells out `?{query}` keeps a repeated parameter (`club=a&club=b`) intact. Task 1.2 checks it.

**D2. The card is built from `public_results`, never from `store.load` directly.** The builder takes the `ResultsOut` the public tab gets, which makes "states nothing the public results do not" hold by construction. This follows the tournament card's D4, which never reads a registration. Filtering, the podium and gaps are pure functions over `ResultDisciplineOut.standing`, testable without a session.

**D3. A new module `app/resultspreview.py`, sharing helpers with `app/linkpreview.py`.** It reuses `discord_text`, `card_date`, `_serialize`, `_component_count`, the budgets, `NOT_FOUND_DOCUMENT` and `APP_NAME`. The helpers it needs lose their leading underscore, or move to a small shared module if that reads better once written. The tournament card's code is not otherwise touched.

**D4. Row selection is a list of indices plus gap markers.** For each discipline:
- `keep = {i | place ≤ 3} ∪ {i | filter keeps row i}`, or every row when no filter is given.
- The rows are walked in standing order, and an `…` is emitted wherever the next kept index is not the previous kept index + 1, and once at the end where rows remain.
- On the tournament card without a filter, `keep` is the podium only.

Folding for the filter reuses `nameranking.normalise`: NFKD, combining marks dropped, standalone letters such as `ł` folded, lower case, split into tokens. Both the value and the text are folded, their tokens joined by single spaces, and then compared as substrings. `KHŠ  Ostrava` and `khs ostrava` therefore meet, and punctuation in club names stops mattering.

**D5. Rows as Discord markdown in text displays.** A row is `14\. 🇨🇿 Jan Novák · KHŠ Ostrava`. The name is strong for places 1–4 and the place never is, since a strong digit is wider than a plain one. The full stop is escaped, because `14. ` at a line's start is an ordered list to Discord, which would renumber shared places.
- Places 1–3 are the medal emoji 🥇 🥈 🥉, unpadded, and the carve-out names them (owner, 2026-12-20).
- A later place is padded at its start with figure spaces (U+2007) to the width of the longest place its discipline lists, so flags and names stand in line under proportional type (owner, 2026-12-20, after the first live card). This relies on Discord's font setting digits at one width; task 5.3 checks it live.
- Rows are joined with `\n` into one text display per discipline. A single display holds at most 4000 characters, which is above the 3000-byte budget, so one per discipline suffices.
- The flag emoji is built from the alpha-2 code as two regional-indicator symbols (`chr(0x1F1E6 + ord(c) - ord("A"))`). Each symbol is 4 bytes, so a flag costs 8 bytes against the budget.
- `RU` becomes `rus`. A nationality with no `country` is the escaped nationality text.
- The `…` line is a row of its own in the same display.

**D6. Cutting to fit.** This is the same loop shape as `component_embed`: build, serialize, measure bytes and components, drop from the end, and add an `and N more` line. On the tournament card, rows of the last discipline go first and whole disciplines after. A discipline with rows dropped ends in `and N more` instead of its `…`. Since rows share text displays, the component count is about 3 + 2 per discipline, and bytes are the binding limit.

**D7. Time line.** `As of {card_date} at {HH:MM} {zone}` is taken at `now` in the tournament's zone, through the same `ZoneInfo` path `window_line` uses. It is written as subtext (`-# `) under the rows, together with the filter line.

**D8. The not-yet answer.**
- It is status 200, so that Discord shows the sentence.
- It carries the header `Cache-Control: no-store`.
- It is built from the tournament's and discipline's names only, without reading the standing.

An unknown discipline slug gets the not-yet card without a discipline name, so that it does not echo crawler-supplied text.

*Fallback, approved by the owner on 2026-12-20:* if a live test shows Discord ignores `no-store`, the sentence becomes `Results are not available yet. Paste the link again once they are published, adding &v=2 if this card shows again.` That is a delta to the spec, not a design change.

**D9. Status of the answers.**
- A tournament that is not public gets 404 with `NOT_FOUND_DOCUMENT`, through `require_public`, identical to the tournament card.
- A results card is answered with 200.
- The router lives in `routers/link_preview.py` next to the tournament card's.

## Risks / Trade-offs

- **[Discord keeps the card after an edit or a withdrawal]** → The time line says when the card was taken. This is accepted by the owner. A withdrawn standing stays visible in old Discord posts, which no preview can undo.
- **[Substring filter over-matches]** `ostrava` also keeps "Ostravští šermíři". → The user writes a longer value. The filter line on the card shows what was matched against.
- **[Flag emoji render differently per platform]** Windows without Discord's Twemoji shows letters. → Discord renders its own Twemoji in every client, so this is acceptable.
- **[`rus` is about a flag's width in proportional type, not exactly]** → The owner allows `ru` if `rus` reads visibly wider in the client. This is checked in the live test (task 5.2).
- **[Caddy query handling]** A repeated parameter or a percent-encoded diacritic could be mangled by the rewrite. → Task 1.2 asserts on a real Caddy before deploy.

## Migration Plan

There is no schema or export change.
1. Deploy the backend and the Caddyfile together (`deploy.sh`), outside deploy windows (`deploy/upcoming-openings.sh`).
2. Paste a filtered and an unpublished link into Discord to check them live.

Rollback is to revert the Caddyfile handle. The results paths then fall back to the tournament card.

## Open Questions

- Whether Discord honours `Cache-Control: no-store` on an unfurl. This is answered by the live test, and D8 gives the fallback.

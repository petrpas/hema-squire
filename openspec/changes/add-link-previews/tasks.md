## 1. Routing crawlers in Caddy

- [x] 1.1 In `deploy/Caddyfile`, add a top-level `handle @preview` beside `handle /api/*` (design D1). The `@preview` matcher combines `path_regexp slug ^/t/([^/]+)` with a case-insensitive `header_regexp User-Agent` over `Discordbot|facebookexternalhit|Facebot|WhatsApp|TelegramBot|Slackbot|Twitterbot|LinkedInBot`. It rewrites to `/api/tournaments/{re.slug.1}/preview` and runs `reverse_proxy app:8000` with the same `header_up X-Forwarded-For {remote_host}` overwrite `/api/*` uses. Add a comment saying why the list is a list and what a missing entry costs.
- [x] 1.2 Run `caddy adapt` on the Caddyfile and confirm that the preview route precedes `try_files`. Against a local Caddy, curl `/t/<slug>` and `/t/<slug>/entrants/x` with a Discordbot User-Agent (expect the backend's answer) and with a browser User-Agent (expect `index.html`), and curl `/` with Discordbot (expect `index.html`).

## 2. Card builder

- [x] 2.1 Extract the program-item selection (`ExtraItem.category in PUBLIC_EVENT_CATEGORIES`, capacity not null, offered order) from `list_counts.program_meters` into one shared function or predicate, and make `program_meters` use it with behaviour unchanged (design D4).
- [x] 2.2 Add the `link_preview.*` keys to `app/locales/en.json` (design D9): window lines, singular/plural units for fencers, teams and places, `and_more`, `open_tournament`.
- [x] 2.3 Create `app/linkpreview.py` with the date and window formatting (design D5): `d.m.yyyy` with no spaces or leading zeros, the hour with the zone abbreviation at the opening instant, the closing date from `setup.registration_closes_on`, and no line for an organizer-kept tournament.
- [x] 2.4 Add Discord-markdown escaping and HTML escaping helpers, and write the JSON with `\u003c` for `<` (design D3, D7).
- [x] 2.5 Build the component payload (design D4): an optional Media Gallery for the cover, a Section with a logo Thumbnail (or a plain Text Display without a logo), a Separator, the capacity lines (disciplines for a tournament, capped program items for an event), and an Action Row with one style-5 "Open tournament" button to `/t/{slug}` on `settings.public_base_url`.
- [x] 2.6 Enforce the 3000-byte budget (design D6). Serialize with `ensure_ascii=False` and compact separators, measure as UTF-8, and drop list lines from the end with an `and N more` line until the payload fits.
- [x] 2.7 Build the Open Graph and Twitter tags from the same text (spec: Open Graph tags give every other crawler a plain preview), and assemble the HTML document. Add the fixed 404 document for anything not public as a module constant (design D8).

## 3. Endpoint

- [x] 3.1 Add `routers/link_preview.py` with `GET /api/tournaments/{slug}/preview` answering `text/html; charset=utf-8`. Return the card for a public tournament. Return the constant 404 document for an unknown slug and wherever `require_public` would refuse. Register the router in `main.py`.

## 4. Tests and checks

- [x] 4.1 Backend tests in `tests/test_link_preview.py`, one per spec invariant, built on real models:
  - registrations, a full discipline and a queue leave the card byte-identical
  - the day before and after the close leave the card byte-identical
  - a draft, a cancelled tournament and an unknown slug get byte-identical 404s that name nothing
  - the window line in all three shapes, CEST vs CET, and the closing date falling back to the tournament date
  - a manual tournament gets no window line
  - a team discipline is counted in teams, a tournament's items are omitted, and an event lists only capped program items
  - Czech letters are written unescaped in the payload
  - an oversized list is cut to at most 3000 bytes with `and N more`, and the essentials are kept
  - `**Brno** </script>` stays literal and the payload still parses
  - the payload meets the structural constraints (one Container, at most 40 components, allowed types, button keys only `type`, `style`, `label`, `url`)
  - the OG tags fall back from cover to logo, with the matching `twitter:card`
- [x] 4.2 Run `uv run ruff check .`, `uv run basedpyright` and `pytest tests/test_link_preview.py tests/test_list_aggregates.py -q --maxfail=3 --tb=short --show-capture=no` from `backend/`.
- [ ] 4.3 After deploy: curl a published tournament with the Discordbot User-Agent and with a browser User-Agent, paste its link into a private Discord channel, and check it in Discord's Embed Debugger (https://discord.com/developers/embeds). Paste it into WhatsApp to see the OG fallback.

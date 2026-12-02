## 1. Routing crawlers in Caddy

- [x] 1.1 In `deploy/Caddyfile`, add a top-level `handle @preview` beside `handle /api/*` (design D1). The `@preview` matcher combines `path_regexp slug ^/t/([^/]+)` with a case-insensitive `header_regexp User-Agent` over `Discordbot|facebookexternalhit|Facebot|WhatsApp|TelegramBot|Slackbot|Twitterbot|LinkedInBot`. It rewrites to `/api/tournaments/{re.slug.1}/preview` and runs `reverse_proxy app:8000` with the same `header_up X-Forwarded-For {remote_host}` overwrite `/api/*` uses. Add a comment saying why the list is a list and what a missing entry costs.
- [x] 1.2 Run `caddy adapt` on the Caddyfile and confirm that the preview route precedes `try_files`. Against a local Caddy, curl `/t/<slug>` and `/t/<slug>/entrants/x` with a Discordbot User-Agent (expect the backend's answer) and with a browser User-Agent (expect `index.html`), and curl `/` with Discordbot (expect `index.html`).

## 2. Card builder

- [x] 2.1 Extract the program-item selection (`ExtraItem.category in PUBLIC_EVENT_CATEGORIES`, capacity not null, offered order) from `list_counts.program_meters` into one shared function or predicate, and make `program_meters` use it with behaviour unchanged (design D4).
- [x] 2.2 Add the `link_preview.*` keys to `app/locales/en.json` (design D9): window lines, singular/plural units for fencers, teams and places, `and_more`, `open_event`.
- [x] 2.3 Create `app/linkpreview.py` with the date and window formatting (design D5): `d.m.yyyy` with no spaces or leading zeros, the hour with the zone abbreviation at the opening instant, the closing date from `setup.registration_closes_on`, and no line for an organizer-kept tournament.
- [x] 2.4 Add Discord-markdown escaping and HTML escaping helpers, and write the JSON with `\u003c` for `<` (design D3, D7).
- [x] 2.5 Build the component payload (design D4): an optional Media Gallery for the cover, a Section with a logo Thumbnail (or a plain Text Display without a logo), a Separator, the capacity lines (disciplines for a tournament, capped program items for an event), and an Action Row with one style-5 "Open event" button to `/t/{slug}` on `settings.public_base_url`.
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

## 5. The cover image, the subtitle and a past opening (owner, after the first deploy)

- [x] 5.1 Add `IBMPlexSerif-Medium.ttf` and its OFL licence under `backend/app/fonts/` (design D12).
- [x] 5.2 Add `app/palette.py`, which reads the day `:root` block of `frontend/src/tokens.css` and resolves `var()`. Copy that file into the backend image at `/frontend/src/tokens.css` in `deploy/Dockerfile` (design D11).
- [x] 5.3 Add `app/cover.py`, porting `slugHash`, `coverTint`, `coverPhoto` and `monogram` with a docstring naming the TypeScript sources. Pin it with vectors computed by the TypeScript (design D13).
- [x] 5.4 Render the cover PNG at 1200 × 630 (design D10): the chosen photo cropped to fill, else the tint; the logo on a `--plate` box of its own aspect ratio, fitted within 720 × 352; without a logo, a 352 px `--paper` plate with the monogram in the tint's ink.
- [x] 5.5 Add `GET /api/tournaments/{slug}/preview.{png|jpg}` behind the card's publication line: JPEG over a chosen photo, PNG otherwise, and only the name the card gives answers.
- [x] 5.6 In the card, replace the cover gallery and logo thumbnail with one gallery of the cover image, add the subtitle line, and leave out an opening already past (builder takes `now`). Point `og:image` at the cover image with its width and height, put the subtitle first in `og:description`, and always use `summary_large_image`.
- [x] 5.7 Tests:
  - the image is 1200 × 630
  - a 400 × 100 logo gives a 4:1 plate
  - a stored but unchosen photo stays out, and a chosen photo is the ground
  - no logo gives the monogram plate
  - a draft's image is 404
  - every needed token resolves
  - the past opening is left out and the subtitle line appears
  - the existing card tests hold with an explicit `now`
- [x] 5.8 Run `ruff`, `basedpyright` and the scoped pytest, render sample covers for the owner to look at, then commit and push.
- [x] 5.9 Remove the monogram from the image (owner, 2026-12-02). Without a logo, a chosen photo shows alone, and with neither there is no image: no gallery, no `og:image`, `twitter:card` is `summary`, and the image address answers 404. The bundled font and the `monogram` port go too, and the tests follow.
- [x] 5.10 Lay each capacity out as a row, name left and capacity right (owner, 2026-12-02): a Section per discipline or item, with the capacity as a style-5 link to its roster. Cut the list at 40 components as well as 3000 bytes. Tests: the row's shape and URL, the eleven-row ceiling, and the event's roster link.
- [x] 5.11 Version the image address by what it shows (`?v=` over the logo, the chosen photo or the tint's color, sizes and `RENDER_VERSION`), so Discord's per-address image cache never serves a stale cover on a fresh card. Tests: the version follows the logo, tint, photo and render version, and ignores the name.

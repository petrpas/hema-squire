## Context

Caddy serves the SPA from `/srv` with `try_files {path} /index.html` and proxies
only `/api/*` to the app container (`deploy/Caddyfile`, add-deployment
Decision 4). FastAPI therefore never sees a request for `/t/{slug}`. Every
path gets the same `index.html`, whose `<head>` holds only `<title>HEMA
Squire</title>`. Link-preview crawlers run no JavaScript, so all of them see
only that title.

Discord now reads a **component embed** from a page's server-rendered
`<head>`: a JSON payload of a subset of message components, which Discord lays
out as the link's card. The feature is marked "subject to change". Its limits
are:

- one top-level Container (type 17)
- at most 40 components
- at most 3000 bytes, with escape sequences counted at full length
- link-style buttons only
- images as png, jpg, webp or avif
- a 10 s budget for the page fetch and every image together

Some validation failures show no card at all. The documentation recommends
Open Graph tags as a fallback. How long Discord caches a crawl is not
documented. A card already attached to a message stays as it was crawled.

Everything the card needs already exists:

- `require_public` (the public detail's guard)
- `setup.registration_opens_at` and `setup.registration_closes_on`
- `Tournament.timezone`
- the disciplines' `capacity`, counted in teams for a team discipline
- the program-item selection in `list_counts.program_meters`
- the public logo (PNG) and cover-photo (JPEG) endpoints
- `settings.public_base_url`
- the backend locale catalog (`app/locales/en.json`)

The owner's decisions (2026-12-02) are recorded in the proposal and the spec.
In short:

- routing by User-Agent in Caddy
- the card always in English
- only facts that do not age: capacity, not fill; window dates, not state
- dates such as `15.7.2028`, with the zone after the hour
- a neutral "Open tournament" link
- no copy-announcement button

## Goals / Non-Goals

**Goals:**
- A tournament address pasted into Discord unfolds into a card with the name,
  date, city, registration window, capacities, logo and cover.
- Other messengers get the same facts through Open Graph.
- Human visitors, the SPA and `index.html` are untouched. The backend image
  stays free of the frontend build, and Caddy stays a stock binary.
- Nothing about a draft is disclosed.

**Non-Goals:**
- Posting to Discord: webhooks, a live editable card, Scheduled Events.
- A feed (Atom/RSS) of tournaments.
- Previews for non-tournament paths (`/`, `/profile`) or a site-wide OG card.
- A generated preview image. The organizer's logo and cover are used as they
  are.
- Any figure that changes with registrations.

## Decisions

### D1. Caddy tells crawlers apart by User-Agent and rewrites them to the backend

A named matcher combines `path_regexp` on `^/t/([^/]+)` with a
case-insensitive `header_regexp` on `User-Agent`. It rewrites to
`/api/tournaments/{re.slug.1}/preview` and proxies to `app:8000` with the same
`header_up X-Forwarded-For {remote_host}` overwrite `/api/*` uses.

It is a top-level `handle @preview` beside `handle /api/*`. It must not be
nested in the SPA's fallback `handle`. Inside that block, directive sorting
runs `try_files` before a nested `handle`, so `/t/x` would already be rewritten
to `/index.html` when the matcher read the path. At the top level, the
matcherless fallback sorts last and the three handles are mutually exclusive.
`caddy adapt` shows the order `/api/*`, `@preview`, fallback. A curl against a
real Caddy with a stub upstream confirmed the routing per User-Agent, and
confirmed that a client-sent X-Forwarded-For is overwritten.

The initial list is `Discordbot`, `facebookexternalhit`, `Facebot`,
`WhatsApp`, `TelegramBot`, `Slackbot`, `Twitterbot` and `LinkedInBot`.

Alternatives:
- **Caddy `templates` with `httpInclude` on every `/t/*` request.** This needs
  no User-Agent list, but every page view becomes a backend subrequest. The SPA
  shell would fail whenever the backend fails, and the Vite dev server would
  serve the template text literally.
- **The backend serves `index.html` itself.** This puts the frontend build into
  the backend image, which reverses Decision 4.
- **Prerendered files on a shared volume.** These need invalidation on every
  settings change, for a page crawlers fetch a few times a month.

A crawler missing from the list gets what every crawler gets today, so the
list only needs to cover the crawlers that matter.

### D2. One endpoint, one tournament-level card

`GET /api/tournaments/{slug}/preview` answers `text/html; charset=utf-8`.
Every path under `/t/{slug}` maps to it, because Caddy captures only the first
segment. The card and `og:url` name `/t/{slug}` on `settings.public_base_url`.

This means a pasted roster link opens the tournament rather than the roster.
Passing the original path through for this one link was not worth the extra
plumbing: Discord's button label would say "Open tournament" either way.

The endpoint lives in its own small router (`routers/link_preview.py`).
`tournaments.py` is already past 2000 lines.

### D3. Inline component embed, not a linked JSON document

The payload goes in `<script id="discord:component-embed"
type="application/json">` inside the answer's `<head>`. A linked
`<link rel="discord:component-embed" href=…>` would cost a second fetch inside
the same 10 s budget and a second endpoint, and buy nothing. The page is
already generated for crawlers alone.

To keep the payload from ending the script element, every `<` in the
serialized JSON is written as `\u003c`. That counts six bytes, but names rarely
contain `<`.

### D4. The card is built from settings only

The builder is a pure function: `Tournament → (status, html)`. It reads the
tournament, its disciplines, its items and its zone. It never reads
registrations, so the spec's invariant (registrations do not change the card)
holds by construction, and a test pins it.

For events, the item selection `list_counts.program_meters` applies (public
event categories, capacity not null, offered order) is extracted into one
shared query, `list_counts.metered_program_items`. The card calls it, but not the
counting that follows it in `program_meters`, since the card needs no roster
count.

Layout inside the one Container:

```
Media Gallery   cover photo                 (only with a cover)
Section         Text Display:               (Text Display alone without a logo)
                  ## <name>
                  <date> · <city>
                  Registration from … to …
                accessory: Thumbnail <logo>
Separator
Text Display    <discipline> · <capacity> <unit>   one line each
                … and N more                       (only if cut)
Action Row      Button style 5 "Open tournament" → /t/{slug}
```

A Section requires an accessory, so without a logo the heading block is a
plain Text Display.

### D5. Dates and zone from the tournament's own clock

- Dates are formatted by hand (`f"{d.day}.{d.month}.{d.year}"`). No locale
  produces `6.9.2028` without spaces, and the format must not drift with the
  platform.
- The opening instant is `setup.registration_opens_at`. Its abbreviation comes
  from `astimezone(ZoneInfo(tournament.timezone)).strftime("%Z")`, which gives
  `CEST` or `CET` at that instant. This matches what `zoneAbbreviation` shows on
  the detail page.
- The closing date is `setup.registration_closes_on`, the same resolution the
  public list uses.
- A tournament with `registrations_kept_by = ORGANIZER` has no window line.

### D6. A byte budget enforced by construction

Serialization is `json.dumps(…, ensure_ascii=False, separators=(",", ":"))`,
measured as UTF-8. Python's default `ensure_ascii=True` would make every Czech
letter a 6-byte `\u` escape, and Discord counts those at full length.

When the payload is over 3000 bytes, the builder drops the last list line,
then adds or updates the `and N more` line, and measures again. The heading
block, the window and the button are never touched. If the heading block alone
were over budget, the name is cut to fit. That cannot happen in practice:
`display_name` is at most 200 characters, about 800 bytes in the worst case.
The branch exists only to make the function total.

### D7. Escaping per context

Organizer text appears in three contexts, and each has its own escape:

- HTML attributes (`og:*` content): `html.escape(…, quote=True)`.
- Discord markdown inside Text Display: a backslash before every character in
  ``\ * _ ~ ` | > # - [ ] ( ) <``, wherever it stands. Discord's markdown reads a
  backslash before any punctuation as "this character itself", so escaping
  more than strictly needed costs a few bytes and nothing else. A tournament
  named `**Brno**` must not render bold, a name starting with `#` must not
  become a second heading, and `<…>` must not become a mention or timestamp.
- The JSON in the script element: D3's `\u003c`.

### D8. One generic answer for everything not public

When `require_public` would refuse, or the slug is unknown, the endpoint
returns 404 with a fixed document: the title `HEMA Squire` and no OG tags
naming a tournament. The document is a module constant, so byte-identity
across a draft, a cancelled tournament and an unknown slug is a property of the
code, not of care.

### D9. Strings in the backend catalog, read in English

The card's own words live in `app/locales/en.json` under `link_preview.*`:

- `registration_from_at_to`
- `registration_from_to`
- `registration_to`
- `fencers` / `fencer`
- `teams` / `team`
- `places` / `place`
- `and_more`
- `open_tournament`

The builder asks the catalog for locale `en` explicitly. The catalog's default
locale is Czech, and the card is English by decision. Only `en.json` gets
these keys. A Czech entry would be dead text.

## Risks / Trade-offs

- [Discord changes or withdraws component embeds ("subject to change")] → The
  OG tags stand on their own, and Discord falls back to them. The component
  builder is one module to adjust or delete.
- [A validation failure shows no card at all] → Unit tests check the payload
  against the documented constraints: the allowed types, the one Container,
  at most 40 components, at most 3000 bytes, and only the allowed button keys.
  Task 4.3 runs the real check in Discord's Embed Debugger after deploy.
- [The User-Agent list goes stale] → A missing crawler degrades to today's
  behaviour, never worse. The list sits in one Caddyfile line with a comment.
- [Signal fetches previews from the sender's device with an undocumented
  User-Agent] → It may not get a card. This is accepted, since the cost is
  today's behaviour.
- [Anyone can send a crawler's User-Agent] → They get public facts about a
  public tournament, which is no more than the detail page shows.
- [Old cards outlive settings changes] → This is inherent to Discord's caching,
  and it is why the card states only settings, which change rarely.
- [The backend is down] → Crawlers get a 502 and no card. Human visitors still
  get the SPA from Caddy.
- [`/logo` answers for a draft's slug too, as it always has] → This change does
  not widen it, because a draft's card is never built. It is noted here because
  the preview makes the logo URL more visible.

## Migration Plan

There is no data migration and no new setting.

1. Deploy as usual. Both the `web` (Caddyfile) and `app` images rebuild.
2. Verify with `curl -A 'Discordbot/2.0' https://<host>/t/<slug>` against a
   published tournament, and with a browser User-Agent to confirm the SPA is
   unchanged.
3. Paste a link into a private Discord channel and check it in the Embed
   Debugger.

Rollback is removing the Caddyfile block and redeploying `web`. Crawlers then
get the shell again, and the endpoint becomes unreachable but harmless.

## Open Questions

- The exact User-Agents of Signal and iMessage previews are not documented
  where we looked. They are left off until someone observes them in practice.
- Whether Discord re-crawls a URL after its cache expires, and after how long,
  is undocumented. It does not affect this design, because the card states
  only settings.

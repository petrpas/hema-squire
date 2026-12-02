## Why

When an organizer pastes a tournament's address into Discord, WhatsApp or a
messenger, the preview reads "HEMA Squire" and nothing else. The SPA shell is
the same file for every path, and no link-preview crawler runs JavaScript, so
nothing about the tournament reaches them. Organizers announce in exactly these
places. A pasted link should carry the tournament's date, town, registration
window and capacities, and Discord now lets a site lay out that card itself
([component embeds](https://docs.discord.com/developers/link-previews/component-embeds)).

The owner explored this against the doc "HSQ → Discord: možnosti publikace
turnajů" on 2026-12-02. The doc offered four routes: a preview, a webhook,
Discord Scheduled Events and a markdown clipboard. The preview comes first.
The clipboard was dropped because the card already carries what the copied
text would say. The webhook and Scheduled Events wait until someone asks
for them.

## What Changes

- **Crawlers get a tournament card.** Caddy recognises link-preview crawlers by
  User-Agent on `/t/*` and rewrites them to a backend preview endpoint. That
  endpoint answers with a small HTML document holding Open Graph tags and an
  inline Discord component embed. Every other visitor gets the static SPA from
  `/srv` exactly as today. The backend image stays free of the frontend build
  and Caddy stays a stock binary (add-deployment Decision 4).
- **The card states only facts that do not age.** Discord keeps a card as it
  was crawled when the link was posted, and may reuse an earlier crawl, so
  the card can be read weeks later. It shows:
  - the tournament's name, subtitle, date and city
  - the registration window as dates
  - each discipline's capacity (fencers, or teams for a team discipline), or,
    for an event, each capped program item's capacity, one row each: the name
    at the left and the capacity at the right as a link to its roster
  - an image of its cover, drawn as the app's card draws it, with the logo at
    the centre at its own aspect ratio (added after the first deploy, when the
    logo sat at the card's side as a thumbnail). Without a logo a chosen photo
    shows alone, and with neither there is no image.
  - a neutral "Open event" button

  It never states fill, seats left, queue length, or whether registration is
  open, full or closed.
- **The card is always English and uses Central European dates.** It follows
  the rule that a visitor without an account reads English. The window line
  reads `Registration from 15.7.2028 at 18:30 CEST to 21.8.2028`, with the
  zone after the hour as the detail page has it. Missing parts are left out,
  and so is an opening already past, since once registration has opened only
  its end is news.
  A tournament whose registration the organizer keeps gets no window line.
- **Publication stays the only line.** A draft, a cancelled tournament and an
  unknown slug all get the same generic answer, which names no tournament.
- Open Graph tags carry the same facts, so WhatsApp, Telegram, Slack and the
  rest get a plain preview where Discord gets the component card.

## Capabilities

### New Capabilities
- `link-previews`: what a link-preview crawler is answered on a tournament's
  public address, covering how it is told apart from a visitor, what the card
  states and never states, its language and date format, its size budget, and
  which tournaments get one.

### Modified Capabilities

None. The routing requirement belongs to `link-previews` itself, not to
`deployment`. That spec is still inside the unarchived `add-deployment`
change, and this change does not reopen it.

## Impact

- `deploy/Caddyfile`: a named matcher (path `/t/*` and a User-Agent regexp)
  placed ahead of the SPA `handle`, which rewrites crawlers to the preview
  endpoint and proxies them like `/api/*`, including the X-Forwarded-For
  overwrite.
- Backend:
  - a new public endpoint `GET /api/tournaments/{slug}/preview` (text/html)
  - a card builder module (component JSON within a 3000-byte budget, OG
    tags, Discord-markdown escaping of organizer text)
  - `link_preview.*` strings in `app/locales/en.json`
  - It reuses `require_public`, `setup.registration_closes_on` /
    `registration_opens_at`, `list_counts.program_meters`' item selection,
    the logo and cover-photo endpoints, and `settings.public_base_url`.
- Frontend: none. The SPA, `index.html` and the routes are untouched.
- No migration, no new setting, no new dependency, no outgoing request.

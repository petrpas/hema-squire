# link-previews Specification

## Purpose
What a tournament's link unfolds into when it is pasted into Discord,
WhatsApp, Telegram, Slack and the like: the deployment routes known
link-preview crawlers on `/t/{slug}` to a backend card while people keep the
static application. A crawled card is a snapshot that the chat keeps as it
was, so it states only facts that do not age (name, date, place, registration
window, capacities and the cover image) and never fill or registration state.
It is always in English, with Central European dates. Discord gets its own
component card; every other crawler reads plain Open Graph tags.

## Requirements

### Requirement: A link-preview crawler is answered with the tournament's card
A request for a tournament's public address, `/t/{slug}` or any path below it, SHALL be answered with that tournament's link preview when its User-Agent names a known link-preview crawler. Every other request for those paths SHALL be answered with the static application exactly as before, with no call to the backend.

The known crawlers SHALL be listed in one place, the deployment's routing configuration. They SHALL include at least Discord's (`Discordbot`), Meta's (`facebookexternalhit`, which WhatsApp and Messenger previews come through, and `WhatsApp`), Telegram's (`TelegramBot`), Slack's (`Slackbot`), X's (`Twitterbot`) and LinkedIn's (`LinkedInBot`). The match SHALL ignore case. A crawler not on the list SHALL get the static application, which is what every crawler got before this capability, so a missing entry costs that crawler a preview and nothing else.

Every path below a tournament's address SHALL get the same card, the one for `/t/{slug}`, except its results: `/t/{slug}/results` and `/t/{slug}/results/{discipline}` SHALL get the results card (spec `results-previews`), and the query of those addresses SHALL reach it. Every other path SHALL get the tournament's card. That includes an entrants roster and the manage address, whose key is in a fragment the crawler never sends. The card SHALL link to the tournament's detail address, not to the path that was pasted.

#### Scenario: Discord asks for a tournament
- **WHEN** a request for `/t/brno-open-2028` carries the User-Agent `Mozilla/5.0 (compatible; Discordbot/2.0; +https://discordapp.com)`
- **THEN** it is answered with the preview for `brno-open-2028`

#### Scenario: A browser is untouched
- **WHEN** a request for `/t/brno-open-2028` carries an ordinary browser's User-Agent
- **THEN** it is answered with the static application's `index.html` and the backend receives no request

#### Scenario: A roster link previews as its tournament
- **WHEN** Discord asks for `/t/brno-open-2028/entrants/longsword`
- **THEN** it gets the same card as for `/t/brno-open-2028`, and the card links to `/t/brno-open-2028`

#### Scenario: An unlisted crawler gets the application
- **WHEN** a request for `/t/brno-open-2028` carries a User-Agent no entry on the list matches
- **THEN** it is answered with the static application, as before this capability

#### Scenario: Other paths are not previews
- **WHEN** Discord asks for `/` or `/profile`
- **THEN** it is answered with the static application

#### Scenario: A results link previews as results
- **WHEN** Discord asks for `/t/brno-open-2028/results/longsword?club=ostrava`
- **THEN** it gets the results card for Longsword, filtered by `club=ostrava`, not the tournament's card

### Requirement: Only a public tournament has a card
The preview SHALL be given only for a tournament the public detail serves, one that is published and not cancelled (spec `public-browsing`). For a draft, a cancelled tournament and a slug that names no tournament, the answer SHALL be identical: status 404, the application's name as the title, and no fact about any tournament. The answer SHALL NOT tell those three cases apart.

#### Scenario: A draft discloses nothing
- **WHEN** Discord asks for the address of a draft named "Brno Open 2028"
- **THEN** the answer is 404, contains neither "Brno Open 2028" nor any of its dates, and is byte-identical to the answer for a slug that names no tournament

#### Scenario: A cancelled tournament has no card
- **WHEN** Discord asks for the address of a published tournament that was later cancelled
- **THEN** the answer is the same 404 an unknown slug gets

### Requirement: The card states only what does not age
Discord keeps a card as it was crawled when the link was posted, and may reuse an earlier crawl of the same address. A card is therefore read long after it was made, so it SHALL state only facts that stay true until the organizer changes the tournament's settings:

- the tournament's name, its subtitle where it has one, its date and its city
- its registration window, as dates (Requirement: The card is English and its dates Central European)
- the capacities its disciplines or program items offer (Requirement: The card lists capacities, not fill)
- an image of its cover, where it has a logo or a chosen cover photo (Requirement: The card's image is the tournament's cover)
- a link to the tournament, and beside each listed discipline or item a link to its roster, labelled with its capacity

The card SHALL be a function of the tournament's settings, and of the clock only in that an opening already past is left out. That omission cannot age: an opening that has passed stays passed. The card SHALL never be a function of the tournament's registrations. It SHALL NOT state any of the following:

- how many places are taken or left
- whether a discipline is full
- how long a queue is
- whether registration is open, not yet open, closed or full
- any entrant's name
- prices
- the venue address
- the description

The link to the tournament SHALL read "Open event" and SHALL NOT read "Register" or any other word that is true only while registration is open. A roster's link SHALL read its capacity and nothing else.

#### Scenario: Registrations do not change the card
- **WHEN** a tournament's card is taken, then forty fencers register and its longsword discipline fills with three queued, then the card is taken again
- **THEN** the two cards are byte-identical

#### Scenario: Closing does not change the card
- **WHEN** a tournament's card is taken the day before its registration closes and again the day after
- **THEN** the two cards are byte-identical and neither states that registration is open or closed

#### Scenario: The link is neutral
- **WHEN** any tournament's card is built
- **THEN** its link to the tournament reads "Open event" and leads to the tournament's detail address

### Requirement: The card lists capacities, not fill
A tournament's card SHALL list its disciplines in their order, each with its name and capacity. The capacity SHALL be counted in fencers for an individual discipline and in teams for a team discipline. It SHALL NOT list the tournament's items.

An event's card (spec `discipline-less-events`) SHALL instead list each publicly listed seminar or other program item (`public-entrants`, The organizer chooses which side events are listed) that has a capacity, in the order the items were offered, each with its name and capacity counted in places. These are the items whose roster a row can lead to, fewer than the event's list entry meters (spec `public-browsing`). An uncapped item, an unlisted item, an afterparty and goods SHALL NOT be listed; an unlisted item has no roster for its row to lead to. An event with no capped program item SHALL list nothing.

Each listed discipline or item SHALL be one row: its name at the left and, at the row's right edge, its capacity as a link to its roster on the public detail (`/t/{slug}/entrants/{discipline}`, `/t/{slug}/entrants/events/{item}`). The row SHALL be a section whose accessory is that link, since Discord sets a section's accessory at its right edge and no spacing in its proportional text could (owner, 2026-12-02). The tournament's date and city stay one line, `6.2.2027 · Praha`.

A count of one SHALL take the singular ("1 team"), and every other count the plural.

#### Scenario: Individual and team disciplines
- **WHEN** a tournament offers longsword with capacity 48 and longsword teams with capacity 8
- **THEN** its card lists "Longsword" with "48 fencers" and "Longsword teams" with "8 teams", in that order

#### Scenario: A tournament's items stay off its card
- **WHEN** a tournament with one discipline also offers a capped seminar and a rental
- **THEN** its card lists the discipline and neither item

#### Scenario: A row is the name left, the capacity linked right
- **WHEN** a tournament offers "Sabre Open" with capacity 24
- **THEN** its card has a row whose text reads "Sabre Open" and whose link, at the row's right, reads "24 fencers" and leads to that discipline's roster

#### Scenario: An event lists capped program items
- **WHEN** an event offers a seminar of capacity 20, an uncapped workshop and an afterparty of capacity 50
- **THEN** its card lists the seminar with "20 places" and nothing else

#### Scenario: An unlisted item stays off the card
- **WHEN** an event offers a listed seminar of capacity 20 and an unlisted dormitory of capacity 30
- **THEN** its card lists the seminar with "20 places" and not the dormitory

### Requirement: The card is English and its dates Central European
The card SHALL be in English whatever the tournament's language, as every page is for a visitor without an account (spec `localization`). Text the organizer wrote, such as the name, the city and the names of disciplines and items, SHALL appear as written.

Every date on the card SHALL be written day, month, year in numbers, separated by full stops with no spaces and no leading zeros: `6.9.2028`. An hour SHALL be written `18:30` and followed by the abbreviation of the tournament's time zone in force at that instant (`CEST` in summer, `CET` in winter), as the detail page writes it (spec `fencer-home`).

The window line SHALL state what the tournament sets, and nothing it does not. An opening whose instant is already past when the card is built SHALL be left out as though none were set. Once registration has opened, only its end is news:

| Opening | Opening time | Line |
| --- | --- | --- |
| ahead | set | `Registration from 15.7.2028 at 18:30 CEST to 21.8.2028` |
| ahead | none | `Registration from 15.7.2028 to 21.8.2028` |
| past, or none | — | `Registration to 21.8.2028` |

The closing date SHALL be resolved as the public list resolves it: the closing date the organizer set, or else the tournament's own date (`setup.registration_closes_on`). A tournament whose registration the organizer keeps outside Squire (spec `tournament-mode`, manual) SHALL have no window line.

#### Scenario: Opening with an hour in summer
- **WHEN** a tournament in `Europe/Prague` opens registration on 15.7.2028 at 18:30 and closes it on 21.8.2028
- **THEN** its card reads `Registration from 15.7.2028 at 18:30 CEST to 21.8.2028`

#### Scenario: Opening with an hour in winter
- **WHEN** the same tournament opens registration on 15.1.2028 at 18:30 instead
- **THEN** the line reads `Registration from 15.1.2028 at 18:30 CET to 21.8.2028`

#### Scenario: No closing date set
- **WHEN** a tournament dated 6.9.2028 opens registration on 15.7.2028 and sets no closing date
- **THEN** the line reads `Registration from 15.7.2028 to 6.9.2028`

#### Scenario: No opening date set
- **WHEN** a tournament sets no opening date and closes registration on 21.8.2028
- **THEN** the line reads `Registration to 21.8.2028`

#### Scenario: An opening already past is left out
- **WHEN** a tournament opened registration on 11.11.2026 at 11:11, closes it on 31.1.2027, and its card is built on 2.12.2026
- **THEN** the line reads `Registration to 31.1.2027`

#### Scenario: The subtitle stands under the name
- **WHEN** a tournament named "TTT 2027" with the subtitle "Team tournament of the season" has its card built
- **THEN** the heading block reads the name, then the subtitle, then the date and city, then the window line

#### Scenario: A manual tournament has no window
- **WHEN** a manual tournament's card is built
- **THEN** it has no line beginning "Registration"

#### Scenario: A Czech tournament reads English
- **WHEN** a tournament whose language is Czech has its card built
- **THEN** the card's own words are English and the tournament's name is as the organizer wrote it

### Requirement: The Discord card fits Discord's limits
The card SHALL be given to Discord as a component embed placed inline in the answer's `<head>`, in a `<script id="discord:component-embed" type="application/json">` element. Its payload SHALL hold one Container at the top level and SHALL use no more than 40 components. Every button SHALL be of the link style, and no component SHALL carry an emoji.

The payload SHALL NOT exceed 3000 bytes in UTF-8, escape sequences counted at full length. Non-ASCII characters SHALL therefore be written as themselves rather than as `\u` escapes. When the payload would exceed 3000 bytes or 40 components, rows SHALL be dropped from the end of the list until it fits both, and a line after the last row SHALL then state how many were dropped, for example `and 3 more`. Each row costs three components, so a list stops at about eleven rows however short its names. The name, the date, the city, the window and the link SHALL never be dropped.

Where the card has an image, it SHALL lead the card as a gallery of one above the heading, given as an absolute address on the application's public origin. The card SHALL carry no thumbnail: Discord places a thumbnail at the heading's side, never at its centre.

#### Scenario: A long list is cut, not the essentials
- **WHEN** a tournament has so many disciplines with long names that listing them all would exceed 3000 bytes
- **THEN** the payload is at most 3000 bytes, still carries the name, date, city, window and link, and its line after the last row states how many disciplines were left out

#### Scenario: Short names stop at forty components
- **WHEN** a tournament with a logo has twenty disciplines named `D0` to `D19`
- **THEN** the card lists eleven rows, then `and 9 more`, and holds at most 40 components

#### Scenario: Diacritics cost their UTF-8 bytes
- **WHEN** a tournament is named "Šermířský turnaj Žďár"
- **THEN** the payload contains those letters as UTF-8 and no `\u` escape

#### Scenario: The image leads, nothing at the side
- **WHEN** a tournament with a logo has its card built
- **THEN** the card's first component is a gallery holding the cover image, and the card carries no thumbnail

### Requirement: The card's image is the tournament's cover
A public tournament with a logo, or with a cover photo chosen as its cover ground, SHALL have one image, rendered by the application at 1200 × 630 and served at `/api/tournaments/{slug}/preview.png`, or at `preview.jpg` as a JPEG where the ground is a photo, which as a PNG would weigh about a megabyte some messengers refuse. Only the name the card gives SHALL answer. A tournament with neither a logo nor a chosen photo SHALL have no image: its card SHALL carry no gallery, its answer no `og:image`, and both image addresses SHALL answer 404. A flat pastel rectangle would say nothing (owner, 2026-12-02). A draft, a cancelled tournament and an unknown slug SHALL be answered 404, the same answer for all three.

The image SHALL draw the cover the application's own card wears (spec `fencer-home`), at its centre:

- **Ground.** The cover photo, cropped to fill, where the organizer chose the photo as the cover ground. Otherwise the cover's tint: the tint the organizer chose, else the one the logo's hue band gives (warm wears yellow), else the one derived from the slug, exactly as the card derives it. A cover photo that is stored but not chosen SHALL NOT appear.
- **Plate.** With a logo, the logo on the plate ground, scaled to fit and keeping its own aspect ratio. A wide logo stays wide and a tall one tall, and neither is cropped to a square. Without a logo there SHALL be no plate: no monogram stands in for it, and a chosen photo shows alone.

The card SHALL name the image with a version drawn from everything it is drawn from — the logo, the chosen photo, the ground's color, its sizes and the drawing itself — as `?v=` on its address. Discord keeps an image by its address, so a cover that changed under an unchanged address would show the old one on a fresh card. Nothing that is not drawn, the tournament's name included, SHALL change the version.

Every color SHALL be read from `tokens.css`, from its day skin, and no other color SHALL be used. The image SHALL carry no text and nothing that states registration's state.

#### Scenario: A wide logo stays wide
- **WHEN** a tournament's logo is 400 × 100 pixels
- **THEN** the image's plate is four times as wide as it is tall, centred, and shows the whole logo

#### Scenario: A stored photo not chosen stays out
- **WHEN** a tournament has a cover photo stored but its organizer chose the green tint as the cover ground
- **THEN** the image's ground is the green tint and the photo appears nowhere

#### Scenario: A chosen photo is the ground
- **WHEN** a tournament's organizer chose its cover photo as the cover ground
- **THEN** the image is `preview.jpg`, its ground is that photo cropped to fill 1200 × 630, with the plate at its centre

#### Scenario: No logo, a chosen photo stands alone
- **WHEN** a tournament has no logo and its organizer chose its cover photo as the cover ground
- **THEN** the image is that photo alone, with no plate and no monogram

#### Scenario: Neither logo nor chosen photo, no image
- **WHEN** a tournament has no logo and wears a tint as its cover ground
- **THEN** its card carries no gallery, its answer no `og:image`, and its `preview.png` answers 404

#### Scenario: A new logo is a new address
- **WHEN** an organizer replaces a tournament's logo and its link is crawled again
- **THEN** the card names its image at an address it has not named before

#### Scenario: A draft has no image
- **WHEN** the image of a draft tournament is requested
- **THEN** the answer is 404, as for a slug that names no tournament

### Requirement: Organizer text cannot change the card's markup
Text the organizer wrote SHALL reach the card as text. It SHALL be escaped for HTML wherever it stands in the answer's markup. It SHALL be escaped for Discord markdown wherever it stands in a component's text, so that `*`, `_`, `~`, `` ` ``, `|`, `#`, `>` and `[` read as themselves. It SHALL NOT be able to end the `<script>` element that holds the payload.

#### Scenario: Markup in a name stays literal
- **WHEN** a tournament is named `**Brno** </script><b>Open</b>`
- **THEN** Discord shows that name character for character, unbolded, and the answer's `<head>` holds exactly one component-embed script whose payload parses as JSON

### Requirement: Open Graph tags give every other crawler a plain preview
The answer SHALL also carry Open Graph tags for crawlers that do not read Discord's component embed, and for Discord when the embed fails validation:

- `og:title`: the tournament's name
- `og:description`: the subtitle where set, then the date, the city and the window line, from the same text the card uses
- `og:image`: the card's image, `preview.png` or `preview.jpg`, where it has one (Requirement: The card's image is the tournament's cover)
- `og:image:width` and `og:image:height`: 1200 and 630, with the image
- `og:url`: the tournament's detail address
- `og:type`: `website`
- `og:site_name`: the application's name
- `twitter:card`: `summary_large_image` with an image, `summary` without

These SHALL state nothing the card does not.

#### Scenario: WhatsApp reads the tags
- **WHEN** WhatsApp's crawler asks for a tournament with a logo, dated 6.9.2028 in Brno, opening registration on 15.7.2028, a date still ahead
- **THEN** the answer's `og:title` is the tournament's name, its `og:description` holds `6.9.2028`, `Brno` and the window line, and its `og:image` is the absolute address of its `preview.png`

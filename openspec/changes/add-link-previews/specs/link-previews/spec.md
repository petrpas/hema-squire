## ADDED Requirements

### Requirement: A link-preview crawler is answered with the tournament's card
A request for a tournament's public address, `/t/{slug}` or any path below it, SHALL be answered with that tournament's link preview when its User-Agent names a known link-preview crawler. Every other request for those paths SHALL be answered with the static application exactly as before, with no call to the backend.

The known crawlers SHALL be listed in one place, the deployment's routing configuration. They SHALL include at least Discord's (`Discordbot`), Meta's (`facebookexternalhit`, which WhatsApp and Messenger previews come through, and `WhatsApp`), Telegram's (`TelegramBot`), Slack's (`Slackbot`), X's (`Twitterbot`) and LinkedIn's (`LinkedInBot`). The match SHALL ignore case. A crawler not on the list SHALL get the static application, which is what every crawler got before this capability, so a missing entry costs that crawler a preview and nothing else.

Every path below a tournament's address SHALL get the same card, the one for `/t/{slug}`. That includes an entrants roster and the manage address, whose key is in a fragment the crawler never sends. The card SHALL link to the tournament's detail address, not to the path that was pasted.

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

- the tournament's name, its date and its city
- its registration window, as dates (Requirement: The card is English and its dates Central European)
- the capacities its disciplines or program items offer (Requirement: The card lists capacities, not fill)
- its logo and cover photo, where it has them
- one link to the tournament

The card SHALL be a function of the tournament's settings alone and never of its registrations. It SHALL NOT state any of the following:

- how many places are taken or left
- whether a discipline is full
- how long a queue is
- whether registration is open, not yet open, closed or full
- any entrant's name
- prices
- the venue address
- the description

The link SHALL read "Open tournament" and SHALL NOT read "Register" or any other word that is true only while registration is open.

#### Scenario: Registrations do not change the card
- **WHEN** a tournament's card is taken, then forty fencers register and its longsword discipline fills with three queued, then the card is taken again
- **THEN** the two cards are byte-identical

#### Scenario: Closing does not change the card
- **WHEN** a tournament's card is taken the day before its registration closes and again the day after
- **THEN** the two cards are byte-identical and neither states that registration is open or closed

#### Scenario: The link is neutral
- **WHEN** any tournament's card is built
- **THEN** its one link reads "Open tournament" and leads to the tournament's detail address

### Requirement: The card lists capacities, not fill
A tournament's card SHALL list its disciplines in their order, each with its name and capacity. The capacity SHALL be counted in fencers for an individual discipline and in teams for a team discipline. It SHALL NOT list the tournament's items.

An event's card (spec `discipline-less-events`) SHALL instead list each seminar or other program item that has a capacity, in the order the items were offered, each with its name and capacity counted in places. These are the items the event's list entry meters (spec `public-browsing`). An uncapped item, an afterparty and goods SHALL NOT be listed. An event with no capped program item SHALL list nothing.

A count of one SHALL take the singular ("1 team"), and every other count the plural.

#### Scenario: Individual and team disciplines
- **WHEN** a tournament offers longsword with capacity 48 and longsword teams with capacity 8
- **THEN** its card lists "Longsword" with "48 fencers" and "Longsword teams" with "8 teams", in that order

#### Scenario: A tournament's items stay off its card
- **WHEN** a tournament with one discipline also offers a capped seminar and a rental
- **THEN** its card lists the discipline and neither item

#### Scenario: An event lists capped program items
- **WHEN** an event offers a seminar of capacity 20, an uncapped workshop and an afterparty of capacity 50
- **THEN** its card lists the seminar with "20 places" and nothing else

### Requirement: The card is English and its dates Central European
The card SHALL be in English whatever the tournament's language, as every page is for a visitor without an account (spec `localization`). Text the organizer wrote, such as the name, the city and the names of disciplines and items, SHALL appear as written.

Every date on the card SHALL be written day, month, year in numbers, separated by full stops with no spaces and no leading zeros: `6.9.2028`. An hour SHALL be written `18:30` and followed by the abbreviation of the tournament's time zone in force at that instant (`CEST` in summer, `CET` in winter), as the detail page writes it (spec `fencer-home`).

The window line SHALL state what the tournament sets, and nothing it does not:

| Opening date | Opening time | Line |
| --- | --- | --- |
| set | set | `Registration from 15.7.2028 at 18:30 CEST to 21.8.2028` |
| set | none | `Registration from 15.7.2028 to 21.8.2028` |
| none | — | `Registration to 21.8.2028` |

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

#### Scenario: A manual tournament has no window
- **WHEN** a manual tournament's card is built
- **THEN** it has no line beginning "Registration"

#### Scenario: A Czech tournament reads English
- **WHEN** a tournament whose language is Czech has its card built
- **THEN** the card's own words are English and the tournament's name is as the organizer wrote it

### Requirement: The Discord card fits Discord's limits
The card SHALL be given to Discord as a component embed placed inline in the answer's `<head>`, in a `<script id="discord:component-embed" type="application/json">` element. Its payload SHALL hold one Container at the top level and SHALL use no more than 40 components. Its one button SHALL be of the link style, and no component SHALL carry an emoji.

The payload SHALL NOT exceed 3000 bytes in UTF-8, escape sequences counted at full length. Non-ASCII characters SHALL therefore be written as themselves rather than as `\u` escapes. When the payload would exceed the budget, lines SHALL be dropped from the end of the discipline or item list until it fits, and the last line SHALL then state how many were dropped, for example `and 3 more`. The name, the date, the city, the window and the link SHALL never be dropped.

Images SHALL be given as absolute addresses on the application's public origin: the logo as a thumbnail beside the heading, and the cover photo as a gallery above it. Either SHALL be left out where the tournament has none.

#### Scenario: A long list is cut, not the essentials
- **WHEN** a tournament has so many disciplines with long names that listing them all would exceed 3000 bytes
- **THEN** the payload is at most 3000 bytes, still carries the name, date, city, window and link, and its last listed line states how many disciplines were left out

#### Scenario: Diacritics cost their UTF-8 bytes
- **WHEN** a tournament is named "Šermířský turnaj Žďár"
- **THEN** the payload contains those letters as UTF-8 and no `\u` escape

#### Scenario: No logo, no thumbnail
- **WHEN** a tournament has a cover photo and no logo
- **THEN** the card carries a gallery with the cover photo and no thumbnail

### Requirement: Organizer text cannot change the card's markup
Text the organizer wrote SHALL reach the card as text. It SHALL be escaped for HTML wherever it stands in the answer's markup. It SHALL be escaped for Discord markdown wherever it stands in a component's text, so that `*`, `_`, `~`, `` ` ``, `|`, `#`, `>` and `[` read as themselves. It SHALL NOT be able to end the `<script>` element that holds the payload.

#### Scenario: Markup in a name stays literal
- **WHEN** a tournament is named `**Brno** </script><b>Open</b>`
- **THEN** Discord shows that name character for character, unbolded, and the answer's `<head>` holds exactly one component-embed script whose payload parses as JSON

### Requirement: Open Graph tags give every other crawler a plain preview
The answer SHALL also carry Open Graph tags for crawlers that do not read Discord's component embed, and for Discord when the embed fails validation:

- `og:title`: the tournament's name
- `og:description`: the date, the city and the window line, from the same text the card uses
- `og:image`: the cover photo, else the logo, else no tag
- `og:url`: the tournament's detail address
- `og:type`: `website`
- `og:site_name`: the application's name
- `twitter:card`: `summary_large_image` with a cover photo, `summary` otherwise

These SHALL state nothing the card does not.

#### Scenario: WhatsApp reads the tags
- **WHEN** WhatsApp's crawler asks for a tournament with a cover photo, dated 6.9.2028 in Brno, opening registration on 15.7.2028
- **THEN** the answer's `og:title` is the tournament's name, its `og:description` holds `6.9.2028`, `Brno` and the window line, and its `og:image` is the cover photo's absolute address

#### Scenario: Logo stands in for a missing cover
- **WHEN** a tournament has a logo and no cover photo
- **THEN** `og:image` is the logo's address and `twitter:card` is `summary`

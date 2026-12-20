## MODIFIED Requirements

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

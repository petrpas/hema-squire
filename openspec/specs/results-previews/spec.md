# results-previews Specification

## Purpose
What a results link unfolds into when it is pasted into Discord: a link-preview
crawler asking for `/t/{slug}/results` or `/t/{slug}/results/{discipline}`
gets a card with the published standing (place, flag, name, club), which a
`?club=` or `?team=` query narrows to one's own people beneath an
always-shown podium. Discord keeps a card as it was crawled, so the card states
when it was built, and its button always leads to the full results.

## Requirements

### Requirement: A crawler asking for results gets the results card
A link-preview crawler (the list `link-previews` keeps) asking for `/t/{slug}/results/{discipline}` SHALL be answered with that discipline's results card. One asking for `/t/{slug}/results` SHALL be answered with the tournament's results card, which holds every published discipline. Every visitor SHALL keep the static application on those paths, as on every other path.

The query the crawler sent SHALL reach the card unchanged, since the filters are written there (Requirement: A filter narrows the card to one's own). A tournament the public detail does not serve SHALL get the same 404 the tournament card gives (`link-previews`). That covers a draft, a cancelled tournament and an unknown slug.

#### Scenario: A discipline's results
- **WHEN** Discord asks for `/t/cup/results/longsword`, and Longsword's results are published
- **THEN** it gets Longsword's results card, not the tournament's card

#### Scenario: The tournament's results
- **WHEN** Discord asks for `/t/cup/results`, and Longsword and Sabre are published while Rapier is not
- **THEN** it gets one card listing Longsword and Sabre, in the tournament's discipline order, and not Rapier

#### Scenario: A browser keeps the application
- **WHEN** a browser asks for `/t/cup/results/longsword?club=ostrava`
- **THEN** it gets the static application and the backend receives no request

#### Scenario: A draft discloses nothing
- **WHEN** Discord asks for `/t/draft-cup/results/longsword` of a draft
- **THEN** the answer is byte-identical to the one for a slug that names no tournament

### Requirement: Unpublished results say only that they are not there yet
A discipline whose results are not published SHALL get a card holding the tournament's name and the discipline's name. Its only other text SHALL be the sentence `Results are not available yet. Paste the link again once they are published.` The same card, without a discipline's name, SHALL answer a discipline slug that names no discipline of the tournament. The tournament's results address, when no discipline is published, SHALL get that sentence under the tournament's name.

That answer SHALL carry `Cache-Control: no-store`, so that a link pasted again after publication can be crawled afresh. It SHALL state nothing of the standing, nor whether a source exists.

#### Scenario: Pasted before publication
- **WHEN** Discord asks for Longsword's results while Longsword is not published, though its standing is complete in Board
- **THEN** the card names the tournament and Longsword, reads `Results are not available yet. Paste the link again once they are published.`, lists no row, and the answer carries `Cache-Control: no-store`

#### Scenario: An unknown discipline reads as unpublished
- **WHEN** Discord asks for `/t/cup/results/no-such-discipline` of a public tournament
- **THEN** the card is the not-yet-available card under the tournament's name alone, and repeats nothing of the slug

### Requirement: A row states place, flag, name and club
Each row SHALL read its place, then the nationality, then the name, then the club after ` · `. A row with no club SHALL end at the name. Rows sharing a place SHALL read the same place, as the public results do (`board-publication`). The name of a row placed 1 to 4 SHALL be strong, as on the public results; no place SHALL be strong, since a strong digit is wider than a plain one.

**The podium as medals.** Places 1, 2 and 3 SHALL be written as the medal emoji 🥇, 🥈 and 🥉 in place of their numbers, rows sharing a place sharing its medal (spec `design-system`, the card's carve-out). The Open Graph description SHALL write them the same way.

**Alignment.** Discord sets the card in proportional type and draws no columns. Each place from 4 on SHALL therefore be padded at its start with figure spaces (U+2007, a space as wide as a digit) to the width of the longest place its discipline lists, so that the flags and names of `9.` and `10.` stand in line. A medal SHALL not be padded.

**The nationality.**
- A nationality from which a country can be read, the way the entrants roster reads it (`public-entrants`), SHALL be drawn as that country's unicode flag emoji.
- Russia SHALL be written `rus`, in lower case, in place of a flag.
- A nationality from which no country can be read SHALL be written as it stands.
- No nationality SHALL leave nothing in its place.

**A team's row** SHALL read its place and the team's name only. It SHALL state no flag, no club and no member, whatever the source carried and whichever filter matched it.

#### Scenario: An individual row
- **WHEN** Jan Novák, nationality "CZE", club "KHŠ Ostrava", is placed 14th
- **THEN** his row reads `14.`, the Czech flag emoji, `Jan Novák · KHŠ Ostrava`, and is not strong

#### Scenario: Places padded to one width
- **WHEN** a discipline's card lists places 1 to 12
- **THEN** places 1 to 3 read 🥇, 🥈 and 🥉, places 4 to 9 each begin with one figure space, and 10 to 12 with none

#### Scenario: A shared third place shares its medal
- **WHEN** two rows are placed 3rd
- **THEN** both read 🥉

#### Scenario: Russia in words
- **WHEN** a fencer whose nationality reads "Russia" is placed 7th
- **THEN** the row carries `rus` where a flag would stand and no flag emoji

#### Scenario: A team row
- **WHEN** team "Draci", whose members' club is "Duelanti", is placed 2nd
- **THEN** its row reads 🥈 and `Draci`, the name strong, and names no member and no club

### Requirement: The podium always shows, then what the filter keeps
A card for one discipline SHALL list rows in the standing's order, as follows.

**Without a filter**, it lists every placed row from the top until Discord's limits stop it (Requirement: The results card fits Discord's limits).

**With a filter**, it lists:
- every row placed 3 or better, however many rows share those places;
- then every row the filter keeps.

Wherever placed rows are left out between two listed rows, or after the last listed row, the card SHALL put a line reading `…` in their place. Two listed rows next to each other in the standing SHALL have no `…` between them. A row both on the podium and kept by the filter SHALL be listed once.

**The tournament's card** SHALL list each published discipline under its name in the same way, except that without a filter each discipline lists only its rows placed 3 or better, followed by `…` where it has more rows.

Unplaced rows SHALL never be listed (`board-publication`).

#### Scenario: Podium, then our fencers
- **WHEN** Longsword's standing has 48 placed rows, and `?club=ostrava` keeps the rows placed 14, 15 and 31
- **THEN** the card lists places 1, 2, 3, `…`, 14, 15, `…`, 31, `…`

#### Scenario: A shared third place
- **WHEN** the standing reads 1, 2, 3, 3, 5, … and the filter keeps no row
- **THEN** the card lists 1, 2, 3, 3, then `…`

#### Scenario: Our fencer on the podium
- **WHEN** the filter keeps the row placed 2 and the row placed 4
- **THEN** the card lists 1, 2, 3, 4, then `…` where more rows follow, and lists the row placed 2 once

#### Scenario: The tournament's card without a filter
- **WHEN** Discord asks for `/t/cup/results`, and Longsword and Sabre are published
- **THEN** the card lists under Longsword its rows placed 3 or better and `…`, then the same for Sabre

### Requirement: A filter narrows the card to one's own
The query MAY hold any number of `club` parameters and, for team disciplines, any number of `team` parameters. Each value SHALL be compared with the text it filters after both are folded: case ignored, diacritics removed, and surrounding space trimmed. A value matches when it occurs anywhere within the text. An empty value SHALL be ignored.

- `club` SHALL keep an individual row whose club matches it.
- On a team discipline, `club` SHALL keep a team any of whose members' clubs matches it, or whose own club matches it where the source carried one.
- `team` SHALL keep a team whose name matches it. On an individual discipline it SHALL keep nothing.
- A row SHALL be kept when any value of any parameter keeps it.

Any other parameter SHALL be ignored, so that `&v=2` changes the address and nothing on the card. The card SHALL state the filter's values on a line after the rows, `Filter: ostrava, duelanti`, written as the query gave them. A filter that keeps no row SHALL still be stated.

#### Scenario: Diacritics and case are ignored
- **WHEN** a fencer's club reads "Šermířský klub Žďár" and the query holds `club=zdar`
- **THEN** the fencer's row is kept

#### Scenario: Team or club
- **WHEN** the query on a team discipline holds `team=draci&club=duelanti`, team "Draci" has no member from Duelanti, and team "Rytíři" has one
- **THEN** both teams are kept, each as a row of place and name only

#### Scenario: Repeated club widens the match
- **WHEN** the query holds `club=KHŠ%20Ostrava&club=Klub%20historického%20šermu%20Ostrava`
- **THEN** rows whose club reads either name are kept

#### Scenario: A filter that keeps nobody
- **WHEN** the query holds `club=nowhere` and no row's club contains it
- **THEN** the card lists the podium, then `…`, then `Filter: nowhere`

### Requirement: The card states when it was built
Every results card listing rows SHALL end its text with the instant it was built, in the tournament's time zone, as `As of 20.12.2026 at 18:30 CET`. The date SHALL be written as `link-previews` writes a date, and the hour followed by the abbreviation of the zone in force. The card can then be read as the snapshot it is. A standing can change after publication, and Discord keeps a card as it was crawled.

#### Scenario: A winter evening in Prague
- **WHEN** a results card of a tournament in `Europe/Prague` is built at 17:30 UTC on 20.12.2026
- **THEN** it reads `As of 20.12.2026 at 18:30 CET`

### Requirement: The card's frame and its link
The card SHALL be in English, the organizer's and the sources' text as written (`link-previews`). Its heading SHALL be the tournament's name, followed on the next line by the discipline's name on a discipline's card. A line `Final standings` SHALL follow. Where the card lists one discipline, the line SHALL add ` — ` and that discipline's number of placed rows, `42 fencers` or `6 teams`, whatever the filter keeps. Where it lists several, the line SHALL stand alone, since one number would count a person who fights two disciplines twice. The tournament's card SHALL place each discipline's name, strong, above its rows.

It SHALL end with one link button reading `Open results`. On a discipline's card the button SHALL lead to that discipline's public results, `/t/{slug}/results/{discipline}`, and on the tournament's card to `/t/{slug}/results`. The link SHALL never carry the filter.

The card SHALL carry no image. Its Open Graph tags SHALL be `link-previews`' tags, with:
- `og:title`: the tournament's name, followed by the discipline's name where there is one;
- `og:description`: the listed rows joined by ` · `, the flags as on the card.

#### Scenario: The field size beside the heading
- **WHEN** Discord asks for `/t/cup/results/sabre?club=ostrava`, Sabre having 42 placed rows
- **THEN** the heading's last line reads `Final standings — 42 fencers`

#### Scenario: Several disciplines state no total
- **WHEN** Discord asks for `/t/cup/results` and Sabre and Longsword are published
- **THEN** the heading's last line reads `Final standings`

#### Scenario: The button drops the filter
- **WHEN** Discord asks for `/t/cup/results/longsword?club=ostrava`
- **THEN** the card's only button reads `Open results` and leads to `/t/cup/results/longsword`

### Requirement: The results card fits Discord's limits
The card SHALL be a component embed under `link-previews`' terms: one Container, at most 40 components, at most 3000 bytes in UTF-8, link buttons only and no component's own emoji field set. A flag emoji stands only within a row's text (Requirement: A row states place, flag, name and club). Its rows SHALL stand in text displays, several rows to one display, so that the list does not spend a component per row.

When the payload would exceed either limit:
1. Listed rows SHALL be dropped from the end. On the tournament's card, the last discipline's rows go first, then whole disciplines.
2. A line SHALL then state how many rows or disciplines were dropped: `and 12 more` or `and 2 more disciplines`.
3. The tournament's name, the heading lines, the filter line, the time line and the button SHALL never be dropped.

All of organizer and source text, names, clubs, team and discipline names alike, SHALL be escaped for Discord markdown and HTML as `link-previews` requires.

#### Scenario: A long standing is cut at its end
- **WHEN** an unfiltered discipline has 120 placed rows
- **THEN** the payload is at most 3000 bytes, lists the rows from place 1 down to where it stops, then `and N more`, and still carries the time line and the button

#### Scenario: Markup in a club stays literal
- **WHEN** a club reads `**Best** club`
- **THEN** Discord shows it character for character and unbolded

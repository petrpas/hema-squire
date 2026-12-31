# floor-results Specification

## Purpose
TBD - created by archiving change add-floor-results. Update Purpose after archive.
## Requirements
### Requirement: The final standing follows the bracket, then the pools
Once a discipline's bracket is closed (`floor-bracket`), the floor SHALL compute its
final standing:

| Place | Who |
|---|---|
| 1 and 2 | the final's winner and loser |
| 3 and 4 | where there was a third-place bout, its winner and loser. Otherwise both semifinal losers share 3 |
| next places | the losers of each earlier round, beginning with the quarterfinals. Within one round they are ordered by the closed pool ranking. The places start after the last place given above |
| last | those who did not advance, ordered by the closed pool ranking |

**Team disciplines** SHALL rank teams the same way. Their pool ranking is the team
seeding of `floor-bracket`.

**A discipline that takes over** another's pool results has no pool ranking of its own. Wherever the
table names the closed pool ranking, the order that seeds its bracket SHALL be used
(`floor-bracket`, A discipline that takes over seeds from its source). Every present entrant of the
discipline SHALL be listed, and nobody who is only in the source.

#### Scenario: Quarterfinal losers by pool ranking
- **WHEN** a bracket of 16 with no third-place bout closes, and its quarterfinal losers were 3rd, 9th, 6th and 12th in the pool ranking
- **THEN** both semifinal losers share 3rd, and the quarterfinal losers are placed 5th–8th in the order 3rd, 6th, 9th, 12th of the pool ranking

#### Scenario: A taken-over discipline lists everybody
- **WHEN** Longsword Women takes over Longsword Open, 8 of its 14 present fencers advance, and its bracket closes
- **THEN** the standing lists all 14, the six who did not advance on places 9 to 14 in their order in Longsword Open's pools

### Requirement: The results tab shows, exports and prints
The `results` tab SHALL show the final standing of the discipline current in its
discipline strip (`floor-console`, Step tabs choose their discipline by tabs, kept
across the console). The standing gives each entrant's name, club and nationality.

**Export.** The tab's operations panel SHALL export the current discipline as CSV:
- the standing;
- every bout of the discipline, with its pool or round, both entrants, the scores and
  the outcomes.

**Print.** The operations panel SHALL print the standing as PDF.

**On `today`.** The Výsledky cell reads "čeká" until the discipline's bracket is closed,
and "hotové" from then on.

**Not public.** The floor SHALL NOT publish the final standing. Final results reach the
public from Board alone (`board-publication`).

#### Scenario: Bouts are exported
- **WHEN** the organizer opens `results` at Sabre and exports its bouts from the operations panel
- **THEN** the CSV lists every pool and elimination bout with both entrants, scores and outcomes

#### Scenario: One discipline at a time
- **WHEN** the organizer opens `results` at Sabre on a tournament with three disciplines
- **THEN** only Sabre's standing is shown, and its export and print stand in the panel titled "Operace · Výsledky"

#### Scenario: A closed bracket publishes nothing
- **WHEN** Sabre's bracket is closed and Board has published nothing
- **THEN** the results tab shows Sabre's standing to the organizer, and the public page offers no "Výsledky" tab

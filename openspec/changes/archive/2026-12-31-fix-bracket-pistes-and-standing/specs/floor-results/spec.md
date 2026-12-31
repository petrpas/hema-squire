## MODIFIED Requirements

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

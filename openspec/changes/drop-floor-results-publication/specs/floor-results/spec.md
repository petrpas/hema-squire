## MODIFIED Requirements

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

## REMOVED Requirements

### Requirement: Publishing results is a gate
**Reason**: Final results are published in Board. Two places publishing the same standing could disagree in public.
**Migration**: Publish a discipline's results in Board. The table `floor_published_results` is dropped.

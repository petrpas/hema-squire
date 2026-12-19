# board-publication Specification

## Purpose
Define how a discipline's results reach the public: publishing and withdrawing a standing at any time, and the Výsledky tab on the tournament's page with its addresses.
## Requirements
### Requirement: A discipline's standing is published by the organizer
Pořadí's operations panel SHALL offer "Zveřejnit výsledky" for the discipline chosen,
and "Zrušit publikaci" once it is published. "Zrušit publikaci" SHALL be drawn as a
destructive action, in `--stamp`, since it takes the standing off the public page. Both SHALL be available at any time:
before, during or after the tournament.

**What is public.** The public SHALL read a published discipline's standing as it
stands. An edit made after publication shows at once, and Pořadí SHALL say so on a
published discipline.

**What it needs.** Publishing a discipline with no placed row SHALL be refused with that
reason.

**History.** Who published and withdrew a discipline, and when, SHALL be kept.

#### Scenario: Unpublished stays private
- **WHEN** Longsword is published and Sabre is not
- **THEN** the public results list Longsword only

#### Scenario: An edit after publication
- **WHEN** the organizer moves a fencer on a published discipline
- **THEN** the public standing shows the move at once, and Pořadí states that the discipline is public

#### Scenario: The withdraw action reads as destructive
- **WHEN** the organizer opens Pořadí at a published Longsword
- **THEN** the panel offers "Zrušit publikaci", drawn in `--stamp`

#### Scenario: Withdrawing
- **WHEN** the organizer withdraws Longsword's results
- **THEN** Longsword no longer appears in the public results, and the withdrawal is kept with its author and time

### Requirement: The public reads the results on the tournament's page
A published tournament with at least one published discipline SHALL offer a "Výsledky"
tab on its detail page (`fencer-home`). It SHALL list the published disciplines in the
tournament's discipline order, each as a link to its own address. Each SHALL show its
standing:
- place;
- name;
- club;
- nationality, drawn as a flag as the entrants roster draws one (`public-entrants`).

**The top four.** The rows placed 1 to 4 SHALL draw their place and name strong, as the
printout prints them (`results-print`). Two rows sharing fourth are both among them. A
team's members are not.

**On a team discipline,** a team's row SHALL name the team. Where the source carried its
members, they SHALL be listed with it.

**What it never shows:**
- unplaced rows;
- unpublished disciplines;
- the source;
- anything about registrations or payments.

#### Scenario: A results address
- **WHEN** a visitor holding no credential opens `/t/cup/results/longsword`
- **THEN** the detail page opens on Výsledky at Longsword's standing

#### Scenario: No tab before publication
- **WHEN** no discipline of a tournament is published
- **THEN** its detail page offers no Výsledky tab

#### Scenario: The top four are strong
- **WHEN** Longsword's standing reads 1, 2, 3, 4, 4, 6
- **THEN** the place and name of the first five rows are drawn strong, and the sixth row's are not

#### Scenario: Shared places in public
- **WHEN** two fencers share third
- **THEN** both public rows read 3, and the next reads 5


## ADDED Requirements

### Requirement: The ranking prints for the wall
"Vytisknout pořadí" SHALL print the discipline's overall ranking after the pools as a PDF.

**When.** It SHALL be offered on `ranking` once no bout of the discipline waits for its result,
both before the pools are closed and after. While a bout waits, the print SHALL be refused.

**What it states.** The print SHALL show everyone in the same order as `ranking`, each with:
- the place;
- the name and the club;
- the victories and the bouts fenced, as "4 / 5";
- the index with its sign, and the touches scored and received it comes from.

**Who advances.** A line SHALL stand under the last entrant who advances, with how many advance
and of how many. An entrant marked as not continuing SHALL be marked so in the print.

**A team discipline** SHALL print the teams first, each with its figure and the members it was
computed from with their places. The members' ranking follows on a page of its own. The line of
who advances belongs to the teams.

**Shared pools.** Where other disciplines take over the discipline's pools (`floor-setup`), the
same PDF SHALL go on with each of them, on a page of its own that names the source:
- **a team discipline** prints its teams, by the members' places in the source's ranking;
- **an individual discipline** prints its own fencers, numbered from 1, with their figures from
  the source.

Each has its own line of who advances. Their order SHALL be the one that seeds their bracket
(`floor-bracket`, A discipline that takes over seeds from its source). Entrants the source does
not place stand last, without figures.

**Pages.** Up to 39 fencers SHALL fit one A4 page. A longer ranking takes more pages. Every page
SHALL be headed with the tournament and the discipline, and numbered where there are more than
one.

**Names.** A name or a club too long for its cell SHALL be set smaller, never cut off.

**Language.** The print's own words are English.

#### Scenario: The ranking hangs before the pools are closed
- **WHEN** every bout of Sabre's pools is recorded, the pools are not closed, and the organizer follows "Vytisknout pořadí"
- **THEN** a PDF opens with Sabre's fencers in the order `ranking` shows

#### Scenario: Nothing to print while a bout is missing
- **WHEN** one bout of pool 4 has no result and both its fencers continue
- **THEN** "Vytisknout pořadí" is not offered

#### Scenario: The line of who advances is on paper
- **WHEN** the format advances 16 of 29 fencers and the ranking is printed
- **THEN** all 29 are listed on one page, with a line under the 16th that states 16 of 29

#### Scenario: A fencer's figures
- **WHEN** a fencer won 4 of 5 bouts, scored 20 touches and received 1
- **THEN** their row states wins 4 / 5 and the index +19 = 20 − 1

#### Scenario: An injured fencer is marked
- **WHEN** a fencer is marked as "Nepokračuje" and the ranking is printed
- **THEN** they stand below everyone who continues, marked as not continuing

#### Scenario: A large discipline
- **WHEN** the ranking of 65 fencers is printed
- **THEN** it takes two pages, both headed with the tournament and the discipline and numbered

#### Scenario: Teams come first on paper
- **WHEN** team sizes are 3–5, Draci's best three members are placed 2, 4 and 9, and the ranking of Longsword Teams is printed
- **THEN** the first page states Draci with the figure 5.0 and those three members with the places 2, 4 and 9, and the members' ranking begins on the next page

#### Scenario: Teams seeded from the individual pools
- **WHEN** Longsword Teams takes over the pools of Longsword Open, and the ranking of Longsword Open is printed
- **THEN** the PDF states all fencers of Longsword Open with its line of who advances, and then, on a page naming Longsword Open as the source, the teams of Longsword Teams with their figures and members

#### Scenario: Women seeded from the open pools
- **WHEN** Longsword Women takes over Longsword Open, and one of its fencers did not fence Longsword Open
- **THEN** its page lists its own fencers from place 1 with their figures from Longsword Open, and that fencer last without figures

#### Scenario: The print stands at the source
- **WHEN** the organizer opens `ranking` at Longsword Teams, which takes over Longsword Open
- **THEN** no print is offered there, and the link leads to `ranking` at Longsword Open, which offers it

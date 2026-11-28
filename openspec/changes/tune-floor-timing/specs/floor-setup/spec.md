## MODIFIED Requirements

### Requirement: Every discipline has a format
Floor Setup's `formats` tab SHALL hold one format per discipline. The format refers to
the discipline by the discipline's id (`floor-roster`), never by its slug.

**What a format carries:**
- **Pool size range:** a minimum and a maximum. Default 5–7. The minimum is at least 3
  and the maximum at most 10, the largest pool the bout-order tables cover.
- **Advancing count:** a choice between "všichni" and a fixed number. It SHALL always
  be set, and its default is "všichni" (owner decision 2026-11-16).
- **Bracket kind:** single elimination. No other kind is offered in this change.
- **Third-place bout:** yes or no. Default yes.
- **Referees per bout**, asked only with "Plánovat rozhodčí" on, for pools and for the
  elimination:
  - Each stage reads "1 hlavní + [n] vedlejší". The one main referee is stated, not
    asked. Only n, the side referees, is a field, from 0 to 8.
  - What is stored is the total, 1 + n. Each defaults to 1, that is n = 0.
  - No other official role is asked for (owner decisions 2026-11-17, 2026-11-22).
- **Point targets**, each optional:
  - a pool bout;
  - an individual discipline's elimination bout;
  - a team discipline's team bout.

  A team discipline asks for points per bout as "Počet bodů na střet v eliminaci", and
  states the match total beside it: "Počet bodů na střet v eliminaci: [5], celkem do
  45 bodů". The total is the points times k², where k is the discipline's minimum team
  size. In a 3-on-3 match, that is nine bouts. An individual discipline is not asked
  for team points, and a team discipline is not asked for an elimination bout target.
- **Take-over:** "Převzít skupinové výsledky z" (see A discipline may take over another
  discipline's pool results).
- **Lengths in minutes**, asked only with "Plánovat rozvrh" on. The organizer may change
  them, and their defaults are starting values:
  - a pool bout, default 4;
  - an elimination bout, default 7 (owner decision 2026-11-28; it was 6). The default
    is a format's that was never saved, and a saved format keeps its length;
  - "Pauza mezi skupinami", the pause a piste keeps after each pool, default 10.

  A team discipline also states a team match, default 25.

**How it is laid out.** The format's text SHALL be set in the body font size: the note
on a team discipline's stages, the elimination's contents and the point targets'
labels. The point fields are as narrow as a two-digit number needs. Where both are
shown, "Rozhodčí na zápas" and "Očekávané trvání zápasů (minuty)" SHALL stand side by
side in one row. On a narrow screen they stack.

**What is refused.** The following SHALL be refused:
- a minimum pool size above the maximum;
- an advancing count below 2;
- a length that is not a positive whole number of minutes;
- a referee count below 1;
- a point target that is not a positive whole number.

**What "incomplete" means.** A discipline with no saved format is incomplete. It counts
as a waiting condition for the `setup` badge, and it is what the planner refuses to
plan.

**Formats of team disciplines.** A team discipline's pools are individual pools of its
teams' members, unless it takes over. Its elimination is a team elimination (owner
decision 2026-11-16). Floor Setup states this beside a team discipline's format and
offers no other choice.

#### Scenario: The advancing count is always stated
- **WHEN** the organizer opens a discipline's format that was never saved
- **THEN** the advancing count reads "všichni", the third-place bout reads yes, and both are saved with the format

#### Scenario: A new format's elimination bout
- **WHEN** the organizer opens a discipline's format that was never saved, with "Plánovat rozvrh" on
- **THEN** the elimination bout reads 7 minutes, the pool bout 4 and "Pauza mezi skupinami" 10

#### Scenario: A saved format keeps its length
- **WHEN** a discipline's format was saved with an elimination bout of 6 minutes
- **THEN** it still reads 6, and the planner plans its elimination bouts at 6 minutes

#### Scenario: Referees differ by stage
- **WHEN** "Plánovat rozhodčí" is on, and for Sabre the organizer states 0 side referees for pools and 1 side referee for the elimination
- **THEN** the format saves one referee for pools and two for the elimination, and Sabre's pool blocks are staffed by a main referee, and its elimination blocks by a main referee and a side referee

#### Scenario: The main referee is stated, not asked
- **WHEN** the organizer opens Sabre's referees per bout
- **THEN** each stage reads "1 hlavní +", a field for the side referees, and "vedlejší", and no field asks for the main referees

#### Scenario: Team points state their total
- **WHEN** a team discipline with team sizes 3–5 states 5 points per bout
- **THEN** the format reads "Počet bodů na střet v eliminaci: 5, celkem do 45 bodů"

#### Scenario: A team discipline's format names both stages
- **WHEN** the organizer opens the format of a team discipline that takes over nothing
- **THEN** it states individual pools of the members followed by a team elimination, and asks for the team match length

### Requirement: Parameters have a default and one editor
Floor Setup's `params` tab SHALL hold these parameters:

| Kind | Parameter | Default |
|---|---|---|
| preference | "Rezerva úseku": the slack planned into each segment with fencing, as a percentage of its content | 10 % |
| estimate constant | minimum rest between a person's activities, minutes | 10 |

**Each parameter is explained.** Under each parameter, the tab SHALL show one line in
plain words saying what it does to the plan:
- **"Rezerva úseku":** "Časová rezerva úseku nad očekávanou dobu všech jeho zápasů."
- **The minimum rest:** "Nejkratší doba, kterou šermíř dostane mezi skupinami a
  eliminací, mezi dvěma disciplínami a před finále. Mezi koly eliminace dostane
  polovinu." It states each place the planner applies it (`floor-planner`), and no
  other.

**Where finals are placed.** No parameter decides it. The skeleton does, by where each
discipline's Finále is listed (`floor-day-skeleton`).

**Rules that are not choices.** A rule that is not a choice SHALL NOT be shown as a
parameter. Pool sizes within a discipline differ by at most one, always
(`floor-planner`), and nothing in Setup states it as a setting.

**The plan's own preferences.** The pool-size preference and the draw weights are the
`plan` tab's (`floor-plan`). Floor Setup offers no field for them.

**Where parameters are edited.** Every parameter SHALL have its default. Each SHALL be
editable in one place only: those above in floor Setup, and the plan's preferences on
the `plan` tab. No other step panel offers a field for one.

**How kinds are labelled.** The kind of each parameter SHALL be stated beside it in
words: "pravidlo", "preference" or "odhad".

**What is refused.** "Rezerva úseku" SHALL be a whole number from 0 to 100.

#### Scenario: A weight is not edited from a step
- **WHEN** the organizer is on the `pools` tab
- **THEN** no field there edits a draw weight, and the weights are read from the `plan` tab's preferences

#### Scenario: Finals default to the elimination's own order
- **WHEN** the organizer opens Parametry for the first time
- **THEN** "Rezerva úseku" reads 10 % and the minimum rest reads 10, and no finals parameter is offered

#### Scenario: Each parameter says what it does
- **WHEN** the organizer opens Parametry
- **THEN** a line under "Rezerva úseku" and a line under the minimum rest each say in words what the parameter does

#### Scenario: The minimum rest says where it applies
- **WHEN** the organizer reads the line under the minimum rest
- **THEN** it says that a fencer gets it between pools and elimination, between two disciplines and before the finals, and half of it between elimination rounds

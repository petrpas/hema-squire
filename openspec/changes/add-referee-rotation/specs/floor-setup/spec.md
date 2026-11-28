## MODIFIED Requirements

### Requirement: Parameters have a default and one editor
Floor Setup's `params` tab SHALL hold these parameters:

| Kind | Parameter | Default |
|---|---|---|
| preference | "Rezerva úseku": the slack planned into each segment with fencing, as a percentage of its content | 10 % |
| estimate constant | minimum rest between a person's activities, minutes | 10 |
| preference | "Střídat rozhodčí ve skupinách": each pool staffed anew from the free referees, the one free the longest first | ne |

**Rotation is shown with the officials.** "Střídat rozhodčí ve skupinách" SHALL be shown
only with "Plánovat rozhodčí" on (Scope decides what is planned). Otherwise it is hidden,
its stored value is kept, and the planner reads none of it. It is on or off and never refused
(owner decision 2026-11-28: a parameter, not a scope choice). On, each pool is staffed
anew from the free referees (`floor-planner`, Referees are seated while activities are
placed), and the elimination does not rotate. Off, a piste keeps its referees through its
run of pools.

**Each parameter is explained.** Under each parameter, the tab SHALL show one line in
plain words saying what it does to the plan:
- **"Rezerva úseku":** "Časová rezerva úseku nad očekávanou dobu všech jeho zápasů."
- **The minimum rest:** "Nejkratší doba, kterou šermíř dostane mezi skupinami a
  eliminací, mezi dvěma disciplínami a před finále. Mezi koly eliminace dostane
  polovinu." It states each place the planner applies it (`floor-planner`), and no
  other.
- **"Střídat rozhodčí ve skupinách":** "Po každé skupině nastoupí na planš volný
  rozhodčí, který nejdéle odpočívá."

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

#### Scenario: Rotation starts off
- **WHEN** "Plánovat rozhodčí" is on and the organizer opens Parametry for the first time
- **THEN** "Střídat rozhodčí ve skupinách" reads off, is labelled "preference", and a line under it says in words what it does

#### Scenario: Rotation is not offered without officials
- **WHEN** "Střídat rozhodčí ve skupinách" was saved on, and the organizer turns "Plánovat rozhodčí" off and opens Parametry
- **THEN** no rotation parameter is shown, and when "Plánovat rozhodčí" is turned on again it reads on

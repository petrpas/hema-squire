## MODIFIED Requirements

### Requirement: A tab's operations stand in a panel on the right
Beside the work, the floor console SHALL draw an operations panel for the current tab,
built as the office console's rail is. Its title reads "Operace · <tab label>".

**What the panel holds.** The panel SHALL hold the actions that act on the tab as a
whole, or on the selected discipline, and the parameters of the operation the tab runs:

| Tab | Its operations panel |
|---|---|
| `data` | adding an entrant, or a team on a team discipline; the selected discipline's ratings refresh with its state line; the line saying the discipline's check-in is closed; the link to the office console's Import phase, where the tournament is kept by the organizer |
| `checkin` | the selected discipline's counts and its close or reopen gate; under "Všichni", how many fencers have arrived |
| `pools` | drawing, redrawing, announcing and reopening the draw; its score, what is highlighted in it, turning swaps on and taking them back; printing the discipline's pool sheets |
| `pool-results` | how many of the discipline's pools are complete |
| `ranking` | closing or reopening the pools; the advancing count; printing the ranking |
| `bracket` | confirming the bracket; how many bouts are recorded, and what is missing; printing; reopening |
| `results` | the CSV export; the PDF print |

**What stays in the work.** An action on one row SHALL stay in that row, as in the
office's fencer table:
- choosing a variant;
- setting an official's seat;
- removing a pin;
- correcting a cell of the Data sheet, removing an entrant or undoing the removal, editing a
  team's lineup;
- ticking a person, withdrawing an entrant or a team;
- swapping two fencers, or two pools, in a draw;
- printing one pool's sheet, beside that pool;
- recording a pool's bouts;
- recording a bout of the bracket, correcting it or deleting its result;
- marking an entrant as not continuing, or taking the mark back.

Search and the discipline strip stay at the head of the work.

**Plan's operations stand at the head of its tab row.** `plan` SHALL show no operations
panel, so its timeline takes the full width (owner, 2026-11-22). The actions the panel
would hold stand in its work instead (`floor-plan`, The Plan tab's work is a row of tabs
over one day's timeline):
- at the head of the tab row: the plan's preferences; asking for variants and
  re-planning; the shown variant's choose-or-publish button with its obstacles;
- in the variant's context box: the pins and adding a pin;
- at the head of the "Obsazení" section, with officials planned: re-running the
  assignment and printing the rozpisy and piste sheets.

**A tab with nothing to act on.** A tab whose content offers no tab-level action SHALL
show no operations panel, never an empty one. Its work SHALL take the full width. This
holds for `today` and `schedule`. `setup` saves through its own tabs (`floor-setup`) and
shows no operations panel either, as office Setup shows none.

**A state with nothing to act on.** Where the tab has a panel but its current state
offers no action, the panel SHALL say so in one line. An example is the pools of a
discipline whose check-in is still open. The panel keeps its place, so the work does
not shift as states change.

#### Scenario: The publish gate stands beside the variants
- **WHEN** the organizer opens `plan` on a wide screen with variants asked for
- **THEN** no operations panel is drawn, the timeline takes the full width, and "Navrhnout znovu" and the shown variant's button, which publishes on the working version's tab, stand at the head of the tab row

#### Scenario: A row keeps its action
- **WHEN** the organizer opens `plan` with three variants
- **THEN** each variant's tab offers its own "Zvolit jako pracovní" at the head of the tab row while it is shown, and no panel offers a choice of variant

#### Scenario: The ratings refresh stands in Data's panel
- **WHEN** the organizer opens `data` at Sabre with Sabre's check-in open
- **THEN** the panel titled "Operace · Data" offers "Přidat účastníka" and "Obnovit ratingy" with Sabre's state line, and each row of the sheet offers its own "Odebrat"

#### Scenario: Přehled has no panel
- **WHEN** the organizer opens `today`
- **THEN** no operations panel is drawn and the matrix takes the full width

#### Scenario: A state with nothing to do
- **WHEN** the organizer opens `pools` at a discipline whose check-in is open
- **THEN** the operations panel states in one line that nothing can be done until check-in closes

#### Scenario: The draw's switches stand in the panel
- **WHEN** the organizer opens `pools` at a discipline whose draw is made and not announced
- **THEN** the panel holds the draw's score, the highlight and "Aktivovat režim výměn", and the swaps themselves are made on the tiles and the pools' heads in the work

#### Scenario: The sheets print from the panel
- **WHEN** the organizer opens `pools` at a discipline whose draw is announced
- **THEN** the panel offers "Vytisknout skupiny", and holds no links for the pistes

#### Scenario: The draw reopens from the panel
- **WHEN** the organizer opens `pools` at a discipline whose draw is announced and whose bouts have no result
- **THEN** the panel offers "Znovu otevřít los" under "Vytisknout skupiny"

#### Scenario: The pools close from Pořadí
- **WHEN** every bout of Sabre's pools is recorded
- **THEN** `ranking` at Sabre offers "Uzavřít skupiny" in its panel, and neither `pools` nor `pool-results` offers it

#### Scenario: The gate stands at its discipline
- **WHEN** the organizer opens `checkin` at "Všichni" and then at Sabre
- **THEN** the panel states the fencers arrived and offers no gate under "Všichni", and offers Sabre's close gate at Sabre

#### Scenario: The ranking prints from Pořadí
- **WHEN** every bout of Sabre's pools is recorded
- **THEN** the panel of `ranking` at Sabre offers "Vytisknout pořadí" beside the close gate, and still offers it once the pools are closed

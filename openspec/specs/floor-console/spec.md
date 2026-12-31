# floor-console Specification

## Purpose
TBD - created by archiving change add-floor-console. Update Purpose after archive.

## Requirements

### Requirement: The tournament day has a console of its own
A tournament with at least one discipline SHALL have a tournament-day console at
`/organizer/:slug/floor/:phase`, beside the office console at
`/organizer/:slug/console/:phase`.

**Who may open it.** The floor console is open to whoever may open the office console:
the tournament's owner and its team (`user-roles`). Everyone else SHALL be refused as the
office console refuses them.

**What has no floor.** A discipline-less event has no floor. Its floor address SHALL end
at the not-found screen (`routing`).

**The link from the office console.** The office console's header already names three
stages: "Před turnajem", "Turnaj" and "Po turnaji". Wherever the floor exists, "Turnaj"
SHALL be a link to the floor console. In the floor console, "Před turnajem" SHALL lead
back to the office console, "Po turnaji" SHALL lead to Board (`board-console`), and
"Turnaj" is the current stage.

**Addresses.** Every floor address SHALL be built from `floorPath` in `routes.ts`.

#### Scenario: An organizer opens the floor
- **WHEN** a team member follows "Turnaj" in the office console's header of a tournament with disciplines
- **THEN** the floor console opens on its default tab

#### Scenario: An event has no floor
- **WHEN** someone opens the floor address of a discipline-less event
- **THEN** the not-found screen is shown

#### Scenario: A stranger is refused
- **WHEN** a signed-in fencer outside the tournament's team opens a floor address
- **THEN** they are refused as at the office console

### Requirement: The tabs stand in a fixed order
The floor console SHALL offer ten tabs in the rail, and an eleventh, "Rozvrh", where a
schedule is planned. They come in this order:

| Tab | Label |
|---|---|
| `setup` | Nastavení |
| `data` | Data |
| `plan` | Plán |
| `schedule` | Rozvrh — only with "Plánovat rozvrh" on |
| `today` | Přehled |
| `checkin` | Prezence |
| `pools` | Skupiny |
| `pool-results` | Výsledky skupin |
| `ranking` | Pořadí |
| `bracket` | Pavouk |
| `results` | Výsledky |

Labels start with a capital letter, and the rest of the label is lowercase. A label is
the tab's hint and accessible name.

**Which tabs are shown.**
- **The rule.** No tab SHALL be added or removed by a setting, and none reordered. What
  a tournament's settings change is a tab's content.
- **The one exception.** "Rozvrh" exists only while "Plánovat rozvrh" is on
  (`floor-setup`). With the tick off, the rail SHALL NOT offer it. Its address then
  resolves as an address naming a tab that does not exist.
- **Teams.** Sections about teams appear only where the tournament has a team
  discipline.
- **Scope.** What floor Setup's scope hides is hidden inside the tabs (`floor-setup`,
  Scope decides what is planned).

**The default tab.** An address naming no tab, or a tab that does not exist, SHALL
resolve to `today` once a plan has been published, and to `setup` before then.

**Tabs whose change has not landed.** A tab whose change has not been implemented SHALL
state that it is not available yet, in one line. It SHALL NOT be hidden.

#### Scenario: Order does not depend on settings
- **WHEN** a tournament with no team discipline and no schedule planned opens its floor console
- **THEN** the ten tabs other than "Rozvrh" are offered in the rail in the order above

#### Scenario: Rozvrh follows Plán where a schedule is planned
- **WHEN** "Plánovat rozvrh" is on and the organizer opens the floor console
- **THEN** the rail offers eleven tabs, with "Rozvrh" fourth, right after "Plán"

#### Scenario: The schedule address without a schedule
- **WHEN** "Plánovat rozvrh" is off and the organizer opens `/organizer/cup/floor/schedule`
- **THEN** the console lands on the default tab

#### Scenario: From the draw to the bracket
- **WHEN** the organizer goes down the rail from "Skupiny"
- **THEN** "Výsledky skupin", "Pořadí" and "Pavouk" follow in this order

#### Scenario: The default tab follows publication
- **WHEN** the organizer opens `/organizer/cup/floor` before any plan is published
- **THEN** the console lands on `setup`

### Requirement: A badge means something here is waiting for you
A floor tab SHALL carry a badge when it holds something that waits on the organizer.

Each tab's waiting conditions are defined by the capability that owns the tab.
- **Setup's.** A discipline without a format, a broken take-over, or no day stated.
  Floor Setup's waiting conditions are what `floor-setup` names incomplete.
- **Plan's, among others.** What the day skeleton leaves incomplete
  (`floor-day-skeleton`, The skeleton is validated where it is saved).

**What a badge is.** A badge SHALL be a static mark drawn with the design-system tokens.
It is never animated and never a count that ticks (`design-system`, A live figure is text,
not an animation).

**How to tell badged tabs apart.** A tab with no badge SHALL NOT be told apart from
another unbadged tab by colour.

#### Scenario: Missing setup is badged
- **WHEN** a discipline has no format
- **THEN** the `setup` tab carries a badge, and the setup section for that discipline names what is missing

#### Scenario: An incomplete skeleton badges Plan
- **WHEN** every discipline has a format, a day is stated, and Sabre's finals are listed in no segment
- **THEN** the `plan` tab carries a badge and the `setup` tab does not

### Requirement: The tabs are a rail of icons on the left
The floor console SHALL keep the office console's top bar across the full width. That
bar holds the logo, the stage control, the tournament's name and date, and the account
menu. Below it, the floor's tabs SHALL be a narrow rail down the left edge, and the
work takes the rest of the width. There is no second band of tabs across the top.

**What a rail tab is.** Each tab is an outline icon from the icon set the frontend
already uses. A filled icon is never used (`design-system`).
- **Its name.** The name is not drawn beside the icon. It appears in a floating hint on
  hover and on keyboard focus, and is the tab's accessible name.
- **Size.** Each tab is a touch target of the size `responsive-layout` requires.
- **The current tab.** It is marked with design-system tokens and never by colour alone.

**Badges and the unsaved mark.** A tab's badge and its unsaved mark SHALL sit on the
icon, as static marks. Each SHALL also be stated in words in the hint and to assistive
technology.

**Keyboard.** The rail is a vertical tab list. The up and down arrows move between its
tabs.

**Narrow screens.** The rail SHALL stay on narrow screens, with the same tabs as on a
wide one. No tab exists only on a narrow screen.

#### Scenario: A name appears only on hover or focus
- **WHEN** the organizer moves the pointer over the rail's fourth icon on a tournament with no schedule planned
- **THEN** a hint reads "Přehled", and no tab name is drawn while nothing is hovered or focused

#### Scenario: A badge is told in words
- **WHEN** the `setup` tab carries a badge
- **THEN** its icon carries the static mark, and its hint and accessible name read "Nastavení" followed by the words for "something is waiting here"

#### Scenario: The rail on a phone
- **WHEN** the floor console of a tournament with a schedule planned is opened below the canonical breakpoint
- **THEN** the rail is drawn on the left with the same eleven icons as on a wide screen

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

### Requirement: The operations panel is a drawer on a narrow screen
Below the canonical breakpoint (`responsive-layout`), the operations panel SHALL NOT
stand beside the work. It SHALL become a drawer.

**The control.** The head of the work SHALL carry a control that opens the drawer. The
control names the panel ("Operace"). A tab with no operations panel has no control.

**How it is drawn.**
- **Its place.** The drawer lies over the work, above it in the z-axis, against the
  right edge, at the full height of the screen.
- **Its edge.** It is drawn with the panel's own paper and a rule on its open edge,
  with no shadow.
- **Behind it.** The work behind it is dimmed by the dialog backdrop the design system
  already uses.
- **The element.** It is the console's dialog element (`Modal`), opened modally. Focus
  moves into it and returns to the control when it closes.

**Opening and closing.**
- **No motion.** It appears and disappears at once, with no slide and no fade, as
  `design-system` restricts transitions to colour.
- **Closing.** It closes on Escape, on a click outside it, and by its own close control.
- **After an action.** An action taken inside it leaves the drawer open, so its result
  line can be read.

#### Scenario: Closing check-in on a phone
- **WHEN** the desk opens `checkin` at Sabre on a phone and follows "Operace"
- **THEN** a drawer opens over the list at once, holding Sabre's counts and its close gate, and Escape closes it with focus back on "Operace"

#### Scenario: No control where there is no panel
- **WHEN** the organizer opens `today` below the breakpoint
- **THEN** the head of the work offers no "Operace" control

### Requirement: Step tabs choose their discipline by tabs, kept across the console
On `data`, `checkin`, `pools`, `pool-results`, `ranking`, `bracket` and `results`, the
discipline SHALL be chosen from a strip of discipline tabs at the head of the work. A drop-down SHALL NOT be used.

**The strip.**
- **Order and names.** It lists the tournament's disciplines in the order floor Setup
  lists them, each by its name.
- **The current one.** It is marked with design-system tokens and never by colour alone.
- **Keyboard.** It is a horizontal tab list, and the left and right arrows move along it.
- **Overflow.** Where the names do not fit the width, the strip scrolls sideways within
  itself and the page does not.

**Prezence alone starts with "Všichni".** It lists every person on the floor roster
(`floor-checkin`, The desk ticks persons, once). It is that tab's address without a
discipline. `data` has no "Všichni".

**Kept across the console.** The discipline last chosen on any step tab SHALL be
carried to the next step tab the organizer opens from the rail. It is carried in that
tab's address, `floorPath(slug, tab, discipline)`.
- **Survives a detour.** Moving through a tab without disciplines (`plan`, `schedule`,
  `today`, `setup`) keeps the choice for the next step tab.
- **"Všichni".** Choosing "Všichni" on `checkin` keeps the choice made before it for
  the other step tabs.
- **Session only.** The choice lives as long as the console is open. It is not stored.
- **Before any choice.** An address without a discipline, with no discipline chosen
  yet, opens the strip's first discipline, or "Všichni" on `checkin`.

#### Scenario: Sabre stays chosen
- **WHEN** the organizer chooses Sabre on `pools`, opens `today`, and then follows the rail to `bracket`
- **THEN** `bracket` opens at Sabre, at `/organizer/cup/floor/bracket/SB`

#### Scenario: Data carries the choice
- **WHEN** the organizer chooses Sabre on `data` and then follows the rail to `checkin`
- **THEN** `checkin` opens at Sabre, at `/organizer/cup/floor/checkin/SB`

#### Scenario: Everybody at the desk
- **WHEN** the organizer opens `checkin` with no discipline chosen yet
- **THEN** "Všichni" is the current tab of the strip and every person is listed

#### Scenario: Many disciplines on a phone
- **WHEN** a tournament with seven disciplines opens `pools` on a phone
- **THEN** the discipline strip scrolls sideways within itself and the page does not scroll horizontally

### Requirement: Parked features are not shown
A parked feature SHALL NOT be shown in the floor console. Its requirements stay as
written in their capability and apply again when it is unparked; while parked, they
bind only what the backend does. Parking hides; it removes nothing stored and changes no
endpoint.

Parked (owner, 2026-11-22):
- the "Obsazení" section of the `plan` tab (`floor-officials`), with the re-run of the
  assignment and the rozpisy and piste-sheet prints at its head;
- "Přeplánovat" at the head of the `plan` tab's row (`floor-plan`, Re-planning is asked
  for and never automatic).

What is not parked keeps working: the assignment is still made on publication and on a
draw, and the `schedule` tab names the officials.

#### Scenario: No Obsazení while parked
- **WHEN** "Plánovat rozhodčí" is on and a plan is published
- **THEN** the `plan` tab shows no "Obsazení" section, and the `schedule` tab names each block's officials

#### Scenario: No Přeplánovat while parked
- **WHEN** a plan is published and the organizer opens `plan`
- **THEN** the head of the tab row offers no "Přeplánovat"

### Requirement: Every way out in the console's frame asks about unsaved changes
While Setup or Plan holds unsaved changes, the floor console SHALL ask before leaving the
tab by any control of its frame:
- **the rail:** another tab;
- **the top bar:** the logo and the links to the other stages;
- **the account menu:** its links, signing out, and the move to a tournament just created.

**One dialog.** The dialog is the one the tab shows when left by the rail (`floor-setup`,
`floor-plan`). Leaving, whether after a save or a discard, SHALL go to where the organizer
was heading. Cancelling stays on the tab with its draft.

**Not asked.** A link opened in a new browser tab leaves nothing, and is not asked about.
Without unsaved changes no control asks.

#### Scenario: The logo with an unsaved skeleton
- **WHEN** the organizer has edited the skeleton without saving and chooses the logo
- **THEN** the dialog opens and Plan stays behind it

#### Scenario: Saving on the way to another stage
- **WHEN** the organizer has edited the skeleton, chooses "Před turnajem", and then "uložit a odejít"
- **THEN** the skeleton is stored and the office console opens

#### Scenario: A stage link with an unsaved piste
- **WHEN** the organizer has added a piste in Setup without saving and chooses "Po turnaji"
- **THEN** the dialog opens, and cancelling it leaves the added piste in place, unsaved

#### Scenario: Signing out with unsaved changes
- **WHEN** the organizer has edited the skeleton without saving and chooses to sign out
- **THEN** the dialog opens, and the organizer is signed out only after saving or discarding

#### Scenario: Nothing unsaved
- **WHEN** the organizer has saved the skeleton and chooses the logo
- **THEN** the home screen opens without a question

### Requirement: Floor prints are set in the tournament's print face
Every PDF the floor prints SHALL be set in the tournament's print face, as `roster-print` decides
it (The print face follows the tournament's owner). The floor SHALL have no rule or setting of its
own for the face.

A print SHALL state the same things in either face, and every limit on its pages SHALL hold in
both. The output SHALL NOT depend on fonts installed on the host.

**Digits.** All digits SHALL be equally wide in either face, so that numbers standing under one
another line up.

#### Scenario: A house tournament's pool sheets
- **WHEN** the tournament's owner is listed in `house_font_owners` and the organizer follows "Vytisknout skupiny"
- **THEN** the list for the wall and every pool's sheet are set in GFS Neohellenic

#### Scenario: Another organizer's prints
- **WHEN** the tournament's owner is not listed and the organizer prints a pool's sheet, the bracket, an official's rozpis, a piste's sheet and the final standing
- **THEN** all five are set in Crimson Pro

#### Scenario: Floor and office agree
- **WHEN** the organizer prints Sabre's roster in the office console and Sabre's pool sheets on the floor
- **THEN** both are set in the same face

#### Scenario: A helper prints for a house tournament
- **WHEN** a team member who is not listed prints a pool's sheet of a tournament whose owner is
- **THEN** the sheet is set in GFS Neohellenic

#### Scenario: Numbers line up in Crimson Pro
- **WHEN** a pool's sheet with bouts 10 to 15 is printed for a tournament whose owner is not listed
- **THEN** bout numbers 10 and 11 are equally wide, and their digits stand under one another

#### Scenario: A pool of eight in either face
- **WHEN** a pool of eight fencers with long names is printed, once for a house tournament and once for another
- **THEN** each sheet fits one A4 page

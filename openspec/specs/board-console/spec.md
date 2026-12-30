# board-console Specification

## Purpose
Define Board, the results console a tournament has after the day: its address, the stage control that leads between Office and Board, its rail of tabs and operations panel, who may open it, and which tournaments have it.

## Requirements

### Requirement: The results board has a console of its own
A tournament with at least one discipline SHALL have a results console, Board, at
`/organizer/:slug/board/:tab`, beside the office console; a tab that works on one
discipline names it as a further segment, `/organizer/:slug/board/:tab/:discipline`.

**Who may open it.** Whoever may open the office console may open Board: the
tournament's owner and its team (`user-roles`). Everyone else SHALL be refused as the
office console refuses them.

**What has no Board.** A discipline-less event has no Board. Its Board address SHALL end
at the not-found screen (`routing`).

**Board stands alone.** Board SHALL be usable on a tournament whose office holds no
registration, as where registration ran elsewhere (`external-registration`).

**Addresses.** Every Board address SHALL be built from `boardPath` in `routes.ts`.

#### Scenario: An organizer opens Board
- **WHEN** a team member opens `/organizer/cup/board` on a tournament with disciplines
- **THEN** Board opens on its default tab

#### Scenario: An event has no Board
- **WHEN** someone opens the Board address of a discipline-less event
- **THEN** the not-found screen is shown

#### Scenario: A stranger is refused
- **WHEN** a signed-in fencer outside the tournament's team opens a Board address
- **THEN** they are refused as at the office console

#### Scenario: Board without registrations
- **WHEN** an organizer whose tournament took registrations elsewhere opens Board
- **THEN** Board opens and offers every tab, with the office roster stated as empty where it would be taken

### Requirement: The stage control leads between the modules
The header's stage control names "Před turnajem", "Turnaj" and "Po turnaji" ("Před akcí",
"Akce", "Po akci" on an event). In every console it SHALL work as follows:
- "Před turnajem" SHALL be a link to the office console, and is current there.
- "Po turnaji" SHALL be a link to Board where Board exists, and is current there.
- "Turnaj" SHALL be a link to the floor console where the floor exists (`floor-console`), and is current there.

On a discipline-less event, "Akce" and "Po akci" SHALL stay disabled.

#### Scenario: From the office to Board
- **WHEN** an organizer in the office console of a tournament with disciplines selects "Po turnaji"
- **THEN** Board opens on its default tab, and "Po turnaji" is marked current

#### Scenario: Back to the office
- **WHEN** the organizer in Board selects "Před turnajem"
- **THEN** the office console opens

#### Scenario: An event's stage stays disabled
- **WHEN** an organizer opens the office console of a discipline-less event
- **THEN** "Akce" and "Po akci" are shown and cannot be selected

### Requirement: Three tabs in a rail of icons
Board SHALL keep the office console's top bar across the full width. Below it, its tabs
SHALL be a narrow rail of outline icons down the left edge, in this order:

| Tab | Label |
|---|---|
| `sources` | Zdroje |
| `people` | Osoby |
| `standing` | Pořadí |

**What a rail tab is.**
- A tab's name SHALL appear as a hint on hover and on keyboard focus, and SHALL be its
  accessible name. It is not drawn beside the icon.
- The current tab SHALL be marked with design-system tokens and never by colour alone.
- The rail is a vertical tab list: the up and down arrows move between tabs.
- Each tab is a touch target of the size `responsive-layout` requires.
- The rail SHALL stay on narrow screens, with the same tabs.

**The default tab.** An address naming no tab, or a tab that does not exist, SHALL
resolve to `standing`.

**The discipline strip.** `standing` SHALL choose its discipline by a strip of
discipline tabs at the head of the work. The chosen discipline SHALL be kept when the
organizer leaves the tab and comes back.

#### Scenario: The rail's order
- **WHEN** the organizer opens Board
- **THEN** the rail offers Zdroje, Osoby and Pořadí in that order, with Pořadí current

#### Scenario: A name on hover only
- **WHEN** the pointer rests on the rail's second icon
- **THEN** a hint reads "Osoby", and no tab name is drawn while nothing is hovered or focused

#### Scenario: An unknown tab
- **WHEN** the organizer opens `/organizer/cup/board/nonsense`
- **THEN** Board lands on Pořadí

### Requirement: A tab's operations stand in a panel on the right
Beside the work, Board SHALL draw an operations panel for the current tab, built as the
office console's rail is. Its title reads "Operace · <tab label>".

| Tab | Its operations panel |
|---|---|
| `sources` | taking the office roster; uploading a table; uploading a Fencing Time file; each for the discipline chosen |
| `standing` | publishing or withdrawing the discipline; printing its results to PDF or PNG (`results-print`); downloading all disciplines' results as XLSX or JSON (`results-data-export`); adding a fencer by hand; dropping the hand order |
| `people` | the journal of Board's rules |

An action on one row SHALL stay in that row: moving it up or down, sharing a place,
unplacing it, picking it into the standing, and correcting a person's cell.

On a narrow screen the panel SHALL open as a drawer with its own close control.

#### Scenario: Publishing stands in the panel
- **WHEN** the organizer opens Pořadí at Longsword
- **THEN** the panel titled "Operace · Pořadí" holds the publish action for Longsword

#### Scenario: Printing stands beside publishing
- **WHEN** the organizer opens Pořadí at Longsword
- **THEN** the panel holds Longsword's export card, with PDF, PNG and the English tick, below the publish card, and in the same card XLSX and JSON for all disciplines

#### Scenario: A row's action stays in the row
- **WHEN** the organizer moves a fencer one place up
- **THEN** the control used sits in that fencer's row, not in the panel

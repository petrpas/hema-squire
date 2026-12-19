## MODIFIED Requirements

### Requirement: Tournament detail — page shell
The tournament detail page SHALL carry a header holding the tournament's display name, a tab control, and a close control, in that order across the header.

Below 768px that header SHALL be laid out on two rows instead: the display name on its own row with the close control at its right, and the tab control below it as one full-width scrolling band. The close control SHALL remain level with the display name.

The tab control SHALL offer a `Tournament` tab, always present, holding the information screen, and after it an `Entrants` tab, always present on a published tournament, holding the tournament's rosters (`public-entrants`). It SHALL offer a `Results` tab ("Výsledky") after these once any of the tournament's disciplines has published results (`board-publication`), standing where the registration tab stands. It SHALL offer a registration tab after these whenever the account holds a registration for that tournament or registration is available to it: labelled `Registered` when a registration is held — active, substituted, or cancelled — and `Register` when none is held and registration is available. When neither condition holds and no results are published, the tab control SHALL offer the `Tournament` and `Entrants` tabs alone, and the reason registration is unavailable SHALL be stated on the information screen as it is today.

The tab control SHALL offer a further tab, `Teams`, exactly when the account holds an active registration for that tournament carrying at least one team and the tournament has not yet been held. It SHALL NOT be offered to an account with no registration, with a cancelled or expired registration, or with a registration holding no team, nor on a tournament dated before today, whose rosters are no longer editable. It SHALL stand last in the tab control, after the registration tab. WHEN the `Teams` tab is offered, the registration tab reads `Registered`, since a team is held only through a held registration.

The page SHALL open on the `Tournament` tab from every entry point, including a URL followed directly, except the Entrants and Results addresses (`routing`), which SHALL open on their tab at the discipline they name, or at the first discipline where they name none. The `Entrants` and `Results` tabs and each discipline within them SHALL be links to their own addresses, so that a roster or a standing can be linked to and Back returns from it. Leaving either tab for another tab SHALL return the URL to the tournament's own address. No other tab SHALL be carried in the URL, and selecting one SHALL NOT push a browser history entry. WHEN a tab in the control ceases to be offered while it is selected, the page SHALL fall back to the `Tournament` tab rather than show a tab that no longer exists.

Amending an existing registration SHALL open the amendment form on the `Registered` tab, in place of the registration it amends, and SHALL return to that registration when it is submitted or abandoned. No further tab SHALL be introduced for it, and leaving the `Registered` tab — for the `Tournament` tab or the `Teams` tab alike — SHALL abandon an amendment in progress as it does today.

The close control SHALL return to the list the page was opened from — the Fencer Home list whose filter tab was selected when the tournament was opened — and SHALL replace the page's back links: no "back to tournaments" link and no "back to information" link SHALL be rendered. WHEN the page was reached by URL rather than from a list, the close control SHALL lead to Fencer Home on its default Open tab. The close control SHALL carry an accessible name naming the action, so it is not announced as an unlabelled glyph.

The page body SHALL scroll to its end whenever its content is taller than the space available, on every tab. No part of the content SHALL be reachable only by resizing the window.

Sections on any tab SHALL be separated from one another by vertical space, so that no two bordered sections share or abut an edge.

The tournament's logo, where set, SHALL be presented at twice the size it is given on a list card and without a frame around it.

Organizer-authored prose on any tab SHALL wrap rather than overflow its column, including an unbroken string such as a bare URL, at every viewport width.

#### Scenario: Detail opens on the tournament tab
- **WHEN** a fencer opens a tournament from Fencer Home
- **THEN** the page shows the tournament name, a tab control resting on `Tournament` with `Entrants` beside it, and a close control, with the information screen below

#### Scenario: Detail header on a narrow phone
- **WHEN** a fencer opens a tournament on a 390px-wide viewport
- **THEN** the tournament name occupies its own row with the close control at its right, the tab control sits below it as a full-width scrolling band, and the page does not scroll sideways

#### Scenario: Register tab offered while registration is available
- **WHEN** a fencer without a registration opens a tournament whose registration is open and has an open slot
- **THEN** the tab control offers `Tournament`, `Entrants` and `Register`, and selecting `Register` shows the registration form in place

#### Scenario: Tab reads Registered once a registration is held
- **WHEN** a fencer holding a reservation opens the same tournament
- **THEN** the second tab reads `Registered` and holds the registration, its state, and its actions

#### Scenario: Teams tab offered for a registration holding a team
- **WHEN** a fencer holding a reservation that includes one team opens the tournament
- **THEN** the tab control offers `Tournament`, `Entrants`, `Registered`, and `Teams` in that order, and selecting `Teams` shows that team's roster editor

#### Scenario: Teams tab withheld from an individual registration
- **WHEN** a fencer holding a registration for individual disciplines only opens the tournament
- **THEN** the tab control offers `Tournament`, `Entrants` and `Registered` alone, with no `Teams` tab

#### Scenario: Teams tab withdrawn when the last team is dropped
- **WHEN** a fencer standing on the `Teams` tab amends their registration to remove its only team
- **THEN** the `Teams` tab is no longer offered and the page falls back to the `Tournament` tab

#### Scenario: Single tab when registration is impossible
- **WHEN** a fencer without a registration opens a tournament whose registration has closed
- **THEN** only the `Tournament` and `Entrants` tabs are offered and the information screen states that registration is closed

#### Scenario: Past tournament with a registration
- **WHEN** a fencer opens a past tournament from the Past tab where they held a paid registration
- **THEN** the `Registered` tab holds the read-only summary, and no register, payment, or cancel action is offered on either tab

#### Scenario: Teams tab withheld on a past tournament
- **WHEN** a fencer opens a tournament dated before today where they held a registration carrying a team
- **THEN** no `Teams` tab is offered, and the team and its members remain readable on the read-only summary

#### Scenario: Returning to the information screen
- **WHEN** the fencer is on the `Entrants`, `Register`, `Registered`, or `Teams` tab
- **THEN** the `Tournament` tab returns them to the information screen without leaving the page

#### Scenario: Amending stays on the registered tab
- **WHEN** a fencer holding a reservation starts an amendment
- **THEN** the amendment form opens on the `Registered` tab, the tab control shows the same tabs as before, and submitting returns to the amended registration on that same tab

#### Scenario: Closing the page
- **WHEN** the fencer activates the close control
- **THEN** they return to the list the detail was opened from, on that list's filter tab

#### Scenario: Closing a page reached by link
- **WHEN** a fencer who followed a `/t/<slug>` link activates the close control
- **THEN** Fencer Home is shown on the Open tab

#### Scenario: Long tournament read to the end
- **WHEN** a fencer opens a tournament whose information is taller than the window
- **THEN** the page scrolls and the last section is reachable

#### Scenario: Sections stand apart
- **WHEN** the information screen renders the header, disciplines, discounts, and other-actions sections
- **THEN** vertical space separates each from the next, with no two section borders touching

#### Scenario: A bare URL in the organizer's description
- **WHEN** an organizer's description contains a long URL with no spaces and the page renders at 360px
- **THEN** the URL wraps within the column and the page does not scroll sideways

#### Scenario: The Entrants address opens its tab
- **WHEN** a visitor follows a link to `/t/spring-open-2026/entrants/sabre-open`
- **THEN** the detail page opens on the `Entrants` tab showing the Sabre Open roster

#### Scenario: Leaving the Entrants tab
- **WHEN** a visitor on `/t/spring-open-2026/entrants/sabre-open` selects the `Tournament` tab
- **THEN** the information screen is shown and the address bar reads `/t/spring-open-2026`

#### Scenario: Other tabs stay unaddressed
- **WHEN** a fencer selects the `Register` tab
- **THEN** the address bar is left as it was and no history entry is pushed

#### Scenario: Results stand where registration stood
- **WHEN** a fencer who held a registration opens a held tournament with Longsword's results published
- **THEN** the tab control offers `Tournament`, `Entrants`, `Results` and `Registered` in that order, resting on `Tournament`

#### Scenario: No results tab before publication
- **WHEN** a visitor opens a held tournament with no published results
- **THEN** the tab control offers `Tournament` and `Entrants` alone

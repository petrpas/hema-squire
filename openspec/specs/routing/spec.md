# routing Specification

## Purpose
Address every screen of the application by URL, so that navigation, back/forward,
refresh, deep links, and unauthenticated visits all behave the way a normal web
application does.
## Requirements
### Requirement: Every screen has a URL
The application SHALL address each of its screens by a URL, and the browser's address bar
SHALL always name the screen on display. The scheme SHALL be:

| path | screen | credential |
| --- | --- | --- |
| `/` | the tournament list, on its default tab | public |
| `/?tab=announced` \| `open` \| `past` | the tournament list on that filter tab | public |
| `/?tab=mine` | the tournament list on the Mine tab | required |
| `/t/:slug` | the tournament's fencer-facing detail page | public |
| `/t/:slug/entrants` | that page on its Entrants tab, at the first discipline | public |
| `/t/:slug/entrants/:discipline` | that page on its Entrants tab, at that discipline's roster | public |
| `/t/:slug/entrants/events/:item` | that page on its Entrants tab, at that side event's roster | public |
| `/t/:slug/results` | that page on its Výsledky tab, at the first published discipline | public |
| `/t/:slug/results/:discipline` | that page on its Výsledky tab, at that discipline's standing | public |
| `/t/:slug/manage#<key>` | that page on its registration tab, managing the guest registration the key names | the key |
| `/verify#<key>` | finishing a signup: the account is created and the fencer signed in | the key |
| `/organizer` | the tournament picker | required |
| `/organizer/:slug/console` | that tournament's console, Load phase | required |
| `/organizer/:slug/console/:phase` | that tournament's console on that phase | required |
| `/organizer/:slug/board` | that tournament's Board, on its default tab | required |
| `/organizer/:slug/board/:tab` | that tournament's Board on that tab | required |
| `/organizer/:slug/board/:tab/:discipline` | that tournament's Board on that tab, on that discipline | required |
| `/admin` | the admin panel | required |
| `/profile` | the profile page | required |

Navigating to a screen SHALL change the URL, and entering a URL SHALL open that screen, in
both directions and for every row of the table. No screen SHALL be reachable only through
in-memory state.

A row marked public SHALL render for a visitor holding no credential. A row marked required
SHALL present the sign-in screen instead, per `Unauthenticated visits keep their destination`.
A row marked with the key SHALL render for a visitor holding no credential. Its key SHALL be
carried in the fragment, which the browser does not send to the server and does not pass on
in a referrer, and SHALL be presented to the API by the page. A key that is not accepted
SHALL produce the row's own statement that the link is no longer valid, never the sign-in
screen and never the not-found screen.

#### Scenario: Address bar follows navigation
- **WHEN** an organizer moves from the tournament list to the picker and opens a tournament's console
- **THEN** the address bar reads `/`, then `/organizer`, then `/organizer/<slug>/console/setup` or the phase opened, without the page being reloaded

#### Scenario: URL opens the screen
- **WHEN** a logged-in fencer types `/t/spring-open-2026` into a fresh tab
- **THEN** the tournament detail page for `spring-open-2026` opens directly, with no intermediate landing on the tournament list

#### Scenario: Public URL opens without a credential
- **WHEN** a visitor holding no credential types `/t/spring-open-2026` into a fresh tab
- **THEN** that tournament's detail page opens, and the sign-in screen is not shown

#### Scenario: Console short URL keeps working
- **WHEN** a logged-in organizer opens `/organizer/spring-open-2026/console`
- **THEN** the console opens on the Load phase and the URL is left as typed

#### Scenario: A roster's address
- **WHEN** a visitor holding no credential types `/t/spring-open-2026/entrants/sabre-open` into a fresh tab
- **THEN** that tournament's detail page opens on its Entrants tab at the Sabre Open roster, and the sign-in screen is not shown

#### Scenario: An unknown discipline
- **WHEN** a visitor opens `/t/spring-open-2026/entrants/no-such-discipline`
- **THEN** the not-found screen is shown

#### Scenario: A manage link survives a refresh
- **WHEN** a guest on `/t/spring-open-2026/manage#<key>` refreshes the page
- **THEN** the same registration is shown again, and the key never appeared in a request line the server received

#### Scenario: A verification link opened on another device
- **WHEN** a fencer who signed up on a laptop opens the verification link on a phone
- **THEN** the account is created and the phone is signed in, landing where the signup was started from

#### Scenario: A standing's address
- **WHEN** a visitor holding no credential types `/t/spring-open-2026/results/sabre-open` into a fresh tab
- **THEN** that tournament's detail page opens on its Výsledky tab at the Sabre Open standing

#### Scenario: An unpublished standing's address
- **WHEN** a visitor opens `/t/spring-open-2026/results/sabre-open` while Sabre Open's results are not published
- **THEN** the not-found screen is shown

#### Scenario: Board's address
- **WHEN** a logged-in organizer opens `/organizer/spring-open-2026/board/people`
- **THEN** Board opens on its Osoby tab

### Requirement: Back, forward, and refresh
Screen-to-screen transitions SHALL push browser history entries, so that Back returns to the
previously displayed screen and Forward returns to the one left. Selecting a Fencer Home
filter tab and switching a console phase SHALL each push an entry, because both are named by
the URL. State that the URL does not name — the tournament detail's `Tournament`/`Register`
tabs, the Setup section tabs, the Setup preview tabs, open dialogs, and in-progress sheet
edits — SHALL NOT push entries.

Reloading the page SHALL redisplay the same screen with the same URL-borne state: the same
tournament, the same filter tab, the same console phase.

Navigation the user did not step into — logging out, and being shown Login for a route they
requested — SHALL replace the current entry rather than push one, so that Back never returns
to a screen the user was moved off.

#### Scenario: Back returns to the previous screen
- **WHEN** a fencer opens a tournament from Fencer Home and presses Back
- **THEN** Fencer Home is shown again, on the filter tab the tournament was opened from, and the application is not left

#### Scenario: Back steps between console phases
- **WHEN** an organizer opens the console on Load, switches to Matching on HR, then to Payments, and presses Back twice
- **THEN** the console shows Matching on HR, then Load, each time reading the phase from the URL

#### Scenario: Refresh preserves the screen
- **WHEN** the browser is refreshed on `/organizer/spring-open-2026/console/payments`
- **THEN** the Payments phase of that tournament's console is shown again after the reload

#### Scenario: Refresh preserves the filter tab
- **WHEN** a fencer selects the Mine tab and refreshes the page
- **THEN** the address bar reads `/?tab=mine` and the Mine tab is shown again

#### Scenario: Within-screen state creates no history
- **WHEN** a fencer opens a tournament detail, switches to its `Register` tab, and presses Back
- **THEN** Fencer Home is shown — Back leaves the detail rather than returning to its `Tournament` tab

#### Scenario: Back after logout does not re-enter
- **WHEN** an organizer logs out from the console and presses Back
- **THEN** they are not returned to the console

### Requirement: Deep links resolve their own data
A screen addressed by URL SHALL obtain everything it needs from that URL and the API, without
depending on data handed to it by the screen a user would otherwise have come from. While a
screen is resolving its data it SHALL show the design system's loading treatment — static
text, never a spinner or animated progress indicator.

#### Scenario: Console resolves its tournament from the slug
- **WHEN** an organizer opens `/organizer/spring-open-2026/console/matching` without having visited the picker
- **THEN** the console fetches that tournament itself, shows the loading text while it does, and then renders the Matching on HR phase

#### Scenario: Detail resolves its tournament from the slug
- **WHEN** a fencer opens `/t/spring-open-2026` directly
- **THEN** the tournament detail page renders that tournament, on its `Tournament` tab

### Requirement: Unauthenticated visits keep their destination
An unauthenticated visit to a route that requires a credential SHALL present the Login screen
while leaving the requested URL in the address bar, and on successful authentication SHALL
show the originally requested screen — path, tournament slug, console phase, and query string
alike. Logging in SHALL NOT leave a history entry that Back would return to afterwards.
Logging out SHALL return to `/`, which is public and therefore still renders.

An unauthenticated visit to a public route SHALL NOT present the Login screen. The tournament
list and a tournament's detail are readable without an account (`public-browsing`); gating
them would be the thing this rule exists to prevent.

A stored credential that the server rejects SHALL be treated as an unauthenticated visit
rather than as an authenticated one. WHEN the request that establishes the session is
answered with 401, the stored credential SHALL be discarded. On a route requiring a
credential the Login screen SHALL then be presented — at the URL the visitor is on, so an
expired session costs them the session and not their destination as well. On a public route
the screen SHALL be shown in its anonymous form instead, since the visitor can still read it.

Any other failure of that request — a lost network, a name-resolution failure, a server
error — SHALL NOT discard the credential and SHALL NOT sign the visitor out. Those failures
resolve themselves, and ending a session over one loses the visitor's place for a reason
that was never about their credential.

The gate SHALL NOT present an authenticated shell on the strength of a stored credential
alone. A shell rendered with an empty identity and empty lists, because the credential
behind it was rejected, is indistinguishable from a broken application and does not tell
the visitor they need to sign in.

#### Scenario: Deep link survives login
- **WHEN** a logged-out visitor follows `/organizer/spring-open-2026/console/payments`
- **THEN** Login is shown, and after they authenticate the Payments phase of that tournament's console is displayed

#### Scenario: Query string survives login
- **WHEN** a logged-out visitor follows `/?tab=mine`
- **THEN** Login is shown, and after they authenticate the tournament list opens on the Mine tab

#### Scenario: Public deep link is not gated
- **WHEN** a logged-out visitor follows `/?tab=past`
- **THEN** the Past list is shown and Login is not

#### Scenario: Back after login does not return to Login
- **WHEN** a visitor authenticates from a deep link and presses Back
- **THEN** the Login screen is not shown again

#### Scenario: Logout returns home
- **WHEN** an authenticated user logs out from any screen
- **THEN** the tournament list is shown at `/`, in its anonymous form

#### Scenario: Expired credential on returning to the app
- **WHEN** a fencer reopens a tab on `/profile` holding a credential the server no longer accepts, and the session request is answered with 401
- **THEN** the credential is discarded and Login is shown, rather than a signed-in shell with an empty identity

#### Scenario: Expired credential keeps the destination
- **WHEN** that fencer was on `/t/spring-open-2026` when the credential was rejected
- **THEN** the tournament's detail is shown in its anonymous form at the same URL, offering sign-in, rather than a signed-in shell with a blank identity

#### Scenario: Offline visitor is not signed out
- **WHEN** the session request fails because the device has no network
- **THEN** the stored credential is kept and the visitor is not returned to Login

### Requirement: Unknown URLs end at a not-found screen
A URL that names no screen SHALL render a not-found screen carrying the page's title, one
line of prose explaining that the address leads nowhere, and a link home. A tournament slug
that does not exist, or that the account may not open, SHALL render the same screen rather
than an empty or partly rendered one, and SHALL be indistinguishable from a slug that does
not exist, so that the URL discloses nothing about which tournaments exist. A console phase
segment outside the known phases SHALL render the not-found screen rather than falling back
to a default phase.

The not-found screen SHALL obey the design prohibitions: no emoji, no exclamation marks, no
default-blue link, sentence case throughout.

#### Scenario: Nonsense path
- **WHEN** a logged-in fencer opens `/nonsense`
- **THEN** the not-found screen is shown with a link back to Fencer Home

#### Scenario: Unknown tournament slug
- **WHEN** a fencer opens `/t/no-such-tournament`
- **THEN** the not-found screen is shown, not a blank detail page

#### Scenario: Tournament the account may not open
- **WHEN** an organizer opens `/organizer/<slug>/console` for a tournament they have no access to
- **THEN** the not-found screen is shown, worded identically to the unknown-slug case

#### Scenario: Unknown console phase
- **WHEN** an organizer opens `/organizer/spring-open-2026/console/invoicing`
- **THEN** the not-found screen is shown rather than the Load phase

### Requirement: The application's name leads to its front page
The Hema Squire name in the top bar SHALL link to the tournament list, from every screen that
carries a top bar, the console included. It is the one fixed landmark on the page and SHALL
mean the same thing everywhere: the console's name used to lead to the tournament picker
instead, which made the landmark's destination depend on which screen it was read from.

#### Scenario: The name on the console
- **WHEN** an organizer activates the Hema Squire name in the console's top bar
- **THEN** the tournament list opens, not the picker

#### Scenario: The name on a public screen
- **WHEN** a visitor with no account activates the Hema Squire name
- **THEN** the tournament list opens, as it does for a signed-in account

### Requirement: Navigation targets are links
A control whose whole purpose is to open another screen — a tournament card on Fencer Home, a
row in the tournament picker, a Fencer Home filter tab, and each account-menu destination —
SHALL be a link carrying its target URL, so that middle-click and modifier-click open it in a
new tab and the browser offers to copy its address. Such links SHALL keep the visual
treatment of the control they replace and SHALL NOT be rendered in the browser's default link
colour or with a default underline.

Controls that act on the current screen rather than opening another — the console's phase
tabs, dialog buttons, form submissions — MAY remain buttons.

#### Scenario: Middle-click opens a tournament in a new tab
- **WHEN** a fencer middle-clicks a tournament card on Fencer Home
- **THEN** that tournament's detail page opens in a new browser tab at `/t/<slug>`

#### Scenario: Copy link address
- **WHEN** a fencer opens the context menu on a tournament card
- **THEN** the browser offers to copy the link address, and the copied address is the tournament's `/t/<slug>` URL

#### Scenario: Links keep their appearance
- **WHEN** the tournament cards, filter tabs and picker rows render as links
- **THEN** they look exactly as they did as buttons, with no default-blue text and no default underline

### Requirement: The not-found screen wears the night skin
The not-found screen SHALL render in the night skin (`design-system`, Skins), whichever URL led to it — a public one, an unknown slug, or a console URL the account may not open — so that it reads the same in every case and discloses nothing by its appearance about which kind of address it was.

#### Scenario: Unknown public address
- **WHEN** a visitor opens `/nonsense`
- **THEN** the not-found screen renders night

#### Scenario: Refused console address
- **WHEN** an organizer opens a console URL for a tournament they have no access to
- **THEN** the not-found screen renders night, identical in appearance to the unknown-slug case


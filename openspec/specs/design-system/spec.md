# design-system Specification

## Purpose
Define the Bureau 1952 visual design system for Squire UI: a single CSS token source, typography conventions, ledger table behavior, form conventions, button hierarchy, tags/stamps, modal and payment-slip framing, icon usage, an accessibility baseline, a bounded personality "wink budget", a global list of prohibited patterns, and the narrow admission of a live text figure — so all screens read as one coherent, restrained, paper-ledger-inspired system.

## Requirements

### Requirement: Single token source
All color, font, and geometry values used by Squire UI SHALL come from CSS custom properties defined once in `tokens.css`. No component SHALL hardcode a literal hex value or a font-family other than `--font-ui`, `--font-data`, or `--font-doc`.

#### Scenario: New component styling
- **WHEN** a screen or component needs a color, font, or radius
- **THEN** it references a `var(--...)` from `tokens.css` and never a literal hex code or inline font name

#### Scenario: Auditing for stray values
- **WHEN** the codebase is searched for hex color literals outside `tokens.css`
- **THEN** none are found in any `.tsx` or `.css` file

### Requirement: Typography conventions
Body text SHALL use `--font-ui` at `--body-size`/1.5 in `--ink`, weight 400 or 500 only; `--body-size` is 14px in the day skin and 15px in the night skin. Form controls — `input`, `select` and `textarea` — SHALL draw their size from a single `--field-size` token: 14px by default, and 16px where the pointing device is coarse. Table headers and field labels SHALL be 10.5–11px uppercase with `letter-spacing: 0.12em`, weight 500, color `--ink-faded`. Data values (IDs, amounts, VS, revision numbers) SHALL use `--font-data` with `font-variant-numeric: tabular-nums` where numeric. Document titles (tournament name, form title) SHALL use `--font-display` at `--weight-display` (see `Display headings read the display tokens`) and appear nowhere else; in the day skin they are 19–22px, and in the night skin they MAY run from 20px to 30px where the fencer screens set them as the page's headline.

The 16px narrow-viewport size is deliberate and SHALL NOT be reverted. A mobile browser zooms the viewport when a control smaller than 16px takes focus and does not zoom back out, which pushes the rest of a form off-screen; the alternative countermeasure, suppressing user scaling in the viewport meta, is an accessibility regression and is prohibited.

The token SHALL be redefined in exactly one place — the token file, under one media block — and call sites SHALL read the token rather than carry media queries of their own, so that at any given width one value governs every control and no component can disagree with another.

A control whose size is inherited from the density of a data table it sits in — the console sheet's editable cell — is exempt, since it is edited with a pointer on a desktop instrument and raising it would change every row's height.

#### Scenario: Rendering a table header
- **WHEN** a ledger table is rendered
- **THEN** its header labels are uppercase, 10.5–11px, `--ink-faded`, with `letter-spacing: 0.12em`

#### Scenario: Rendering a monetary amount
- **WHEN** an amount is displayed in a table or payment slip
- **THEN** it uses `--font-data`, tabular numerals, is right-aligned, and shows currency after the number (e.g. "1 200 Kč")

#### Scenario: Rendering a form control on a touch device
- **WHEN** a text input, select, or textarea is rendered on a device whose pointer is coarse
- **THEN** it is 16px from the `--field-size` token, while the body text around it stays at `--body-size`

#### Scenario: Rendering a form control under a mouse
- **WHEN** the same control is rendered on a machine driven by a fine pointer, at any window width
- **THEN** it is 14px, and the sheet's own density is unchanged

#### Scenario: Auditing a form against the body-text rule
- **WHEN** an audit finds form controls set larger than the body text on a touch device
- **THEN** the difference is the recorded 16px control size, not drift, and is left in place

#### Scenario: Body text in the night skin
- **WHEN** a paragraph is rendered on a public screen
- **THEN** it is 15px, while the same paragraph on an organizer screen is 14px

### Requirement: Ledger table behavior
Tables SHALL have no zebra stripes. Rows are separated by a 1px `--hairline` rule; the header is underlined by a 2px `--rule-strong` rule. Row hover SHALL only change `background` to `--paper-shade`, no other hover effect. The first column SHALL show a zero-padded ordinal (`001, 002…`) in `--font-data`, colored `--ink-faded`. The table footer SHALL show a left-aligned summary and right-aligned metadata in `--font-data`. A column that states a number — the row's ordinal, an identifier, a variable symbol, an amount, a rating, a rank, a numeric field — SHALL state it right-aligned; a column of words or dates SHALL be left-aligned.

#### Scenario: Hovering a table row
- **WHEN** a user hovers over a ledger row
- **THEN** only its background changes to `--paper-shade`; no shadow, border, or transform is applied

#### Scenario: Rendering rows
- **WHEN** a ledger table with multiple rows is rendered
- **THEN** no row has an alternating background color, and each row is separated from the next only by a 1px `--hairline` rule

### Requirement: Form (tiskopis) conventions
Forms SHALL number their sections with Roman numerals ("I.", "II.", …). Every labeled field, in panels and in modal dialogs alike, SHALL place its label above the control, styled per the typography conventions (10.5–11px uppercase, `letter-spacing: 0.12em`, weight 500, `--ink-faded`), with the control occupying the full width of its container. Inputs SHALL have a transparent background with a bottom rule only (`1px solid var(--ink)`), switching to a 2px `--stamp` bottom rule on focus, and no full-perimeter frame. Multiline text areas SHALL follow the same treatment and SHALL resize vertically only. Select and checkbox inputs SHALL use a full `1px solid var(--hairline)` frame on `--paper-raised` with 2px radius. Field error messages SHALL be `--stamp`-colored, 12px, placed below the field, stating what happened and what to do, with no exclamation marks.

A field carrying an error SHALL mark itself with a `1px solid var(--stamp)` bottom rule, thickening to 2px on focus exactly as a valid field does, and SHALL carry `aria-invalid` with its message associated by `aria-describedby`. No other visual treatment SHALL signal invalidity: no browser default outline, no glow, no background fill, no icon, no animation. Numeric fields SHALL be rendered as text controls with a numeric input mode rather than native number inputs, so no separator a user types is discarded by the browser and no spinner appears.

When a save is blocked because fields need attention, the save control SHALL state so plainly — what is wrong and how many fields — in the same 12px `--stamp` text as a field error, with no exclamation mark, and the statement SHALL move focus to the first invalid field when activated.

#### Scenario: Focusing a text input
- **WHEN** a user focuses a form text input
- **THEN** its bottom rule becomes `2px solid var(--stamp)` and no other frame or outline appears around it

#### Scenario: Validation failure
- **WHEN** a field fails validation (e.g. an invalid variable symbol)
- **THEN** an error message appears below the field in `--stamp`, 12px, describing the problem and the fix, without an exclamation mark

#### Scenario: Marking the invalid field itself
- **WHEN** a field is showing an error message
- **THEN** its bottom rule is `--stamp`-colored, it reports `aria-invalid`, its message is reachable through `aria-describedby`, and no outline, glow, fill or icon is added

#### Scenario: A numeric field
- **WHEN** a form presents a field that accepts only numbers
- **THEN** it is a text control with a numeric input mode, showing no spinner and accepting a typed decimal comma or point without discarding it

#### Scenario: A blocked save
- **WHEN** a save is attempted while fields in that section are invalid
- **THEN** the save control states how many fields need attention in 12px `--stamp` text without an exclamation mark, and activating that statement focuses the first invalid field

#### Scenario: Field inside a modal dialog
- **WHEN** a form field is rendered inside a modal dialog
- **THEN** its label sits above the control in the uppercase label style and the control spans the dialog's content width, identical to the same field rendered in a panel

#### Scenario: Multiline field
- **WHEN** a form presents a multiline text area
- **THEN** it carries the same label-above, transparent, bottom-ruled treatment as single-line inputs and can be resized vertically but not horizontally

### Requirement: Field help hints
A form field MAY carry a help hint explaining what belongs in it. The hint SHALL be reached through a marker placed after the field's label, drawn from the outline icon set or as a bordered glyph in `--ink-faded`, never an emoji and never filled. The hint SHALL be revealed on pointer hover **and** on keyboard focus of the marker, and SHALL be rendered as a static box on `--paper-raised` with a `1px solid var(--ink)` border and 2px radius — with no shadow, no blur, no transition, and no entrance animation. The marker SHALL be a focusable control associated with the hint text via `aria-describedby`. Help hints SHALL be reserved for fields whose expected content is not evident from the label; they SHALL NOT replace field labels or error messages.

A revealed hint SHALL be legible in full, above every element it overlaps — including the neighbouring cells of a sticky table header it is opened from, and the rows beneath it. Nothing on the page SHALL paint over an open hint box.

#### Scenario: Revealing a hint by pointer
- **WHEN** a user hovers the help marker next to a field label
- **THEN** the hint text appears in a static bordered box with no shadow and no animation, and disappears when the pointer leaves

#### Scenario: Revealing a hint by keyboard
- **WHEN** a user tabs to the help marker
- **THEN** the same hint box appears and the marker's `aria-describedby` resolves to the hint text

#### Scenario: A self-evident field
- **WHEN** a field's label already states what belongs in it
- **THEN** no help marker is rendered

#### Scenario: Hint opened from a table header
- **WHEN** a user reveals the hint on a column header that has other column headers to its right in the same sticky header row
- **THEN** the whole hint box is readable above those headers, with no part of it hidden behind them

### Requirement: Button hierarchy
Each screen SHALL have at most one primary button (filled `--stamp`, uppercase text, `--paper` text color, `--radius-pill`). Secondary buttons SHALL be outlined (`1px solid var(--ink)`, `--ink` text) at `--radius-pill`. `--radius-pill` is 2px in the day skin, so the console's buttons are unchanged; in the night skin every button is a pill. Tertiary actions SHALL be underlined text with no frame. All button and in-text link labels SHALL be verbs or verb phrases naming the action, never generic labels like "OK" or "Submit", and in-text links SHALL be `--ink` with underline, never the browser default blue.

#### Scenario: Screen with a primary action
- **WHEN** a screen is rendered
- **THEN** at most one button uses the primary (filled `--stamp`) style

#### Scenario: Labeling a submit action
- **WHEN** a registration form's submit button is rendered
- **THEN** its label is a verb phrase describing the action (e.g. "Register fencer"), not "Submit" or "OK"

#### Scenario: A button on each side
- **WHEN** the registration form's submit button is shown on a tournament's public detail and a console save button is shown in Setup
- **THEN** the first is a pill and the second keeps its 2px corners

### Requirement: Destructive actions
An action that ends or rewrites something the user already holds — cancelling a registration, amending one that is already reserved or paid — SHALL be presented as a destructive control: outlined in `--stamp` with `--stamp` text, never filled, so it stays distinct from the screen's single primary button and adds no second saturated color.

A destructive control SHALL ask for confirmation before acting. The confirmation SHALL be the static, unanimated pattern already used for cancellation — a plain statement of the consequence with a pair of controls, one confirming and one abandoning — and SHALL NOT be a browser dialog.

WHERE two or more destructive controls stand together, they SHALL be laid out as one centered row with space between them, so neither reads as the continuation of the other and neither can be hit by aiming at its neighbour.

#### Scenario: A destructive control is drawn
- **WHEN** a screen offers a cancel-registration control
- **THEN** it is outlined in `--stamp` with `--stamp` text, unfilled, and the screen's primary button remains the only filled one

#### Scenario: Confirmation before acting
- **WHEN** a user activates a destructive control
- **THEN** a static confirmation states what will happen and offers confirming and abandoning controls, with no animation and no browser dialog

#### Scenario: Two destructive controls together
- **WHEN** a screen offers both amend and cancel
- **THEN** the two stand in one centered row separated by space

#### Scenario: Abandoning changes nothing
- **WHEN** a user abandons the confirmation
- **THEN** nothing is sent, and the screen returns to the state it was in

### Requirement: Tags and stamps
Category tags SHALL render as a pastel background with its matching `-ink` text color, 11px, 2px radius. The "Paid" stamp SHALL be an outlined (`1.5px solid var(--stamp)`) uppercase 10px label with `letter-spacing: 0.1em` and a rotation between −2° and +2° that is deterministically derived from the registration ID, so the same record renders the same tilt on every render. Pending payments SHALL render as plain `--ink-faded` text with the VS in `--font-data`, never as a badge.

#### Scenario: Rendering a Paid stamp twice for the same registration
- **WHEN** the same registration's "Paid" stamp is rendered on two different page loads
- **THEN** both renders show the identical rotation angle

#### Scenario: Rendering a Paid stamp for two different registrations
- **WHEN** two different registrations both show a "Paid" stamp
- **THEN** their rotation angles are independently derived from each registration's own ID (not necessarily different, but not coordinated)

#### Scenario: Pending registration
- **WHEN** a registration is unpaid and awaiting payment
- **THEN** it shows plain text "pending — VS <number>" with no badge, frame, or background fill

### Requirement: Modal and payment slip framing
Modals SHALL use a double frame (`1px solid var(--ink)` border plus a `1px solid var(--ink)` outline at 3px offset) on `--paper-raised`, with no `box-shadow`, over a backdrop painted in `--scrim`. `--scrim` is `--ink` at 0.35 opacity in the day skin; in the night skin, where `--ink` is light, it SHALL be a dark veil that dims the page rather than lightening it. The SPAYD QR payment block SHALL be framed as a labeled "Payment slip" with the QR on `--qr-paper` and amount/VS in `--font-data`. The QR SHALL show dark modules on a light ground in both skins, its quiet zone included: inverted codes fail in some banking applications. The code is drawn as an opaque image carrying its own light ground and quiet zone; `--qr-paper`, the ground around it, is `--paper-raised` in the day skin and a light plate in the night skin.

#### Scenario: Opening a modal
- **WHEN** any modal dialog opens
- **THEN** it renders with the double-frame border/outline treatment and no box-shadow

#### Scenario: Opening a modal on a public screen
- **WHEN** a modal dialog opens over a night screen
- **THEN** the page behind it is dimmed darker, not veiled in a light color

#### Scenario: Displaying the payment slip
- **WHEN** a registration's payment slip is shown
- **THEN** it is titled "Payment slip", contains the SPAYD QR code, and shows amount and VS in `--font-data`

#### Scenario: The QR on a night screen
- **WHEN** the payment slip is shown on a tournament's detail in the night skin
- **THEN** the QR is dark modules on a light plate that also covers its quiet zone, as it is in the day skin

### Requirement: Icon usage
Icons SHALL be used sparingly, only where a text label would be insufficient, and SHALL come exclusively from a single outline icon set at 1.5px stroke, 16–18px, colored from inherited text color. Filled icon variants and emoji SHALL never be used.

#### Scenario: A screen needing a status indicator
- **WHEN** a UI element could be conveyed by a text label alone
- **THEN** no icon is used

#### Scenario: A screen using an icon
- **WHEN** an icon is used because text alone is insufficient
- **THEN** it is drawn from the single outline icon set at 1.5px stroke, never filled, never emoji

### Requirement: Interaction and accessibility baseline
Every interactive element SHALL show a visible focus ring (`outline: var(--focus); outline-offset: 2px`). Transitions SHALL be limited to `background-color`/`border-color` at up to 120ms, with no transform-based hover effects; this SHALL be disabled entirely when `prefers-reduced-motion` is set. All text on paper backgrounds SHALL pass WCAG AA contrast, with `--ink-faded` restricted to 11px+ metadata and never used for primary content.

One departure is admitted, and only this one: a confirmation that a momentary action succeeded — the note beside a copied payment field being the case this system has — MAY leave by a transition on `opacity` of up to 400ms. It SHALL appear instantly, with no entrance transition of any kind, and SHALL occupy its space whether or not it is showing, so that its arrival and departure move nothing around it. This is the fade-out the global prohibitions already contemplate when they bar toast entrance animations, stated here so a later audit reads a 400ms opacity transition as sanctioned rather than as drift from the 120ms rule.

A hover rule SHALL additionally be declared by pointer capability or given a resting form, per the `responsive-layout` capability: on a touch screen hover does not exist and is emulated stickily, so a rule left ungated costs the first tap.

#### Scenario: Keyboard navigation
- **WHEN** a user tabs to any interactive element
- **THEN** a visible focus outline appears using `--focus`

#### Scenario: Reduced motion preference
- **WHEN** the user's OS has `prefers-reduced-motion` enabled
- **THEN** the app's 120ms color transitions are disabled, and so is the confirmation fade-out

#### Scenario: Confirming a copied value
- **WHEN** a fencer copies a payment field and the confirmation note appears
- **THEN** it appears at once with no entrance animation, holds, then leaves by fading out, and nothing around it moves as it comes or goes

### Requirement: Wink budget
Personality/microcopy touches SHALL be limited to at most one per screen, drawn only from the four touches registered in the design spec (deterministic Paid-stamp rotation, empty-state microcopy, tiskopis form numbering, document/table footer line with revision number). None SHALL appear on error paths, failed payments, or payment-related emails. Adding a new wink requires amending `squire-design-spec.md` first, not an ad hoc addition in implementation.

#### Scenario: Counting winks on a screen
- **WHEN** any single screen is rendered
- **THEN** at most one of the four registered personality touches is visible on it

#### Scenario: Error state
- **WHEN** a screen is showing a validation error or a failed payment
- **THEN** no wink-budget personality touch is present; copy is strictly matter-of-fact

### Requirement: Global prohibitions
The implementation SHALL NOT use: gradients, `box-shadow`/`text-shadow`, blur, or glow; zebra-striped tables; `border-radius` greater than 2px, EXCEPT through the skin geometry tokens `--radius-card`, `--radius-pill`, `--radius-plate` and `--radius-chip`, which are 2px in the day skin and larger only under `[data-skin="night"]`; pure `#FFF` or `#000`; default browser blue links or blue focus outlines; emoji or filled icons; skeleton shimmer, spinners, or animated progress bars; toast entrance animations; font weight 600+, EXCEPT `--weight-display` on display headings, which is 500 in the day skin and 700 only under `[data-skin="night"]`; Title Case or exclamation marks in system copy; more than one saturated color (`--stamp` is the only one, in either skin); or any hex value outside `tokens.css`, EXCEPT a national flag stating a nationality on the public entrants roster (`public-entrants`) or on the public results (`board-publication`), or naming a country in the nationality picker (`fencer-accounts`), and a flag emoji stating a nationality, or a medal emoji stating a place from 1 to 3, on the Discord results card (`results-previews`).

`--radius` itself stays 2px in both skins: form fields, tags and table cells keep it, and only cards, pills, plates and status chips round. Everything else on this list binds both skins. A small solid dot marking a status beside its words is a mark, not an icon, and is not a filled icon.

A national flag on the public entrants roster, on the public results or in the nationality picker is a picture of a country, not a color of the system: its colors are the country's, it is exempt from the one-saturated-color rule and from the hex rule, and from nothing else. It casts no shadow, rounds no more than `--radius`, and is never an emoji. The carve-out names those three places — the picker being the one the account form and the Profile page share; a flag anywhere else is a second saturated color.

The Discord results card (`results-previews`) is a fourth place, and the one exception to "never an emoji": Discord draws the card, and the only flag it can draw in a card's text is its unicode flag emoji. There a flag SHALL be that emoji, and Russia SHALL be written `rus` rather than drawn, since an emoji cannot be greyscale. The same card SHALL write places 1, 2 and 3 as the medal emoji 🥇, 🥈 and 🥉, the only other emoji it carries. The exception reaches no screen Squire draws itself.

#### Scenario: Auditing any screen against the prohibition list
- **WHEN** any Squire screen is inspected
- **THEN** none of the prohibited patterns (gradients, shadows, zebra stripes, radius > 2px outside the skin geometry tokens, pure white/black, blue links, emoji/filled icons, shimmer/spinners, toast entrance animation, weight 600+ outside `--weight-display`, Title Case, exclamation marks, a second saturated color, hex outside `tokens.css`) are present

#### Scenario: The carve-outs do not reach the day
- **WHEN** an organizer screen is inspected
- **THEN** no element has a radius above 2px and no text is heavier than 500, the skin tokens resolving to their day values

#### Scenario: The carve-outs do not reach a literal
- **WHEN** the stylesheet is searched for a `border-radius` or `font-weight` value
- **THEN** every radius above 2px and every weight above 500 is read through a skin token, never written as a literal

#### Scenario: A flag outside its carve-out
- **WHEN** a screen other than the public entrants roster, the public results, the account form and the Profile page is inspected
- **THEN** no national flag is drawn on it
- **AND** on the account form and the Profile page a flag is drawn only within the nationality picker

#### Scenario: A flag on the public results
- **WHEN** the public Výsledky tab shows a fencer whose nationality is "CZ"
- **THEN** the Czech flag is drawn in its own colors, under the same terms as on the entrants roster

#### Scenario: A flag in the nationality picker
- **WHEN** the nationality picker of the account form is opened
- **THEN** each country is drawn with its flag in its own colors, under the same terms as on the entrants roster, the flag of Russia in greyscale

#### Scenario: A flag on the Discord results card
- **WHEN** the Discord results card lists a fencer whose nationality is "CZ"
- **THEN** the row carries the Czech flag emoji, while no screen Squire draws carries a flag emoji

### Requirement: A live figure is text, not an animation
A figure that changes because the value it states has changed — a countdown to a known moment being the case this system has — SHALL be admitted, and SHALL be drawn as a line of type in the ordinary ink of its context. It is distinct from the animated progress indicators the prohibitions forbid: those move to suggest progress they do not measure, while a live figure only ever states a measured quantity.

Such a figure SHALL NOT be accompanied by a bar, a ring, a track, a fill, a spinner, or any decoration that moves. No CSS animation and no transition SHALL be attached to it or to its container. It SHALL use tabular numerals at a fixed width so that its line neither reflows nor shifts as its digits change — the jitter, not the change of value, is what would read as animation.

A live figure SHALL update no more often than once per second, and SHALL be shown only while its value is worth watching. Where a figure counts towards a moment, it SHALL stop at that moment rather than continue past it, and SHALL never present a negative quantity.

This requirement admits nothing else: it does not relax the prohibition on skeleton shimmer, spinners, or animated progress bars, and it is not a licence to animate a value that is not being measured.

#### Scenario: A countdown is drawn
- **WHEN** a screen counts down to a known moment
- **THEN** the figure is a line of type in the surrounding ink, with no bar, ring, track, fill, or spinner beside it

#### Scenario: Digits change without moving the line
- **WHEN** a live figure ticks from one value to the next
- **THEN** its line keeps its width and its position, and nothing fades, slides, or fills

#### Scenario: The figure stops at its moment
- **WHEN** a countdown reaches the moment it counts towards
- **THEN** it stops and is replaced by what the moment brings, and no negative figure is shown

#### Scenario: The prohibition still stands
- **WHEN** a screen is waiting on work whose duration is unknown
- **THEN** no spinner, shimmer, or animated progress bar is drawn, and this requirement does not permit one

### Requirement: Skins
The system SHALL have two skins, day and night, that differ only in the values of the custom properties in `tokens.css`. The day skin is the values on `:root`. The night skin SHALL be defined as one block under `[data-skin="night"]` in `tokens.css` and nowhere else. No component SHALL read which skin is active, and no component SHALL carry a skin-specific value: a component reads `var(--paper)`, `var(--ink)`, `var(--stamp)` and the other role tokens, and the skin decides what they are.

A role token introduced for the night skin SHALL also be defined on `:root` with a day value that renders the day skin exactly as it rendered before the token existed, so introducing it changes no organizer screen.

The night skin SHALL apply to every screen rendered under the fencer layout — the tournament list, a tournament's detail and all of its tabs, and the sign-in screen when the fencer layout renders it — and to the Profile page and the not-found screen. Organizer and admin screens (the picker, the console, the admin panel) SHALL stay day, with one exception: the console's preview of the public page wears the night skin on its own panel, since what it previews is a night screen (`setup-preview`). The skin follows the route, not the role: an organizer reading the public list sees night. The skin SHALL NOT follow `prefers-color-scheme` and SHALL offer no toggle.

The night root SHALL declare `color-scheme: dark`, so native controls and scrollbars match, and SHALL paint `--paper` at least to the viewport's full height, so no day paper shows on overscroll or below short content.

Both skins SHALL share: the Plex family; `--font-data` with tabular numerals for every figure; one saturated color, `--stamp`, of which `--stamp-hover` and `--stamp-on-tint` are shades and not further colors; the Paid stamp with its deterministic rotation; zero-padded ordinals; and every prohibition not carved out by name in `Global prohibitions`.

In the night skin `--ink-faded` SHALL be used only on `--paper`, `--paper-raised` and `--paper-shade`, and every `-ink` pastel token SHALL reach at least 4.5:1 on its own tint.

#### Scenario: A public screen renders night
- **WHEN** the tournament list, a tournament's detail, its entrants tab, the sign-in screen reached from the list, the Profile page, or the not-found screen is rendered
- **THEN** its root carries `data-skin="night"` and the page shows no day paper anywhere, including on overscroll

#### Scenario: An organizer screen renders day
- **WHEN** the tournament picker, a console phase or the admin panel is rendered
- **THEN** no ancestor of it carries `data-skin="night"`, and it is pixel-identical to its rendering before the night skin existed; the Setup preview panel alone carries the attribute, on itself

#### Scenario: An organizer reads the public list
- **WHEN** an account that organizes tournaments opens the tournament list
- **THEN** the list renders night, the same as for any other visitor

#### Scenario: The device asks for light
- **WHEN** a visitor whose system prefers a light color scheme opens the tournament list
- **THEN** the list renders night

#### Scenario: No component knows the skin
- **WHEN** the frontend source is searched for code that reads `data-skin` or branches on the active skin
- **THEN** the only occurrences are the attributes that set it on a layout root or the preview panel, and the selector in `tokens.css`

#### Scenario: Auditing for stray values with two skins
- **WHEN** the codebase is searched for hex color literals outside `tokens.css`
- **THEN** none are found, the night values included

### Requirement: A capacity meter is a static figure
A discipline's fill MAY be shown as a meter: a 4px track in `--paper-shade` with a fill whose width is the measured ratio of entered to capacity, capped at the full track. The meter SHALL be static. No transition and no animation SHALL be attached to it or to its fill, and it SHALL carry no motion on load or when the figure changes.

The figure SHALL also be stated as text beside the meter (`24/32`) in `--font-data` with tabular numerals, and the meter itself SHALL be `aria-hidden`: the text is the statement and the meter only draws it. A full discipline SHALL fill in `--stamp` and SHALL state `plno · +N čeká` / `full · +N waiting` in place of the fraction where a queue exists, and `plno` / `full` where none does.

This requirement sits beside `A live figure is text, not an animation` and does not relax the prohibition on animated progress bars: a meter states a measured quantity at the moment the page was built, and is redrawn only by a re-render with new data.

#### Scenario: A discipline part full
- **WHEN** a card shows a discipline with 24 of 32 places entered
- **THEN** the text beside it reads `24/32`, the meter's fill covers three quarters of its track, and the meter is hidden from assistive technology

#### Scenario: A full discipline with a queue
- **WHEN** a discipline has every place entered and three fencers waiting
- **THEN** its meter is filled to the end in `--stamp` and the text reads `plno · +3 čeká` in Czech and `full · +3 waiting` in English

#### Scenario: Nothing moves
- **WHEN** a page with meters loads, or re-renders with a changed count
- **THEN** each meter appears at its width at once, with no transition, animation, or growth from zero

### Requirement: Display headings read the display tokens
Document titles — a tournament's name, a form's title, the top bar's page title — SHALL read `--font-display` at weight `--weight-display`. In the day skin these resolve to `--font-doc` at 500, so the day renders as before. In the night skin they resolve to IBM Plex Sans Condensed at 700. IBM Plex Sans Condensed SHALL be loaded through the same mechanism as the rest of the Plex family, not a second one.

#### Scenario: A title in each skin
- **WHEN** a tournament's name is rendered on the organizer console and on the public detail
- **THEN** the console shows it in Plex Serif 500 as before, and the detail shows it in Plex Sans Condensed 700

### Requirement: A fourth pastel tint
`tokens.css` SHALL define a fourth pastel pair, `--ledger-red` and `--ledger-red-ink`, beside file-blue, seal-green and form-yellow, in the day skin and again in the night skin. It is a pastel like its siblings and SHALL NOT count as a second saturated color: `--stamp` remains the only one (`Global prohibitions`).

`--ledger-red` SHALL be told apart from `--stamp-tint` at a glance in both skins, because the open status block stands on `--stamp-tint` at the top left of a cover that may wear `--ledger-red`: it SHALL lean toward rose-brown where `--stamp-tint` leans pink. Because two pastels this close cannot be held apart by lightness alone in the night skin, on a cover wearing `--ledger-red` the open status block SHALL also be outlined 1px in `--stamp`, an outline and not a shadow. `--ledger-red-ink` SHALL reach at least 4.5:1 on `--ledger-red` in both skins.

The pair SHALL be used only as a cover tint and its Setup swatch; tags, faces and statuses keep the three original tints.

#### Scenario: Open status on a red cover
- **WHEN** a tournament whose cover wears the ledger-red tint has registration open
- **THEN** its status block on `--stamp-tint` is outlined 1px in `--stamp` and stands apart from the band around it, in the day skin and in the night skin

#### Scenario: Token audit
- **WHEN** the codebase is searched for the red tint's color values
- **THEN** they appear only in `tokens.css`

### Requirement: The draw's marks
`tokens.css` SHALL define six muted mark colors for the highlight of the floor's draw
(`floor-draw`, One category is highlighted at a time). Each SHALL be less saturated than
`--stamp`. They SHALL NOT count as a second saturated color: `--stamp` remains the only one
(`Global prohibitions`).

**Where they are worn.** Only as the frame of a tile whose highlighted value is shared, in the
draw. They are never a text color or a background, and appear on no other screen.

**Telling them apart.** A mark is a color and a line style, solid, dashed or double, so there
are eighteen. Two marks next to each other in order SHALL differ in both. Each color SHALL reach
at least 3:1 on `--paper-raised`. The value a mark stands for is always written out, so a mark is
never the only carrier of a meaning.

#### Scenario: The marks stay in the draw
- **WHEN** any screen other than the floor's draw is inspected
- **THEN** none of the mark colors is used on it

#### Scenario: A mark without its color
- **WHEN** the draw with the club highlighted is seen without color
- **THEN** each club is still readable on its tile, and the first and the second mark differ in their line style

# setup-navigation

## Purpose

Govern how the Setup phase's settings pane is navigated and committed: which
tabs the tournament's mode offers, their fixed order and which sections belong
to each, the opening time and timezone the timeline carries, the default and
persistence of the selection, the per-tab
incompleteness markers now that the checklist lives on `PUBLISH`, the
preservation of unsaved edits across tab switches, the
one-save-per-tab rule with its drafted row tables, the non-atomic flush and its
error reporting, the stated immediate-action exceptions, and the confirmation
on leaving Setup dirty.

## Requirements

### Requirement: Setup settings are navigated by tabs
The Setup phase's settings pane SHALL present its tabs in the fixed order `TOURNAMENT`,
`DISCIPLINES`, `EXTRA`, `TIMELINE`, `PAYMENTS`, `OTHER`, `PUBLISH`, and SHALL show the
sections of exactly one tab at a time. `TOURNAMENT` SHALL be selected when the Setup
phase is opened. The tab bar SHALL use the same control treatment as the preview pane's
tabs, and its labels SHALL be localized like all other user-facing text.

`TIMELINE` SHALL stand between `EXTRA` and `PAYMENTS`, so the bar reads in the order the
organizer works: what the tournament is, what it offers, what those cost, when it all
happens, and how it is paid for.

**Which of those tabs are offered SHALL follow the tournament's features**, as fixed by
`tournament-features`. `EXTRA` SHALL be offered only while the extra services feature is on.
`OTHER` SHALL keep its owner-only restriction. The remaining five SHALL always be
offered, so that a tournament with no feature enabled is navigated by `TOURNAMENT`, `DISCIPLINES`,
`TIMELINE`, `PAYMENTS`, `OTHER` and `PUBLISH`. Whichever tabs are offered SHALL keep the
fixed order above; the mode removes tabs, it never reorders them.

**Below the width at which the preview fits beside the settings, the bar SHALL end with
one further tab, `PREVIEW`**, after `PUBLISH`, as fixed by `setup-preview`. It follows
the viewport, not the tournament: it SHALL be offered in every mode and to every account
with console access, and SHALL NOT be offered on a viewport wide enough to show the
preview beside the settings. It is a tab to look at, not a settings tab, and the
requirement "The preview tab holds no settings" governs it.

**The payments tab SHALL be titled `PRICING` while the payments feature is off**, because
what it then holds is the currency the tournament prices in and the discounts it gives,
and a tab titled for payments on a tournament that takes none states something untrue.
The tab's identifier SHALL NOT change with its title: it remains the `payments` tab for
the URL it produces, for the incompleteness marker attributed to it, and for the panel it
controls.

#### Scenario: Seven tabs offered
- **WHEN** the organizer opens the Setup phase of a tournament with every feature enabled, on a wide viewport
- **THEN** the settings pane offers the seven tabs in that order, with `TOURNAMENT` selected and only its sections shown

#### Scenario: Preview tab added on a narrow viewport
- **WHEN** the organizer opens the Setup phase of a tournament with every feature enabled, on a viewport too narrow for the preview beside the settings
- **THEN** the settings pane offers the seven tabs in that order followed by `PREVIEW`, with `TOURNAMENT` selected

#### Scenario: Switching tabs
- **WHEN** the organizer selects `DISCIPLINES`
- **THEN** the discipline table is shown and no other tab's sections are shown

#### Scenario: Selection survives a save
- **WHEN** the organizer has `EXTRA` selected and saves an extra item
- **THEN** `EXTRA` is still the selected tab, with its sections refreshed from the saved state

#### Scenario: Timeline reachable like any other tab
- **WHEN** the organizer selects `TIMELINE`
- **THEN** the tournament's dates are shown and no other tab's sections are shown

#### Scenario: Easy mode offers six tabs
- **WHEN** the tournament owner opens the Setup phase of a tournament with no feature enabled, on a wide viewport
- **THEN** the tab bar offers `TOURNAMENT`, `DISCIPLINES`, `TIMELINE`, `PRICING`, `OTHER` and `PUBLISH`, in that order, and no `EXTRA` tab

#### Scenario: Payments tab titled for what it holds
- **WHEN** the organizer turns the payments feature off
- **THEN** the tab is titled `PRICING`, its URL and its incompleteness marker are unchanged, and turning payments back on titles it `PAYMENTS` again

#### Scenario: EXTRA appears with its feature
- **WHEN** the organizer turns the extra services feature on from `OTHER`
- **THEN** `EXTRA` appears in its fixed place between `DISCIPLINES` and `TIMELINE`, without leaving Setup

### Requirement: Section allocation to tabs
Every Setup settings section SHALL belong to exactly one tab, and no section SHALL be
dropped, duplicated, or split by this navigation:

- `TOURNAMENT` — the tournament's identity fields (display name, subtitle, logo, date,
  city, address, description, qualification statement, registration instructions), the
  titular organizers, and the communication language.
- `DISCIPLINES` — the disciplines table.
- `EXTRA` — the extra-items table.
- `TIMELINE` — every date that governs the tournament as a whole: when registration
  opens, the seating deadline, when registration closes, and the team composition
  deadline.
- `PAYMENTS` — how fencers pay (the payment mode, the deposit, the payment window and
  the reminder day), the bank account payments are collected into, the currency and
  exchange-rate section, the VS series statement, the discount list, the discount
  codes directly below it — on an automatic tournament — and, only while the
  tournament still carries them, the legacy fixed fees.
- `OTHER` — the tournament mode, the contact address (`tournament-contact-email`),
  console team access, and the danger zone, in that order.
- `PUBLISH` — the publication state, the items blocking publication, and the publish
  action, as fixed by `tournament-publication`.

The payment-mode section SHALL stand first on `PAYMENTS`, before the bank account the
money arrives in; the bank account SHALL keep its place ahead of the currency it is
denominated in.

**A section whose feature is off SHALL NOT be shown**, as fixed by `tournament-features`,
and its stored values SHALL be retained rather than cleared. On `PAYMENTS` this SHALL
divide the tab: while payments are off, the tab — then titled `PRICING` — SHALL hold the
currency and exchange-rate section, the discount list, the discount codes, and any
legacy fixed fees the tournament still carries, and SHALL NOT hold the payment mode, the deposit, the payment
window, the reminder day, the bank account or the VS series statement. On `TIMELINE` the
seating deadline SHALL be offered only while payments are on, since nothing settles
against it when no money is owed. The mode section on `OTHER` SHALL be shown in every
mode, because it is the way back.

**One field, one editor.** A field that governs whether a tournament may be published
SHALL be offered in exactly one place, so that an organizer reading it in Setup is
reading the value the publication check reads. This SHALL hold for the bank account, the
deposit amount, and the legacy fixed fees alike. No tournament parameter SHALL be offered
in the console's phase panels. A feature turned off SHALL NOT move a field to a second
editor: it removes the one editor there is, and the item it governs is reported on
`PUBLISH` naming the feature that restores it.

**A tool's destination is not a tournament parameter.** A value that only says where one
console tool puts its output — governing no rule, gating no publication, read by nothing
but the tool itself — SHALL be configured with that tool in its phase panel rather than in
Setup, and SHALL then not appear in Setup at all. The export sheet address is such a
value, and is fixed there by `data-export`. This is the only exception to the paragraph
above, and it does not weaken it: the field still has exactly one editor.

The team composition deadline SHALL sit on `TIMELINE` in its chronological place, and
SHALL be offered only while the team disciplines feature is on and at least one
discipline row is of the team kind, including a row added in the current unsaved draft on
`DISCIPLINES`. A deadline already stored on a tournament whose team disciplines have all
been removed, or whose team feature has been turned off, SHALL be retained rather than
cleared.

The registration window — when registration opens and closes — SHALL sit on `TIMELINE`
in every mode. The tournament's own date SHALL remain editable on `TOURNAMENT` and SHALL
appear on `TIMELINE` read-only, as the anchor the other dates run towards.

Within a tab, sections SHALL keep their existing relative order, except on
`TOURNAMENT`, where the identity fields follow the order fixed by `tournament-admin`.
Sections that are shown only to the tournament owner SHALL keep that restriction; when
a non-owner opens `OTHER` and it would therefore be empty, the tab SHALL NOT be
offered at all rather than opening onto nothing. `PUBLISH` SHALL be offered to every
account with console access.

**The communication language is a setting, and is saved as one.** It SHALL stand on
`TOURNAMENT` as its own section after the titular organizers, and a change to it SHALL
count among that tab's unsaved changes and SHALL be written only by the tab's save
control, like every other field there. It SHALL NOT be applied on being picked. Only the
tournament owner may change it (`localization`); the section SHALL be shown to every
account with console access, and to anyone but the owner it SHALL state the language
without offering a control. A save SHALL send the language only when it was changed, so a
save of the tab by someone else never carries it. A save of it that is refused SHALL be
reported by the save control as any other refused write is
(`A tab save is not atomic and reports what it failed to write`): a refusal because the
published tournament is missing a mandatory item SHALL name that item and the tab it is
supplied on.

`OTHER` SHALL hold actions only — the settings section's dialog, the contact address,
console team access and the danger zone — each acting through its own control.

#### Scenario: Every section reachable
- **WHEN** the organizer of a tournament with every feature enabled visits all seven tabs
- **THEN** every settings section the tournament has is present on exactly one of them, and every tournament parameter is present on one of them

#### Scenario: Deadline appears with the first team row
- **WHEN** the organizer of a tournament with the team feature on sets a discipline row's kind to team in an unsaved draft on `DISCIPLINES`
- **THEN** the composition deadline field appears in its place on `TIMELINE`

#### Scenario: Deadline hidden without team disciplines
- **WHEN** the tournament offers only individual disciplines
- **THEN** no composition deadline field is shown on `TIMELINE`

#### Scenario: Stored deadline survives removing the team discipline
- **WHEN** the organizer removes the last team discipline from a tournament that had a composition deadline set
- **THEN** the field stops being shown and the stored deadline is not cleared

#### Scenario: Money settings together
- **WHEN** the organizer of a payments-enabled tournament opens `PAYMENTS`
- **THEN** how fencers pay, the bank account, the currency and exchange rate, the VS series statement, and the discount list are shown together, with the payment mode first and the bank account ahead of the currency

#### Scenario: Pricing tab holds only what survives payments being off
- **WHEN** the organizer of a payments-off tournament opens `PRICING`
- **THEN** it holds the currency and exchange-rate section and the discount list, and offers no payment mode, deposit, payment window, reminder day, bank account or VS series statement

#### Scenario: Seating deadline follows the payments feature
- **WHEN** the organizer turns payments off on a tournament with a seating deadline set
- **THEN** `TIMELINE` stops offering the seating deadline, the stored date is unchanged, and registration opens and closes are still offered

#### Scenario: Mode section always on OTHER
- **WHEN** the tournament owner opens `OTHER` on a tournament with no feature enabled
- **THEN** the tournament mode section is present alongside the console team and the danger zone

#### Scenario: Bank account has one editor
- **WHEN** the organizer looks for the bank account in the console's payments-phase panels
- **THEN** it is not offered there, and `PAYMENTS` in Setup is the only place it can be edited

#### Scenario: Deposit has one editor
- **WHEN** the organizer looks for the deposit amount in the console's payments-phase panels
- **THEN** it is not offered there, and `PAYMENTS` in Setup is the only place it can be edited

#### Scenario: Tournament date is shown but not edited on the timeline
- **WHEN** the organizer opens `TIMELINE`
- **THEN** the tournament date is shown as the timeline's anchor with no field to change it, and `TOURNAMENT` remains the only place it can be edited

#### Scenario: Non-owner sees no empty tab
- **WHEN** a console team member who is not the tournament owner opens Setup
- **THEN** the `OTHER` tab is not offered, and the remaining tabs its mode allows — including `PUBLISH` — behave as usual

#### Scenario: The export address is not in Setup
- **WHEN** the organizer of a published tournament visits every Setup tab
- **THEN** none of them offers the export sheet address, and `OTHER` carries the mode section, console team access and the danger zone

#### Scenario: The exception is narrow
- **WHEN** the organizer looks in a console phase panel for any tournament parameter other than the export sheet address
- **THEN** it is not offered there, and its one editor is in Setup

#### Scenario: The communication language is saved with its tab
- **WHEN** the tournament owner picks another communication language on `TOURNAMENT`
- **THEN** nothing is written yet, the tab's save control counts one more unsaved change, and the language is written when that control is used

#### Scenario: A non-owner reads the language
- **WHEN** a console team member who is not the owner opens `TOURNAMENT`
- **THEN** the communication language is stated with no control to change it, and saving the tab's other changes does not send it

#### Scenario: A refused language save names what is missing
- **WHEN** the owner saves a new communication language on a published tournament that lacks the account holder, having been published before the holder became mandatory
- **THEN** nothing is written, and the save control's report names the missing account holder and the `PAYMENTS` tab it is supplied on

#### Scenario: OTHER holds no setting
- **WHEN** the tournament owner opens `OTHER`
- **THEN** it offers no communication language, and every control on it is an action with its own control

#### Scenario: Codes below the discount list
- **WHEN** the organizer of an automatic tournament opens `PAYMENTS` or `PRICING`
- **THEN** the discount codes stand directly below the discount list, each row showing its uses

#### Scenario: Manual tournament offers no codes
- **WHEN** the organizer of a manual tournament opens the tab
- **THEN** no discount codes section is shown

#### Scenario: Contact address above the team
- **WHEN** the tournament owner opens `OTHER`
- **THEN** the contact address section stands directly above console team access, and saving it does not involve the tab save

### Requirement: The timeline carries the opening time and the tournament timezone
The opening time of day SHALL sit on `TIMELINE` beside the registration-opens date it belongs to, in every mode, as one field pair rather than as two independent rows: it is read as a qualifier of that date, not as a date of its own, and SHALL therefore never take its own place in the chronological sequence the timeline presents.

The tournament's timezone SHALL also sit on `TIMELINE`, in every mode, presented as governing the whole section rather than any single date — it is the zone every date and time on the timeline is read in, as fixed by `tournament-admin`. It SHALL sit apart from the chronological sequence so that it does not read as another deadline.

Both SHALL save with the rest of the timeline section, through the same single save the section already performs, so that a date and its time can never reach the system as two separate saves with an inconsistent state between them.

#### Scenario: Opening time beside its date
- **WHEN** the organizer opens `TIMELINE`
- **THEN** the opening time is offered beside the registration-opens date, and the chronological sequence of dates is unchanged, with the tournament's own date still closing it read-only

#### Scenario: Timezone offered apart from the sequence
- **WHEN** the organizer opens `TIMELINE`
- **THEN** the tournament's timezone is offered as a property of the section as a whole, not as an entry in the sequence of dates

#### Scenario: Offered whatever the tournament includes
- **WHEN** the organizer of a tournament with no feature enabled opens `TIMELINE`
- **THEN** both the opening time and the timezone are offered, exactly as the registration window itself is

#### Scenario: Saved with the section
- **WHEN** the organizer changes the registration-opens date and its opening time and saves the section
- **THEN** both reach the system in the same save, and a rejection of either leaves neither stored

### Requirement: Unsaved edits survive tab switching
Switching tabs SHALL NOT discard edits typed into a section and not yet saved.
Returning to a tab SHALL show the section exactly as the organizer left it, including
half-filled rows and rows added but not yet saved. No confirmation prompt SHALL be
required on tab switch. Tab switching SHALL NOT save anything: a tab's changes SHALL
be written only by its own save control.

#### Scenario: Typed edit preserved
- **WHEN** the organizer types a price into a discipline row, switches to `PAYMENTS`, then switches back to `DISCIPLINES`
- **THEN** the typed price is still in the field, still unsaved

#### Scenario: Tab switch saves nothing
- **WHEN** the organizer edits a field and switches tabs without saving
- **THEN** the tournament is unchanged and the preview still shows the previously saved state

### Requirement: Per-tab incompleteness markers
Each tab that contains at least one unconfigured mandatory item SHALL carry a marker in
the tab bar, drawn in `--stamp` with a localized accessible label, so that an item read
on `PUBLISH` can be traced to the tab that resolves it.

**Every item the publication check can report SHALL be attributed to a tab, and that tab
SHALL hold a section that resolves it.** The city and organizers attribute to
`TOURNAMENT`; missing disciplines, missing discipline prices and missing team bounds to
`DISCIPLINES`; missing extra-item prices to `EXTRA`; and the missing bank account, missing
discount amounts, the missing deposit amount, and the currency-mode conflicts — including
legacy fixed fees that cannot be priced in EUR — to `PAYMENTS`.

**A marker SHALL only ever be raised on a tab the mode offers.** An item whose editor the
tournament's features conceal — an extra item's price while extra services are off, a
team discipline's roster bounds while team disciplines are off — SHALL mark `PUBLISH`
alone, and `PUBLISH` SHALL name the feature that restores its editor alongside the item.
No marker SHALL be raised on a tab that is not in the bar, and no item SHALL be left
unreachable: either its tab is offered and marked, or `PUBLISH` says which feature to turn
on. Items that cannot arise in a mode — the bank account and the deposit while payments
are off — SHALL simply not be reported.

An item the client does not recognize SHALL mark no tab and SHALL NOT break the tab bar.
That fallback exists for a backend reporting something a deployed client has never heard
of; it SHALL NOT be the resting state of an item this client is expected to resolve.
`PUBLISH` SHALL carry a marker whenever any other tab does, since that is where the items
are listed.

The settings pane header SHALL consist of the tab bar alone. No list of unconfigured
items SHALL appear outside the `PUBLISH` tab. The header SHALL stay in place while the
selected tab's sections scroll beneath it, and no part of a scrolling section SHALL
ever be visible above it or through its background, at any scroll position and on any
tab.

#### Scenario: Marker points at the responsible tab
- **WHEN** the tournament has a discipline with no price and no other missing item
- **THEN** the `DISCIPLINES` tab carries the marker, `PUBLISH` carries one, and no other tab does

#### Scenario: Missing bank account marks PAYMENTS
- **WHEN** a payments-enabled tournament that charges has no bank account recorded and no other missing item
- **THEN** the `PAYMENTS` tab carries the marker, `PUBLISH` carries one, and no other tab does

#### Scenario: Missing deposit marks the payments tab
- **WHEN** a deposit-mode tournament has no deposit amount
- **THEN** `PAYMENTS` carries the marker, `PUBLISH` carries one, and the deposit field is on `PAYMENTS`

#### Scenario: No bank account item while payments are off
- **WHEN** a priced tournament with payments off has no bank account recorded
- **THEN** nothing is reported about a bank account, no tab is marked on its account, and publication is not blocked by it

#### Scenario: Hidden editor reported on PUBLISH alone
- **WHEN** a tournament with extra services off holds an extra item whose EUR price is empty
- **THEN** `PUBLISH` reports the missing price and names the extra services feature as what restores its editor, `PUBLISH` carries the marker, and no other tab does

#### Scenario: Legacy fees blocking EUR mark the tab that clears them
- **WHEN** a EUR-priced tournament still carries legacy fixed fees
- **THEN** the payments tab carries the marker and holds the section that clears them, whether it is titled `PAYMENTS` or `PRICING`

#### Scenario: Every reported item marks a tab
- **WHEN** the publication check reports any item this client knows whose tab the mode offers
- **THEN** that tab carries a marker, and `PUBLISH` carries one — no such item leaves the tab bar unmarked

#### Scenario: Marker appears when a price is set on another tab
- **WHEN** the organizer sets the first nonzero discipline price on `DISCIPLINES` for a payments-enabled tournament with no bank account
- **THEN** the `PAYMENTS` tab gains the marker, without the organizer having visited it

#### Scenario: Markers clear on publication
- **WHEN** the tournament is published
- **THEN** no tab carries a marker, and none can appear again

#### Scenario: Nothing listed outside PUBLISH
- **WHEN** the organizer moves through the tabs of an incomplete draft
- **THEN** no tab except `PUBLISH` lists the missing items, and the header above the sections is the tab bar alone

#### Scenario: Nothing shows above the tab bar
- **WHEN** the organizer scrolls a long tab such as `TOURNAMENT` to its bottom
- **THEN** the band above the tab bar stays empty and opaque, with no field, table row or table header visible in it

#### Scenario: Sticky table header stays below the pane header
- **WHEN** the organizer scrolls the `DISCIPLINES` table far enough for its column headers to stick
- **THEN** those headers stick below the tab bar, and never over it

#### Scenario: Unrecognized item key
- **WHEN** the setup state reports an item the client has no tab mapping for
- **THEN** no tab is marked because of it and the tab bar renders normally

### Requirement: Tabs do not change what a section stores
Placing a section under a tab SHALL NOT change its fields, its validation rules,
its owner-only restriction, or the state it persists. What changes is when the write
happens, which is governed by the one-save-per-tab requirement. On a viewport wide
enough for both panes, the preview pane SHALL remain beside the settings pane on every
tab; on a narrower one it SHALL be reached through `PREVIEW`. In both layouts it SHALL
keep refreshing after a save regardless of which tab is selected, so that `PREVIEW`
opened after a save shows the newly saved state.

#### Scenario: Fields and validation unchanged
- **WHEN** the organizer edits any settings section from within its tab
- **THEN** it offers the same fields and rejects the same invalid input as before the tabs existed, and a saved section stores exactly what it stored before

#### Scenario: Preview present on every tab
- **WHEN** the organizer moves through every tab its mode offers, on a wide viewport
- **THEN** the preview pane is beside the settings on each of them, showing the tournament's saved state

#### Scenario: Save on one tab reflected in the preview
- **WHEN** the organizer changes the currency on `PAYMENTS` and saves the tab, with the preview showing the registration form
- **THEN** the preview refreshes to the newly saved state without leaving `PAYMENTS`

#### Scenario: Save reflected in the preview tab
- **WHEN** on a narrow viewport the organizer changes a discipline price on `DISCIPLINES`, saves the tab, and selects `PREVIEW`
- **THEN** the preview shows the new price

### Requirement: One save control per tab
Each editing tab SHALL carry exactly one save control, at the bottom of the tab, and
that control SHALL be the only element in the tab that writes to the server. It SHALL
state how many unsaved changes it will write, and SHALL be inert when the tab has
none. No section within a tab SHALL carry a save control of its own, and no row within
a table SHALL carry one.

Two categories of control are exempt, and SHALL be visibly distinguishable from the
save control so the exemption is legible rather than surprising: the logo upload and
removal on `TOURNAMENT`, which act on file choice, and every action on `OTHER` and
`PUBLISH` — team invitation and removal, tournament cancellation and deletion,
publication — which are actions rather than settings and keep their own controls and
confirmations. `OTHER` and `PUBLISH` SHALL therefore carry no save control. The logo
controls SHALL take the tertiary text-action treatment fixed by `tournament-admin`,
which is how their exemption is made legible.

Controls that compute or restructure without persisting — "recalculate missing", "add
discount", "add row" — SHALL be presented as tertiary text actions, never in the save
control's treatment.

#### Scenario: One writer per tab
- **WHEN** the organizer inspects any editing tab
- **THEN** it carries exactly one save control, at the bottom, and no section or row within it carries a save control

#### Scenario: Save control reports its scope
- **WHEN** the organizer has edited two discipline rows and added a third on `DISCIPLINES`
- **THEN** the save control states that three changes are unsaved, and it is the only control on the tab that will write them

#### Scenario: Nothing to save
- **WHEN** a tab has no unsaved changes
- **THEN** its save control is inert and states that there is nothing to save

#### Scenario: Non-saving controls are not saves
- **WHEN** the organizer looks at "recalculate missing" or "add discount"
- **THEN** they are presented as tertiary text actions, distinct from the tab's save control, and clicking them writes nothing to the server

#### Scenario: OTHER has no save control
- **WHEN** the tournament owner opens `OTHER`
- **THEN** there is no save control, and inviting a member, cancelling the tournament and deleting it each act through their own control with their own confirmation

#### Scenario: PUBLISH has no save control
- **WHEN** the organizer opens `PUBLISH`
- **THEN** there is no save control, and publication acts through its own control with its own confirmation

#### Scenario: Logo controls read as exempt
- **WHEN** the organizer looks at the logo upload and removal on `TOURNAMENT`
- **THEN** they are tertiary text actions, plainly distinct from the tab's save control, and they act immediately on file choice rather than waiting for a save

### Requirement: Row tables are drafts until the tab is saved
In the discipline and extra-item tables, adding a row, editing a row, and deleting a
row SHALL change only the local draft. No create, update, or delete SHALL reach the
server until the tab's save control is used. A deleted row SHALL leave the list
immediately; it SHALL be recoverable only by leaving the tab without saving, which
discards that tab's other pending changes with it. A drafted row that is invalid SHALL
be marked, and SHALL block the save until corrected rather than being written or
silently dropped.

#### Scenario: Added row is not written until save
- **WHEN** the organizer adds a discipline row, fills it, and leaves the Setup phase without saving
- **THEN** the tournament has no such discipline, and the preview never showed one

#### Scenario: Deleted row leaves the list at once
- **WHEN** the organizer deletes an extra-item row
- **THEN** the row disappears from the table, the save control counts the removal among the unsaved changes, and the item still exists on the server until the tab is saved

#### Scenario: Save flushes the whole tab
- **WHEN** the organizer has one edited row, one added row and one deleted row, and saves the tab
- **THEN** all three are written, the tournament detail is refetched once, and the tab reports no unsaved changes

#### Scenario: Invalid drafted row blocks the save
- **WHEN** a drafted discipline row is missing a value its own validation requires
- **THEN** that row is marked, the save does not proceed, and no other pending change is written by that attempt

### Requirement: A tab save is not atomic and reports what it failed to write
Saving a tab SHALL flush its pending changes in a defined order. If the server rejects
one of them, the changes already written SHALL remain written, the flush SHALL report
which change failed and why against the row or section that caused it, and that change
SHALL remain pending so it can be corrected and saved again. The save SHALL NOT claim
success while anything remains unwritten, and the tab's unsaved count SHALL continue
to reflect what is still pending.

#### Scenario: One rejected row among several changes
- **WHEN** the organizer saves a tab with three pending row changes and the server rejects the second
- **THEN** the first is written and stays written, the second is marked with the reason it was rejected and stays pending, and the tab reports that changes remain unsaved

#### Scenario: Corrected change saves on the next attempt
- **WHEN** the organizer corrects the rejected row and saves again
- **THEN** only what is still pending is written, nothing already written is written twice, and the tab reports no unsaved changes

#### Scenario: Price change warned once per save
- **WHEN** the organizer saves a tab whose pending changes alter a price, on a tournament that already has registrations
- **THEN** the existing price-change warning is raised once before anything is written, and cancelling it writes nothing

### Requirement: Leaving Setup with unsaved changes is confirmed
When the organizer moves from the Setup phase to another console phase while any tab
holds unsaved changes, the console SHALL ask for confirmation and SHALL state that the
changes will be discarded. Confirming SHALL leave without writing them; declining SHALL
stay in Setup with every pending change intact. Moving between Setup's own tabs SHALL
NOT be confirmed, because nothing is discarded by it.

#### Scenario: Confirmation on leaving Setup dirty
- **WHEN** the organizer has unsaved changes on `EXTRA` and clicks the Payments phase
- **THEN** a confirmation states the changes will be discarded, and declining returns to Setup with the changes intact

#### Scenario: Clean Setup leaves without asking
- **WHEN** the organizer has saved everything and switches to another phase
- **THEN** no confirmation appears

#### Scenario: Tab switching is never confirmed
- **WHEN** the organizer switches between Setup tabs with unsaved changes in both
- **THEN** no confirmation appears and no change is discarded

### Requirement: Setup offers no section for a registration Squire does not run
WHEN a tournament is in manual mode (`tournament-mode`), Setup SHALL NOT offer the sections that govern a registration Squire runs and no one operates on such a tournament — in particular the reminder day, which schedules notice about an obligation Squire neither sets nor chases.

The line SHALL be drawn at **who acts on a setting**, not at who might read it. A setting the organizer still acts on SHALL remain offered even where Squire does nothing with it: prices price the export, the totals and what the organizer charges; the seating deadline is about seats; the registration-opens and registration-closes dates still state when the organizer's own registration runs, and SHALL remain editable although they no longer gate anything, as fixed by `tournament-admin`.

A hidden section SHALL follow the treatment `setup-navigation` already fixes for a section the tournament's mode does not offer: its stored values SHALL be retained unchanged, and it SHALL become available again if the tournament's registrations return to Squire's keeping.

The external registration address SHALL be offered on such a tournament and SHALL be marked as a mandatory item, since it is what publication now depends on. Conversely it SHALL NOT be offered on a tournament whose registrations Squire keeps, where it is shown to no fencer; its stored value SHALL be retained as for any hidden section.

#### Scenario: The reminder day is not offered
- **WHEN** the organizer opens Setup on a tournament whose registrations they keep
- **THEN** no reminder day is offered

#### Scenario: The timeline dates remain
- **WHEN** the same organizer opens the timeline
- **THEN** the registration-opens and registration-closes dates are offered and editable, stating when their own registration runs

#### Scenario: Hidden values survive the switch back
- **WHEN** a tournament carrying a reminder day is switched to organizer-kept and later back to Squire-kept
- **THEN** the reminder day holds the value it held before, with nothing to re-enter

#### Scenario: The external address is not offered where Squire keeps the registrations
- **WHEN** the organizer opens Setup on a tournament whose registrations Squire keeps, carrying a stored external registration address
- **THEN** the address is not offered, and saving Setup leaves the stored address as it was

#### Scenario: The external address is offered and marked
- **WHEN** the organizer opens Setup on an organizer-kept tournament with no external registration address
- **THEN** the address is offered and reported among the mandatory items still to supply

### Requirement: The tournament's settings are configured on one surface
A tournament's mode, its payments setting and the three features it may include SHALL be offered together on **one surface**, never on a sequence of screens and never split between sections that describe one configuration in parts.

The surface SHALL present them in three tiers, in this order, and SHALL make the ordering legible rather than merely sequential:

1. the **mode** — automatic or manual (`tournament-mode`) — as a choice between two, with automatic preselected, **on a tournament that is still a draft**. Once the tournament is published the mode SHALL be **stated rather than offered**: it is fixed at publication, and a control that exists only to be refused teaches an organizer that the product argues with them. It SHALL NOT be hidden, since "which mode is this?" is a question the surface should answer;
2. the **payments** setting (`payments`);
3. **what the tournament includes** — schedule, team disciplines, extra services (`tournament-features`) — as independent checkboxes.

The first two SHALL be presented as decisions about what Squire does, and the third as a statement of what Setup offers, so that an organizer can see which of their choices carry consequences beyond the console. The third tier SHALL carry no collective name and no summary of how many are enabled.

Each of the three features SHALL carry a help hint stating which tournaments it is for; the mode's two values and the payments setting SHALL each carry a hint stating the consequence rather than restating the label.

#### Scenario: All three tiers on one surface
- **WHEN** the organizer opens the tournament's settings on a draft
- **THEN** the mode, the payments setting and the three inclusions are all present, in that order, each of them choosable

#### Scenario: The mode is stated once the tournament is published
- **WHEN** the organizer opens the settings of a published tournament
- **THEN** its mode is stated in words with no control to change it, and the payments setting and the three inclusions are offered as before

#### Scenario: No tier name over the inclusions
- **WHEN** the organizer has none of the three features enabled
- **THEN** the surface states which features are off and gives that condition no name

#### Scenario: Consequence in the hint
- **WHEN** the organizer reaches the help marker beside the manual mode
- **THEN** a hint states that fencers cannot register in the application and Squire sends them nothing, rather than restating the word

### Requirement: The settings surface is the second half of creating a tournament
Creating a tournament SHALL take its display name, date and slug on one panel and its settings on the next, in one window, with no further dialog after them.

**No tournament SHALL exist until the settings panel is confirmed.** The two panels are one act: the request that creates the tournament SHALL carry its settings, so there is no moment at which a tournament exists without them and none at which one exists because of a step the organizer then backed out of.

The settings panel SHALL be dismissible, and dismissing it SHALL return to the naming panel with every field holding what was typed, having created nothing. Dismissing the naming panel SHALL abandon the creation.

Because the tournament is created at the end, a refusal — a slug already taken, or any other — SHALL be reported on the naming panel with the input intact, whichever panel the organizer was on when it was raised.

The settings panel SHALL NOT ask for confirmation of what it is about to write. Confirmation exists to count what a change would hide and whom it would affect, and a tournament that does not yet exist holds nothing and has taken no registrations.

#### Scenario: Settings chosen at creation
- **WHEN** an organizer names a tournament, chooses manual mode, ticks team disciplines and confirms
- **THEN** the tournament is created manual with the team feature on and the other two off, and the console opens on Setup

#### Scenario: Cancelling the settings panel creates nothing
- **WHEN** an organizer names a tournament, reaches the settings panel and cancels
- **THEN** no tournament has been created, and the naming panel is shown again holding the name, date and slug that were typed

#### Scenario: Confirming with nothing chosen
- **WHEN** an organizer confirms the settings panel without changing anything
- **THEN** the tournament is created in automatic mode with every feature off, and the console opens on Setup

#### Scenario: A taken slug is reported where it was typed
- **WHEN** the creation is refused because the slug is taken
- **THEN** the naming panel is shown again with the input intact and the reason stated, and no tournament exists

#### Scenario: Nothing is confirmed twice
- **WHEN** an organizer chooses manual mode on the settings panel at creation
- **THEN** no confirmation is asked for, because nothing is being hidden and nobody has registered

### Requirement: OTHER carries one settings section
The Setup phase's `OTHER` tab SHALL carry **one** section stating the tournament's whole configuration — its mode, its payments setting, and which of the three features are enabled — in words, with a single control that reopens the settings surface on the tournament's current values. It SHALL NOT carry a second section describing any part of that configuration.

Confirming the surface SHALL apply the settings immediately and SHALL refresh the tab bar and the sections around it, without leaving Setup.

The section SHALL follow the `OTHER` tab's rule that its actions carry their own controls: it SHALL NOT be written by a save control, and `OTHER` SHALL continue to carry none.

#### Scenario: One section states everything
- **WHEN** the organizer opens `OTHER` on a manual tournament with payments on and extra services enabled
- **THEN** one section states that the tournament is manual, that it collects payments, and that it includes extra services, and offers one control to change any of it

#### Scenario: No second section
- **WHEN** the organizer reads `OTHER`
- **THEN** no separate section describes the mode, the payments setting or the features on its own

#### Scenario: Change applies at once
- **WHEN** the organizer enables extra services through the settings surface on `OTHER`
- **THEN** the `EXTRA` tab appears without a save and without leaving Setup

### Requirement: The preview tab holds no settings
`PREVIEW` SHALL hold the preview and nothing else. It SHALL carry no save control, so
the save bar of the tab selected before it SHALL NOT be shown on it; no settings
section SHALL be shown on it; and it SHALL NOT be counted among the tabs that can carry
unsaved changes.

It SHALL carry neither an incompleteness marker nor an unsaved marker: no item the
publication check reports is attributed to it, and it holds nothing to save. The
markers of the other tabs SHALL be shown as usual while `PREVIEW` is selected, since
the organizer still needs to see where unsaved changes and missing items are.

Selecting `PREVIEW` SHALL NOT save, discard or confirm anything, like any other tab
switch, and leaving Setup from it SHALL be confirmed exactly as leaving from any other
tab is when another tab holds unsaved changes.

**When the viewport widens past the threshold while `PREVIEW` is selected**, the
settings pane SHALL return to the settings tab that was selected before `PREVIEW`, and
the preview SHALL be shown beside it. Narrowing the viewport SHALL NOT select `PREVIEW`
on its own: the selected settings tab stays selected.

#### Scenario: No save bar on the preview tab
- **WHEN** on a narrow viewport the organizer edits a discipline price on `DISCIPLINES` without saving and selects `PREVIEW`
- **THEN** no save control is shown, `DISCIPLINES` still carries its unsaved marker, and the preview shows the previously saved price

#### Scenario: No marker on the preview tab
- **WHEN** an incomplete draft is opened on a narrow viewport
- **THEN** `PUBLISH` and the tabs that resolve the missing items carry their markers, and `PREVIEW` carries none

#### Scenario: Widening returns to the settings tab
- **WHEN** the organizer selects `TIMELINE`, then `PREVIEW`, and widens the window past the threshold
- **THEN** `TIMELINE` is selected, its sections are shown, the preview is beside them, and the tab bar no longer offers `PREVIEW`

#### Scenario: Narrowing keeps the selected tab
- **WHEN** the organizer has `PAYMENTS` selected on a wide viewport and narrows the window below the threshold
- **THEN** `PAYMENTS` stays selected with its sections shown, and `PREVIEW` is offered at the end of the bar

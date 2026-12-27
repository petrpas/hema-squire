## MODIFIED Requirements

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

# qualification-criteria Specification

## Purpose
Let a discipline state whom it is meant for — tiers of one weapon such as
Longsword Basic and Longsword Elite, cut by HEMA Ratings figures, and
conditions Squire cannot measure, in the organizer's own words — and present
those conditions as one sentence, the same for the organizer and the fencer,
beside the discipline wherever it is read.

The conditions are a statement. Nothing here checks a registration against
them, refuses one or moves one; the confirmation email does not carry them.
Whether they are shown at all is the qualification feature's to decide
(`tournament-features`), and the tournament's own entry statement reads them
as qualification by discipline (`tournament-admin`).
## Requirements
### Requirement: A discipline carries ordered qualification conditions
A discipline MAY carry qualification criteria: an ordered list of conditions
stating whom the discipline is meant for. A condition SHALL be one of:

- **HEMA Rating**, with a bound and a whole-number threshold. The bound is
  either *at least X* (the fencer's weighted rating is X or more) or *below X*
  (less than X).
- **HEMA Rank**, with a bound and a whole-number threshold. The bound is
  either *in the top X* (ranked X-th or better) or *outside the top X* (ranked
  worse than X-th).
- **Free text**, as the organizer writes it, for a condition Squire cannot
  measure.

The bounds SHALL be half-open. When two disciplines are cut at one number,
every fencer then meets the condition of exactly one of them. A threshold one
discipline's condition reaches is a threshold the other's falls short of.

The rating and the rank SHALL be those of the HEMA Ratings category that the
discipline's taxonomy code maps to (`hr-integration`, Ratings snapshots). A
condition SHALL NOT name a category of its own.

HEMA Ratings conditions SHALL be accepted only on an individual discipline
whose taxonomy code maps to a rating category. Free text SHALL be accepted on
any discipline, including a team discipline and one whose weapon lies outside
the taxonomy.

A discipline SHALL hold at most one HEMA Ratings condition per metric and
bound. Where it holds both bounds of one metric, they SHALL leave a non-empty
range.

A free-text condition SHALL hold between one and 200 characters.

A discipline SHALL hold at most eight conditions.

A discipline save that breaks any of these rules SHALL be refused, and nothing
of it SHALL be stored. That includes a change to the discipline's kind or
weapon that leaves a HEMA Ratings condition on a discipline that no longer
accepts one. The refusal SHALL name the offending condition.

A HEMA Ratings condition whose discipline stops mapping to a category without
being saved, because the tournament's category mapping changed, SHALL be kept
and SHALL NOT be in force.

Criteria SHALL be editable at any point in the tournament's life, including
after publication and after registrations exist.

Within this capability the criteria are a statement. No registration SHALL be
refused, moved or mailed because of them, and changing them SHALL change no
registration. How the console judges and marks a registration against them is
fixed by `qualification-check`.

#### Scenario: Two tiers cut at one rating
- **WHEN** Elite states "HEMA Rating at least 1400" and Basic states "HEMA Rating below 1400"
- **THEN** a fencer rated exactly 1400 meets Elite's condition and not Basic's, and a fencer rated 1399 meets Basic's and not Elite's

#### Scenario: Two tiers cut at one rank
- **WHEN** Elite states "HEMA Rank in the top 300" and Basic states "HEMA Rank outside the top 300"
- **THEN** a fencer ranked 300th meets Elite's condition and not Basic's, and a fencer ranked 301st meets Basic's and not Elite's

#### Scenario: Rating condition on a team discipline refused
- **WHEN** the organizer saves a team discipline carrying "HEMA Rating at least 1000"
- **THEN** the save is refused, the condition is named, and nothing is stored

#### Scenario: Free text on a team discipline accepted
- **WHEN** the organizer saves a team discipline carrying the free-text condition "všichni členové z jednoho klubu"
- **THEN** it is stored and presented with the discipline

#### Scenario: Weapon outside the taxonomy takes free text only
- **WHEN** the organizer saves a knife discipline carrying a free-text condition and a HEMA Rank condition
- **THEN** the save is refused because of the HEMA Rank condition, and the same discipline saved with the free text alone is accepted

#### Scenario: An empty range refused
- **WHEN** one discipline carries "HEMA Rating at least 1400" and "HEMA Rating below 1200"
- **THEN** the save is refused, and the refusal names the range as empty

#### Scenario: A repeated bound refused
- **WHEN** one discipline carries "HEMA Rank in the top 300" and "HEMA Rank in the top 100"
- **THEN** the save is refused, and the refusal names the repeated bound

#### Scenario: Changing the weapon under a rating condition
- **WHEN** the organizer reopens the identity dialog of an unfrozen discipline carrying "HEMA Rating below 1400", changes its weapon to knife and saves
- **THEN** the save is refused, the rating condition is named, and the stored discipline is unchanged

#### Scenario: Changing criteria moves nobody
- **WHEN** the organizer adds "HEMA Rating below 1400" to a discipline already holding 20 registrations, some of them rated above 1400
- **THEN** all 20 registrations keep their entries, seats and totals, and no mail is sent

### Requirement: Criteria are entered in a dialog
When the qualification feature is on (`tournament-features`), each discipline's
row in Setup SHALL present the discipline's criteria as the sentence fencers
read, with a control that opens a dialog on them. A discipline without criteria
SHALL offer a control that adds them instead.

The dialog SHALL list the conditions in order. Each condition SHALL be shown as
a choice of kind followed by either its bound and threshold or its text, with a
control that removes it. The dialog SHALL also offer a control that appends a
new condition.

The dialog SHALL offer HEMA Rating and HEMA Rank only where the discipline
accepts them. Where it does not, the dialog SHALL say that the discipline
carries no HEMA Ratings figures and so takes free-text conditions only. Where
it does offer them, the dialog SHALL name the HEMA Ratings category the figures
are read from. It SHALL also say that HEMA Ratings ranks only fencers who have
competed within the last 24 months, so that a fencer inactive longer than that
is reached by a rating condition rather than a rank one.

Beneath the list, the dialog SHALL show the sentence as fencers will read it,
updated as the conditions change.

Confirming the dialog SHALL update the row in the tab's draft, to be saved with
the tab's other changes. Cancelling it SHALL change nothing.

A condition the server would refuse SHALL be stated in the dialog, at that
condition, before the dialog can be confirmed.

The dialog SHALL be a dialog of its own and not the discipline identity dialog.
Criteria do not freeze with a discipline's identity (`discipline-identity`), and
they stay editable on every discipline.

#### Scenario: Adding criteria
- **WHEN** the organizer opens the qualification dialog on a discipline without criteria, appends "HEMA Rating below 1400", confirms and saves the tab
- **THEN** the discipline's row states "Kvalifikace: HEMA Rating pod 1400" with a control to edit it

#### Scenario: Category named
- **WHEN** the organizer opens the dialog on an individual open steel longsword discipline
- **THEN** the dialog offers HEMA Rating, HEMA Rank and free text, and states that the figures are read from the HEMA Ratings category "Longsword (Mixed & Men)"

#### Scenario: Rank limited to the active, stated
- **WHEN** the organizer opens the dialog on a discipline offering HEMA Rank
- **THEN** the dialog states that only fencers active within the last 24 months hold a rank, and that a rating condition reaches the inactive

#### Scenario: Team discipline offers free text only
- **WHEN** the organizer opens the dialog on a team discipline
- **THEN** only free text is offered, and the dialog says why

#### Scenario: The preview follows the conditions
- **WHEN** the organizer changes a condition's bound from "pod" to "alespoň" in the dialog
- **THEN** the sentence beneath the list changes at once to read "alespoň"

#### Scenario: Cancelling changes nothing
- **WHEN** the organizer edits the conditions in the dialog and cancels
- **THEN** the row states the criteria it stated before, and the tab reports no further unsaved changes than before

#### Scenario: A frozen discipline keeps its criteria editable
- **WHEN** a discipline's identity is frozen because registrations reference it
- **THEN** its row still offers the qualification dialog

#### Scenario: An empty range stated in the dialog
- **WHEN** the organizer enters "HEMA Rating alespoň 1400" and "HEMA Rating pod 1200" in the dialog
- **THEN** the dialog states the range as empty at those conditions and cannot be confirmed until it is resolved

### Requirement: The criteria read as one sentence
Criteria SHALL be stated as one sentence, identical for the organizer and the
fencer. The sentence is:

- the label "Kvalifikace" ("Qualification" in English) and a colon
- then the conditions in their order, joined as a list in the reader's
  language: in Czech "A, B a C", in English "A, B and C"

A HEMA Ratings condition SHALL read:

| condition | Czech | English |
|---|---|---|
| rating, at least X | HEMA Rating alespoň X | HEMA Rating at least X |
| rating, below X | HEMA Rating pod X | HEMA Rating below X |
| rank, in the top X | HEMA Rank v top X | HEMA Rank in the top X |
| rank, outside the top X | HEMA Rank mimo top X | HEMA Rank outside the top X |

The threshold SHALL be written in plain digits with no grouping, as HEMA Ratings
writes it.

A free-text condition SHALL be presented as typed, in the tournament's words
whatever the reader's language. It SHALL be plain text, not markdown
(`organizer-prose`).

The sentence SHALL NOT name the HEMA Ratings category. The discipline's name
states its weapon, and the dialog names the category for the organizer.

#### Scenario: Three conditions in Czech
- **WHEN** a discipline carries, in order, "HEMA Rating below 1400", "HEMA Rank outside the top 300" and the free text "bez medaile na turnaji o 30 a více lidech", and a Czech reader views it
- **THEN** it reads "Kvalifikace: HEMA Rating pod 1400, HEMA Rank mimo top 300 a bez medaile na turnaji o 30 a více lidech"

#### Scenario: The same discipline in English
- **WHEN** an English reader views the same discipline
- **THEN** it reads "Qualification: HEMA Rating below 1400, HEMA Rank outside the top 300 and bez medaile na turnaji o 30 a více lidech"

#### Scenario: Free text is not markdown
- **WHEN** a free-text condition reads `**jen** [členové](https://example.com)`
- **THEN** it is presented with those characters as typed, and no emphasis or link is rendered

### Requirement: The sentence is presented beside its discipline
Where a discipline carries criteria in force, the sentence SHALL be presented in
these places:

- **On the tournament's information screen (`fencer-home`) and in the Setup
  preview.** It is a subordinate line of its own beneath the discipline, below
  the line carrying its when, where and ruleset, in the same type as that line.
- **On the registration form.** It is an indented line beneath the discipline's
  row. For an individual discipline it goes beneath the discipline's when and
  where and above its free places. For a team discipline it goes beneath the
  roster bounds.
- **On the discipline's row in Setup**, as fixed by "Criteria are entered in a
  dialog".

The criteria in force are a discipline's conditions when the tournament's
qualification feature is on, less any HEMA Ratings condition whose discipline no
longer maps to a category. The fencer-facing answer SHALL carry only the
criteria in force. A fencer's client SHALL therefore never receive a condition
it would have to decide not to show (`public-browsing`, The public detail
carries no organizer's business).

The sentence SHALL NOT be added to the confirmation email, the fencer's
registration summary, the tournament cards, the entrant rosters, the console's
export tables, or any export.

A discipline without criteria in force SHALL be presented exactly as it is
without this capability.

#### Scenario: Read on the information screen
- **WHEN** a fencer opens the detail of a tournament whose Basic longsword states "HEMA Rating below 1400"
- **THEN** the Basic discipline shows a line reading "Kvalifikace: HEMA Rating pod 1400" beneath its when, where and ruleset line, and the other disciplines show none

#### Scenario: Read on the registration form
- **WHEN** the same fencer opens the registration form
- **THEN** the Basic row carries the same sentence beneath its when and where and above its free places

#### Scenario: The organizer reads what the fencer reads
- **WHEN** the organizer opens the Setup preview of that tournament
- **THEN** the Basic discipline carries the same sentence, word for word, as the fencer's detail

#### Scenario: The confirmation email is unchanged
- **WHEN** a fencer registers for the Basic discipline
- **THEN** the confirmation email names the discipline as before and carries no qualification sentence

#### Scenario: A discipline without criteria is unchanged
- **WHEN** a tournament has the qualification feature on and a discipline carries no conditions
- **THEN** that discipline is presented on the detail and the form exactly as it was before this capability existed


# etl-console Specification

## Purpose
Provide the organizer console: a phase-tabbed fencer table with per-row status, HR matching review, deterministic reruns, operation parameters, and reversible row deletion.

## Requirements

### Requirement: Phase-tabbed fencer table
The organizer console SHALL present phase tabs in the fixed order Setup, Import, Fencers, Teams, Matching on HR, Deduplication, Payments, Mail, Queue, Export. Teams stands immediately after Fencers because the two are read together: Fencers lists who will fight, Teams lists the entries those fighters fight under, and a reader moving between them is answering one question. Queue stands before Export because it changes who holds a seat, and Export is what leaves the tournament once nothing further changes it. Every tab, including Setup, SHALL be clickable from every other tab. Selecting a phase tab SHALL change the console's URL to that phase and push a browser history entry, so that Back returns to the previously open phase and a reload reopens the phase on display. The Setup tab (step 0) SHALL present the tournament configuration — identity fields, titular organizers, disciplines, registration window, pricing, and the completeness checklist — instead of a fencer table. Deduplication, Teams, Mail, Queue and Export SHALL likewise replace the fencer table with their own views, as fixed by **Deduplication candidate review**, `team-disciplines`, `mail-console`, `seating-queue` and `export-tables`. The Export tab SHALL present a band of tables derived from the tournament — the fencer list, one per individual discipline, one per extra-item category it offers — rather than one table of its own, and SHALL therefore declare no phase columns. Its fencer table is one tab of that band and remains the fencer table in every respect this requirement fixes.

**The Import tab SHALL show imported rows alone.** In-app registrations SHALL NOT appear there, whatever their state.

**The Fencers tab and every processing tab after it that shows a fencer table SHALL show one and the same set of fencers** — every fencer who will fight, as **The fencer list is the tournament's start field** fixes: the fencers of in-app and imported registrations, those entered by hand, and every member of every team's roster — as that set stands at the moment of viewing, minus the rows a removal earlier in the phase order has already taken out of it (Reversible row deletion). **Payments is the one exception among the tabs that show a fencer table:** it SHALL list that same set without its roster member rows, together with every registration whose holder fights nothing, because what it reads is orders and a member row holds none (**The fencer list is the tournament's start field**). On a tournament with no team discipline the two sets are the same, so Payments lists exactly what Fencers lists. A phase tab SHALL NOT present a state frozen as of some earlier operation; what distinguishes one from another is the columns it shows, the parameter panel of the operation it runs (general rules), the log of manual edits belonging to that phase, and the removals it stands after. A phase whose operation has already run and one whose operation has not therefore differ in what the rows say, never in which fencers are listed.

Deduplication is the other tab after Fencers whose population differs. It differs because it shows candidate groups rather than the fencer table at all; which rows may become candidates is fixed by **The fencer list is the tournament's start field**.

A phase whose operation concerns a small and usually empty subset of the fencers SHALL NOT be given the fencer table for that reason: where the work is a handful of rows out of fifty, listing the fifty states the work in the one place it is hardest to see. Deduplication is such a phase and shows its candidates instead.

Which phases are offered SHALL follow the tournament's settings. The Teams phase SHALL be offered only while the team disciplines feature is on (`tournament-features`). **The Import phase SHALL be offered only on a manual tournament** (`table-import`): an automatic tournament's entrants register in the application or are entered by hand, and neither arrives by file. **The Queue phase SHALL be offered only on an automatic tournament** (`tournament-mode`): a manual tournament never places anyone in a queue, so the phase would hold a capacity mark with nothing to act on. **The Payments phase SHALL be offered on every tournament**, whoever handles its payments: where Squire handles them it holds what it holds today, and where it does not it is boned out to the settled mark alone (`payments`). It is the place a reader looks for who has paid, and that answer SHALL NOT move to another phase depending on a setting the reader may not know about. **The Mail phase SHALL be offered on every tournament**: where Squire writes little or nothing to the entrants, their addresses are still there to be copied. The remaining phases SHALL always be offered, since they are what every tournament is made of. Whichever phases are offered SHALL keep the fixed order above; a setting removes phases, it never reorders them.

A phase's **columns** SHALL remain a property of that phase. Where a phase's contents follow a tournament's settings, it SHALL be the phase that branches, not its column table — so that no column has to be understood as sometimes present.

A phase the mode does not offer SHALL NOT be reachable by its URL either. Addressing it SHALL open the console on the phase it opens on by default rather than on an empty view, so that a bookmark saved before a feature was turned off still lands somewhere useful.

#### Scenario: Switching phases
- **WHEN** the organizer switches from Matching on HR to Payments
- **THEN** the table re-renders with payment columns and the Payments parameter panel and edits log, over the same fencer list less its roster member rows, and the URL names the Payments phase

#### Scenario: Import shows imported rows alone
- **WHEN** a manual tournament has ten registrations entered by other roads and a five-row imported batch, and the organizer opens Import
- **THEN** the five imported rows are listed and none of the ten registrations is

#### Scenario: Fencers shows both populations
- **WHEN** the same organizer opens Fencers
- **THEN** all fifteen rows are listed together

#### Scenario: Teams stands beside Fencers
- **WHEN** an organizer of a tournament with a team discipline reads the phase tabs
- **THEN** Teams is the tab immediately after Fencers

#### Scenario: A phase after a deletion lists fewer rows
- **WHEN** the organizer deletes one of those fifteen rows on Fencers and then opens Payments
- **THEN** fourteen rows are listed there, and Fencers still lists fifteen

#### Scenario: Duplicates stand until deduplication
- **WHEN** one fencer is present once as an in-app registration and twice in the imported batch, and deduplication has not yet run
- **THEN** that fencer occupies three rows in the Fencers table

#### Scenario: Deduplication lists candidates, not fencers
- **WHEN** the organizer opens Deduplication on a tournament of fifty fencers among whom the operation raised two candidate groups
- **THEN** the two groups are shown and the fencer table is not, and the fifty fencers remain listed on Fencers

#### Scenario: Setup tab
- **WHEN** the organizer opens the Setup tab
- **THEN** the tournament configuration forms and completeness checklist are shown in place of the fencer table

#### Scenario: Returning to Setup
- **WHEN** the organizer is on any processing tab and clicks the Setup tab
- **THEN** the Setup phase opens; the tab's full visual extent accepts the click

#### Scenario: Back returns to the previous phase
- **WHEN** the organizer moves from Import to Fencers and presses Back
- **THEN** the Import phase is shown again

#### Scenario: Payments phase absent without the feature
- **WHEN** the organizer opens the console of a tournament whose payments setting is off
- **THEN** no Payments phase is offered, and the other phases its mode allows behave as usual

#### Scenario: Teams phase absent without the feature
- **WHEN** the organizer opens the console of a tournament whose team disciplines feature is off
- **THEN** no Teams phase is offered

#### Scenario: Stale bookmark to a hidden phase
- **WHEN** an organizer opens a saved URL naming the Teams phase of a tournament whose team disciplines feature has since been turned off
- **THEN** the console opens on its default phase rather than on an empty Teams view

#### Scenario: Phase reappears with its feature
- **WHEN** the organizer of a tournament that handled its own payments switches it to Squire handling them
- **THEN** the Payments phase, which was present all along, gains the queues, the intake and the transactions in its fixed place between Deduplication and Export — what returns with the setting is the phase's contents, not the phase

#### Scenario: No Import on an automatic tournament
- **WHEN** the organizer opens the console of an automatic tournament, or a saved URL naming its Import phase
- **THEN** no Import phase is offered, and the URL opens the console on its default phase

#### Scenario: Queue before Export
- **WHEN** the organizer reads the phase tabs of an automatic tournament
- **THEN** Mail follows Payments, and Queue stands between Mail and Export

#### Scenario: No Queue on a manual tournament
- **WHEN** the organizer opens the console of a manual tournament, or a saved URL naming its Queue phase
- **THEN** no Queue phase is offered, and the URL opens the console on its default phase

#### Scenario: Export is a band of tables
- **WHEN** the organizer opens Export
- **THEN** a band of tables derived from the tournament is shown in place of the single fencer table, and the fencer list is one of its tabs

#### Scenario: Payments lists orders on a team tournament
- **WHEN** a tournament holds sixteen registrations, each entering one team, and the rosters of those teams hold fifty-nine members, among them the sixteen holders
- **THEN** Fencers lists fifty-nine rows, and Payments lists sixteen rows, one per registration

#### Scenario: Mail on a manual tournament
- **WHEN** the organizer opens the console of a manual tournament
- **THEN** Mail is offered between Payments and Export

### Requirement: Console addressed by tournament and phase
The console SHALL be addressed by the URL `/organizer/:slug/console/:phase`, where `:slug`
identifies the tournament and `:phase` names the open phase tab; `/organizer/:slug/console`
without a phase segment SHALL open the Fencers phase. The console SHALL resolve the tournament
from `:slug` through the API on its own, so that it opens from a URL alone, with no
tournament object handed to it by the picker or by any other screen. While it resolves the
tournament it SHALL show the design system's static loading text, never a spinner or an
animated progress indicator.

A slug naming no tournament, or one the account may not open, SHALL render the not-found
screen (`routing`) rather than an empty console. A phase segment outside the console's known
phases SHALL do the same rather than silently opening a default phase.

Creating a tournament from the picker SHALL land the creator on that tournament's Setup
phase URL, which is how `tournament-admin`'s create-from-picker requirement is now satisfied.

#### Scenario: Console opened by URL alone
- **WHEN** an organizer opens `/organizer/spring-open-2026/console/dedup` in a fresh tab, having never visited the picker in that session
- **THEN** the console loads that tournament itself and opens on the Deduplication phase

#### Scenario: Phase omitted from the URL
- **WHEN** an organizer opens `/organizer/spring-open-2026/console`
- **THEN** the Fencers phase is shown

#### Scenario: Console survives a refresh
- **WHEN** the organizer refreshes the browser while the Payments phase is open
- **THEN** the same tournament's Payments phase is shown again

#### Scenario: Unknown tournament
- **WHEN** an organizer opens `/organizer/no-such-thing/console`
- **THEN** the not-found screen is shown

#### Scenario: Creation lands on Setup
- **WHEN** an organizer creates a tournament from the picker
- **THEN** they arrive at `/organizer/<new-slug>/console/setup` with the Setup phase open

### Requirement: The console states what it is waiting for on a draft
On an unpublished tournament every phase the tournament's settings offer SHALL still be
drawn, in its fixed place in the phase order, and none of them SHALL act. Each such
phase SHALL state, in place of its own body, that the work it holds begins at
publication.

Drawn rather than hidden, because a tab that vanishes teaches nothing about when it
returns, and "where did Import go?" is a question the surface raises and should
therefore answer. The console has settled this twice already: the Payments phase on a
tournament Squire collects nothing for is boned out rather than removed, and a
published tournament's mode is stated rather than hidden.

The statement SHALL be made once per phase, in the phase's body. It SHALL NOT be
repeated on the tab, on each panel, or beside each control the phase would otherwise
offer: a phase whose five panels each explain the same wait states it four times too
often.

Setup SHALL be exempt and SHALL behave exactly as it does on a published tournament,
being what a draft is for.

The phase order, which phases the settings offer, and the URL a phase is addressed by
SHALL be unaffected by publication. A draft's phase is reachable, states its wait, and
becomes the phase it always was when the tournament is published — what publication
changes is the body, never the strip.

#### Scenario: A draft's phases are present and inactive
- **WHEN** an organizer opens the console of a draft
- **THEN** every phase its settings offer appears in the usual order, and each one other than Setup states that its work begins at publication instead of showing its table, panels or controls

#### Scenario: Setup is untouched
- **WHEN** the organizer opens Setup on that draft
- **THEN** the configuration forms and the completeness checklist are shown and save as usual

#### Scenario: The wait is stated once
- **WHEN** the organizer opens the Payments phase of a draft, which on a published tournament carries five views and a table
- **THEN** the phase states its wait once, rather than once per view

#### Scenario: A phase is addressable on a draft
- **WHEN** the organizer opens a URL naming the Matching on HR phase of a draft
- **THEN** the console opens on that phase and states its wait, rather than redirecting to the default phase

#### Scenario: Publication turns the phases on
- **WHEN** the draft is published and the organizer returns to the console
- **THEN** every phase shows its own body, with no phase having moved or changed its address

### Requirement: Per-row phase status
Processing status SHALL be tracked per row, not globally. A row originating from in-app registration SHALL enter structured and HR-bound — it belongs to the fencer list from the moment it is created and SHALL never appear in the Import view — so Matching is satisfied for it at birth. An imported row SHALL enter unstructured and unmatched and SHALL traverse matching and deduplication. A manually entered row SHALL enter structured, its fields having been chosen from the tournament's own structure, but unmatched unless the organizer supplied a HEMA Ratings id, and SHALL traverse matching and deduplication as an imported row does.

The three populations SHALL coexist in one table without being separated: a phase showing the fencer table SHALL NOT hide rows for which its operation is already satisfied, and SHALL NOT group or mark rows by which population they came from beyond what the Import view's own scope already implies. A phase that shows no fencer table is not selecting among the fencers by their status; it is not listing them at all, and this requirement says nothing about it.

#### Scenario: Mixed table
- **WHEN** the table contains native registrations and freshly imported rows
- **THEN** native rows show as matched while imported rows still await matching, in the same view

#### Scenario: Registration never appears in Import
- **WHEN** a fencer registers in the application while an imported batch is present
- **THEN** their row joins the fencer list and the Import view is unchanged

#### Scenario: A phase without a fencer table selects nothing
- **WHEN** the organizer opens Deduplication, where only candidate groups are shown
- **THEN** no row is hidden for having satisfied the operation, because no fencer table is presented from which to hide it

#### Scenario: Manual row awaits matching
- **WHEN** a fencer is entered by hand without a HEMA Ratings id
- **THEN** their row appears on the fencer list awaiting matching, beside imported rows in the same state

### Requirement: HR matching review
The Matching phase SHALL present each row as a ledger line per **The ledger
idiom**: the registered name, nationality and club as the claim; the HR columns
(HRID, HR_Name, HR_Nat, HR_Club) as the evidence; and a per-row match verdict.
The verdict SHALL be one of confirmed, found, proposed, no match, or unmatched,
and SHALL distinguish those owing the organizer work from those that do not.

The evidence register SHALL state the profile's nationality as its two-letter
ISO country code, whatever vocabulary the source spells it in, so that it can be
read
against a claim written in codes without the reader taking a difference in
spelling for a difference in country. Where no country can be identified the
source's own words SHALL stand — a spelling the system cannot read is still the
evidence it has.

The organizer SHALL ratify a proposed match in one action on the row. From any
row, whatever its verdict, the organizer SHALL be able to search the fighters
index and select a different profile, or mark the fencer as having no HR
profile. Entering a HEMA Ratings id directly into the row SHALL be a verdict,
carrying the same weight and the same consequences as a selection made by
search. Each resolution SHALL persist as a rule.

A resolution SHALL read in the manual-edits log as **one entry**. Binding an id,
the verdict that binding reaches, the canonical name it promotes, the registered
name that promotion displaces, and the evidence register it moves are one
decision by one organizer; as separate entries they would report a single click
several times over. The entry SHALL state what the organizer decided — the id
where the resolution moved it, and the verdict where it did not.

#### Scenario: Resolving an uncertain match
- **WHEN** the organizer confirms the suggested profile on a row marked proposed
- **THEN** the row becomes confirmed, the hr_id is bound, and the decision survives future reruns

#### Scenario: One vocabulary down the evidence column
- **WHEN** the fighters index records a fencer's country as an English name
- **THEN** the row states it as a two-letter ISO code, and every row states it the same way whatever the verdict and whenever the verdict was reached

#### Scenario: Comparing claim against evidence
- **WHEN** the organizer reviews a row whose registered name, club or nationality differs from the matched profile's
- **THEN** both sets of values are visible on the row at once, without opening anything

#### Scenario: One decision, one entry
- **WHEN** the organizer confirms a proposed match and the canonical name is promoted over the registered one
- **THEN** the log carries a single entry for that row, naming the verdict reached, and the promotion is visible on the row rather than as further entries

#### Scenario: A typed id is a verdict
- **WHEN** the organizer types a HEMA Ratings id into a row's HRID cell
- **THEN** the row's verdict becomes confirmed and the id's consequences follow, as though the profile had been selected by search

#### Scenario: Settled rows are still revisable
- **WHEN** the organizer opens the search on a row already reading found or confirmed
- **THEN** an alternative profile may be selected, and the new verdict supersedes the old one

### Requirement: HR identity in the phases after matching
On every phase after Matching — Deduplication, Payments and Export — the three
identity columns (name, nationality, club) of every row those phases display
SHALL state the values of the HEMA Ratings profile the row is bound to, not the
values the fencer registered under or an import file spelled. On Payments and
Export those rows are the fencer table's; on Deduplication they are the member
rows and the conclusion row of each candidate group. The profile's nationality SHALL be stated as the
two-letter ISO country code, the same reading the Matching evidence register
uses, so that one identity column speaks one vocabulary down its whole length.

Where a row is bound to no profile — never matched, or resolved as having none —
those columns SHALL state the registered name, nationality and club, rendered in
italic. The italic SHALL be the whole of the marking: no dash, no badge, no
second column. A row without a profile therefore stays identifiable and stays
comparable against its neighbours, while a reader can see at a glance which lines
of the table the profile stands behind.

The identity columns SHALL be read-only on those phases, whether HR-backed or
italic. An HR-backed value belongs to the profile and is changed by rebinding the
id on Matching; a registered value is corrected where it is claimed, on the
fencer list or on Import. Identity cells SHALL be editable on Import and on the
fencer list, and nowhere else.

**Matching SHALL open no cell but the binding.** Its table exists to be read:
the claim on one side, the register's evidence on the other. The claim is the
text the evidence is judged against, so editing it there would move the answer
while the question is being asked, and a reader returning to the row could not
tell which side had been changed. Only `hr_id` and the verdict beside it SHALL
be editable there; a wrong claim is corrected one tab to the left, where the row
is plainly a row.

The conclusion row of a deduplication candidate group is the one exception, and
only where no profile stands behind the group: choosing which registered
spelling the merged record keeps is the merge's own decision and is taken
nowhere else. Where the group's records are bound to a profile, its identity
cells state the profile's values and stay read-only like every other cell of
these phases.

Matching itself SHALL keep the claim-beside-evidence layout fixed by **HR
matching review** unchanged: the registered values and the HR register are shown
side by side there, because comparing them is what the phase is for.

#### Scenario: A matched row is identified by its profile
- **WHEN** the organizer opens Deduplication on a candidate group whose records are bound to a profile reading `Lukas Mueller`, `Germany`, `Berlin Schwert`, registered as `Lukáš Müller`, `DE`, `Berlin`
- **THEN** the group's member rows and its conclusion read `Lukas Mueller`, `DE`, `Berlin Schwert`, upright

#### Scenario: An unmatched row keeps its own words
- **WHEN** the organizer opens Deduplication on a candidate group no profile is bound to
- **THEN** its member rows state the name, nationality and club each record registered under, in italic, and not an em dash

#### Scenario: One vocabulary down the identity column
- **WHEN** two matched rows sit side by side and the index spells one country in English and the other as a code
- **THEN** both nationality cells read the two-letter ISO code

#### Scenario: The same reading on every later phase
- **WHEN** the organizer moves from Deduplication to Payments and on to Export
- **THEN** each phase identifies the row the same way, HR-backed values upright and registered values in italic

#### Scenario: Identity is not rewritten after matching
- **WHEN** the organizer clicks a name, nationality or club cell of the fencer table on Payments or Export, or of a member row on Deduplication
- **THEN** no edit opens, and no field-edit rule can be created from those cells on those phases

#### Scenario: A bound group's identity is not the merge's to decide
- **WHEN** the organizer opens the conclusion of a candidate group whose records are bound to a profile and clicks its name cell
- **THEN** no edit opens, and the cell states the profile's name

#### Scenario: An unbound group's identity is the merge's to decide
- **WHEN** the organizer opens the conclusion of a candidate group no profile is bound to and clicks its name cell
- **THEN** the cell opens, offering each member's registered spelling and accepting one typed in

#### Scenario: Corrections still have their place
- **WHEN** the organizer clicks the same fencer's name cell on the fencer list
- **THEN** the cell opens for editing as before, and the correction persists as a rule

#### Scenario: Matching still compares claim against evidence
- **WHEN** the organizer opens Matching on a row whose registered club differs from the matched profile's
- **THEN** both the registered values and the HR register are visible on the row at once, unchanged by this requirement

#### Scenario: Resolving a match changes how later phases read the row
- **WHEN** the organizer binds a profile to a row that had none and then opens Payments
- **THEN** the row's identity columns state the profile's values, upright, where they had been the registered ones in italic

### Requirement: Deduplication candidate review
The Deduplication phase SHALL present the tournament's candidate duplicate
groups in place of the fencer table, and SHALL list nothing else: a fencer no
candidate names is not this phase's business, and listing them all states the
work in the one place it is hardest to see.

Each candidate group SHALL be presented as a table of its own, one row per member
record, stating that record's fixed number, its identity per **HR identity in the
phases after matching**, its email, its registration moment, its disciplines, its
weapon rentals, its afterparty and its note. Beneath the members, separated by a
rule, the group SHALL state its **conclusion**: the merged record the system
recommends, in the same columns as the members, so that what a merge would keep
and what it would drop are read down one column. The group SHALL name what raised
it — the HEMA Ratings id its records share, or the classifier's band — and SHALL
carry the merge note prepared for it.

The conclusion SHALL be editable before it is confirmed. An editable cell SHALL
offer the members' own values for that field as choices and SHALL accept a value
typed in. A field holding a list SHALL be edited by including or excluding each
value the members carry between them. The merge note SHALL be editable as prose.
Confirming SHALL record the conclusion as the organizer left it, never the
recommendation it started from. The HEMA Ratings id SHALL NOT be editable in the
conclusion: binding a profile is Matching's verdict and is reached there.

Every group SHALL carry one of three verdicts and SHALL state which: awaiting a
decision, merged, or kept separate. A group SHALL read as merged while a merge
rule for it stands and SHALL NOT read as merged otherwise, so that withdrawing
the merge from the manual-edits log returns the group to those awaiting a
decision rather than leaving it settled and unmerged. A group merged by the
operation itself SHALL be listed with the rest, stating that the machine decided
it.

From any group, whatever its verdict, the organizer SHALL be able to reach the
opposite verdict in one action, and to reopen the conclusion, edit it, and
confirm it again. Confirming a merge SHALL replace whatever merge stood for that
group rather than adding a second one.

The phase SHALL state how many groups await a decision. Where none does — the
ordinary case — it SHALL say so in one sentence and offer the operation's run,
rather than presenting an empty table. The phase's rail SHALL keep the run
control and the phase's manual-edits log, as every processing phase does.

Groups the operation discarded as too weak to raise SHALL NOT be listed: they
exist to keep false positives off the screen, and listing them would return them
to it.

A merge SHALL read in the manual-edits log as **one entry**, as a match
resolution does. The values the merge decided, the merge note it recorded and the
absorption it performed are one decision by one organizer; as separate entries
they report a single click once for every field that happened to differ, and a
field that merged one empty value onto another reports a change that changed
nothing. The entry SHALL state the absorption — which row went into which — and
the values SHALL be applied without appending to the log. Undoing that entry
SHALL reverse the whole merge, values included.

#### Scenario: Only candidates are listed
- **WHEN** the operation has raised two candidate groups among fifty fencers and the organizer opens Deduplication
- **THEN** two group tables are shown, and the forty-six fencers no group names appear nowhere on the phase

#### Scenario: A group states its members and its conclusion together
- **WHEN** the organizer opens a group of two records, one carrying a club and the other a later note
- **THEN** both records are listed as rows, and beneath them the conclusion states the merged record in the same columns, with the merge note

#### Scenario: Choosing a member's value
- **WHEN** the organizer opens the conclusion's name cell of a group whose records read `Jan Novák` and `Novák Jan`
- **THEN** both spellings are offered as choices, and choosing one puts it in the conclusion

#### Scenario: Typing a value the members do not carry
- **WHEN** the organizer types a name into the conclusion's name cell that neither record spelled
- **THEN** the typed value stands in the conclusion, and confirming records it

#### Scenario: A list field is edited by inclusion
- **WHEN** one record entered longsword and the other longsword and rapier
- **THEN** the conclusion offers both disciplines, each removable, and confirms with those left in

#### Scenario: An edited conclusion is what takes effect
- **WHEN** the organizer edits the recommended club and confirms the merge
- **THEN** the surviving record carries the edited club, not the recommended one

#### Scenario: The id is not rebound here
- **WHEN** the organizer clicks the HEMA Ratings id cell of a conclusion
- **THEN** no edit opens

#### Scenario: An automatic merge is visible
- **WHEN** the operation merged a group of its own accord
- **THEN** the group is listed as merged, stating that the machine decided it

#### Scenario: An automatic merge is one action from being undone
- **WHEN** the organizer disagrees with such a merge and asks for the records to be kept separate
- **THEN** the merge is withdrawn, the records stand apart again, and the group reads as kept separate by the organizer

#### Scenario: Withdrawing a merge in the log reopens the group
- **WHEN** the organizer removes a merge from the phase's manual-edits log
- **THEN** the group returns to those awaiting a decision and is counted again

#### Scenario: A settled group can be decided again
- **WHEN** the organizer opens a group kept separate earlier and merges it
- **THEN** the merge takes effect and the group reads as merged, without a second merge standing beside the first

#### Scenario: A merge reads as one entry
- **WHEN** the organizer confirms a merge that changed a club, wrote a merge note and absorbed a row
- **THEN** the phase's log carries a single entry for that decision, naming the absorption, and no entry for any field the merge decided

#### Scenario: A field that changed nothing says nothing
- **WHEN** a merged field replaces one empty value with another
- **THEN** no entry reports it

#### Scenario: Undoing the entry undoes the whole merge
- **WHEN** the organizer removes that entry from the log
- **THEN** the absorbed row returns, the merged values are gone from the survivor, and the group awaits a decision again

#### Scenario: Nothing to decide
- **WHEN** no candidate group stands
- **THEN** the phase says so in one sentence and offers the run, showing no table

### Requirement: Rerun
The organizer SHALL be able to rerun processing at any time. A rerun SHALL recompute the table deterministically from source records, the persisted rule set, and current operation parameters. Previously materialized LLM decisions SHALL NOT be re-invoked; only rows without decisions may trigger LLM processing.

#### Scenario: Rerun after new import
- **WHEN** the organizer imports additional rows and reruns
- **THEN** existing rows keep their decisions and edits, and only the new rows are processed

### Requirement: Operation parameters
An operation whose behaviour the organizer tunes SHALL expose its own parameters in the phase that runs it — the matching similarity threshold in the matching phase, the amount-matching tolerance in the payments phase. Parameter changes SHALL be audited and take effect on the next rerun.

A phase panel SHALL carry only parameters of the operation that phase runs. **Configuration of the tournament itself SHALL NOT be offered in any phase panel**: what the tournament costs, when it happens, and how fencers pay are decisions taken in Setup before publication, and offering them in a phase panel puts a second editor on a field Setup is responsible for. A phase that has no parameters of its own SHALL show no parameter panel rather than an empty one.

#### Scenario: Threshold change
- **WHEN** the organizer lowers the matching similarity threshold and reruns
- **THEN** undecided rows are re-evaluated under the new threshold while resolved rows keep their rules

#### Scenario: Tolerance belongs to the payments phase
- **WHEN** the organizer opens the payments phase during reconciliation
- **THEN** the amount-matching tolerance is offered there and takes effect on the next rerun

#### Scenario: No tournament configuration in a phase panel
- **WHEN** the organizer looks for the payment mode, the deposit, a tournament date, or a price in any console phase panel
- **THEN** none is offered, and Setup is the only place each can be edited

#### Scenario: A phase with no parameters shows no panel
- **WHEN** the organizer opens a phase whose operation has no tunable parameters
- **THEN** no parameter panel is shown for it

### Requirement: Reversible row deletion
Deleting a row SHALL be a manual, reversible operation: the row is excluded from active views and exports but remains restorable. Both deletion and restoration SHALL persist as rules.

**A row standing for a live registration SHALL NOT be deleted.** Deletion settles what the table holds, and a live registration is not a record to tidy away but a person holding a seat. Taking only the row away left that seat held and its clocks and payments running, unseen. Such a row SHALL offer **Zrušit registraci** in deletion's place (`registration`, An organizer may cancel a registration), and a deletion asked of it SHALL be refused with a reason naming the registration. A row whose registration has expired, an imported or hand-entered row not yet issued, and a row of import noise remain deletable and restorable as before. A row deleted while holding a live registration before this rule stood SHALL stay deleted and restorable; restored, it offers cancellation like any other.

A deleted row SHALL be listed on the phase whose deletion removed it and on every phase before that one in the fixed phase order, marked as deleted; the phases after it SHALL NOT list the row at all. The deletion is a decision taken at one step, and the steps that follow stand after it.

**Rows SHALL be removed and restored on Import and on the fencer list alone.** Those two are where the roster is settled; every phase after them reads it. A delete offered at the end of a row about money reads as an action on the money, and one at the end of a row about an HR profile reads as unbinding the profile — neither is what it does, and both are reachable one tab to the left where the row is plainly a row. A phase that offers no removal SHALL offer no restoration either, and SHALL attribute no deletion to itself.

Within those two phases the offer to restore a row SHALL be made wherever the row is listed, so that a row can always be brought back from the phase that removed it. Removing the deletion from that phase's manual-edits log SHALL restore the row equally.

A phase that lists no fencer table neither removes rows nor lists removed ones, and no deletion SHALL be attributed to it. A deleted row SHALL NOT be raised as a deduplication candidate, and a candidate group SHALL lose a member a deletion took out of the table.

A row a merge absorbed SHALL NOT be listed on any phase but Import, whatever phase the merge was decided on: a merge states that two rows are one fencer, which is true of every phase, and it is undone by withdrawing the merge rather than by restoring the row.

Whether a row is listed SHALL NOT change what the sheet holds: a hidden row remains in the projection, in the audit, and in the manual-edits log that names it.

#### Scenario: Delete and restore
- **WHEN** the organizer deletes a withdrawn fencer's row and later restores it
- **THEN** the row disappears from views and exports, then returns with its full history intact

#### Scenario: Gone from the phases that follow
- **WHEN** the organizer deletes a row on Fencers and moves through Matching on HR, Payments and Export
- **THEN** none of those tables lists the row

#### Scenario: A deleted row is no longer a duplicate of anything
- **WHEN** the organizer deletes one of two rows a deduplication candidate group named, and opens Deduplication
- **THEN** the group no longer stands as a candidate

#### Scenario: Still there where it was deleted
- **WHEN** the organizer returns to Fencers after deleting a row there
- **THEN** the row is listed, struck through, and offers to be restored

#### Scenario: The later phases offer nothing on a row
- **WHEN** the organizer opens Matching on HR, Payments or Export
- **THEN** no row offers to be deleted or restored, and a row deleted on Fencers is simply absent

#### Scenario: Restoring returns it to every phase
- **WHEN** the organizer restores a row deleted on Fencers
- **THEN** every phase lists it again, unmarked

#### Scenario: The edits log still names a hidden row
- **WHEN** an entry of the Fencers log names a row deleted on Import
- **THEN** the entry still names that row by its fixed number and the fencer's name, though no table on Fencers lists it

#### Scenario: An absorbed row is not listed again
- **WHEN** deduplication merges an imported row into an in-app registration and the organizer opens Fencers
- **THEN** the absorbed row is not listed there, and the Import view still shows it marked as absorbed

#### Scenario: A live registration is cancelled, not deleted
- **WHEN** the organizer opens the actions of a fencer-list row standing for a reserved registration
- **THEN** Zrušit registraci is offered and deletion is not

#### Scenario: The server refuses the deletion
- **WHEN** a deletion is asked of a live registration's row by any route
- **THEN** it is refused with a reason naming the registration, and no rule is written

#### Scenario: An expired registration's row may still be tidied
- **WHEN** the organizer deletes the row of a reservation that has expired
- **THEN** the row is deleted and remains restorable

### Requirement: Registration moment in the fencer table
The console's fencer table SHALL state each row's registration moment as a day
and a clock time together, never as a day alone. The clock SHALL be shown on
the 24-hour scale to the minute; seconds SHALL NOT be shown.

The moment SHALL be read in the tournament's own zone — the same zone every
other date and time on that tournament's timeline is read in — so that two
organizers in different places read one registration as the same instant. A
registration moment that carries no zone of its own, as an imported row's does,
SHALL be shown as the wall clock it states, unshifted; it SHALL NOT be
reinterpreted as an instant in the reader's zone or the tournament's.

A row with no registration moment SHALL keep the em dash the table uses for an
absent value. The column SHALL be set in tabular numerals so the moments align
down the column.

#### Scenario: Registration moment carries a zone
- **WHEN** a registration recorded at 15:32 in the tournament's zone is shown in the fencer table
- **THEN** its cell states that day and `15:32`, whatever zone the organizer's browser sits in

#### Scenario: Two registrations on one day
- **WHEN** two fencers registered on the same day, one in the morning and one in the evening
- **THEN** their cells differ by their clock times, and the order the table is sorted in is visible in the column

#### Scenario: Imported row states a bare local time
- **WHEN** an imported row's registration time arrives as a date and time without a zone or offset
- **THEN** its cell states that same date and time, shifted by no zone conversion

#### Scenario: Row without a registration moment
- **WHEN** a row carries no registration moment
- **THEN** its cell shows the em dash, not a fallback date or an empty cell

### Requirement: Readable manual-edits log
Every entry in the manual-edits log SHALL be readable without knowledge of the
system's internals. An entry SHALL identify its row the way the table names that
row — by the row's number and the fencer's name — and never by the row's
internal id. The number SHALL be the row's fixed number, so that an entry keeps
naming the same fencer however the table is later sorted, deleted from, or
merged. A field SHALL be named by its column label. A change that has no
column of its own SHALL be phrased as a sentence rather than a field assignment:
a deletion reads as a deletion, a restoration is absent (it cancels), and a
merge reads as a merge into the named surviving row. Values SHALL be rendered as
the table renders them, with an empty value shown as a dash.

#### Scenario: Deleted row
- **WHEN** the organizer deletes the row of a withdrawn fencer
- **THEN** the log entry names the row by its number and the fencer's name and states that the row is deleted, in place of a `_deleted` field assignment

#### Scenario: Field edit
- **WHEN** the organizer corrects a fencer's club
- **THEN** the log entry names the row and reads as the club's column label with the old and new value

#### Scenario: Merged row
- **WHEN** the organizer confirms a duplicate merge
- **THEN** the absorbed row's entry states that it was merged into the surviving row, named by its number and fencer name

#### Scenario: Entry survives a deletion elsewhere
- **WHEN** an entry names fencer number 12 and the organizer then deletes an earlier row
- **THEN** the entry still names fencer number 12 and the same fencer

#### Scenario: Both languages
- **WHEN** the console is read in Czech
- **THEN** every part of an entry — field labels, the deletion and merge sentences, and rendered values — is Czech

### Requirement: Fixed fencer number
Every row of the fencer list SHALL carry a number that identifies the fencer within the tournament. The number SHALL be allocated once, when the row first enters the tournament — by registration, by import, by manual entry, or by being added to a team's roster — and SHALL NOT change afterwards for any reason: not when the table is sorted, not when an earlier row is deleted or restored, not when a duplicate is merged away, and not when a further import arrives.

A number SHALL NOT be reissued. The number of a row deleted or merged away SHALL remain retired rather than passing to another fencer; a restored row SHALL come back with the number it had.

Clearing the tournament's imported content SHALL be the one exception: the numbers held by the cleared rows SHALL be released, since the tournament is asserting that those rows never existed. No number still held by a row that survives the clear SHALL be reissued.

The number SHALL be allocated in the order rows enter the tournament, which is not necessarily the order the table displays. Where an imported row states a registration moment earlier than that of rows already numbered, the table SHALL sort it into its chronological place and its number SHALL stand out of sequence there. The number counts nobody's position in the list; it names a fencer.

Every view SHALL number its rows by this number, the Import view included. No view SHALL number rows by their line in an uploaded file: a line number describes a file, and the Import view describes what the tournament imported across every file it was given. Import's numbers SHALL therefore be those of the tournament, gaps and all, where rows of other populations were numbered between them.

The number SHALL be written one way wherever it is shown — the fencer table, a duplicate
group, the pointer from a merged row to the row that absorbed it, and the manual-edits
log: as `#23`, in the data face and faded ink, so it reads as a name tag rather than a
figure to compare. The table's column of it SHALL be headed `ID`. The mark `#` SHALL
NOT be given to anything else: a position is headed `Poř.` or carries no heading, and a
HEMA Ratings identifier is written `HR 4321`.

#### Scenario: Deletion does not renumber
- **WHEN** the organizer deletes the third row of a fifteen-row table
- **THEN** the remaining rows keep the numbers they had, and no number moves up

#### Scenario: Merge retires a number
- **WHEN** two rows are merged and the absorbed row disappears
- **THEN** the surviving row keeps its own number and the absorbed row's number is used by no one

#### Scenario: Backdated import numbers out of sequence
- **WHEN** an import brings a fencer whose registration moment precedes existing rows
- **THEN** that row is displayed among the earliest rows while carrying a number higher than theirs

#### Scenario: Import shows the tournament's numbers
- **WHEN** the organizer opens the Import view of a tournament whose imported rows are numbered three, four, seven and eight, in-app registrations holding the rest
- **THEN** those four rows are shown numbered three, four, seven and eight, and no numbering starts again at one

#### Scenario: A second upload continues the numbering
- **WHEN** a second file brings four rows to a tournament numbered one to thirty
- **THEN** they are numbered thirty-one to thirty-four, and the rows of the first file keep the numbers they had

#### Scenario: Manual entry takes the next number
- **WHEN** the organizer enters a fencer by hand into a table whose highest number is forty
- **THEN** that row is numbered forty-one, whatever registration moment it states

#### Scenario: Clearing releases the cleared numbers
- **WHEN** a tournament numbered one to thirty, of which eleven to thirty came from a file, is cleared
- **THEN** the surviving rows keep numbers one to ten and the next row entered is numbered eleven

#### Scenario: A roster member is numbered when it is added
- **WHEN** a fencer adds a member to a team's roster
- **THEN** that member carries a number of its own from then on, and removing and restoring it returns the same number

### Requirement: Order of the fencer list
The fencer list SHALL be ordered by registration moment, earliest first, across all populations together — an imported row, a manually entered row and an in-app registration SHALL interleave by their moments rather than being grouped by origin.

A roster member's moment SHALL be the moment its team's registration was made, and members of one team SHALL be ordered among themselves by their place in the roster. A team therefore stands together in the list, at the moment the team entered, rather than scattering by when each member happened to be typed in. This is the team's own moment, not an invented one.

A row whose registration moment is unknown SHALL be placed after every row that states one, and such rows SHALL keep the order in which they were numbered — which for an imported batch is the order of its file. No substitute moment SHALL be invented for them.

#### Scenario: Populations interleave
- **WHEN** an imported row states a registration moment falling between two in-app registrations
- **THEN** it is listed between them

#### Scenario: Rows without a moment sort last
- **WHEN** an imported batch states no registration times
- **THEN** its rows follow every row that has a moment, in the order they appeared in the file

#### Scenario: Backdated manual entry interleaves
- **WHEN** the organizer enters a fencer by hand with a registration moment falling between two existing rows
- **THEN** it is listed between them rather than at the end

#### Scenario: A team stands together
- **WHEN** a team entered between two individual registrations has four members added over several days
- **THEN** the four are listed together, in roster order, between those two registrations

### Requirement: Import view of everything imported
The Import view SHALL show every row the tournament has imported, from every upload, in the order the rows arrived. Each SHALL be shown as it was read, parsed, and hand-corrected. A row that a later operation has absorbed or deleted SHALL remain listed there, marked as such, rather than disappearing — the view is a record of what the tournament's files contained and how they were understood, not a list of who is competing.

A row SHALL be listed there for as long as it is imported. A later upload that does not carry it SHALL NOT remove it from the view, and neither the upload a row arrived in nor the order the uploads happened in SHALL group or separate rows there.

The Import view SHALL carry the import operation's controls; the fencer list SHALL NOT.

#### Scenario: Absorbed row stays visible
- **WHEN** deduplication merges an imported row into an in-app registration
- **THEN** the row remains in the Import view marked as absorbed, and is gone from the fencer list

#### Scenario: Rows of every upload listed together
- **WHEN** the organizer has uploaded three files and opens the Import view
- **THEN** the rows of all three are listed together in arrival order, with nothing marking where one upload ended and the next began

#### Scenario: An issued row is still an imported row
- **WHEN** an imported row has been issued a registration
- **THEN** it is still listed in the Import view, with its number and its parse problems

#### Scenario: Import controls belong to Import
- **WHEN** the organizer opens the Fencers tab
- **THEN** no file upload is offered there

### Requirement: Two manual-edits logs with two meanings
A correction made on the Import view and a decision made on the fencer list SHALL be recorded in separate logs. The Import log SHALL hold corrections to how a file was read — errata against a batch. The fencer list's log and those of the phases after it SHALL hold the organizer's decisions about fencers.

Re-uploading a corrected file SHALL preserve the Import log's corrections for rows the file did not change, and SHALL NOT disturb the decisions recorded on the fencer list.

#### Scenario: Correction logged against the batch
- **WHEN** the organizer fixes a mangled name on the Import view
- **THEN** the entry appears in the Import log and not in the fencer list's log

#### Scenario: Decision logged against the fencer
- **WHEN** the organizer changes a fencer's club on the fencer list, the fencer having moved between clubs since registering
- **THEN** the entry appears in the fencer list's log and not in the Import log

### Requirement: Manual entry of a fencer
The organizer MAY add a fencer to the fencer list by hand, without a file and without the fencer registering. The action SHALL be offered on the Fencers tab and nowhere else, and SHALL open a dialog rather than an editable blank row — a row is entered whole or not at all. A team is entered by hand from the Teams tab, in a dialog of its own (`team-disciplines`, **A team entered by hand**).

Where the tournament offers a team discipline and no individual one, the Fencers tab SHALL NOT offer the entry, since there is nothing a fencer could be entered into alone. On an automatic tournament it SHALL say in its place that the fencers of a team tournament are its teams' members, added through the rosters on the Teams tab, where a team is entered, and the words SHALL lead to that tab. On a manual tournament it SHALL say nothing there, since a team cannot be entered by hand there either.

**What an entry becomes depends on the tournament's mode.** On an **automatic** tournament it SHALL become a registration at once, as `registration` fixes under **A registration entered by hand**: placed against capacity, carrying a variable symbol, and sent nothing. On a **manual** tournament it SHALL be a source record, as follows in the rest of this requirement.

On a manual tournament a manually entered row SHALL be a source record of the tournament in its own right, a third population beside in-app registrations and imported rows. It SHALL take a fixed number when it is entered, SHALL sort by the registration moment it states, SHALL carry its note, and SHALL travel through matching, deduplication and export exactly as an imported row does. It SHALL be editable and deletable by the same means as any other row.

A manual entry SHALL NOT create an account for the fencer, and SHALL NOT cause any mail to be sent, in either mode. **On a manual tournament it SHALL NOT be given a variable symbol or a payment instruction when it is entered.** It states who is competing; entering it does not enrol them in the application.

On a manual tournament a row SHALL become billable when registrations are issued for the fencer list, which happens as a step of payment intake rather than by any action the organizer takes on this phase (`imported-registrations`). Issuing SHALL apply to manually entered rows and imported rows alike — both state who is competing, and neither is enrolled by arriving. Being issued a registration SHALL NOT cause mail to be sent either, and SHALL NOT create an account.

The Fencers phase SHALL NOT offer an action that issues registrations. An organizer reconciling a payment SHALL NOT have to know that issuing exists, and SHALL NOT be sent to another phase to make the roster billable first.

A manually entered row SHALL NOT appear on the Import view, in any state. The Import view records what a file contained, and a manual entry came from no file.

The entry SHALL be offered whenever the tournament is published, including after registration closes and after seating settles: the fencer at the door on the tournament's day is the case it exists for.

#### Scenario: Entered at the door of an automatic tournament
- **WHEN** the organizer of an automatic tournament enters a fencer by hand for a discipline with a free place, before seating settles
- **THEN** a registration is created at once, seated, carrying a variable symbol, and no mail is sent

#### Scenario: Entered after seating settled
- **WHEN** the organizer of an automatic tournament enters a fencer by hand after seating settled
- **THEN** the registration is placed in the queue, from where the organizer may promote it

#### Scenario: Fencer entered at the door
- **WHEN** the organizer enters a fencer by hand on the Fencers tab
- **THEN** one new row joins the fencer list, carrying a fixed number of its own, in the chronological place its registration moment gives it

#### Scenario: A team tournament's Fencers tab points to Teams
- **WHEN** the organizer opens the Fencers tab of an automatic tournament whose only discipline is a team discipline
- **THEN** no manual entry is offered there, and the panel says that the fencers are the teams' members, added through the rosters on the Teams tab, leading to it

#### Scenario: A manual team tournament's Fencers tab offers nothing
- **WHEN** the organizer opens the Fencers tab of a manual tournament offering a team discipline and no individual one
- **THEN** no manual entry is offered and nothing is said in its place

#### Scenario: Manual entry absent from Import
- **WHEN** the organizer enters a fencer by hand while an imported batch is present
- **THEN** the Import view is unchanged and lists only the file's rows

#### Scenario: Manual entry is not offered on Import
- **WHEN** the organizer opens the Import tab
- **THEN** no manual entry action is offered there

#### Scenario: Manual row deduplicates like any other
- **WHEN** a manually entered fencer shares an hr_id with an imported row
- **THEN** the pair is queued for the organizer's review as a duplicate pair

#### Scenario: Manual row is editable afterwards
- **WHEN** the organizer corrects the club of a manually entered fencer in the table
- **THEN** the correction is recorded in the fencer list's manual-edits log, as it would be for any other row

#### Scenario: No account is created
- **WHEN** a fencer is entered by hand
- **THEN** no account exists for them, no confirmation mail is sent, and no payment instruction is issued

#### Scenario: Entry alone issues no variable symbol
- **WHEN** a fencer is entered by hand on a manual tournament whose payments feature is on
- **THEN** the row carries no variable symbol until the next payment intake issues registrations for the list

#### Scenario: Manual rows are issued alongside imported ones
- **WHEN** a statement is imported against a manual tournament's list holding both imported and manually entered rows
- **THEN** both populations are issued registrations, and neither is sent mail

#### Scenario: The Fencers phase offers no issuing action
- **WHEN** the organizer opens the Fencers tab on a tournament whose rows have no registrations
- **THEN** no action to issue registrations is offered there

### Requirement: Manual entry fields follow the tournament's structure
The manual entry dialog SHALL offer the tournament's own structure rather than a generic fencer form. Disciplines SHALL be offered as the tournament's own offered individual disciplines, by their names. A choice the tournament does not offer SHALL NOT be presented.

**Items follow what the entry becomes.** On an automatic tournament, where the entry is a registration, the items SHALL be offered as the registration form offers them (`registration`): every item the tournament offers, under the form's own sections, each with its price, a quantity up to the item's maximum, and its option where it declares one. An item's capacity SHALL be stated as the form states it, and SHALL NOT limit the entry, since the organizer's own entry is not refused by a full item (`item-capacity`, **The organizer's own entry is not refused**). On a manual tournament, where the entry is a source row, items to borrow SHALL be offered as the items the tournament lends, by their names, and the afterparty SHALL be offered only where the tournament holds one, since a row states nothing more.

Team disciplines SHALL NOT be offered in the dialog. A team is entered from the Teams tab (`team-disciplines`, **A team entered by hand**), not by naming a team discipline on a fencer's row.

Where at least two individual disciplines are chosen, the dialog SHALL offer the participation condition as the registration form does (`registration`, **Participation condition**), as one tick, unticked by default. It SHALL be offered on an automatic tournament only: a manual tournament queues nobody, so the condition would have nothing to govern.

The dialog SHALL additionally take the fencer's name, nationality, club, HEMA Ratings id, e-mail, a registration moment, and a note. The registration moment SHALL default to the present moment in the tournament's own time zone and SHALL be changeable, so that a form received last week can be entered with the moment it was received.

#### Scenario: Only the offered disciplines appear
- **WHEN** a tournament offers three individual disciplines and one team discipline, and the organizer opens the dialog
- **THEN** the three individual disciplines are offered and the team discipline is not

#### Scenario: Rentals named as the tournament names them
- **WHEN** a manual tournament lends a mask and a longsword under those names
- **THEN** those are the items the dialog offers to borrow, and no others

#### Scenario: Items as the form offers them
- **WHEN** an automatic tournament offers a sabre to borrow up to four pieces and a T-shirt with a size, and the organizer opens the dialog
- **THEN** both are offered under the form's sections, the sabre with a quantity up to four and the T-shirt with its size

#### Scenario: A full item is stated, not closed
- **WHEN** an item of an automatic tournament has no free piece left
- **THEN** the dialog states it is sold out and still lets the organizer take it

#### Scenario: No afterparty, no question
- **WHEN** a manual tournament holds no afterparty
- **THEN** the dialog asks nothing about one

#### Scenario: Backdated entry
- **WHEN** the organizer changes the registration moment to a date three days ago and submits
- **THEN** the row is listed among the rows registered that day, not among today's

#### Scenario: The condition offered at the door
- **WHEN** the organizer of an automatic tournament chooses two disciplines in the dialog
- **THEN** the participation condition tick is offered, unticked

### Requirement: Strict validation of a manual entry
A manual entry SHALL be accepted whole or refused whole. The system SHALL NOT repair, guess at, or silently drop any value the organizer supplied.

A name SHALL be required and SHALL NOT be blank. At least one individual discipline or one team SHALL be required, as the registration form requires one or the other: a registration may consist of teams alone (`team-disciplines`, **A team is entered by one registered fencer**). Items alone SHALL NOT suffice on a tournament, as they do not on the form. A discipline SHALL be one the tournament offers as individual. A team SHALL name a discipline the tournament offers as team and SHALL carry a name that is not blank; on a manual tournament an entry carrying a team SHALL be refused. On an automatic tournament an item SHALL be one the tournament offers, in a quantity within its maximum, with its option answered where it declares one and absent where it does not, and items named the manual way SHALL be refused; on a manual tournament items in the form's shape SHALL be refused, and an item to borrow SHALL be one the tournament lends; a HEMA Ratings id SHALL be a whole number; an e-mail SHALL have the shape of an e-mail address; a registration moment SHALL be a readable moment. Nationality, club, e-mail, HEMA Ratings id and note SHALL be optional and, when left empty, SHALL be recorded as absent rather than as an empty value.

A refusal SHALL name the field it refuses and why, SHALL keep everything else the organizer has typed, and SHALL add no row. A refusal SHALL be shown against the field itself, not only as a summary.

An entry duplicating a fencer already on the list SHALL NOT be refused for that reason: duplicates are the deduplication phase's business, and refusing here would prevent the organizer from recording what actually happened.

#### Scenario: Blank name refused
- **WHEN** the organizer submits with no name
- **THEN** the entry is refused, the name field is marked, and no row is added

#### Scenario: No discipline refused
- **WHEN** the organizer submits without choosing a discipline
- **THEN** the entry is refused and says a discipline is required

#### Scenario: A team alone suffices
- **WHEN** an entry names one team and no individual discipline
- **THEN** the entry is accepted

#### Scenario: A team posted to a manual tournament refused
- **WHEN** an entry carrying a team is posted to a manual tournament directly
- **THEN** it is refused with a reason naming teams, and nothing is added

#### Scenario: An unanswered option refused
- **WHEN** the organizer of an automatic tournament takes a T-shirt that declares a size and gives none
- **THEN** the entry is refused, saying which item needs its option, and nothing is added

#### Scenario: Items in the wrong shape refused
- **WHEN** an entry naming a rental the manual way is posted to an automatic tournament directly
- **THEN** it is refused, and nothing is added

#### Scenario: Non-numeric HEMA Ratings id refused
- **WHEN** the organizer types a profile URL into the HEMA Ratings id field
- **THEN** the entry is refused against that field and the rest of the form stands as typed

#### Scenario: Duplicate is allowed through
- **WHEN** the organizer enters a fencer whose name and hr_id match a row already on the list
- **THEN** the row is added, and the pair is left for deduplication to raise

#### Scenario: Empty optional field
- **WHEN** the organizer leaves the club empty
- **THEN** the row is added with no club, and the table shows a dash there

### Requirement: Manual entry of a fencer waits for publication
Entering a fencer by hand SHALL be refused on an unpublished tournament, and the
control that offers it SHALL NOT be presented there.

It is the one path by which a participant could reach a tournament without an import
or an in-app registration, so leaving it open would defeat the rule by the least
visible route available (`tournament-publication`).

#### Scenario: No hand entry on a draft
- **WHEN** the organizer opens the Fencers phase of a draft
- **THEN** the phase states its wait and offers no control to enter a fencer

#### Scenario: The endpoint refuses it too
- **WHEN** a hand-entered fencer is posted to a draft directly
- **THEN** it is refused with a reason naming publication, and the tournament holds no manual row

### Requirement: Where the two source actions live
The Import tab's operation panel SHALL carry both actions that concern a file: uploading one and clearing what has been imported. The Fencers tab's panel SHALL carry the manual entry action, except where the tournament offers a team discipline and no individual one (**Manual entry of a fencer**). On an automatic tournament the Teams tab's panel SHALL carry the entry of a team (`team-disciplines`, **A team entered by hand**). Import SHALL NOT carry either entry, and neither the Fencers tab nor the Teams tab SHALL carry a file's action: each panel holds only the operations its own phase performs.

#### Scenario: Clear belongs to Import
- **WHEN** the organizer opens the Import tab
- **THEN** the upload and the clear action are both offered in its panel

#### Scenario: Fencers offers entry, not clearing
- **WHEN** the organizer opens the Fencers tab of a tournament offering an individual discipline
- **THEN** manual entry is offered and no clear action is

#### Scenario: Teams offers the entry of a team
- **WHEN** the organizer opens the Teams tab of a published automatic tournament
- **THEN** its panel offers entering a team by hand, and no file action

#### Scenario: No team entry on a manual tournament's Teams tab
- **WHEN** the organizer opens the Teams tab of a manual tournament
- **THEN** no entry is offered there

### Requirement: The ledger idiom
Every console phase in which a machine proposes and an organizer ratifies SHALL
present its decision unit as a ledger line carrying three registers together, in
one place, without navigation: the **claim** (what the fencer told us), the
**evidence** (what the consulted source holds), and the **verdict** (what the
system concluded). The decision unit is whatever the decision is about — a row
in Matching, a candidate group of rows in Deduplication, a pairing of a row and
a transaction in Payments — and the ledger line is rendered wherever that unit
lives; this requirement fixes the registers, not the surface. Where the unit is a
group, the verdict register SHALL state the record the decision would produce, in
the same terms as the claim register, so that the two are read against each
other rather than described to the organizer.

No operation SHALL write the claim register. The fencer's own words are rewritten
only by an organizer's field edit; a machine's finding belongs in the evidence
register, never in place of the claim.

Consequences SHALL follow the verdict, not the proposal. Canonical naming, row
absorption, payment binding and every other effect of a decision SHALL fire when
the organizer ratifies, never when the machine proposes. A proposal changes
nothing but the verdict register.

Ratifying the machine's proposal SHALL cost one action on the ledger line
itself. Overriding it SHALL be reachable from the same place. Both SHALL persist
as rules and SHALL therefore be removable, so that a mistaken ratification costs
one undo and leaves a trail. Where the verdict register states a record rather
than a single value, correcting that record before ratifying SHALL be possible on
the ledger line itself, and what is ratified SHALL be the record as corrected.

Where a capability spec grants a machine a verdict of its own — a finding so
strong that waiting for a human costs more than it protects — that verdict is
not exempt from this requirement, only from the ratification. It SHALL be listed
among the phase's decision units, stated as the machine's rather than the
organizer's, and the opposite verdict SHALL cost one action, as ratifying costs
one. A consequence a machine applied and did not show is what this permission
must not become.

A distinction the organizer cannot see, the system SHALL NOT draw: where a
verdict distinguishes degrees of machine confidence, the reason for the degree
SHALL be derivable from the difference between the claim and evidence registers
already on screen. A confidence the machine merely asserts is not a ground for
drawing the distinction.

A phase holding a queue of undecided units SHALL state how many remain.

#### Scenario: Proposal does not displace the claim
- **WHEN** a machine proposes a value for a field the fencer supplied
- **THEN** the fencer's value stays in the claim register, the proposed value appears in the evidence register, and both are visible at once

#### Scenario: One action ratifies
- **WHEN** the organizer accepts the proposal on a ledger line
- **THEN** the verdict is recorded in one action, its consequences fire, and the action can be undone

#### Scenario: Unexplainable confidence is not drawn
- **WHEN** a machine reports a confidence that nothing in the claim or evidence registers accounts for
- **THEN** the verdict does not distinguish that unit from any other proposal

#### Scenario: A machine's own verdict is stated, not hidden
- **WHEN** an operation applies a verdict of its own without asking the organizer
- **THEN** the unit is listed with the phase's other decision units, stating that the machine decided it, and one action reaches the opposite verdict

#### Scenario: The record is corrected before it is ratified
- **WHEN** the verdict register proposes a record and the organizer changes one of its values before accepting
- **THEN** the record as changed is what the verdict records, and the machine's proposal is not what takes effect

#### Scenario: The queue is countable
- **WHEN** units await a verdict in a phase
- **THEN** the phase states how many

### Requirement: A standing indicator of the tournament's running work
The console SHALL carry an indicator, in the bottom right, present on every phase, stating the tournament's running operation: what kind of work it is and how far it has come. The indicator SHALL belong to the console rather than to any phase, so that stepping between phases neither creates nor hides it.

The indicator SHALL be absent when nothing is running. On conclusion it SHALL state the outcome briefly and then leave by fade-out.

The indicator SHALL be static text that changes when the count changes. It SHALL carry no spinner, no animated bar, and no motion of its own.

The indicator SHALL be shown in the console only. Screens outside a tournament's console SHALL NOT carry it.

#### Scenario: Running work follows the organizer between phases
- **WHEN** the organizer starts an import and steps to Payments
- **THEN** the indicator is still present, naming the import and its progress

#### Scenario: Absent when idle
- **WHEN** no operation is running for the tournament
- **THEN** no indicator is shown

#### Scenario: Leaves after concluding
- **WHEN** a running operation concludes
- **THEN** the indicator states the outcome and then fades out

### Requirement: A phase panel reports its own phase's operation
The rail panel of a phase that starts work — Import, Matching, Dedup — SHALL take both its readiness and its report from the tournament's record of that work, not from what the panel itself has done. Its action SHALL be unavailable while any operation of the tournament is running, and SHALL state what is running. Its result line SHALL state the outcome of the most recent operation of its own kind.

A panel SHALL report the same thing after a remount as before it. Leaving the phase and returning, or reloading the console, SHALL NOT clear a running operation's progress or a concluded one's outcome.

#### Scenario: Action unavailable while other work runs
- **WHEN** an import is running and the organizer opens the Matching phase
- **THEN** the matching action is unavailable and the panel names the running import

#### Scenario: Report survives leaving the phase
- **WHEN** an import concludes, and the organizer steps away from Import and returns
- **THEN** the panel still states what the import produced

#### Scenario: Progress survives a reload
- **WHEN** the organizer reloads the console while deduplication is running
- **THEN** the Dedup panel shows the operation running with its progress, and its action unavailable

### Requirement: The fencer list follows a concluded operation
When an operation concludes, the console SHALL reload the fencer list on its own. The organizer SHALL NOT have to refresh the console to see what an operation produced.

The manual refresh action SHALL remain available; it SHALL stop being the only way to see the result of finished work.

#### Scenario: Results appear without a refresh
- **WHEN** an import concludes while the organizer is looking at the Import phase
- **THEN** the parsed rows appear in the table without the organizer pressing Refresh

#### Scenario: Results appear on the phase the organizer is on
- **WHEN** matching concludes while the organizer is on the Fencers phase
- **THEN** the fencer list reloads and shows what matching decided

### Requirement: The Payments phase is boned out where Squire collects nothing
WHERE Squire does not handle a tournament's payments, the Payments phase SHALL hold exactly one thing: whether each registration has been marked settled, and the control that marks and unmarks it (`payments`).

It SHALL hold nothing else. No queue of unmatched or flagged transactions, no intake card, no matching tolerance, no transaction list, no recorded-payments view, no variable symbol, no payment window — none of them has a meaning when no money passes through Squire, and a phase offering a control that answers a refusal is worse than one that does not offer it.

Where Squire does handle the payments the phase SHALL be everything it is today **and SHALL also offer the settled mark**, which there is the waiver and asks for a reason before it is written (`payments`). It SHALL offer it on the registration's state cell rather than in a column, and SHALL offer recording a payment among the row's actions rather than in a column: the phase's table is already wide, and neither a control that is empty on almost every row nor an action dressed as a value earns a column of its own. The mark has a column only in the boned-out phase, where it is the whole content.

The phase SHALL state what the mark means where it could mislead: where Squire collects nothing, that it records the organizer's word that the money was received and that Squire has received nothing itself; where Squire collects, that the registration owes nothing and no money arrived for it.

**The mark SHALL be a write to the registration, not a rule.** Every other manual edit in the console persists as a rule replayed over the projection, which changes what the table and the export show and reaches nothing else. This mark changes what the registration *is* — the public participant list and the registration's own state depend on it — so it SHALL be written through. Recording a payment SHALL be written through for the same reason and by the same route. The departure SHALL be deliberate and confined to these two actions.

#### Scenario: The boned-out phase
- **WHEN** the organizer opens the Payments phase on a tournament that handles its own payments
- **THEN** each row states whether it is marked settled and the mark can be set and unset, and no queue, intake, tolerance, transaction list or recorded-payments view is offered

#### Scenario: The full phase offers the mark without a column
- **WHEN** the organizer opens the Payments phase on a tournament whose payments Squire handles
- **THEN** it holds every queue, panel and column it holds today, the mark is reached on the state cell, recording a payment sits at the end of the row, and no column was added

#### Scenario: The mark reaches the registration
- **WHEN** a registration is marked settled and the tournament's public participant list is read
- **THEN** that entrant is shown as confirmed, which no rule over the projection could have achieved

### Requirement: Outstanding balance in the Payments phase table
The Payments phase's fencer table SHALL carry an outstanding-balance column alongside the total. The balance SHALL be a value on the sheet row, so it sorts, exports and reruns with the rest of the table rather than living only in a side panel or in the fencer's own view.

The column SHALL show the one balance the registration has, in the one currency that balance is in (`payments`). It SHALL NOT show a figure per currency lane. The total beside it names both prices, because both are what the place costs; the balance names one, because only one lane is owed. Read as a pair the second figure passes for a conversion of the first, and a fully paid row states a debt.

A row whose registration is settled but credited short of its total SHALL state the shortfall rather than zero (`payments`). The tolerance decides whether the registration counts as paid; it does not decide what the column says, and a column reading zero on money that never arrived tells the organizer their books balance when they do not.

**A balance of exactly zero SHALL read as nothing at all, and an overpayment SHALL be named rather than signed.** Three facts share this column and only one of them is a debt. A column of zeroes is a column of noise — every finished row looks like a row with a figure to read, and the handful wanting attention stop standing out — so a row owing nothing states nothing. An overpayment printed as a negative figure made the sign carry the whole meaning in a column read for what is missing, so the column names it instead. A row with no registration behind it keeps its dash: it has no balance at all, which is not the same fact as a balance that came to zero (owner decision, 2026-09-10).

Money an organizer recorded by hand SHALL be counted in what has been credited, exactly as an ingested transaction's amount is, so that a registration settled in cash shows no balance outstanding.

WHERE a registration has been settled by hand, the column SHALL state that the balance is **waived** rather than showing the figure it would otherwise owe. Nothing was credited and nothing is due, and presenting the full total there would read as a fault in every roster it appears in.

The column SHALL state the word alone and SHALL NOT print the organizer's reason beside it. A reason is a sentence — *volný vstup za čtvrté místo dosažené v loňském roce* — and a money column set to the width of the longest of them stops being a money column. The reason SHALL be reachable from that word, opening where it is asked for.

The word SHALL carry no mark of its own — no glyph, no underline, no altered cursor. The one word standing in a column of figures is already conspicuous, and each of those would be a second mark saying only that the first has more behind it. Where a waiver carries no reason there SHALL be nothing to open.

#### Scenario: Part-paid reservation
- **WHEN** a fencer has paid half of a reservation's total and the organizer opens the Payments phase
- **THEN** the row shows the total and the remaining balance, without the organizer subtracting anything by hand

#### Scenario: Settled reservation
- **WHEN** a registration has been paid in full
- **THEN** its outstanding-balance cell is empty, so that the rows still owing something are what the column shows

#### Scenario: A registration credited more than it owed
- **WHEN** a registration owing 1000 Kč has been credited 1200 Kč
- **THEN** the column names the 200 Kč as an overpayment rather than printing a negative balance

#### Scenario: A row with no registration behind it
- **WHEN** an imported row nobody has issued a registration for is shown in the Payments phase
- **THEN** its balance cell reads a dash, which is not the same as the empty cell of a registration owing nothing

#### Scenario: One currency in the column
- **WHEN** the tournament prices in both crowns and euro and a registration has been paid in crowns
- **THEN** the cell is empty, with no euro figure in it

#### Scenario: A shortfall the tolerance accepted
- **WHEN** a paid registration was credited a converted transfer that fell a few crowns short, within tolerance
- **THEN** the column states those crowns, and the row still reads paid

#### Scenario: A surcharge is not hidden
- **WHEN** a paid registration is amended upward and owes 300
- **THEN** the column reads 300

#### Scenario: Settled in cash
- **WHEN** a registration's whole total was recorded as a cash payment
- **THEN** its outstanding balance reads as zero, as it would had a transaction settled it

#### Scenario: Waived registration
- **WHEN** a registration with a total of 1750 has been settled by hand
- **THEN** its outstanding column states that the balance is waived, and does not show 1750 owed

#### Scenario: A long reason does not widen the column
- **WHEN** a registration is waived with the reason *volný vstup za čtvrté místo dosažené v loňském roce*
- **THEN** the column reads only that the balance is waived, and the reason opens from that word rather than standing in the row

#### Scenario: A waiver with no reason marks nothing
- **WHEN** a registration is waived without a reason
- **THEN** the column reads that the balance is waived and offers nothing to open

#### Scenario: Balance survives a rerun
- **WHEN** the organizer reruns processing
- **THEN** the outstanding column is recomputed from the current credited amounts, with no rule required to maintain it

#### Scenario: The Payments phase keeps its table
- **WHEN** the organizer opens the Payments phase
- **THEN** the fencer table is present with the outstanding column, below the phase's resolution queues — unlike Deduplication, which replaces the table entirely

### Requirement: The disciplines cell is not closed by the row having a registration
The disciplines cell SHALL be offered on the fencer list for every row that
phase lists. Whether a registration stands behind the row SHALL decide what the
edit *does* — a correction to the row, or an amendment of the registration
(`discipline-amendment`) — and SHALL NOT decide whether the cell opens.

The cell was previously offered only for a row with no registration behind it,
on the ground that an edit reaching an issued registration would move the table
without the money. Issuing became a step of payment intake, so after any import
every row has a registration and the cell opened for nothing. A condition that
names a state the product no longer produces is not a safeguard; it is a
feature withdrawn without saying so.

The cell SHALL remain closed on every phase but the fencer list. The phases
after it read the roster rather than settle it, and Import has no registration
to amend.

#### Scenario: Offered on a roster that has been issued
- **WHEN** the organizer opens the fencer list after an import has issued registrations for every row
- **THEN** the disciplines cell opens for editing on every row

#### Scenario: Offered on a row that has not been issued
- **WHEN** the organizer opens the fencer list of a roster no intake has issued yet
- **THEN** the disciplines cell opens for editing, and the edit is carried into the registration when the row is issued

#### Scenario: Still closed on the phases that read the roster
- **WHEN** the organizer opens Matching on HR, Payments or Export
- **THEN** no disciplines cell opens for editing

### Requirement: The rentals cell is open on the fencer list
The rentals cell SHALL be offered on the fencer list for every row that phase
lists, and SHALL be edited as the item names separated by commas, the way the
disciplines cell is edited. Whether a registration stands behind the row SHALL
decide what the edit *does* — a correction to the row, or an amendment of the
registration (`discipline-amendment`) — and SHALL NOT decide whether the cell
opens.

What a row borrows is priced, so an uncorrectable rentals cell is a wrong total
with no remedy in the console. It SHALL remain closed on every phase but the
fencer list, which is the phase that reads what a fencer asked for.

#### Scenario: Offered on a roster that has been issued
- **WHEN** the organizer opens the fencer list after an import has issued registrations for every row
- **THEN** the rentals cell opens for editing on every row

#### Scenario: Edited as the text it is shown as
- **WHEN** the organizer opens a rentals cell holding two items
- **THEN** the draft is those item names separated by a comma, and saving it states both

#### Scenario: Still closed on the phases that read the roster
- **WHEN** the organizer opens Matching on HR, Payments or Export
- **THEN** no rentals cell opens for editing

### Requirement: The teams a row entered, on the fencer list

On a tournament that has a team discipline, the Fencers phase's table SHALL state,
in a column of its own placed directly after Club, the team each row stands in. The
column SHALL be labelled as the team, in both languages the console speaks.

What a row's team is follows from what the row is. **A member row states the team
it fights for** and nothing else: it is on one roster, and that is its place in the
tournament. **A registration row states the teams that registration entered** —
which it may have done while also holding individual entries, and which is a fact
about the contract rather than about where anybody fights. The two readings are
one sentence: the column states the team this row stands in, as a fighter or as an
entry.

A row MAY have entered several teams — in different team disciplines, or more than
one in the same discipline. The cell SHALL state every one of them, one team per
line, in the order the teams were entered.

Where the tournament has **more than one** team discipline, each team SHALL be
named with the discipline it was entered into: there a bare name does not say
which of the tournament's team disciplines this team stands in. Where the
tournament has **one** team discipline, the team SHALL be stated by name alone —
every team is in that discipline, and naming it on every row repeats what the
reader already knows.

A registration row's column SHALL state the teams that registration **entered** —
those billed on it — and no roster it is merely named on. A fencer named on
somebody else's roster SHALL NOT be shown by that row as being in that team; they
are shown by their own member row, which is where they fight.

A row standing in no team SHALL read a dash, on the same terms as an absent club:
an imported row, a row entered by hand, and a registration holding only individual
entries all read a dash rather than an empty cell. A member row SHALL never read a
dash: a member is on a roster by definition.

The column SHALL be read-only. A team's name belongs to the fencer who entered it
and is corrected in that fencer's own roster editor (`team-disciplines`); the cell
SHALL NOT open for editing and an edit to it SHALL NOT be offered, so that the
console never shows a correction the roster never received.

The column SHALL be offered only where the tournament's team disciplines feature is
on and the tournament has at least one team discipline. A tournament with no team
discipline SHALL show the fencer table it shows today, unwidened. In keeping with
**Phase-tabbed fencer table**, this SHALL be a second declared set of columns for
the phase rather than a condition inside one set, so that no column has to be
understood as sometimes present.

The column SHALL belong to the Fencers phase alone. The Export tables, the public
entrants rosters and the read-only Teams view SHALL be unchanged by it.

#### Scenario: The team stands after the club
- **WHEN** the organizer of a tournament with a team discipline opens the Fencers phase
- **THEN** the table's columns read name, nationality, club, team, and then the phase's own columns

#### Scenario: Two teams in two disciplines
- **WHEN** a row's registration entered "Rudá růže" into the longsword team discipline and "Ulice 2" into the sabre team discipline
- **THEN** its team cell states both, each with the discipline it was entered into, one above the other

#### Scenario: The tournament's only team discipline is not named
- **WHEN** the tournament has one team discipline and a row entered "Rudá růže" into it
- **THEN** its team cell reads the name alone, without the discipline

#### Scenario: Two teams in one discipline
- **WHEN** a row's registration entered two teams into the same team discipline, on a tournament that has another team discipline as well
- **THEN** its team cell states both, each naming that discipline, in the order they were entered

#### Scenario: A row that entered no team
- **WHEN** the row holds only individual entries, or arrived by import, or was entered by hand
- **THEN** its team cell reads a dash

#### Scenario: A roster member is not a team entry
- **WHEN** a fencer holds a registration of their own and is also named on a team another fencer entered
- **THEN** their registration row does not state that team, and their member row does

#### Scenario: A member row states the team it fights for
- **WHEN** the organizer reads the fencer list of a tournament with two team disciplines
- **THEN** each member row states its own team with that team's discipline, and no member row reads a dash

#### Scenario: The cell does not open
- **WHEN** the organizer clicks a team cell on the Fencers phase
- **THEN** nothing opens for editing, and the manual-edits log gains no entry

#### Scenario: No team discipline, no column
- **WHEN** the organizer of a tournament whose team disciplines feature is off, or which has the feature on but no team discipline configured, opens the Fencers phase
- **THEN** the table has no team column, and the columns read name, nationality, club, and then the phase's own

### Requirement: Note and problem markers on both views
A row's note and its parse problems SHALL NOT occupy table columns of their own. Each SHALL be shown as a marker in a narrow column, and the marker SHALL be shown only on a row that carries such content — a row with no note SHALL show nothing in the note column, not a dash and not an empty marker.

Activating a marker SHALL disclose the full text in place, as static bordered text that closes on dismissal. The disclosed text SHALL be read-only: a note is the fencer's words or the parser's, and a problem is the parser's report, neither of which the organizer rewrites.

The note marker SHALL be offered on the Import view and on the fencer list alike, since both populations carry notes.

The problem marker SHALL be offered on both as well. It began as a property of an imported row, but a row now states problems that outlive parsing — a borrowed item the tournament lends nothing by, which nothing is billing for — and the fencer list is where that item is read and corrected. A problem stated only on the view the organizer is not looking at is a problem stated nowhere.

#### Scenario: Row without a note
- **WHEN** a row carries no note
- **THEN** its note column is empty, showing no marker and no placeholder

#### Scenario: Reading a note
- **WHEN** the organizer activates the note marker on a row
- **THEN** the note's full text is shown, and it cannot be edited there

#### Scenario: A problem that outlives parsing is on the fencer list
- **WHEN** a row borrows an item the tournament lends nothing by
- **THEN** the fencer list shows a problem marker on that row naming the item nothing prices

#### Scenario: A row with nothing wrong shows no problem marker
- **WHEN** a row on the fencer list carries no parse problem and borrows only items the tournament lends
- **THEN** its problem column is empty

#### Scenario: A registration's note is reachable
- **WHEN** an in-app registration carries a note from the fencer
- **THEN** its marker appears on the fencer list and discloses that note

### Requirement: Dates in the Payments phase table are read in the tournament's zone
The Payments phase's fencer table states two moments — when a reservation
expires and when its registration was paid. Both SHALL be read in the
tournament's own zone, the same zone the registration moment in the fencer table
is already read in, so that two organizers in different places read one
registration the same way.

The paid date SHALL be shown as a day alone. What it states is the day the money
arrived (`payments`), which a statement gives without a clock, and printing an
hour the bank never stated would invent precision. The expiry SHALL keep the form
it has.

A registration with no paid date SHALL keep the em dash the table uses for an
absent value.

#### Scenario: A reader in another zone
- **WHEN** a registration paid on the 3rd in the tournament's zone is read by an organizer whose browser sits west of it
- **THEN** the cell states the 3rd

#### Scenario: An expiry late in the local evening
- **WHEN** a reservation expires at 23:00 in the tournament's zone and is read by an organizer whose browser sits east of it
- **THEN** the cell states the day the expiry falls on where the tournament is held, not the following day

#### Scenario: An unpaid registration
- **WHEN** a reservation has not been paid
- **THEN** its paid cell shows the em dash, not a fallback date

### Requirement: Substitution is offered on the fencer list
The fencer table SHALL offer a substitution action at the end of each row, beside the removal action and not in its place. The two are different decisions and both are needed: removal is a seat given up, substitution a seat handed on.

It SHALL be offered on the **fencer list alone**, and not on Import. The Import view is the record of what a file contained, and rewriting a person on it would make it say the file held something it did not; the fencer list is where the roster is settled, and a substitution is a decision about the roster.

The action SHALL open a dialog titled for choosing a substitute, rather than making the row's name cell editable: a substitution is a name, a profile, an address and a notice about mail taken together, and is entered whole or not at all.

The action SHALL carry an outline icon and an accessible name, as every row action does, and SHALL be distinguishable from removal at a glance without reading the tooltip.

Phases after the fencer list SHALL offer no substitution, for the reason they offer no removal: an action at the end of a row about money reads as an action on the money.

#### Scenario: Two actions at the end of a row
- **WHEN** the organizer opens the Fencers tab
- **THEN** each live row offers both substitution and removal, and the two are told apart by their icons

#### Scenario: Import offers removal only
- **WHEN** the organizer opens the Import tab
- **THEN** rows offer removal and restoration as before, and no substitution

#### Scenario: Later phases offer neither
- **WHEN** the organizer opens Matching on HR, Payments or Export
- **THEN** no row offers substitution

#### Scenario: The dialog is a dialog
- **WHEN** the organizer triggers substitution on a row
- **THEN** a dialog opens for choosing the substitute, and the row's cells remain as they were until it is confirmed

### Requirement: A substituted row states that it was substituted
A row whose fencer has been replaced SHALL state it in the fencer table, so that a reader of the list knows this seat changed hands rather than wondering why a paid fencer's name is unfamiliar. The mark SHALL name the fencer replaced, on the row itself or on demand from it, and SHALL use the table's existing marker idiom rather than a colour of its own.

The mark SHALL be a statement about the row and SHALL NOT strike it through, grey it, or otherwise read as a removal: the row is fully live.

#### Scenario: The row says whose seat it was
- **WHEN** the organizer reads the fencer list after a substitution
- **THEN** the substituted row is marked, the mark names the replaced fencer, and the row is otherwise shown as any live row is

### Requirement: The fencer list is the tournament's start field

The fencer list SHALL be the list of everyone who will fight: the fencer of every
registration holding an individual entry, every imported and hand-entered row,
and **every member of every team's roster**. A roster member SHALL therefore be a
row of the console's projection, alongside the three populations the list already
carries.

Only a team that will fight puts its fighters on the list. **The members of a team
whose entering registration has expired or been cancelled SHALL NOT be listed**,
whether or not the team was seated, because neither kind of team fights. A team
cancelled alone already takes its members off the list (`team-disciplines`,
Cancelling one team), and a team whose registration lapsed SHALL do the same. The
registration's own row, where the registration holds an individual entry, SHALL
stay listed and state its state as it does today. Where the organizer still reads
such a team is the Teams and Queue phases (`team-disciplines`, `seating-queue`). A
registration reinstated by a late payment SHALL bring its members back, each under
the fixed number it already holds.

A registration that holds no individual entry — one whose whole content is team
entries — SHALL NOT be listed, and its holder SHALL NOT appear as a fencer on the
strength of having entered a team. Entering a team is not fighting: the roster's
prefill is a convenience and marks no role (`team-disciplines`). Such a
registration SHALL remain fully present where its agenda is — the Teams phase,
Payments, and the Queue — so that nothing about it becomes unreachable.

**A member row SHALL carry what a fighter has and nothing a contract has.** It
SHALL state a name, nationality, club, the HEMA Ratings identifier claimed for
it, the evidence and verdict standing against that claim, the team it fights for
and that team's discipline, and a fixed number of its own. It SHALL NOT state a
variable symbol, a total, an outstanding balance, a payment state, an expiry, a
seat or a queue place: a member holds no registration, and a cell that would
state one SHALL read as absent in the idiom the list already uses for a row that
has none. **A member row SHALL NOT be listed on Payments at all**: that phase reads orders, and a member row is none. The money of the team the member fights for is read on the registration that entered it.

A member row's Disciplines cell SHALL state its team's discipline, faded and never
open for editing, so the start field reads a discipline on every fighter. The
statement SHALL be the cell's alone: what the row entered stays empty, so no export
tab, count or rating reads the member as having entered the discipline itself. A
registration row's cell SHALL NOT state the disciplines of the teams it entered, since
entering a team is not fighting in it.

**A row SHALL offer the actions its own registration gives it, and no others.**
A row holding a live registration SHALL keep what it has today: correcting the
disciplines and items that registration bought, cancelling it, and handing it to
somebody else. A member row SHALL offer none of those, because it holds no
registration to correct, cancel or hand over; the agenda of the registration a
team was entered on SHALL be offered on that team, in the Teams phase. What a
member row SHALL offer is what a fighter has: its identity, correctable as every
other row's identity is, and its HEMA Ratings binding.

Replacing a fighter SHALL NOT be an action of the fencer list. Handing over a
registration and replacing a member of a roster are different acts on different
things, and the roster has one editor, in the Teams phase.

**Matching SHALL reach member rows.** The identifier an entrant typed into a
roster SHALL be read as a claim, exactly as a registration's own identifier is;
the fighters index SHALL answer it as evidence; and the organizer's verdict SHALL
be recorded as the verdict on any other row is. The ratings snapshot SHALL fetch
for every identifier the projection carries, not for registrations alone.

**Deduplication SHALL NOT take a member row as a candidate.** Two rosters naming
one person are two places in two competitions rather than one record entered
twice, and a member row standing beside the registration row of the fencer who
entered its team is one person in two roles. Neither is a duplicate, and merging
either would destroy a fact rather than a repetition. Deduplication shows
candidate groups rather than the fencer list, so excluding these rows removes
nothing from what that phase shows.

#### Scenario: The start field is everyone who fights
- **WHEN** a tournament holds eighteen registrations, each entering one team, and those teams' rosters hold sixty-seven members between them
- **THEN** the fencer list states sixty-seven rows

#### Scenario: A fencer who entered a team but fights nothing
- **WHEN** such a registration's holder is on no roster
- **THEN** they are not listed as a fencer, and their registration is still listed on Teams, Payments and the Queue

#### Scenario: A fencer who both fights individually and is on a roster
- **WHEN** a fencer holds a registration with two individual entries and is also named on a team's roster
- **THEN** they occupy two rows: the registration's, stating its disciplines and money, and the roster's, stating the team

#### Scenario: A member row states no money
- **WHEN** the organizer opens the Payments phase of a tournament whose rosters hold members
- **THEN** no member row is listed there. Every money cell a member row would carry has nowhere to stand, and no payment can be recorded against a member

#### Scenario: A member row offers no cancellation
- **WHEN** the organizer opens the row actions of a member row
- **THEN** neither cancellation nor deletion nor handing over a registration is offered

#### Scenario: A member is matched like anybody else
- **WHEN** the organizer opens Matching on a tournament whose rosters hold sixty-seven members
- **THEN** each member is a row with its claimed identifier, the index's evidence beside it, and a verdict to give

#### Scenario: The snapshot reaches the fighters
- **WHEN** a ratings snapshot is taken
- **THEN** the identifiers of matched roster members are fetched with everyone else's

#### Scenario: Two rosters naming one person are not duplicates
- **WHEN** two teams in different disciplines each name the same fighter and both are matched to the same profile
- **THEN** deduplication offers no candidate group for them and both rows stand

#### Scenario: A member beside their own entrant's registration
- **WHEN** a fencer enters a team and is also the first member of its roster
- **THEN** the registration row and the member row both stand, and deduplication offers neither against the other

#### Scenario: A lapsed team's fighters leave the start field
- **WHEN** a registration holding one individual entry and one team of four expires unpaid
- **THEN** the four member rows are no longer listed, and the registration's row stands stating that its reservation expired

#### Scenario: Reinstated, the fighters return
- **WHEN** that registration is reinstated by a payment within the grace period
- **THEN** the four member rows are listed again, each under the number it held before

### Requirement: Position in the list

Every phase that shows the console's fencer table SHALL state, in the leftmost column
and left of the fencer's own number, the row's position among the rows that stand — one
for the first, rising by one down the table, so that the last number read is how many fencers the view
lists. This is what the fixed number cannot answer: a number names a fencer, carries the
gaps of retired numbers, and stands out of sequence where a backdated row was numbered
late (**Fixed fencer number**). An organizer counting a start field of seventy needs the
count, and counting it by hand down a column of numbers that skips is the work this
column removes.

The position SHALL be drawn as the table's gutter rather than as a column of data: it
SHALL carry no heading, SHALL stay in place while the table scrolls sideways, and SHALL
stand off the data behind a hairline. Every table that counts its own rows — the fencer
table, the public entrants roster, the Queue's rosters and the Export tabs — SHALL draw
its count this way.

A row a removal has taken out of the table but which the phase still lists SHALL take no
position: it is not a fencer the tournament has, and the positions of the rows around it
SHALL read as though it were absent. Its own number SHALL stand, struck through with the
rest of the row.

The position SHALL be the table's own reading of itself: it SHALL NOT be stored, SHALL NOT
be carried into an export, and SHALL NOT name a fencer anywhere. A phase listing a subset
of the tournament's rows SHALL count the rows it lists, since the count answers how many
this view holds.

#### Scenario: The count rises by one whatever the numbers
- **WHEN** the organizer reads a fencer list whose rows are numbered seven, twelve and three
- **THEN** the leftmost column reads one, two, three, and `#7`, `#12` and `#3` stand beside them under the heading `ID`

#### Scenario: The last position is the size of the field
- **WHEN** the organizer reads a fencer list of sixty-seven standing rows
- **THEN** the last row's position reads sixty-seven

#### Scenario: A removed row takes no position
- **WHEN** a phase lists a deleted row struck through among the rows that stand
- **THEN** that row states no position, the rows after it continue the count unbroken, and its own number is still shown

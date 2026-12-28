# team-disciplines Specification

## Purpose
Define team disciplines: how a discipline is marked as individual or team, how a
team is entered and priced through its entrant's registration, how a roster of
named members is composed and edited without touching money, how the optional
composition deadline checks (but never enforces) roster completeness, and the
organizer's read-only view of teams.

## Requirements

### Requirement: A discipline is individual or team
Every discipline SHALL carry a kind: individual or team. An individual discipline is
entered by one fencer and behaves exactly as disciplines behave today. A team discipline
SHALL additionally carry a minimum and a maximum roster size, both whole numbers with
minimum at least 1 and maximum not below minimum; the customary values are 3 and 4.

For a team discipline, the discipline's capacity SHALL count **teams**, not fencers, and
the discipline's configured fee SHALL be the fee for **one team**, charged once per team
entered, never multiplied by roster size. Every reading of capacity or fee — pricing, the
price preview, availability, the registration form, the confirmation email, the console,
the exports — SHALL interpret the number according to the discipline's kind.

A discipline's kind SHALL NOT change once any registration references it.

#### Scenario: Team discipline configured
- **WHEN** an organizer configures a team discipline with capacity 8, minimum 3, maximum 4, and fee 3000
- **THEN** the discipline admits 8 teams, each charged 3000 once, with rosters of 3 to 4 members

#### Scenario: Roster bounds validated
- **WHEN** an organizer saves a team discipline with a maximum below its minimum, or a minimum below 1
- **THEN** the save is rejected with a validation error naming the field

#### Scenario: Existing disciplines are individual
- **WHEN** a tournament configured before team disciplines existed is read
- **THEN** every one of its disciplines is individual and its capacity and fee mean what they meant before

#### Scenario: Kind frozen once entered
- **WHEN** an organizer attempts to change the kind of a discipline that a registration already references
- **THEN** the change is rejected

### Requirement: A team is entered by one registered fencer
A team SHALL be entered by exactly one fencer, through that fencer's own registration for
the tournament. The team SHALL carry a name, the team discipline it enters, and a roster.

The team's fee SHALL be charged to the entering fencer's registration: it enters that
registration's total in every configured currency, is owed against that registration's
VS, appears in its confirmation email and payment QR codes, and lives under its
reservation expiry. No separate registration, VS, payment window, or payment instruction
SHALL be created for a team.

A registration MAY carry more than one team, in the same team discipline or in different
ones. A registration MAY consist of teams alone, with no individual discipline entries
and no extra services; such a registration is valid and is priced, confirmed, paid, and
expired like any other.

A team name SHALL be required and SHALL NOT be required to be unique. Two teams in one
discipline MAY carry the same name, whether entered by the same fencer or by different
ones, and the system SHALL NOT reject, warn about, or disambiguate the collision. The
organizer sees both teams with their entering fencers and rosters in the teams view and
resolves it by talking to them.

Entering, renaming, or removing a team is an amendment of the entering fencer's
registration and SHALL be validated and gated exactly as any other amendment is.

#### Scenario: Team fee on the entrant's registration
- **WHEN** a fencer registers for one individual discipline at 900 and enters one team at 3000
- **THEN** their registration totals 3900 against a single VS, with one confirmation email and one payment QR code per configured currency

#### Scenario: Two teams entered by one fencer
- **WHEN** a fencer enters two teams into the same team discipline
- **THEN** both teams exist independently with their own names and rosters, and the discipline's fee is charged twice on that registration

#### Scenario: Duplicate team names accepted
- **WHEN** two fencers each enter a team named "Wolves" into the same team discipline
- **THEN** both entries are accepted unchanged, with no warning and no renaming, and the organizer's teams view lists both with their entering fencers and rosters

#### Scenario: Registration consisting only of a team
- **WHEN** a fencer registers entering one team and selecting no individual discipline and no extra service
- **THEN** the registration is accepted, totals the team fee, and receives a VS and confirmation like any other registration

#### Scenario: Removing a team is an amendment
- **WHEN** a fencer removes a team from a reserved registration
- **THEN** the total is recomputed without that team's fee, the VS and expiry instant are unchanged, and an updated confirmation is sent

#### Scenario: Team entry refused after the amendment window
- **WHEN** a fencer attempts to enter a team after the tournament's amendment window has closed
- **THEN** the attempt is rejected with the closed-window reason

### Requirement: Team capacity and the team waitlist
A team discipline's capacity SHALL be consumed by teams on every reserved registration, paid or not, until the registration stops being reserved, as `registration` fixes under **Capacity and substitutes**. When a team discipline is full, further teams SHALL be recorded as waitlisted, in waitlist order — for a team waitlisted at entry, its entry moment. A waitlist position SHALL count only teams on live registrations.

A waitlisted team SHALL NOT be charged: its fee SHALL be excluded from the entering fencer's total, exactly as an individual substitute placement is excluded. A team's waitlisted state SHALL be shown to the entering fencer and to the organizer.

The organizer SHALL admit a waitlisted team into a free slot, and return a seated team to the waitlist, from the Queue phase, as `seating-queue` fixes under **The team waitlist in the Queue phase**.

#### Scenario: Team entered into a full discipline
- **WHEN** a fencer enters a team into a team discipline that already holds teams to capacity
- **THEN** the team is recorded as waitlisted in entry order, its fee is not charged, and the fencer is told the team is waitlisted

#### Scenario: Waitlisted team excluded from the total
- **WHEN** a registration carries one placed team at 3000 and one waitlisted team at 3000
- **THEN** the registration totals 3000

#### Scenario: Team discipline fills between form load and submission
- **WHEN** a team discipline shown as open has filled by the time the fencer submits
- **THEN** the submission is accepted with that team waitlisted, and the fencer is told which teams were waitlisted

#### Scenario: Admitted from the Queue phase
- **WHEN** a slot frees in a full team discipline
- **THEN** the organizer can admit a waitlisted team from the Queue phase

### Requirement: A roster member is a named person, never an account
A team's roster SHALL consist of members, each carrying a name and, when bound to a HEMA
Ratings profile, that profile's identifier together with the club and nationality it
carries. A member SHALL NOT be a fencer account: no member SHALL have an email, a
password, a login, a registration, a payment, or an entry in any account list, and no
member SHALL be created as or converted into a fencer account by this capability.

A member MAY be unbound — a name with no HEMA Ratings identifier. An unbound member is a
valid, complete member. No validation, status, count, warning, or export SHALL treat an
unbound member as missing, incomplete, or erroneous.

Members SHALL be named through the existing nationality-filtered HEMA Ratings similarity
search. Selecting a search result SHALL bind the member to that profile and take its
canonical name, club, and nationality; typing a name without selecting a result SHALL
store that name unbound.

A member's nationality SHALL be held as the two-letter ISO country code of the country
it names, whatever vocabulary it was given in — the reading the Matching evidence
register and every identity column after it use (`etl-console`), so that one column does
not read `CZ` on the fencer table and `Czech Republic` on a roster beside it. Where no
country can be identified from the spelling, that spelling SHALL stand as given: a
spelling Squire cannot read is still what it was given. The rule SHALL hold wherever a
member is written, so that every screen listing members states one vocabulary without
converting anything itself.

The canonical JSON export (`data-export`) SHALL state the member's nationality as the
record holds it, as it states every other stored field: it is a dump reporting rows, not
a display. A restore SHALL apply this reading to what the document carries, as it already
parses a classification out of an older document's discipline code — a document written
before this reading restores into rows that obey it, rather than into the only rows in
the database that do not.

Member identity SHALL be local to its roster. The same person named on two rosters
produces two independent members, and a member is never linked to a registration or a
fencer account, even when a HEMA Ratings identifier would match one.

#### Scenario: Member bound through the HR search
- **WHEN** the entering fencer types a partial name and selects a search result
- **THEN** the member is stored with that profile's identifier, canonical name, club, and nationality

#### Scenario: One vocabulary across the roster
- **WHEN** a member is bound to a profile the fighters index records as `Czech Republic`
- **THEN** the member's nationality reads `CZ` on the Teams tab, in the organizer's teams view and on the public roster

#### Scenario: A country Squire cannot read keeps its words
- **WHEN** a member is bound to a profile whose nationality names no country Squire can identify
- **THEN** that spelling is kept as given and the member is not treated as incomplete

#### Scenario: Member HR does not know
- **WHEN** the entering fencer types a name and the search offers no matching profile
- **THEN** the member is stored with that name and no identifier, and is treated as a complete member everywhere

#### Scenario: Member is not an account
- **WHEN** a roster names a person who has no Squire account
- **THEN** no account, no invitation, no registration, and no payment obligation is created for that person

#### Scenario: Same person on two rosters
- **WHEN** two teams name the same HEMA Ratings profile
- **THEN** both rosters carry their own member row and neither team is affected by the other

### Requirement: The roster is an ordered list without roles
A roster SHALL be an ordered list of members. It SHALL NOT record which member is the
team's captain, which members fence, or which member is the reserve: those are decided at
the tournament and are not modelled.

The roster SHALL be editable to at most the discipline's maximum roster size. It MAY hold
fewer members than the discipline's minimum, including none, at any time.

When the roster editor is first opened for a newly entered team, the entering fencer
SHALL be prefilled as the first member, bound to their own HEMA Ratings profile when they
have one. The prefill is a convenience only: that member SHALL be editable and removable
exactly like any other, and no stored field SHALL mark it as the entrant's.

#### Scenario: Order preserved
- **WHEN** a roster of four members is saved and read back
- **THEN** the members are returned in the order they were entered

#### Scenario: Maximum enforced
- **WHEN** the entering fencer adds a fifth member to a team whose discipline allows four
- **THEN** the addition is rejected with a validation error naming the maximum

#### Scenario: Roster below the minimum accepted
- **WHEN** the entering fencer saves a roster of one member for a discipline requiring three
- **THEN** the roster is saved, and the team is neither rejected nor flagged before the composition deadline

#### Scenario: Entrant prefilled and removable
- **WHEN** a fencer enters a team and opens its roster for the first time
- **THEN** they appear as the first member, and removing or renaming that member is accepted

### Requirement: A roster member keeps its identity across saves

A roster member SHALL have an identity of its own that survives every save of the
roster it belongs to. Saving a roster SHALL NOT discard and recreate its members.

A save SHALL state the roster it wants and SHALL be applied as a difference
against the roster stored: a member stated with its identity SHALL be updated in
place, a member stated without one SHALL be added, and a member the save does not
state SHALL be removed. A member whose fields are unchanged SHALL be left
untouched, and its identity SHALL be the same identity afterwards.

A member's identity SHALL NOT be its position. The order SHALL be rewritten from
the order the save states, and reordering a roster SHALL change no member's
identity — the list is ordered and without roles, as **The roster is an ordered
list without roles** fixes, so position carries no meaning that could identify
anybody.

Two members of one roster MAY be identical in every stored field; their
identities SHALL still be distinct, and a save SHALL apply to the one it names.

#### Scenario: A correction keeps the member
- **WHEN** the entering fencer corrects one member's nationality and saves
- **THEN** that member is the same member afterwards, and the other members are untouched

#### Scenario: Reordering identifies nobody differently
- **WHEN** a roster of four is saved in a different order with no other change
- **THEN** the four are the same four members, in the new order

#### Scenario: Two members alike are still two members
- **WHEN** a roster holds two members with the same name, club, nationality and no identifier, and a save renames one of them
- **THEN** only the named one is renamed

#### Scenario: A member added and a member removed in one save
- **WHEN** a save states three of a roster's four members and one member not stored before
- **THEN** the three keep their identities, the fourth is removed, and the new member is added

### Requirement: A removed roster member is retained

Removing a member SHALL mark it removed rather than erase it. A removed member
SHALL be excluded from everything that states a roster or counts one: the
entrant's editor, the organizer's teams view, the public entrants roster, the
member count against the discipline's minimum and maximum, the below-minimum
mark, and the composition reminder. It SHALL remain retrievable as part of the
roster's history, and restoring it SHALL be possible while the roster has room
for it.

Restoring a removed member SHALL return the same member, not a copy: whatever
the tournament has decided about that person SHALL still be about them.

The tournament's backup document SHALL carry removed members, so that a restore
does not quietly erase a roster's history.

#### Scenario: A removed member counts for nothing
- **WHEN** a team of four removes one member on a discipline requiring three
- **THEN** every list and count states three members, and the team is not below minimum

#### Scenario: A removal is not an erasure
- **WHEN** the roster's history is read after that removal
- **THEN** the removed member is there, named, with the moment it was removed

#### Scenario: Restored rather than retyped
- **WHEN** the organizer restores that member at the venue
- **THEN** the roster states four members again and the restored member is the member that was removed

#### Scenario: A full roster has no room to restore into
- **WHEN** a restore would exceed the discipline's maximum roster size
- **THEN** it is refused, naming the maximum

### Requirement: Every roster change is recorded in one log

Every change to a roster SHALL be recorded: a member added, removed, restored, or
any stored field of a member changed. One log SHALL hold the entering fencer's
changes and the organizer's together, so that a roster's story is whole rather
than half of one.

Each entry SHALL state what changed — the member, and for a field change the
field with its value before and after — who changed it, and when. Where the
organizer changed it, the entry SHALL name the organizer; where the entering
fencer did, it SHALL name them. An entry SHALL state whether the change was made
after the tournament's composition deadline, since a change made afterwards is
read differently from one made before it.

Reordering a roster SHALL NOT be recorded: order carries no meaning, so a
reorder changes nothing anybody could dispute.

The log SHALL be visible to the organizer beside the roster it belongs to. It
SHALL be append-only: no entry SHALL be edited or deleted while the team exists.

#### Scenario: The entrant's own edit is in the log
- **WHEN** the entering fencer replaces a member the evening before the tournament
- **THEN** the log holds the removal and the addition, naming them as the actor and the moment

#### Scenario: The organizer's edit names the organizer
- **WHEN** the organizer swaps a member at the venue
- **THEN** the log holds that change, naming the organizer, and states that it was made after the composition deadline

#### Scenario: A field change states before and after
- **WHEN** a member's club is corrected
- **THEN** the log holds one entry naming the member, the club field, and both values

#### Scenario: A reorder is not a change
- **WHEN** a roster is saved in a different order and nothing else differs
- **THEN** the log gains no entry

### Requirement: Roster editing changes no money
Editing a roster — adding, removing, restoring, renaming, rebinding, or reordering
members — SHALL NOT recompute any total, SHALL NOT issue or reissue a VS, SHALL
NOT change any amount owed or credited, SHALL NOT alter refund state, SHALL NOT
send a confirmation email, and SHALL NOT consume or check capacity. This holds
whoever edits it: a team's fee is per team and never multiplied by its roster, so
there is no edit to a roster that money could follow.

Roster editing SHALL NOT be gated by the tournament's amendment window, and SHALL
NOT be gated by the composition deadline. It SHALL be available to the entering
fencer from the moment the team is entered until the tournament date, on a
reserved or a paid registration alike, and SHALL be refused on a cancelled or
expired registration. It SHALL be available to the organizer on the same terms,
as **Organizer's teams view** fixes.

The organizer's edit SHALL send nothing to the entering fencer. A roster edit
moves no money, and a letter for each corrected row would cost more than the
error it reports; the change SHALL be visible to the entering fencer on the
tournament's detail page, where their own roster already is.

#### Scenario: Total unmoved by a roster edit
- **WHEN** the entering fencer replaces two members of a team on a paid registration
- **THEN** the registration's totals, amounts credited, outstanding balance, and refund state are all unchanged, and no email is sent

#### Scenario: Roster editable after amendments close
- **WHEN** the entering fencer edits a roster after the tournament's amendment window has closed
- **THEN** the edit is accepted

#### Scenario: Roster editing refused on a dead registration
- **WHEN** the entering fencer attempts to edit a roster on a registration that has expired or been cancelled
- **THEN** the edit is rejected

#### Scenario: The organizer's edit after the deadline moves nothing and says nothing
- **WHEN** the organizer swaps a member on a paid registration after the composition deadline
- **THEN** the edit is accepted, the registration's money is unchanged, and no mail is sent

### Requirement: Rosters are edited on the detail page's Teams tab
Every roster the entering fencer may edit for a tournament SHALL be presented together on
the tournament detail page's `Teams` tab, one editor per team, in the order the teams
stand on the registration. No roster editor SHALL be rendered on the `Registered` tab:
that tab states what the registration holds and what it costs, and the money lines there
SHALL continue to name each team and list its members as read-only text.

Each team's editor SHALL be enclosed in its own bordered block drawn with a solid rule,
and consecutive blocks SHALL be separated by vertical space, so no two team borders touch
or share an edge.

The control that adds a member SHALL be offered as a link, in the same shape as every
other add control in the application, rather than as a filled or bordered button. It
SHALL continue to be withheld when the roster already holds the discipline's maximum.

A member's name field SHALL be underlined by the ordinary hairline rule at rest and SHALL
take the accent rule only while focused. The accent-coloured rule SHALL NOT be used to
draw an unfocused member row, since it reads there as an error state that no member row
is in.

#### Scenario: Rosters reached through the Teams tab
- **WHEN** an entering fencer holding two teams opens the `Teams` tab
- **THEN** both roster editors are shown, each in its own solid-bordered block with space between them

#### Scenario: Registration tab keeps the money only
- **WHEN** the same fencer opens the `Registered` tab
- **THEN** each team appears as a priced line listing its members as text, and no roster editor, add control, or save control is offered there

#### Scenario: Adding a member is a link
- **WHEN** a roster below its discipline's maximum is shown
- **THEN** the add-member control is rendered as a link, matching the add controls elsewhere in the application

#### Scenario: Add control withheld at the maximum
- **WHEN** a roster already holds the discipline's maximum number of members
- **THEN** no add-member control is offered

#### Scenario: Member rows are not drawn as errors
- **WHEN** a roster of three valid members is shown and none of the name fields is focused
- **THEN** no member row carries an accent-coloured or thickened underline

### Requirement: One save commits every roster on the tab
The `Teams` tab SHALL offer exactly one save control, standing at the foot of the tab
below the last team's block, whatever the number of teams. Per-team save controls SHALL
NOT be offered. The control SHALL be sized to its own label rather than stretched to the
width of its container.

The control SHALL be inactive while no roster on the tab has unsaved changes, and active
as soon as any one of them has. Activating it SHALL save every team whose roster changed,
each through that team's own roster endpoint, and SHALL leave untouched teams alone.

WHEN one team's save fails while another's succeeds, the successful saves SHALL stand,
the failed teams SHALL keep their unsaved changes and stay dirty, and a single message
SHALL name the teams that were not saved. A failure SHALL NOT discard any edit and SHALL
NOT prevent the remaining teams from being attempted.

#### Scenario: One control for several teams
- **WHEN** the `Teams` tab shows three roster editors
- **THEN** exactly one save control is rendered, at the foot of the tab, no wider than its own label

#### Scenario: Save inactive until something changes
- **WHEN** the tab is opened and no roster has been touched
- **THEN** the save control is inactive, and it becomes active as soon as a member is added, renamed, reordered, rebound, or removed on any team

#### Scenario: Only changed rosters are written
- **WHEN** the fencer edits one of three teams and saves
- **THEN** only that team's roster is written, and the other two teams' rosters are not resubmitted

#### Scenario: Partial failure named
- **WHEN** two teams are dirty and one of the two saves fails
- **THEN** the successful team is saved and clean, the failed team keeps its edits and stays dirty, and the message names the team that was not saved

### Requirement: A bound member's HEMA Ratings identifier is shown on its row
A roster editor SHALL show, for each member, the HEMA Ratings identifier the member is
bound to, in its own column beside the name. The identifier SHALL be rendered as plain
text in the form `HR <id>` and SHALL NOT be a link or any other control.

The column SHALL be left empty for an unbound member. An empty cell SHALL carry no
placeholder, no warning, and no mark: an unbound member remains a complete member
(requirement "A roster member is a named person, never an account").

#### Scenario: Bound member shows its identifier
- **WHEN** a roster holds a member bound to HEMA Ratings profile 1234
- **THEN** that member's row shows `HR 1234` as plain text alongside the name

#### Scenario: Unbound member shows nothing
- **WHEN** a roster holds a member typed in by name with no profile
- **THEN** that member's identifier cell is empty, with no placeholder and no warning

#### Scenario: Identifier follows a rebinding
- **WHEN** the fencer rebinds a member to a different HEMA Ratings profile
- **THEN** the row shows the new profile's identifier

### Requirement: Team composition deadline checks rather than enforces
A tournament SHALL carry an optional team composition deadline: the date by which rosters
are expected to reach their disciplines' minimum sizes. It SHALL be configurable only as
a date, SHALL be meaningful only when the tournament offers at least one team discipline,
and SHALL be presented to the entering fencer alongside their teams.

The deadline SHALL NOT enforce anything. Passing it SHALL NOT lock a roster, SHALL NOT
cancel or waitlist a team, SHALL NOT free capacity, SHALL NOT change a total or a refund
state, and SHALL NOT block any action. Rosters remain editable after it under the same
rules as before it.

Its sole effect SHALL be to mark, from the day after it passes, every team whose roster is
below its discipline's minimum, for the organizer to act on through the controls that
already exist.

It SHALL be read as a whole day in the tournament's timezone, as `day-boundaries` fixes
for every date the organizer entered — the same rule the registration close beside it
already follows. Whether a team is marked below minimum SHALL NOT depend on the hour the
organizer opens the view, nor on the deployment's timezone.

#### Scenario: Deadline passes with a short roster
- **WHEN** the composition deadline passes and a team holds two members against a minimum of three
- **THEN** the team is marked as below minimum for the organizer, remains entered, keeps its capacity slot, and its registration's total and payment state are unchanged

#### Scenario: Roster completed after the deadline
- **WHEN** the entering fencer adds the missing member after the deadline has passed
- **THEN** the edit is accepted and the team is no longer marked as below minimum

#### Scenario: Member swapped the night before
- **WHEN** the entering fencer replaces a member the day before the tournament
- **THEN** the edit is accepted

#### Scenario: No deadline configured
- **WHEN** a tournament offering a team discipline has no composition deadline set
- **THEN** no team is ever marked as below minimum and nothing is reminded

#### Scenario: The deadline's last hours are local
- **WHEN** a tournament held in a zone ahead of UTC has a composition deadline of the 20th, and the organizer opens the teams view after midnight UTC on the 21st but before midnight where the tournament is held
- **THEN** no team is marked as below minimum, because the deadline has not passed

### Requirement: Composition reminder to the entering fencer
When a tournament has a composition deadline, the system SHALL remind the entering fencer,
once, ahead of that deadline, of every team of theirs whose roster is still below its
discipline's minimum. The reminder SHALL name the teams, state how many members each
still needs, state the deadline, and link to the roster editor. That link SHALL be the
tournament link every registration message carries (`outgoing-mail`), which opens the
tournament page where the entering fencer's roster editor lives, and for a guest
registration additionally its manage link.

The reminder SHALL be sent at most once per team and SHALL record when it was sent, so
that a repeated run does not resend it. No reminder SHALL be sent for a team already at
or above its minimum, for a cancelled or expired registration, or for a waitlisted team.

No reminder SHALL be sent for a team whose registration Squire does not write to: one
entered by hand at the console and one issued from an imported list, on the same terms as
the confirmation (`registration`). Such a team SHALL NOT be stamped as reminded, so the
stamp continues to mean that a message was sent.

#### Scenario: Reminder for a short roster
- **WHEN** the reminder runs ahead of the deadline for a team holding one member against a minimum of three
- **THEN** the entering fencer receives one localized reminder naming the team, the shortfall, and the deadline, carrying the link to the tournament page

#### Scenario: Reminder not repeated
- **WHEN** the reminder job runs again while the roster is still short
- **THEN** no second reminder is sent for that team

#### Scenario: Complete roster not reminded
- **WHEN** the reminder runs for a team already at its minimum
- **THEN** no reminder is sent

#### Scenario: Hand entry not reminded
- **WHEN** the reminder runs ahead of the deadline for a short team on a registration the organizer entered by hand
- **THEN** no reminder is sent and the team is not stamped as reminded

#### Scenario: Imported registration not reminded
- **WHEN** the reminder runs ahead of the deadline for a short team on a registration issued from an imported list
- **THEN** no reminder is sent and the team is not stamped as reminded

### Requirement: Organizer's teams view
The console SHALL present, per team discipline, the teams entered into it: the team name, the entering fencer, the roster in order with each member's name and — where bound — HEMA Ratings identifier, club, and nationality, the member count, and which teams are waitlisted and in what order. Teams marked below minimum after the composition deadline SHALL be distinguished.

The view SHALL be offered only while the tournament's team disciplines feature is on, as fixed by `tournament-features`. An organizer who has turned the feature off SHALL see no Teams phase; the teams, rosters and waitlist positions it would have shown SHALL be retained untouched and SHALL be shown again when the feature is turned back on. The entering fencer's own roster editor on the tournament detail page SHALL be unaffected by the feature, which governs the organizer's console alone.

**The view SHALL let the organizer edit a roster**: add a member, remove one, restore a removed one, and correct a member's name, HEMA Ratings identifier, club or nationality. A team arrives at the tournament and the fencer who entered it cannot always reach their own editor; the organizer acting for them is the remedy, and it is a safe one — a roster edit moves no money, as **Roster editing changes no money** fixes. Every such edit SHALL be recorded as **Every roster change is recorded in one log** fixes, and the log SHALL be shown beside the roster.

**The view SHALL be a table**, one row per team, read the way the fencer list is read: the team's name, the fencer who entered it, the address mail about that registration goes to (`outgoing-mail`), the extra items that registration bought, its member count, and the payment standing of the registration it was entered on. The waitlisted teams SHALL stand below a capacity line, in waitlist order, as the public roster draws them; the line SHALL be drawn only where a team waits, and no column SHALL state a waitlist position, since the line says which teams wait and the rows' order says in what order. The table SHALL count its rows in a gutter, as **Position in the list** (`etl-console`) draws it: the seated teams from one, and below the line the waitlisted teams from one again, so each waiting team's count is its place on the waitlist, as the public roster numbers it. The member count and the payment standing SHALL be centred in their columns. The table SHALL list one team discipline at a time and SHALL NOT state the discipline as a column: where the tournament offers two or more team disciplines, tabs under the view's heading SHALL choose the discipline, each counting its teams; where it offers one, no tabs SHALL be drawn, since most tournaments hold a single team discipline. The count SHALL be stated as the number alone, without the bounds beside it — the organizer configured the discipline and knows the size it asks for, and a bound repeated on eighteen rows is eighteen readings of one fact. A count the bounds do not admit, short of the minimum or over the maximum, SHALL be distinguished from one they do, which is the comparison the bounds were there to make. The roster SHALL be reachable from its team's row rather than printed under every row, so that a tournament's teams can be read as a list: a disclosure control beside the member count SHALL unfold it beneath the row and fold it again. The phase SHALL stand immediately after Fencers (`etl-console`): Fencers lists who will fight, this lists the entries they fight under.

**The view SHALL carry the agenda of a team entry**, since a registration that entered a team offers that agenda nowhere else: a fencer who entered a team and fights nothing is not on the fencer list at all (`etl-console`). The organizer SHALL be able to cancel one team of a registration, as **Cancelling one team** fixes.

Admission from the waitlist and return to it remain the Queue phase's (`seating-queue`), and the view SHALL say so on the capacity line above the waitlisted teams: admission moves money and opens a payment window, and the phase that does that is the phase that shows the queue.

**The view SHALL list the teams the organizer has lost.** A team whose entering registration has expired or been cancelled SHALL NOT disappear from the view. It SHALL stand below the discipline's live teams, the waitlisted ones included, beneath a line of its own that names what stands below it. Its row SHALL be drawn faded, the way a queued row is. An expiry happens on its own, by the payment clock, and a team that vanished without a word is one the organizer still expects at the venue.

Such a row SHALL state the team's name, the entering fencer, the address mail about that registration goes to, and the member count, as a live row does. In place of the payment standing it SHALL state **why** the team is gone, expired or cancelled, together with the day it happened, read in the tournament's own zone. Where the registration still holds credited money it SHALL also state that amount, as the fencer table states an expiry holding money, so that the organizer sees the money is the organizer's to settle with the fencer. Its roster SHALL unfold from the row as a live team's does, and SHALL NOT be editable. No action SHALL be offered on the row: no roster edit, no cancellation, and no statement about admission.

Below the line the rows SHALL be ordered by that day, the most recent first. The gutter SHALL NOT count them, because a count there would read as a place, and these teams hold none. They SHALL NOT enter the count on the discipline's tab, take a place against capacity, or take a place on the waitlist (**Team capacity and the team waitlist**). A registration reinstated by a late payment brings its team back among the live teams on its own, with no action of the view's.

A team cancelled on its own (**Cancelling one team**) takes its roster with it and SHALL NOT be listed here: nothing of it remains to show. Where no team of the discipline has lapsed, no line SHALL be drawn and nothing SHALL be said.

#### Scenario: Teams listed per discipline
- **WHEN** an organizer opens the teams view for a team discipline holding six teams
- **THEN** each team is listed with its name, entering fencer, ordered roster, and member count

Extra items belong to the registration, not to one of its teams, and a registration
that entered two or more teams cannot say whose they are. Each of its teams SHALL state
all of the registration's items, and SHALL carry a marker, opened on demand, naming the
other teams of the same registration that share them. A registration that entered one
team SHALL carry no such marker.

#### Scenario: Items shared by two teams of one registration
- **WHEN** a registration entered the teams "Wolves" and "Bears" and bought two swords to rent
- **THEN** both teams' rows state the swords, and each carries a marker naming the other team as sharing them

#### Scenario: Two team disciplines are chosen by tab
- **WHEN** an organizer opens the teams view of a tournament offering a longsword team event and a sabre team event
- **THEN** tabs under the heading name both with their team counts, and the table lists the teams of the chosen one with no discipline column

#### Scenario: One team discipline draws no tabs
- **WHEN** the tournament offers a single team discipline
- **THEN** the view lists its teams with no tabs above the table

#### Scenario: A bound member states its identifier here too
- **WHEN** a listed roster holds a member bound to a HEMA Ratings profile
- **THEN** the view states that identifier, as the public entrants roster already does

#### Scenario: Short teams distinguished after the deadline
- **WHEN** the composition deadline has passed and two of the listed teams are below minimum
- **THEN** those two are distinguished from the rest

#### Scenario: Unbound members shown plainly
- **WHEN** a listed roster contains members with no HEMA Ratings identifier
- **THEN** those members are shown by name with no identifier, club, or nationality, and are not marked as a problem

#### Scenario: The organizer swaps a member at the venue
- **WHEN** the organizer removes a member of a listed team and adds another in their place
- **THEN** the roster states the new member, the log holds both changes naming the organizer, and the entering fencer's registration is unchanged

#### Scenario: No actions offered
- **WHEN** an organizer views a waitlisted team
- **THEN** the view offers no control to admit it, and its row states that admission is on the Queue phase

#### Scenario: A count the bounds do not admit
- **WHEN** a discipline asking for three to four members holds a team of two and a team of three
- **THEN** both rows state the number alone, and the two is distinguished while the three is not

#### Scenario: Teams read as a table
- **WHEN** an organizer opens the Teams phase of a tournament holding eighteen teams
- **THEN** the teams are one table of eighteen rows, each stating its discipline, entering fencer, member count and payment standing, with its roster reachable from the row

#### Scenario: No teams view while the feature is off
- **WHEN** an organizer opens the console of a tournament whose team disciplines feature is off
- **THEN** no Teams phase is offered

#### Scenario: Teams reappear with the feature
- **WHEN** that organizer turns the team disciplines feature back on
- **THEN** the Teams phase is offered again, listing the same teams and rosters as before

#### Scenario: Entrants keep their roster editor
- **WHEN** a fencer who entered a team opens the tournament detail page while the team feature is off
- **THEN** the team is listed and its roster editor is offered as usual

#### Scenario: An expired team stays in sight
- **WHEN** the reservation of a fencer who entered the team "Wolves" expires unpaid on 12 November
- **THEN** the Teams view lists "Wolves" below the discipline's live teams, beneath its own line, faded, stating that it expired on 12 November, with its entering fencer and member count

#### Scenario: A cancelled registration's team stays in sight
- **WHEN** the organizer cancels a registration that entered one team
- **THEN** that team is listed below the line stating that it was cancelled and on which day

#### Scenario: Money still held is stated
- **WHEN** a registration that entered a team expires holding 500 credited
- **THEN** the team's row below the line states the 500 the registration still holds

#### Scenario: A lapsed team offers nothing
- **WHEN** the organizer unfolds the roster of a team below the line
- **THEN** the roster is shown read-only, and the row offers no edit, no cancellation and no admission

#### Scenario: A lapsed team holds no place
- **WHEN** a discipline of capacity 8 holds 8 seated teams and one lapsed team
- **THEN** the tab counts 8 teams, the gutter numbers the seated teams 1 to 8, and the lapsed team's row carries no number

#### Scenario: Reinstated, the team returns
- **WHEN** a payment arriving within the grace period reinstates an expired registration that entered a team
- **THEN** the team stands among the live teams again and no longer below the line

#### Scenario: A team cancelled alone is not listed
- **WHEN** the organizer cancels one team of a registration that stands
- **THEN** that team is listed nowhere in the view

#### Scenario: Nothing lapsed, no line
- **WHEN** no team of the discipline stands on an expired or cancelled registration
- **THEN** the view draws no line below the live teams and says nothing about lapsed teams

### Requirement: Cancelling one team

The organizer SHALL be able to cancel a single team of a registration, leaving that
registration and every other team and entry on it standing. A registration may carry
several teams, in one discipline or several (**A team is entered by one registered
fencer**), so cancelling the registration is too blunt an instrument for a team that has
withdrawn.

Cancelling a team SHALL be an amendment of the registration it was entered on: the team's
fee SHALL leave the registration's total, the registration SHALL be repriced on its own
frozen prices, and what that leaves owed or overpaid SHALL be stated as any amendment's
result is. A seated team's place SHALL be freed, and the discipline's waitlist SHALL NOT
be promoted from automatically — a freed place waits for the organizer, as a freed
individual seat does (`seating-queue`).

The team's roster SHALL go with it and SHALL NOT be retained as a roster of nobody. Its
members SHALL leave the fencer list, since they will not fight.

The organizer SHALL confirm it, and the confirmation SHALL state in plain words what the
cancellation does before it is taken: that it cannot be undone, that the team's fee leaves
what the registration pays while its other teams and entries stand, that the roster goes
with the team and its members leave the fencer list, that the place is freed and nobody
moves up from the waitlist by itself, and, where Squire writes to that registration, that
the entering fencer is written to. No part of it SHALL be stated in the vocabulary of the pricing machinery: the reader is an
organizer cancelling a team, not a reader of the repricing rules.

It SHALL be refused on a registration that is cancelled or expired, and on a tournament
whose team disciplines feature is off — the teams a hidden feature holds are retained
untouched.

The entering fencer SHALL be told, naming the team and the discipline and stating what
the registration now owes or is owed, unless it is a registration Squire sends nothing
to. This is money changing hands and is not the silent correction a roster edit is.

On a manual tournament Squire sends nothing to any registration, so **no mail SHALL be
sent** there, and the confirmation SHALL NOT state that the entering fencer is written to.
The same holds on an automatic tournament for a registration entered by hand at the console
(`registration`, **A registration entered by hand**): no mail SHALL be sent, and the
confirmation SHALL NOT state that anyone is written to. Whether the confirmation says it
SHALL follow from whether the cancellation writes, never from the tournament's mode alone.

#### Scenario: The confirmation says what will happen
- **WHEN** the organizer opens the cancellation of a seated team of four
- **THEN** it states that the cancellation cannot be undone, that the fee leaves the registration, that four fighters leave the fencer list, that the freed place promotes nobody, and that the entering fencer is told

#### Scenario: One team of two cancelled
- **WHEN** a registration carrying two teams has one cancelled
- **THEN** the other team stands, the registration stands, and its total is reduced by the cancelled team's fee alone

#### Scenario: The place is freed but nobody is promoted
- **WHEN** a seated team is cancelled in a discipline with a waitlist
- **THEN** the discipline states one free place and no waitlisted team is admitted

#### Scenario: Its fighters leave the start field
- **WHEN** a team of four is cancelled
- **THEN** those four members are no longer listed on the fencer list

#### Scenario: The entrant is told
- **WHEN** the organizer cancels a team on a paid registration
- **THEN** the entering fencer receives one message naming the team and the discipline and stating the resulting balance

#### Scenario: A manual tournament's entrant is not told
- **WHEN** the organizer cancels a team on a manual tournament, on a registration carrying an address
- **THEN** the team is cancelled, no mail is sent, and the confirmation said nothing about one

#### Scenario: A hand-entered team's entrant is not told
- **WHEN** the organizer cancels a team on an automatic tournament, on a registration entered by hand
- **THEN** the team is cancelled, no mail is sent, and the confirmation said nothing about one

#### Scenario: Refused on a dead registration
- **WHEN** the organizer attempts to cancel a team on a cancelled registration
- **THEN** it is refused

### Requirement: A team entered by hand

The organizer's teams view SHALL offer entering a team by hand on an automatic tournament,
once it is published. A team that registered on paper, by e-mail or at the door SHALL
otherwise have no way into the tournament before the day, since the fencer's own
registration is the only other road a team takes.

The entry SHALL be offered from an operations panel beside the teams table, and SHALL open
a dialog shaped as a team, not as a fencer. It SHALL take, in this order: the team
discipline, chosen only where the tournament offers two or more; the team's name; its
members, named through the same editor and the same HEMA Ratings search the view's roster
editor uses, up to the discipline's maximum; the items the team takes, offered as the
registration form offers them (`etl-console`, **Manual entry fields follow the
tournament's structure**), since on a team tournament the rentals and the afterparty are
the team's; who registered the team, as a name and an e-mail address only, both
optional; the
registration moment; and a note. It SHALL be submitted by one action.

Who registered the team SHALL be a contact, not a fencer of it. The dialog SHALL NOT ask
their nationality, club or HEMA Ratings identifier, SHALL NOT record them as the team's
captain, and SHALL NOT put them on its roster; they SHALL be listed as the team's entering
fencer wherever the view lists one, as a submitting fencer is. Where no name is given, the
registration SHALL be held under the team's own name, so that its row on Payments and a
payment naming the team still find it. Wherever the view lists an entering fencer whose
name is the team's own, it SHALL state a dash instead, since the name already heads the
row.

The registration the entry makes SHALL be a registration entered by hand (`registration`,
**A registration entered by hand**), made through the console's own hand entry and
created and placed by the same rules as a submitted registration's team. The members SHALL
be saved as an organizer's roster edit of the new team, immediately after it is created,
and SHALL be recorded in the roster's log as any organizer edit is. Where that save fails,
the team SHALL stand with an empty roster, and the dialog SHALL say so and that the roster
can be filled from the team's row. A roster may stay short of the discipline's minimum, as
**The roster is an ordered list without roles** allows.

Teams SHALL be entered by hand from this view only. The Fencers tab's entry SHALL NOT
offer teams.

On a manual tournament the panel SHALL NOT be drawn: a manually entered row carries no
teams, and entering teams there is outside this requirement.

#### Scenario: A team entered from the teams view
- **WHEN** the organizer of a published automatic tournament enters "Brno B" with three members and four sabres, registered by Jana Nováková
- **THEN** the team is listed in its discipline with its three members, Jana Nováková as its entering fencer and the sabres among its items, and its roster log records the organizer adding the three

#### Scenario: The person registering is not asked as a fencer
- **WHEN** the organizer opens the entry of a team
- **THEN** it asks who registered the team by name and e-mail only, and asks no nationality, club or HEMA Ratings identifier for them

#### Scenario: Nobody named as registering
- **WHEN** the organizer enters the team "Brno B" giving no name for who registered it
- **THEN** the registration is held under "Brno B", Payments lists it as "Brno B", and the teams view states a dash as its entering fencer

#### Scenario: One discipline, no choice
- **WHEN** the tournament offers a single team discipline
- **THEN** the dialog offers no choice of discipline

#### Scenario: A roster that did not save
- **WHEN** the team is created and the save of its members fails
- **THEN** the team stands with an empty roster, and the dialog says the roster was not saved and can be filled from the team's row

#### Scenario: No entry on a manual tournament
- **WHEN** the organizer opens the teams view of a manual tournament
- **THEN** no panel offering a team entry is shown

#### Scenario: No entry on a draft
- **WHEN** the organizer opens the Teams phase of an unpublished tournament
- **THEN** the phase states its wait and offers no entry

### Requirement: A team discipline carries a rating category for its fighters

A team discipline SHALL derive a HEMA Ratings category from its taxonomy code, as an
individual discipline does, and the tournament's category map SHALL offer and store an
entry for it. A team discipline classified alike with an individual one SHALL share that
one entry, since the map is keyed by taxonomy code and not by a discipline's identity
(`hr-integration`).

The category SHALL rate the discipline's **fighters**, not its teams. A team SHALL carry
no rating and no rank of its own: what a tournament makes of four fighters' ratings when
it seeds is the tournament's decision and SHALL NOT be computed here.

A team discipline whose weapon lies outside the HEMA taxonomy SHALL be skipped by the
snapshot without being reported as a failure, on the same terms as an individual one.

#### Scenario: Team discipline present in the map
- **WHEN** a tournament offering an individual and a team discipline of different weapons exposes its HR category map
- **THEN** both are present, each with its own entry

#### Scenario: Alike disciplines share one entry
- **WHEN** a tournament offers sabre individually and sabre in teams
- **THEN** the map offers one sabre entry governing both, and a snapshot fetches one sabre rating per fighter

#### Scenario: A team carries no rating of its own
- **WHEN** a snapshot has been taken for a tournament with a team discipline
- **THEN** each matched roster member carries a rating and a rank, and no team carries either

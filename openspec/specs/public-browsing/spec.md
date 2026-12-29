# public-browsing Specification

## Purpose
Define what a visitor with no account may read: which fencer-facing endpoints and
screens answer without a credential, what an anonymous payload leaves out, and how
an action that needs an account leads to sign-in rather than to a refusal.

## Requirements

### Requirement: The tournament list and a tournament's detail are public
The fencer-facing tournament list — its upcoming scope and its held scope — and a
published tournament's fencer-facing detail SHALL be readable without a
credential. A request carrying no credential SHALL be answered with the same
tournaments, in the same order, as a request from an account with no bond to any
of them; it SHALL NOT be refused with 401 and SHALL NOT be answered with an empty
list.

A request carrying a credential the server rejects SHALL be refused, not silently
treated as anonymous. An absent credential and a bad one are different facts, and
a visitor holding an expired session is told so rather than quietly downgraded.

The personal list — the tournaments an account is bound to — SHALL remain
authenticated and SHALL be refused with 401 without a credential.

Publication SHALL remain the only line. A draft, a cancelled tournament, and a
tournament whose setup is incomplete SHALL be absent from the public list and
SHALL yield a not-found answer on the public detail, for an anonymous visitor
exactly as for an authenticated one. The same SHALL hold for the reads the
registration form makes beside the detail — discipline and item availability and
the price preview, with or without a code — except that the tournament's own
organizers (its owner and team) SHALL be answered on a draft, since the Setup
preview reads it through them.

#### Scenario: A draft's capacities and prices stay unread
- **WHEN** a visitor, signed in or not and with no bond to it, asks for a draft's availability or a price preview
- **THEN** the answer is the same not-found an unknown slug gets
- **AND** the draft's own organizer asking the same is answered

#### Scenario: Upcoming list without a credential
- **WHEN** the upcoming tournament list is requested with no credential while two published upcoming tournaments exist
- **THEN** both are returned, soonest first, with their names, dates, places, organizers, disciplines and registration statuses

#### Scenario: Held list without a credential
- **WHEN** the held scope is requested with no credential
- **THEN** every published, non-cancelled tournament dated before today is returned, newest first

#### Scenario: Detail without a credential
- **WHEN** a published tournament's fencer-facing detail is requested with no credential
- **THEN** the tournament's information is returned

#### Scenario: A rejected credential is not anonymous
- **WHEN** the list is requested with a credential the server does not accept
- **THEN** the request is refused with 401 rather than answered as an anonymous one

#### Scenario: The personal list still needs an account
- **WHEN** the personal list is requested with no credential
- **THEN** it is refused with 401

#### Scenario: A draft is not public
- **WHEN** an unpublished tournament's detail is requested with no credential
- **THEN** the answer is not-found, worded as it is for an authenticated visitor who may not open it

### Requirement: The organizer's index is the caller's own
The listing that feeds the tournament picker — drafts included, in the console's full shape —
SHALL require a credential, SHALL be refused without one, and SHALL carry only the tournaments
the caller may open a console on: those it owns and those it sits on the console team of,
cancelled ones excluded. No global role widens it, the console itself admitting none.

It is named here because it carries the same fields the fencer-facing detail withholds, for
every tournament it lists at once. A public detail that withheld the bank account while an
index handed it out to any signed-in account would state a rule the deployment does not keep.
A row the caller cannot follow is a row that answers 403, and the picker is the account's own
tournaments rather than the deployment's.

The fencer-facing lists remain the public ones.

The count of that same set SHALL be carried on the account, so the account menu can ask
whether there is a picker worth offering without fetching the listing on every page.

#### Scenario: The index needs a credential
- **WHEN** the picker's listing is requested with no credential
- **THEN** it is refused with 401

#### Scenario: A draft is not handed out by the index
- **WHEN** a deployment holds an unpublished tournament with a bank account on file
- **THEN** no unauthenticated request returns either the draft or the account number

#### Scenario: Another account's tournament
- **WHEN** an organizer who neither owns a tournament nor sits on its console team opens the picker
- **THEN** that tournament is not listed, while their own are, drafts among them

#### Scenario: A seat on the console team
- **WHEN** an account is added to a tournament's console team
- **THEN** that tournament appears in their picker, and their account's count of tournaments rises by one

### Requirement: An anonymous payload carries no bond
Fields describing the relationship between the caller and a tournament — the
caller's registration state for it, and whether the caller may manage it — SHALL
be absent from a payload answered without a credential, rather than sent as a
default value. A registration state of "none" and an unmanageable tournament are
claims about an account; with no account behind the request there is nothing to
claim, and a client that reads an absent field as "no bond" is reading a fact
rather than guessing at one.

Every field that does not depend on the caller SHALL be present exactly as it is
for an authenticated request.

#### Scenario: Bond fields omitted
- **WHEN** the list is answered without a credential
- **THEN** each entry omits the caller's registration state and the manage mark, and carries its name, subtitle, date, city, organizers, disciplines with counts, and registration status unchanged

#### Scenario: Counts are not personal
- **WHEN** an anonymous visitor and a registered fencer read the same tournament's entry
- **THEN** the per-discipline taken/capacity numbers and the queue lengths are identical

### Requirement: An action needing an account leads to sign-in
A control on a public screen whose effect requires an account — managing a registration from the detail page, opening the personal list — SHALL lead an
anonymous visitor to the sign-in screen rather than fail, disappear, or be
presented as unavailable. After signing in the visitor SHALL be returned to the
screen they left, on the tournament they were reading.

Registering for a tournament SHALL lead to the same sign-in screen, which SHALL
offer, beside signing in and creating an account, **registering without signing
up** (`guest-registration`). Because registering no longer needs an account,
the screen SHALL NOT state that it does. It SHALL state instead, in one line in
the design system's static treatment, that the visitor may sign in, create an
account, or register without one. A visitor who registers without signing up
SHALL be returned to the tournament's registration tab as `guest-registration`
fixes, and one who creates an account to the same place once the account is
verified (`fencer-accounts`).

The reason for any other gated action SHALL be stated where the action was
taken, in one line, in the same static treatment. It SHALL NOT be delivered as
an error.

#### Scenario: Register while signed out
- **WHEN** an anonymous visitor selects Register on a tournament whose registration is open
- **THEN** the sign-in screen is shown, offering sign-in, account creation and registering without signing up, and it does not say that registering needs an account

#### Scenario: Back to the tournament after signing in
- **WHEN** that visitor signs in
- **THEN** the tournament's detail is shown again, on its registration tab

#### Scenario: Registering without signing up from the prompt
- **WHEN** that visitor chooses to register without signing up and completes the guest form
- **THEN** the tournament's detail is shown again, on its registration tab, with the checklist ready to submit as a guest

#### Scenario: No personal list without an account
- **WHEN** an anonymous visitor opens the personal list's URL directly
- **THEN** the sign-in screen is shown, offering no way to register without signing up, and after signing in the personal list is displayed

### Requirement: Sign-in can be declined
The sign-in screen shown by an action on a public screen SHALL offer a way back
to the screen it stands in front of, taken either by a control on the form or by
Escape. The visitor SHALL be returned to the page they were reading, at the URL
they were already on, with nothing signed in.

The screen renders over that URL rather than at one of its own, so the browser's
own Back leads away from the page behind it instead of off the sign-in screen:
without a way back of its own, an anonymous visitor who reaches for a control
needing an account has no way to decline it.

Where the sign-in screen is the whole of a gated URL — an address whose screen
cannot be read without an account — the way back SHALL lead to the public
tournament list instead, and the account-creation form's own way back SHALL lead
to sign-in rather than out of both screens at once.

#### Scenario: Declining the prompt
- **WHEN** an anonymous visitor who selected Register takes the sign-in screen's way back
- **THEN** the tournament's detail is shown again at the same URL, with no account signed in

#### Scenario: Escape dismisses the prompt
- **WHEN** that visitor presses Escape on the sign-in screen
- **THEN** the screen is dismissed exactly as its own control dismisses it

#### Scenario: Declining at a gated URL
- **WHEN** a visitor declines sign-in at the personal list's URL, which has no public page behind it
- **THEN** the tournament list is shown on the tab that its default resolution names

#### Scenario: Escape on the account-creation form
- **WHEN** a visitor presses Escape while creating an account
- **THEN** the sign-in screen is shown again, the screen behind it left standing

### Requirement: The shell offers sign-in in place of an identity
On a public screen with no account behind it, the place the shell gives a
fencer's identity SHALL offer sign-in instead. No name, no hemaratings identity
and no account menu entry that acts on an account — profile, admin, the picker,
tournament creation, sign-out — SHALL be shown to an anonymous visitor. Where
that leaves the account menu with nothing to offer, the menu SHALL be absent
rather than rendered empty.

The shell SHALL NOT render an authenticated appearance with the identity left
blank. An empty identity block reads as a broken application rather than as being
signed out.

#### Scenario: Sign-in offered in the bar
- **WHEN** an anonymous visitor opens the tournament list
- **THEN** the top bar offers sign-in where a signed-in fencer's name and hemaratings identity stand, and shows neither

#### Scenario: Account actions absent
- **WHEN** the shell renders for an anonymous visitor
- **THEN** no profile, admin, picker, create-tournament or sign-out entry is reachable, and the account menu is absent rather than shown holding nothing

#### Scenario: Signing in fills the bar
- **WHEN** the visitor signs in from the list
- **THEN** the same screen is shown with their name and hemaratings identity in the bar and the account menu's own entries available

### Requirement: The public detail carries no organizer's business
The fencer-facing detail SHALL carry only what a fencer reads: the tournament's identity,
dates, city and address, qualification, organizers, disciplines with their fees and counts, extra
services with their prices, the registration window and its status, the currency, and the
feature flags that decide which of those are shown at all.

It SHALL NOT carry the organizer's own configuration: the bank account, whether a bank-feed
token is on file, the accounting sheet address, the variable-symbol series, reservation and
reminder parameters, the amount tolerance, the HR category map,
the setup-completeness report, or the owner's account identifier. Those belong to the
console, which reads them through its own authenticated path.

A field is withheld by being absent from the fencer-facing answer, not by being blanked:
what a fencer is never shown is not something a fencer's client should have to decide to
ignore.

#### Scenario: Bank details are not in the fencer's answer
- **WHEN** the fencer-facing detail of a tournament with a bank account and a stored feed token is read
- **THEN** the answer carries neither the account number nor any statement about the token

#### Scenario: Setup state is not in the fencer's answer
- **WHEN** the fencer-facing detail of a published tournament with incomplete optional setup is read
- **THEN** the answer carries no setup-completeness report

#### Scenario: The console still reads everything
- **WHEN** a member of a tournament's console team opens its Setup phase
- **THEN** every organizer-owned field is available to it, unchanged

### Requirement: The entrant rosters are public
A published, non-cancelled tournament's entrant rosters (`public-entrants`) SHALL be readable without a credential, and SHALL be answered identically for an anonymous visitor and for any account. A roster carries nothing about the caller.

Publication SHALL be the line here as it is for the detail. A draft and a cancelled tournament SHALL yield a not-found answer on the rosters, worded as the public detail words it, and SHALL NOT hand out any entrant. A cancelled tournament's roster is not evidence of who would have fenced in it.

#### Scenario: Rosters without a credential
- **WHEN** a visitor holding no credential requests a published tournament's entrants
- **THEN** the rosters are returned, the same as for a signed-in fencer

#### Scenario: A cancelled tournament lists nobody
- **WHEN** the entrants of a cancelled tournament holding forty registrations are requested
- **THEN** the answer is not-found and names no entrant

#### Scenario: A draft lists nobody
- **WHEN** the entrants of a draft are requested
- **THEN** the answer is not-found

### Requirement: A list entry states its public aggregates
Each entry of the tournament list SHALL carry three facts that do not depend on the caller, present alike for an anonymous and an authenticated request:

- `registration_closes_on`: the last day registration is open, resolved as the detail page resolves it (the set closing date, else the tournament's date), and absent where the tournament keeps no window here.
- `entrant_count`: the number of distinct seated fencers across the tournament's disciplines. A fencer seated in two disciplines SHALL count once; a fencer only queued, a cancelled registration, and an entry the organizer took off the public table SHALL NOT count.
- `club_count`: the number of distinct clubs among those fencers, clubs compared after normalization (case and diacritics folded, whitespace collapsed and trimmed), an empty club counting as none.

In a team discipline the seated fencers SHALL be the live members of its seated teams, as their rosters name them, each with the club and nationality the roster states for that member; a waitlisted team's members, and the members of a team whose entering registration is cancelled or taken off the public table, SHALL NOT count. A member has no account, so a member SHALL count as the same fencer as another entrant where both are bound to the same hemaratings profile, or, where either is bound to none, where their names are equal after the same folding as clubs. Two different profiles are two fencers whatever their names. A fencer seated alone and on a team, or on two teams, SHALL count once.

On an event (`discipline-less-events`), which has no discipline to be seated in, the fencers counted SHALL instead be those listed on its side-event rosters (`public-entrants`, Side events have rosters, the afterparty does not): live registrations holding a place at a seminar or other program item, that the organizer lists publicly (`public-entrants`, The organizer chooses which side events are listed), whose row the organizer has not taken off the public table. A fencer holding places at two such items SHALL count once. Registrations holding only an afterparty, goods or an unlisted item SHALL NOT count. A tournament's figures SHALL NOT include side-event attendees.

An event's entry SHALL also carry `program_meters`: one meter for each seminar, afterparty or other program item the event offers that has a capacity, in the order the items were offered, whether or not its attendees are listed publicly, each stating the item's name, the number of fencers holding a place at it by a live registration whose row the organizer has not taken off the public table, and its capacity. For an item with a roster that is the number its roster lists. An uncapped item and goods SHALL have no meter. A tournament's entry SHALL carry `program_meters` empty.

These are aggregates and name nobody. The fencer and club counts disclose nothing the public rosters do not; a meter of an item without a roster discloses its fill and nothing else. The list SHALL compute them for all its entries together, not with a query per entry.

#### Scenario: A fencer in two disciplines
- **WHEN** a tournament has one fencer seated in both its longsword and its sabre discipline, and two others seated in one each
- **THEN** its entry states three fencers

#### Scenario: A team-only tournament counts its members
- **WHEN** a tournament's only discipline is a team discipline, with one seated team of three members from two clubs and one waitlisted team
- **THEN** its entry states three fencers and two clubs

#### Scenario: A fencer alone and on a team counts once
- **WHEN** a fencer bound to hemaratings profile 7 is seated in the individual discipline and a team roster lists a member bound to profile 7
- **THEN** that fencer counts once

#### Scenario: Clubs compared loosely
- **WHEN** the three fencers name their clubs `Šermířský klub Brno`, `sermirsky klub brno ` and an empty club
- **THEN** the entry states one club

#### Scenario: The queue does not count
- **WHEN** a discipline is full with two fencers waiting
- **THEN** the waiting fencers are not in the entry's fencer count

#### Scenario: An event counts its program
- **WHEN** an event holds three live registrations, two for its seminar and one for the afterparty alone
- **THEN** its entry states two fencers

#### Scenario: A fencer at two program items
- **WHEN** one fencer holds a place at both an event's seminar and its castle tour
- **THEN** they count once

#### Scenario: A tournament ignores its seminar
- **WHEN** a tournament has two fencers seated in its discipline and a third registered for its seminar alone
- **THEN** its entry states two fencers and carries no program meter

#### Scenario: Event meters
- **WHEN** an event offers a seminar of capacity 20 holding 12, an uncapped workshop, an afterparty of capacity 50 holding 30, and a T-shirt of capacity 40
- **THEN** its entry carries two program meters, the seminar's stating 12 of 20 and the afterparty's stating 30 of 50

#### Scenario: Aggregates are not personal
- **WHEN** an anonymous visitor and a registered fencer read the same tournament's entry
- **THEN** the closing date, the fencer count, the club count and the program meters are identical

#### Scenario: Closing date matches the detail
- **WHEN** a tournament with no explicit closing date is listed
- **THEN** its entry's closing date is the tournament's date, the same day its detail states

#### Scenario: An unlisted item is metered but its fencers are not counted
- **WHEN** an event offers a listed seminar of capacity 20 holding 12 and an unlisted dormitory of capacity 30 holding 8 fencers, 3 of whom take nothing else
- **THEN** its entry states twelve fencers, and carries two program meters, 12 of 20 and 8 of 30

#### Scenario: An unlisted item names no acquaintance
- **WHEN** a signed-in fencer's only clubmate at an event holds a place at its unlisted dormitory alone
- **THEN** the entry's `familiar` does not count or name that clubmate

### Requirement: A signed-in caller is shown familiar entrants
A list entry answered for a signed-in caller SHALL carry `familiar` when the selection below finds anyone, and SHALL omit it otherwise. It SHALL be absent from every entry of a payload answered without a credential, for the same reason the other bond fields are (`An anonymous payload carries no bond`).

The selection is made per tournament, among its seated entrants — not queued, not cancelled, not taken off the public table — excluding the caller. The seated entrants include the members of seated teams, told apart and deduplicated as `entrant_count` counts them; a team member is the caller where the two name the same person by that rule. On an event, the entrants selected among SHALL be the same fencers its `entrant_count` counts (`A list entry states its public aggregates`):

1. **Club.** The caller's club is the club of the hemaratings profile bound to the account, falling back to the account's own club where no profile is bound or the profile names none. Entrants whose club equals it after normalization (case and diacritics folded, whitespace collapsed and trimmed) match. `basis` is `club`.
2. **Country**, only when step 1 matched nobody: entrants whose nationality names the same country as the caller's, both read as ISO 3166 alpha-2 codes whatever vocabulary they were written in, the caller's taken from the bound profile and falling back to the account's own. `country` carries that code. `basis` is `country`. A caller with no nationality stops here.
3. Nobody matched: `familiar` is absent.

Matches SHALL be ordered by their hemaratings rating in the tournament's disciplines, highest first, where the tournament's latest rating snapshot holds one, then by name. At most three are returned as `people`, each with `initials` (first letter of the first name and of the surname) and `label` (first name and surname initial, `Kateřina V.`); `total` states how many matched in all, and `ranked` whether the order is by rating — true only where the tournament has a rating snapshot and at least one individual discipline. An event has no discipline to be rated in, so its matches SHALL be ordered by name and `ranked` SHALL be false, whatever snapshot it kept from a time it had one.

The selection SHALL be computed for all entries of a response together, not with queries per entry. It exposes nothing the public rosters do not already state.

#### Scenario: Club beats country
- **WHEN** a signed-in fencer from `Šermířský klub Brno` reads a tournament where two clubmates and five compatriots are seated
- **THEN** the entry's `familiar` has basis `club`, total 2 and two people

#### Scenario: Country fallback
- **WHEN** no clubmate is seated but four fencers of the caller's nationality are
- **THEN** `familiar` has basis `country`, total 4 and the three highest-rated of them

#### Scenario: Clubmates on a team
- **WHEN** a signed-in fencer reads a team-only tournament where a seated team lists two members of the caller's club and the caller themselves
- **THEN** `familiar` has basis `club`, total 2, and the caller is not among the people

#### Scenario: The caller is not their own acquaintance
- **WHEN** the caller is seated in the tournament themselves
- **THEN** they are not among the people and not in the total

#### Scenario: Queued entrants excluded
- **WHEN** a clubmate is only in the queue
- **THEN** they are not among the people

#### Scenario: No nationality, no country step
- **WHEN** no clubmate is seated and the caller has no nationality
- **THEN** `familiar` is absent

#### Scenario: Anonymous caller
- **WHEN** the list is answered without a credential
- **THEN** no entry carries `familiar`

#### Scenario: Clubs written differently
- **WHEN** the caller's club is `Šermířský klub Brno` and an entrant wrote `sermirsky  KLUB brno`
- **THEN** the entrant matches

#### Scenario: Clubmates at an event's seminar
- **WHEN** a signed-in fencer reads an event whose seminar lists two of their clubmates and whose afterparty alone is taken by a third
- **THEN** the entry's `familiar` has basis `club`, total 2, and `ranked` false

### Requirement: The public detail carries the caller's manage bond
The public tournament detail answered for a signed-in caller SHALL carry `organized`: whether the caller may manage the tournament, as its owner or a console team member. It SHALL be absent from a detail answered without a credential, as the list's bond fields are (`An anonymous payload carries no bond`).

#### Scenario: Owner reads the detail
- **WHEN** the owner requests their published tournament's public detail
- **THEN** it carries `organized: true`

#### Scenario: Anonymous reads the detail
- **WHEN** the same detail is requested without a credential
- **THEN** it carries no `organized` field

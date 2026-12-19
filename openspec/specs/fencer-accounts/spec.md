# fencer-accounts Specification

## Purpose
Give fencers portable, globally scoped accounts bound to HEMA Ratings identities, reusable across tournaments.
## Requirements
### Requirement: Account creation with HR binding
The system SHALL offer a self-service registration window, reachable from the login screen, with the fields, in this order: email, password, name, the optional HEMA Ratings step, nationality and club on one row, and preferred UI language (selected from the implemented localizations). Nationality and club SHALL be optional; how each is entered is fixed by `Nationality is chosen from a list of flags` and `The club field offers the clubs of the chosen country`. The HEMA Ratings step SHALL reuse the form's own name field as the search query (there SHALL NOT be a second name input inside the step), search the fighters index by name, and present candidate profiles (name, nationality, club). Before a candidate is bound, the system SHALL present an explicit ownership confirmation that shows the candidate's details (name, nationality, club, HR id) and a link to that fighter's hemaratings.com profile page opening in a new browser tab, and asks the fencer to confirm the account is theirs; binding SHALL occur only on that confirmation. On confirmation the HR canonical name SHALL become the account display name and be visible in the form before submitting, and a confirmed profile SHALL be clearable before submit. On confirmation the nationality and club fields SHALL be filled from the profile, replacing what they held; the profile's nationality SHALL be filled as the country it names. A field the profile leaves empty, or a nationality from which no country can be read, SHALL be left as it was. Both fields SHALL stay editable after a confirmation. Clearing a confirmed profile SHALL leave both fields as they then stand. When a profile is confirmed, the form SHALL show a confirmation line carrying the canonical name and the HR id (for example `HEMA Ratings profile confirmed: Petr Lukeš (8956)`). The step SHALL be skippable; an account created without it can be bound later from the Profile page.

The nationality and club the form holds at submission SHALL be what the account holds. Where a profile was confirmed and a field was emptied before submission, that field SHALL be empty; the profile SHALL NOT fill it back in on the server.

Submitting the window SHALL NOT create the account and SHALL NOT sign the fencer in. It SHALL record a pending signup and mail a verification link to the address given, and the window SHALL then state, in place of the form, that a link has been sent to that address and must be followed to finish creating the account. The account SHALL come into existence only when the link is followed, as fixed by `An account exists only once its address is verified`, and the fencer SHALL then be signed in and land on the screen the signup was started from, or on Fencer Home where it was started from none.

Where the verification takes over a record without credentials (`A fencer record may exist without an account`), a nationality and a club the signup gave SHALL replace the record's, each change recorded in the profile audit trail; a field the signup left empty SHALL leave the record's value as it was.

An address that belongs to an account SHALL be rejected at submission with a clear message. An address held only by a fencer record without credentials SHALL NOT be rejected. The signup SHALL proceed, and its verification SHALL take that record over (`A fencer record may exist without an account`).

#### Scenario: Fencer signs up without HEMA Ratings
- **WHEN** a fencer submits the registration window with email, password, name, and a language, skipping the HR step
- **THEN** no account exists yet, a verification link is mailed to the address, and the window states that the link must be followed

#### Scenario: Following the link finishes the signup
- **WHEN** that fencer follows the verification link
- **THEN** the account exists with the typed name and chosen language, and the fencer is signed in and lands on Fencer Home

#### Scenario: Signup started from a tournament returns there
- **WHEN** a visitor who selected Register on a tournament creates an account and follows the verification link
- **THEN** they are signed in and shown that tournament's detail on its registration tab

#### Scenario: Name field drives the HR search
- **WHEN** a fencer with a name typed in the form opens the HR step
- **THEN** the step searches by that name without asking for the name again

#### Scenario: Explicit ownership confirmation before binding
- **WHEN** a fencer selects a candidate profile in the HR step
- **THEN** an ownership confirmation is shown with the candidate's name, nationality, club, HR id, and a hemaratings.com profile link opening in a new tab, and the profile is bound only after the fencer confirms it is theirs

#### Scenario: Fencer confirms an HR profile
- **WHEN** a fencer uses the HR step, confirms one of the candidate profiles before submitting, and follows the verification link
- **THEN** the account stores the hr_id and the HR canonical name, nationality, and club
- **AND** the form showed the canonical name as the account name before submission
- **AND** the confirmation line displayed the canonical name together with the HR id

#### Scenario: Fencer has no HR profile but states a country and a club
- **WHEN** a fencer skips the HR step, chooses Slovakia and types the club "Fénix Bratislava", and follows the verification link
- **THEN** the account's nationality is "SK" and its club is "Fénix Bratislava", and its hr_id is empty

#### Scenario: Confirming a profile fills the row
- **WHEN** a fencer who had chosen Austria confirms an HR profile whose nationality reads "Czech Republic" and whose club is "Prague HEMA"
- **THEN** the nationality field shows Czechia and the club field reads "Prague HEMA", and both can still be changed

#### Scenario: The fencer's club overrides the profile's
- **WHEN** a fencer confirms an HR profile, replaces its club with "Šermířský klub Ostrava", and verifies the signup
- **THEN** the account's club is "Šermířský klub Ostrava"

#### Scenario: An emptied field stays empty
- **WHEN** a fencer confirms an HR profile, empties the club field, and verifies the signup
- **THEN** the account holds no club

#### Scenario: Verification takes over a record and its club
- **WHEN** a signup giving nationality "PL" and club "Krakow HEMA" verifies onto a record without credentials that held club "Old club" and no nationality
- **THEN** the record holds nationality "PL" and club "Krakow HEMA", and both changes are in the profile audit trail

#### Scenario: Duplicate email rejected
- **WHEN** a fencer submits the registration window with an email that already belongs to an account
- **THEN** the signup is rejected with a message that the email is already registered, and nothing is mailed

#### Scenario: Fencer has no HR profile
- **WHEN** a fencer declares they have no HEMA Ratings profile and verifies the signup
- **THEN** the account is created with an empty hr_id
- **AND** the account can be bound to an HR profile later without losing history

### Requirement: Non-exclusive HR profile claims
The system SHALL allow multiple accounts to claim the same HEMA Ratings profile — a claim to an already-claimed profile SHALL NOT be rejected at signup or Profile binding. Wherever HR candidate profiles are presented for claiming, profiles already claimed by another account SHALL be marked with a non-blocking notice so the fencer can recognize they may already have an account. The admin accounts list SHALL flag accounts whose hr_id is shared with at least one other account; resolution remains the existing administrative unbinding.

#### Scenario: Claiming an already-claimed profile succeeds
- **WHEN** a fencer confirms an HR profile that another account has already claimed, at signup or on the Profile page
- **THEN** the claim succeeds exactly as for an unclaimed profile

#### Scenario: Fencer warned about an existing claim
- **WHEN** HR candidate profiles are listed and one of them is already claimed by another account
- **THEN** that candidate carries a visible notice that it is already claimed, and the fencer may still confirm it

#### Scenario: Admin sees duplicate claims
- **WHEN** an Admin opens the accounts list while two accounts share the same hr_id
- **THEN** both accounts are flagged as sharing their HR profile, and the Admin can resolve the duplicate by unbinding the wrong account

### Requirement: Portable profile across tournaments
Fencer accounts SHALL be global, not tournament-scoped, and reusable to register for any tournament in the deployment. Profile changes SHALL be audited.

#### Scenario: Returning fencer registers for a new tournament
- **WHEN** an existing fencer opens registration for another tournament
- **THEN** the registration is prefilled from the account profile without re-entering identity data

### Requirement: Administrative HR unbinding
An Admin SHALL be able to unbind a wrongly linked HEMA Ratings profile from an account: the hr_id is cleared while profile fields keep their current values, and the change is recorded in the profile audit trail. The account can then be bound to the correct profile through the existing binding flow. Fencer-initiated rebinding SHALL remain rejected — the binding stays write-once from the fencer's side.

#### Scenario: Admin unbinds a wrong profile
- **WHEN** an Admin clears the hr_id of an account linked to the wrong HEMA Ratings profile
- **THEN** the hr_id is empty, the unbinding is audited, and the fencer can bind the correct profile

#### Scenario: Fencer still cannot rebind
- **WHEN** a fencer whose account already has an hr_id attempts to bind a different profile
- **THEN** the request is rejected as before

### Requirement: Credential managers can fill and save the account forms
The sign-in and account-creation forms SHALL declare their fields to the browser and to
password managers, so that iCloud Keychain, Google Password Manager and third-party
managers offer to fill an existing credential and to save a newly created one.

Each field SHALL carry a `name` and the autocomplete purpose it serves. The e-mail
field SHALL declare itself the account identifier on **both** forms — including
account creation, where it is the signal that makes a manager offer to save the new
pair — and SHALL additionally suppress autocapitalisation, autocorrection and
spellcheck, and request an e-mail keyboard. The password field SHALL declare the
current password on sign-in and a new password on account creation. The display-name
field SHALL declare itself a name and capitalise words.

Sign-in and account creation SHALL each render their own `<form>` element carrying its
own stable `id`, so a manager's heuristics have a durable identity for each and cannot
attribute one form's fields to the other.

#### Scenario: Returning fencer signs in on a phone
- **WHEN** a fencer with a saved credential opens the sign-in form on a mobile browser
- **THEN** the password manager offers to fill the e-mail and password, and accepting it fills both

#### Scenario: Password offered for saving after account creation
- **WHEN** a fencer completes the account-creation form
- **THEN** the browser or password manager offers to save the e-mail and password as a pair

#### Scenario: E-mail field keyboard and text handling
- **WHEN** a fencer focuses the e-mail field on a touch device
- **THEN** an e-mail keyboard is presented and the entry is neither autocapitalised, autocorrected, nor spellchecked

#### Scenario: The two forms are distinguishable
- **WHEN** the sign-in form and the account-creation form are inspected
- **THEN** each is its own `<form>` with its own stable `id`

### Requirement: The account forms do not summon a keyboard before they are read
A field SHALL take focus automatically on load only at viewport widths of 768px and
above. On a narrower viewport, the on-screen keyboard raised by an automatic focus
covers the form and pushes its heading and its first fields out of view before they
can be read — most severely on account creation, which is the longer form.

The viewport width SHALL be resolved once when the form mounts, not re-evaluated during
rendering, so that focus behaviour cannot change under a resize while the fencer is
typing.

#### Scenario: Sign-in opens on a phone
- **WHEN** the sign-in form is opened on a 390px-wide viewport
- **THEN** no field takes focus automatically and no keyboard appears until the fencer taps a field

#### Scenario: Sign-in opens on a desktop
- **WHEN** the sign-in form is opened at 1024px or wider
- **THEN** the e-mail field takes focus automatically as before

### Requirement: A submission in flight is stated in words
WHILE a sign-in or account-creation request is in flight, the submit control SHALL
state so by changing its own label to a progress wording, in addition to being
disabled. The wording SHALL exist in every supported language.

A disabled control whose label does not change gives no feedback across the seconds a
mobile connection can take, and the fencer taps again. The statement SHALL be static
text: no spinner, no animated indicator, and no progress bar, per the design
prohibitions.

#### Scenario: Slow sign-in on a mobile connection
- **WHEN** a fencer submits the sign-in form and the response takes two seconds
- **THEN** the submit control is disabled and its label reads the progress wording for the whole interval, with no animated indicator

#### Scenario: Submission completes
- **WHEN** the request finishes, whether it succeeded or failed
- **THEN** the submit control returns to its resting label

### Requirement: An error appearing does not move the submit control
The space an error message occupies on the account forms SHALL be reserved in the
layout, so that the message appearing does not displace the submit control.

On a touch device a control that moves between the moment a person aims and the moment
they tap is a control they miss, and a failed sign-in is exactly when a second tap is
most likely.

#### Scenario: Sign-in rejected
- **WHEN** a fencer submits invalid credentials and the error message appears
- **THEN** the submit control stays at the same position on screen as before the message appeared

### Requirement: Finding an HR profile during account creation is its own step on a narrow screen
Below 768px, the HEMA Ratings profile search offered during account creation SHALL be
presented as a full-screen step layered over the form, rather than expanded inline
within it. Inline, the form grows past three screens with a search field and its
results in the middle, and the fencer loses track of what they were filling in.

Entering and leaving the step SHALL NOT navigate to a different screen and SHALL NOT
unmount the form: everything already entered — e-mail, password, name, nationality,
club and language — SHALL be present and unchanged on return, except where confirming a
candidate fills them. Confirming a candidate SHALL return to the form and fill in the
name, the nationality and the club, exactly as the inline flow does.

Because the step searches by the name already held in the form and offers no query
field of its own, it SHALL display the name it is searching for, so the fencer is not
presented with a nationality control and a search action with nothing stating what is
being searched.

At 768px and above the search SHALL remain inline in the form, unchanged.

#### Scenario: Finding a profile mid-signup on a phone
- **WHEN** a fencer on a 390px viewport has filled in e-mail, password and name and opens the HR profile search
- **THEN** the search covers the screen as its own step and states the name it is searching for

#### Scenario: Form survives the step
- **WHEN** that fencer confirms a candidate and returns to the form
- **THEN** the e-mail, password and language they had entered are unchanged, and the name, nationality and club are filled from the confirmed profile

#### Scenario: Leaving the step without choosing
- **WHEN** the fencer backs out of the step without confirming a candidate
- **THEN** the form returns with every entered value intact, the nationality and club included, and no profile bound

#### Scenario: Desktop behaviour unchanged
- **WHEN** the HR profile search is opened at 1024px
- **THEN** it appears inline within the form as before

### Requirement: A fencer record may exist without an account
A fencer record SHALL be able to exist without an account. Where the organizer
enrols a tournament's own roster — issuing registrations for rows that state who
is competing — the fencer records those registrations need SHALL be created on
the tournament's behalf. A visitor registering without signing up
(`guest-registration`) SHALL likewise be held on such a record.

Such a record SHALL hold no credentials and SHALL NOT be usable to log in. Its
creation SHALL send no mail: no invitation, no welcome, no notice that a record
exists. A person SHALL learn of it, if at all, from the organizer, or, for a
guest, from the messages about their own registration.

**Such a record SHALL be able to hold no e-mail address.** An address identifies
an account and is what a login is looked up by; a record that cannot be logged
into needs none, and requiring one forces the organizer to write an address that
is not the person's — most often a parent's or a club representative's, entered
once for several fencers. A record SHALL therefore be creatable with the address
absent, and its absence SHALL NOT be treated as an incomplete record.

**An e-mail address SHALL belong to at most one fencer record.** Where a row
carries an address a record already holds **and names the person that record
names**, that record SHALL be reused, and its name, credentials and HEMA Ratings
binding SHALL be left as they are. Where the names disagree the address is
somebody else's — a parent's, a club representative's — and the row SHALL be
given its own record with no address: an address is a way of reaching a person,
never a statement of who they are. Where a
second row of the same list repeats an address the enrolment has just claimed,
the second record SHALL be created without one: two rows sharing an address are
one person's address written against another, which deduplication has already
had its say about, and asserting it as the second person's would be a claim
nobody made. Which row keeps it SHALL be the order the rows are enrolled in.

**A message SHALL NOT be constructed without a recipient.** Attempting it SHALL
be refused rather than sent, skipped or delivered empty. A fencer with no
address is consequently sent nothing, but that SHALL hold as a property of the
mail path itself rather than as a consequence of every caller happening to
avoid it: a caller that would mail such a record is a fault to be raised where
it happens, not a message to be silently dropped.

Creating a record SHALL NOT claim a HEMA Ratings profile on the person's behalf
unless a human has already confirmed that the row is that fighter. A proposed or
unresolved match SHALL leave the record unbound, for the same reason self-service
signup binds only on an explicit ownership confirmation: a profile is claimed by
someone who says it is theirs, never by a similarity.

A person whose record was created this way SHALL be able to sign up for an
account afterwards on the ordinary terms, and doing so SHALL NOT be obstructed by
the record existing. **Where the record carries the address the person signs up
with, the verified signup SHALL take the record over** rather than create a
second one. The record gains the signup's credentials and language and becomes
an account, and every registration it holds stays with it. Its HEMA Ratings
binding SHALL be kept where it has one. Where it has none, the profile confirmed
in the signup SHALL be bound. The display name SHALL become the one the signup
gives. Each changed field SHALL be recorded in the profile audit trail. The
takeover SHALL happen only on verification: the address is what proves the
record is the signer's, and an unverified signup proves nothing.

Where the record carries no address there is nothing for the signup to recognise,
and a second record SHALL be created — the person's own, carrying no history from
the first. A registration that only carries the address as its contact address
SHALL NOT be taken over by it, since a contact address is not an identity
(`registration`). It stays a guest registration, managed through its link.
Reconciling the two is not addressed here.

#### Scenario: Record created without credentials or mail
- **WHEN** the organizer issues registrations for rows that have no fencer records
- **THEN** fencer records are created, none can be logged into, and no mail of any kind is sent

#### Scenario: Two rows entered on one address are both enrolled
- **WHEN** registrations are issued for a list holding two fencers whose rows carry the same e-mail address
- **THEN** both are enrolled, the first record carries the address, and the second carries none

#### Scenario: An existing account keeps its address and its identity
- **WHEN** a row carries the address of a fencer who already has an account, and names that fencer
- **THEN** that record is reused, and its name, credentials and HEMA Ratings binding are unchanged

#### Scenario: A parent's address does not enrol the child as the parent
- **WHEN** a roster carries a father and his two sons, all three on the father's address
- **THEN** three records exist, the father's keeps the address, and neither son is enrolled under his name

#### Scenario: A record with no address is not incomplete
- **WHEN** a record created on the tournament's behalf holds no address
- **THEN** it is a fencer of the tournament in every respect other than logging in and being written to, and no surface reports it as faulty

#### Scenario: Mail with no recipient is refused
- **WHEN** any path attempts to send a message to a fencer holding no address
- **THEN** the attempt is refused as a fault, and no message is sent, skipped or delivered empty

#### Scenario: An unconfirmed HR match is not claimed
- **WHEN** a record is created for a row whose HEMA Ratings match has only been proposed
- **THEN** the record carries no HR id

#### Scenario: A confirmed HR match carries over
- **WHEN** a record is created for a row whose HEMA Ratings match the organizer has confirmed
- **THEN** the record carries that HR id

#### Scenario: Signing up afterwards is not obstructed
- **WHEN** a person for whom such a record exists, holding their address, signs up for an account with that address
- **THEN** the signup is accepted and a verification link is mailed

#### Scenario: Verification takes the record over
- **WHEN** that person follows the verification link
- **THEN** the record holds the signup's credentials and language and can be signed into, it is the same record with the same registrations, and no second record exists for the address

#### Scenario: A bound record keeps its binding
- **WHEN** a record bound to one HEMA Ratings profile is taken over by a signup that confirmed a different one
- **THEN** the record's original binding stands

#### Scenario: Signing up where the record carries no address
- **WHEN** a person whose record carries no address signs up with their own
- **THEN** the signup is accepted, and on verification a second, separate record is created

### Requirement: An account exists only once its address is verified
A signup SHALL be held as pending until the verification link mailed to its address is followed. A pending signup SHALL NOT be a fencer record, SHALL NOT be signed into, and SHALL NOT be visible on any surface other than the sign-in screen's answer to its own address.

Following the link SHALL, in one step, create the account from what the signup gave, or take over the record without credentials that holds the address. It SHALL sign the fencer in and consume the pending signup. A link SHALL work once. It SHALL expire 48 hours after it was mailed. An expired or consumed link SHALL lead to a static statement that it is no longer valid, offering sign-in and account creation. It SHALL NOT be presented as an error.

A second signup on an address that is still pending SHALL replace the first: the earlier link SHALL stop working, and only the latest signup's password, name and choices SHALL be used. Otherwise somebody who mistyped their address, or somebody else, would hold an address its owner could not sign up with for as long as the first link lived.

Sign-in on an address whose signup is still pending SHALL state that the address has not yet been verified, and SHALL offer to send the link again. Sending it again SHALL mail a fresh link that replaces the previous one, and SHALL be rate-limited.

The verification link SHALL carry its key in a part of the URL the browser does not send to the server. The key SHALL be stored only as a hash.

Every account that existed before verification was introduced SHALL count as verified, and none SHALL be asked to verify.

#### Scenario: A pending signup cannot sign in
- **WHEN** a fencer who submitted a signup and has not followed the link tries to sign in
- **THEN** sign-in is refused with the statement that the address is not yet verified, and sending the link again is offered

#### Scenario: Resending the link
- **WHEN** that fencer asks for the link again
- **THEN** a fresh link is mailed, and the previous one no longer works

#### Scenario: A link works once
- **WHEN** a verification link that has already been followed is followed again
- **THEN** the statement that the link is no longer valid is shown, and no second account exists

#### Scenario: An expired link
- **WHEN** a verification link is followed 49 hours after it was mailed
- **THEN** the statement that the link is no longer valid is shown, with sign-in and account creation offered

#### Scenario: The latest signup wins
- **WHEN** two signups are submitted on one address before either is verified, and the first one's link is followed
- **THEN** that link is no longer valid, and only the second one's link creates the account, with the second signup's password

#### Scenario: Existing accounts are unaffected
- **WHEN** a fencer whose account was created before this change signs in
- **THEN** they are signed in as before, with no verification asked of them

### Requirement: The account form has a guest variant
The account-creation form SHALL also serve a visitor registering without signing up (`guest-registration`). The guest variant SHALL be the same form with its own heading and subtitle and without the password field. It SHALL render as its own `<form>` with its own stable `id`. Its e-mail field SHALL declare itself an e-mail address rather than an account identifier, so that no password manager offers to save a credential that does not exist. The HEMA Ratings step, its ownership confirmation, the narrow-screen step, the nationality picker and the club field SHALL behave in it exactly as in the account variant, and the nationality and club it holds at completion SHALL be part of the identity the guest registers under. Where the guest's identity resolves to a record that is reused, that record's nationality and club SHALL be left as they are, as its name is (`guest-registration`).

Completing the guest variant SHALL mail nothing and SHALL record no pending signup.

#### Scenario: Guest form has no password
- **WHEN** a visitor opens the guest variant
- **THEN** it shows the e-mail, name, HEMA Ratings step, nationality, club and language under its own heading, has no password field, and is a `<form>` with an `id` distinct from sign-in's and account creation's

#### Scenario: No credential offered for saving
- **WHEN** a visitor completes the guest variant
- **THEN** no password manager offers to save a credential, and no verification mail is sent

#### Scenario: A first-time guest states a country
- **WHEN** a guest with no HR profile chooses Germany and types a club, and submits a registration from an address no record holds
- **THEN** the new record holds nationality "DE" and that club

### Requirement: Nationality is chosen from a list of flags
The nationality field of the account form, in both its variants, and of the Profile page
(`profile-page`) SHALL be a picker of countries, not free text. A country SHALL be a
country of ISO 3166-1; the value held SHALL be its alpha-2 code.

Closed, the picker SHALL show the chosen country's flag and its alpha-2 code, its
accessible name being the country's name in the form's language; with nothing chosen it
SHALL show an empty state. Opened, it SHALL list each country as its flag followed by its
name in the form's language, in this order: Czechia, Slovakia, Germany, Poland, Austria;
then a horizontal rule; then every other country, ordered alphabetically by its name in
the form's language under that language's collation. An entry stating no nationality
SHALL head the list, so a chosen country can be cleared.

The open list SHALL offer a filter field that narrows the list as the fencer types,
matching the start of any word of a country's name in the form's language or in English,
or its alpha-2 code, disregarding case and diacritics. While a filter is typed the rule
and the leading five SHALL give way to one list of what matches, ordered by how closely
each answers it — the code typed exactly first, then names beginning with what was
typed, then names where a later word does — and alphabetically within each. The list
SHALL be operable from the keyboard: arrows move, Enter chooses, Escape closes the list
without changing the value and before it closes anything the list sits in.

The flags SHALL be the ones the public roster draws, served by Squire itself, at the
roster's size and framing. The flag of Russia SHALL be drawn in greyscale, and it is
otherwise listed, named and chosen as every other country.

Below 768px the opened list SHALL be presented as a full-screen step layered over the
form, as the HEMA Ratings search is, entered and left without navigating and without
unmounting the form. At 768px and above it SHALL open beneath the field.

A value the record already holds from which no country can be read SHALL be stated as
written in the closed picker, and SHALL be kept until a country or the empty entry is
chosen.

The server SHALL accept as a nationality only an alpha-2 code of an ISO 3166-1 country,
or none, and SHALL refuse anything else as a field error.

#### Scenario: The leading five
- **WHEN** a fencer reading Czech opens the nationality picker
- **THEN** the list shows the empty entry, then Česko, Slovensko, Německo, Polsko, Rakousko, then a rule, then every other country in Czech alphabetical order, each with its flag

#### Scenario: Typing narrows the list
- **WHEN** a fencer reading English types "slo" into the filter
- **THEN** the list holds Slovakia and Slovenia, in that order, with no rule

#### Scenario: The closest match first
- **WHEN** a fencer reading English types "pol" into the filter
- **THEN** Poland is listed before French Polynesia

#### Scenario: The Russian flag in the list
- **WHEN** the list shows Russia
- **THEN** its flag is drawn in greyscale while the other flags keep their colors, and it can be chosen

#### Scenario: Choosing and clearing
- **WHEN** a fencer chooses Poland and then reopens the picker and chooses the empty entry
- **THEN** the field shows no country and the form submits no nationality

#### Scenario: A phone opens the list as a step
- **WHEN** the picker is opened on a 390px viewport
- **THEN** the list covers the screen as its own step, and backing out returns to the form with every entered value unchanged

#### Scenario: A code the server does not know
- **WHEN** a signup arrives with nationality "XX"
- **THEN** it is refused as a field error on the nationality, and nothing is recorded

### Requirement: The club field offers the clubs of the chosen country
The club field of the account form, in both its variants, and of the Profile page SHALL be
free text. Once a nationality is chosen it SHALL offer, beneath the field, the clubs of
that country as the HEMA Ratings fighters index lists them (`hr-integration`), narrowed
by what has been typed — the typed text found anywhere in the club's name, disregarding
case and diacritics — at most eight at a time in the index's order.
Choosing one SHALL fill the field with it. A club typed that the index does not list
SHALL be kept as typed; the offer SHALL NOT correct, complete or refuse it.

With no nationality chosen, or where the index lists no club for the country, the field
SHALL behave exactly as a plain text field, with no empty list and no placeholder entry.
Changing the nationality SHALL NOT clear a club already in the field. The offer SHALL
follow the suggestion list's treatment and keyboard behaviour (`setup-field-suggestions`).

#### Scenario: Czech clubs offered
- **WHEN** a fencer who chose Czechia types "brno" into the club field
- **THEN** the Czech clubs of the index whose names contain "Brno" are offered beneath the field, "Šerm Brno" among them however its diacritics are typed

#### Scenario: A club the index does not know
- **WHEN** a fencer types "Šermířský kroužek Horní Dolní", which the index does not list, and submits
- **THEN** the club recorded is "Šermířský kroužek Horní Dolní"

#### Scenario: No country, no offer
- **WHEN** a fencer with no nationality chosen types into the club field
- **THEN** nothing is offered beneath it

#### Scenario: Changing the country keeps the club
- **WHEN** a fencer with "Prague HEMA" in the club field changes the nationality from Czechia to Slovakia
- **THEN** the club field still reads "Prague HEMA", and Slovak clubs are offered as they type


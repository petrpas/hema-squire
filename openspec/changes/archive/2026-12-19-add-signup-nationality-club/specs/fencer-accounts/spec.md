## MODIFIED Requirements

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

## ADDED Requirements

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

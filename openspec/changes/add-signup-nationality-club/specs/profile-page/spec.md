## MODIFIED Requirements

### Requirement: Account information section
The account section SHALL display the account's email, full (display) name, nationality and club. The full name SHALL be editable through the account-update contract, with changes audited per fencer-accounts. The nationality and the club SHALL be editable through the same contract, for every account whether or not it is bound to a HEMA Ratings profile, with the nationality picker and the club field the account form uses (`fencer-accounts`, "Nationality is chosen from a list of flags", "The club field offers the clubs of the chosen country"); each change SHALL be audited, and either SHALL be clearable. A nationality stored before this section could edit it, in a spelling from which a country can be read, SHALL be shown as that country. The email SHALL be shown read-only and SHALL change only through the address change, as **Address change** requires. The account-update contract SHALL refuse an address.

#### Scenario: Rename
- **WHEN** the user edits the full name and saves
- **THEN** the account's display name is updated and the change is recorded in the profile audit trail

#### Scenario: The address is not an ordinary edit
- **WHEN** an account-update request carries an e-mail address
- **THEN** it is refused, and neither the address nor any other field of that request is changed

#### Scenario: An unbound account states its country and club
- **WHEN** an account with no HR profile chooses Slovakia, types a club, and saves
- **THEN** the account holds nationality "SK" and that club, and both changes are in the profile audit trail

#### Scenario: A bound account changes its club
- **WHEN** an HR-bound account replaces its club and saves
- **THEN** the account holds the new club and its hr_id is unchanged

#### Scenario: An older spelling shown as its country
- **WHEN** an account whose nationality was stored as "Czech Republic" opens the Profile page
- **THEN** the nationality picker shows the Czech flag and Czechia

### Requirement: HEMA Ratings section — bound state
WHEN the account is bound to a HEMA Ratings profile, the section SHALL display the HRID and the HR canonical name. It SHALL NOT repeat the club and the nationality, which the account section states and edits. The HRID itself SHALL be the link to the fighter's hemaratings.com profile page, opening in a new tab and marked as leading outside the application, as an HRID is in the entrant rosters; there SHALL NOT be a separate link line beneath the fields. No rebinding controls SHALL be offered (binding is write-once from the fencer's side per fencer-accounts).

#### Scenario: Bound profile shown with link
- **WHEN** an account with a bound hr_id opens the Profile page
- **THEN** the HEMA Ratings section shows the HRID and the name, and the HRID is a working link to the hemaratings.com profile marked as external
- **AND** the club and the nationality are stated once, in the account section

### Requirement: HEMA Ratings section — find and match
WHEN the account has no bound HR profile, the section SHALL offer a find-and-match flow: the user first narrows by nationality, then searches by name; candidates are listed with HRID, name, club, and nationality, ranked by name similarity. Confirming a candidate SHALL bind it through the existing binding contract (one account per hr_id; audited). Binding SHALL set the account's nationality to the country the profile names, as its alpha-2 code, where a country can be read from it, and otherwise to the profile's own spelling; it SHALL set the club from the profile only where the account holds none.

Below 768px the flow SHALL be presented as a full-screen step layered over the Profile page rather than expanded within the section, and SHALL offer a way back from that step without binding. Entering and leaving the step SHALL NOT navigate to a different screen and SHALL NOT discard anything the fencer has edited elsewhere on the page.

The step SHALL be the same component the account-creation form uses for its own HR search, not a second implementation of it. The two differ in what they supply — account creation searches by the name held in its form and offers no query field, while the Profile page offers its own query field seeded with the account's display name — and the step SHALL carry that difference through rather than flatten it.

At 768px and above the flow SHALL remain within the section, unchanged.

#### Scenario: Find, match, bind
- **WHEN** an unbound user picks a nationality, enters a name, and confirms one of the listed candidates
- **THEN** the account stores that hr_id with the HR canonical name, club, and nationality, and the section switches to the bound state

#### Scenario: Binding keeps a club already stated
- **WHEN** an unbound account holding club "Fénix Bratislava" and nationality "SK" binds a profile whose club is "Fenix" and whose nationality reads "Slovakia"
- **THEN** the account's club stays "Fénix Bratislava" and its nationality is "SK"

#### Scenario: Candidate already bound elsewhere
- **WHEN** the user confirms a candidate whose hr_id is already bound to another account
- **THEN** the binding is rejected and the section explains the conflict

#### Scenario: Finding a profile from Profile on a phone
- **WHEN** an unbound fencer opens the HR search from their Profile page at 390px
- **THEN** the search covers the screen as its own step, carrying its own query field seeded with their display name, and offers a way back

#### Scenario: Backing out of the step
- **WHEN** the fencer leaves the step without confirming a candidate
- **THEN** the Profile page returns with nothing bound and nothing they had edited lost

#### Scenario: One implementation across both surfaces
- **WHEN** the full-screen HR step is used from account creation and from the Profile page
- **THEN** both render the same component, each supplying its own query behaviour

#### Scenario: Desktop behaviour unchanged
- **WHEN** the HR search is opened from the Profile page at 1024px
- **THEN** it appears within the section as before

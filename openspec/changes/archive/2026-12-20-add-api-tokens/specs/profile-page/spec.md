## MODIFIED Requirements

### Requirement: The Profile page has a Privacy tab
The Profile page SHALL be split into tabs, `Profile` and `Privacy`, and a third, `API`, for an account that holds the organizer role or a seat on any tournament's organizer team, or that still has a token. The first tab SHALL be selected by default. The Privacy tab and the API tab SHALL each have an address of their own, so that the privacy notice and a message can lead to them. The Privacy tab SHALL hold everything about the account's personal data in one place:

- who is responsible and the contact for requests, with a link to the full privacy notice (`privacy`);
- the download of the account's own data (`privacy`, An account holder can download their own data);
- account deletion, opening a dialog that states the impact and asks for the password. While a deletion is pending the tab SHALL state the date it takes effect and SHALL offer withdrawal;
- for an account that has accepted the organizer data terms or owes them, a button below the other sections opening the terms, with which version it accepted and when, or that acceptance is due.

The Profile tab SHALL hold the account, role and HEMA Ratings sections and none of the above.

#### Scenario: Pending deletion
- **WHEN** an account with a pending deletion opens the Privacy tab
- **THEN** the date is stated and withdrawal is offered

#### Scenario: Reached by address
- **WHEN** someone follows a link to the Profile page's Privacy tab
- **THEN** the Privacy tab is selected and shows the download and deletion

#### Scenario: The Profile tab stays about the account
- **WHEN** an account opens the Profile page
- **THEN** the Profile tab is selected and neither the download nor deletion is on it

#### Scenario: A fencer sees no API tab
- **WHEN** an account with the fencer role, no seat on any organizer team and no token opens the Profile page
- **THEN** there is no API tab

## ADDED Requirements

### Requirement: The API tab manages personal access tokens
The API tab SHALL list the account's tokens, those that ended in the last 90 days included, each with its name, its hint (`hsq_pat_…a3f9`), its permissions, its creation, its expiry stated as a date and as days left, its last use, and whether it has ended and why. A live token SHALL offer revocation, confirmed in a `Modal`. Each token SHALL unfold into its record of writes (`api-tokens`), the newest 100 of them, with how many older ones there are.

`Nový token…` SHALL open a `Modal` asking for the name, the validity, the two area levels and the password (`api-tokens`). On success the same dialog SHALL show the token once, with a copy control and the sentence that it will not be shown again. Closing the dialog SHALL leave no copy of the token on the page.

#### Scenario: Creation shows the token once
- **WHEN** an organizer creates a token
- **THEN** the dialog shows it with a copy control, and after closing, the list shows only its hint

#### Scenario: Revocation is confirmed
- **WHEN** an organizer chooses to revoke a token
- **THEN** a dialog names the token and revokes it only on confirmation, after which the list states it as revoked

#### Scenario: An ended token stays visible for a while
- **WHEN** a token expired 30 days ago
- **THEN** the list still shows it, stated as expired, with its record

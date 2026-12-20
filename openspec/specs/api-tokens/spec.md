# api-tokens Specification

## Purpose
Personal access tokens: a long-lived, individually revocable credential for an organizer's own tools, scripts and AI agents. How a token is made and shown, what it may reach (the meet of its grant and the account's console access), the routes that admit it, how it ends, its rate limit and its record of writes.

## Requirements
### Requirement: An account can create a personal access token
An account SHALL be able to create a personal access token on its Profile page. Creation SHALL ask for:

- a name of the organizer's choosing;
- a validity of 30 days, 90 days or 1 year, 90 days preselected;
- a level for each of two areas, **tournament setup** and **fencer data**, each one of *off*, *read* or *read & write*, both *off* preselected;
- the account's current password.

The server SHALL refuse a creation whose validity exceeds 365 days (`token_validity_too_long`), whose validity is another number of days than those offered (`token_validity_invalid`), whose password is wrong (`wrong_password`), or whose areas are both off (`token_without_permission`). On success the token SHALL be shown exactly once, in full, in the form `hsq_pat_` followed by at least 256 bits of randomness. Squire SHALL keep only a SHA-256 digest of it and its last four characters as a hint. A notice SHALL be mailed to the account naming the token, its permissions and its expiry, and saying how to revoke it.

#### Scenario: The token is shown once
- **WHEN** an organizer creates a token with valid input
- **THEN** the full token is shown with a copy control, and no later page or response states it again

#### Scenario: Validity beyond a year is refused
- **WHEN** a request to create a token asks for 400 days
- **THEN** it is refused with `token_validity_too_long` and no token exists

#### Scenario: A stolen session cannot mint a token silently
- **WHEN** a create request carries a valid session but a wrong password
- **THEN** it is refused with `wrong_password`, and no token or mail is created

#### Scenario: The account is told
- **WHEN** a token is created
- **THEN** the account receives a mail naming the token, its permissions and its expiry

### Requirement: A token's permission is the meet of its grant and the account's access
A token's permission on a tournament SHALL be the token's level for the area concerned, and only where the account itself has console access to that tournament at the moment of the request, including the owner's duty to accept the organizer data terms (`privacy`). *Read & write* SHALL include *read*. A permission SHALL cover every tournament the account can open in the console, those created after the token included. The stored grant SHALL name either all tournaments or one tournament. This change creates only grants for all tournaments.

Creating a tournament with a token SHALL require *read & write* on tournament setup for all tournaments, and the account's own organizer role.

#### Scenario: A token follows the account off a team
- **WHEN** an account is removed from a tournament's organizer team
- **THEN** its tokens' next request about that tournament is refused as `not_an_organizer`

#### Scenario: Read does not write
- **WHEN** a token with fencer data at *read* asks for a write of fencer data
- **THEN** it is refused with `token_permission_missing`, naming the area and level it lacks

#### Scenario: A tournament created later is covered
- **WHEN** an account creates a tournament after making a token with setup *read & write*
- **THEN** the token may change that tournament's setup

### Requirement: A token is admitted only where a route declares it
Every route SHALL refuse a token with `401 token_not_accepted` unless the route declares the area and level it requires of a token. A route that declares one SHALL accept both a session and a token. A session SHALL be held to the account's own access as before. A token SHALL also be held to its permission.

The routes that change the password, the address or the account, delete the account, manage a tournament's organizer team or ownership, record the Fio token, publish, cancel or delete a tournament, and the routes of the token management itself, SHALL NOT declare one.

#### Scenario: A token cannot change the password
- **WHEN** a request to change the password carries a valid token
- **THEN** it is refused with `401 token_not_accepted`

#### Scenario: An internal route refuses a token
- **WHEN** a console route that declares no token area is called with a valid token
- **THEN** it is refused with `401 token_not_accepted`, whatever the token's permissions

### Requirement: A token ends
A token SHALL stop being accepted when it is revoked, when its expiry passes, when the account's deletion is executed, and whenever the account's earlier sessions are ended: a password change or reset (`password-reset`) or an address change (`profile-page`). A token created before that moment SHALL be refused like a session signed in before it. The API tab SHALL state why each ended token ended. An ended token SHALL be refused with `401 token_expired` if it expired and `401 invalid_token` otherwise. A token SHALL NOT be extended: the organizer creates a new one. Revocation SHALL take effect on the next request.

#### Scenario: Expiry
- **WHEN** a token is used the moment after its expiry
- **THEN** it is refused with `401 token_expired`

#### Scenario: Revocation
- **WHEN** an organizer revokes a token on the Profile page
- **THEN** the token's next request is refused with `401 invalid_token`

#### Scenario: A password reset ends tokens
- **WHEN** an organizer with two live tokens resets their password
- **THEN** both tokens are refused from the next request, and the API tab states them as ended by the password change

### Requirement: Use of a token is rate limited per token
Requests carrying a token SHALL be counted per token, not per address, and SHALL be refused with `429 rate_limited` beyond 120 requests a minute. Requests the server makes to itself on a token's behalf SHALL NOT be counted again.

#### Scenario: One token's burst does not throttle another
- **WHEN** one token exceeds its limit
- **THEN** its requests are refused with `429 rate_limited` while another token from the same address is still served

### Requirement: Writes made with a token are recorded and shown
Every request made with a token that writes SHALL record the token, the tournament if any, the method, the path, the response status and the moment. Reads SHALL NOT be recorded. The token's last use SHALL be kept to the minute. The Profile page SHALL show, for each token, its last use and its recorded writes, newest first.

#### Scenario: A write leaves a line
- **WHEN** a token changes a discipline's price
- **THEN** the token's record on the Profile page shows the write with its tournament, path, outcome and moment

#### Scenario: A read leaves none
- **WHEN** a token reads a tournament's setup
- **THEN** the last use is updated and no record line is added


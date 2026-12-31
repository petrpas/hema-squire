## MODIFIED Requirements

### Requirement: A visitor without an account reads English
The application SHALL render in English for every visitor who is not signed in — public tournament pages, the picker, and anything else reachable without an account — from the first paint, without a swap after one. Signing out SHALL return the UI to English, so a preference belonging to a session that has ended does not outlive it. Browser-detected locale SHALL NOT select the anonymous language.

**The one exception** is the page a pool sheet's code opens (spec `floor-sheet-photo`). Once the code is recognized, that page SHALL render in the tournament's communication language. Until then, and for a code that is not valid, it renders in English. Leaving the page SHALL return the UI to English.

#### Scenario: Public page opened without an account
- **WHEN** a visitor with no account opens a public tournament page
- **THEN** the page renders in English on its first paint

#### Scenario: Signing out drops the account's language
- **WHEN** a fencer whose account prefers Czech signs out
- **THEN** the UI returns to English rather than staying in Czech

#### Scenario: A pool sheet's code opened without an account
- **WHEN** a visitor with no account scans the code on a pool sheet of a tournament whose communication language is Czech, and then goes on to the list of tournaments
- **THEN** the sheet's page is in Czech, and the list is in English

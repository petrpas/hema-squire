## ADDED Requirements

### Requirement: Every way out in the console's frame asks about unsaved changes
While Setup or Plan holds unsaved changes, the floor console SHALL ask before leaving the
tab by any control of its frame:
- **the rail:** another tab;
- **the top bar:** the logo and the links to the other stages;
- **the account menu:** its links, signing out, and the move to a tournament just created.

**One dialog.** The dialog is the one the tab shows when left by the rail (`floor-setup`,
`floor-plan`). Leaving, whether after a save or a discard, SHALL go to where the organizer
was heading. Cancelling stays on the tab with its draft.

**Not asked.** A link opened in a new browser tab leaves nothing, and is not asked about.
Without unsaved changes no control asks.

#### Scenario: The logo with an unsaved skeleton
- **WHEN** the organizer has edited the skeleton without saving and chooses the logo
- **THEN** the dialog opens and Plan stays behind it

#### Scenario: Saving on the way to another stage
- **WHEN** the organizer has edited the skeleton, chooses "Před turnajem", and then "uložit a odejít"
- **THEN** the skeleton is stored and the office console opens

#### Scenario: A stage link with an unsaved piste
- **WHEN** the organizer has added a piste in Setup without saving and chooses "Po turnaji"
- **THEN** the dialog opens, and cancelling it leaves the added piste in place, unsaved

#### Scenario: Signing out with unsaved changes
- **WHEN** the organizer has edited the skeleton without saving and chooses to sign out
- **THEN** the dialog opens, and the organizer is signed out only after saving or discarding

#### Scenario: Nothing unsaved
- **WHEN** the organizer has saved the skeleton and chooses the logo
- **THEN** the home screen opens without a question

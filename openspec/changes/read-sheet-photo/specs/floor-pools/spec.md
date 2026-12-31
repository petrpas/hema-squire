## MODIFIED Requirements

### Requirement: Bouts are recorded by the adopted model
A bout result SHALL be recorded as the adopted `hema-agent` model records it:
- each side's score;
- each side's outcome: Win, Loss, Draw or No;
- an optional note, such as a walkover or a medical.

**A bout not fenced.** The console SHALL let a bout be recorded as not fenced, without
scores. Both sides then have the outcome No. A bout broken off after it began is recorded
with the score it had.

**How results are entered.** `pool-results` SHALL offer two ways:
- bout by bout;
- transcribing a whole paper sheet at once, for tournaments where one person enters at
  a table.

Both SHALL work in every tournament, whatever else can fill the results in.

A photo of the paper sheet can fill the form in beforehand. It records nothing until the
organizer confirms it (`floor-sheet-photo`).

**Correcting.** A recorded result can be corrected until the discipline's pools are
closed. A correction replaces the result, and the floor keeps who changed it and when.

#### Scenario: A whole sheet is transcribed
- **WHEN** a pool of five's paper sheet is entered as one form of ten bouts
- **THEN** all ten bouts are recorded, and the pool reads complete

#### Scenario: A photo fills the sheet in
- **WHEN** a photo of a pool of five's sheet was read, and the organizer checks it on `pool-results` and confirms it
- **THEN** all ten bouts are recorded, and the pool reads complete

#### Scenario: A tournament without photos
- **WHEN** nobody photographs any sheet
- **THEN** every pool can be entered by hand, and no step waits for a photo

#### Scenario: A bout is not fenced
- **WHEN** the organizer marks bout 7 as not fenced, with the note "zranění", and saves it
- **THEN** bout 7 is recorded with no score and its note, and no longer waits for a result

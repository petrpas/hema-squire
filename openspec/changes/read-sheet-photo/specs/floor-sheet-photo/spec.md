## Purpose
Define how a finished pool sheet gets from paper into the console by a phone's photo: the code each sheet carries, the page it opens for the volunteer, what is read from the photo, and the organizer's check before anything is recorded.

## ADDED Requirements

### Requirement: Each pool sheet carries its pool's code
A printed pool sheet SHALL carry a QR code at its top right, on every page of the sheet. It opens
the page of that pool, without an account. The secret in the link stays out of the address the
server sees and out of any referrer.

**Lasting.** Printing the sheet again SHALL give the same code. Reopening the draw SHALL make every
code of that draw invalid, and announcing it again gives new ones.

**No reading.** Where Squire has no language model configured, sheets SHALL print without the code.

#### Scenario: A lost sheet is printed again
- **WHEN** pool 3's sheet is printed a second time
- **THEN** the codes on both prints open pool 3's page

#### Scenario: The draw was reopened
- **WHEN** Sabre's draw is reopened and announced again, and a volunteer scans a sheet printed before that
- **THEN** the page states that the sheet is no longer valid

### Requirement: The code takes photos in and nothing else
A sheet's code SHALL allow only:
- learning the tournament and its communication language, the discipline and the number of its
  pool, and whether the pools are closed;
- sending a photo of that pool's sheet, until the discipline's pools are closed.

It SHALL NOT show a name, a bout or a result, what was read from a photo included. It SHALL NOT
record or change a result. Requests made with a code SHALL be rate limited, and the number of
photos per pool and day SHALL be limited.

#### Scenario: A stranger scans a sheet
- **WHEN** a spectator scans the code on pool 3's sheet
- **THEN** the page names the tournament, the discipline and pool 3, and no fencer or score

#### Scenario: The pools are closed
- **WHEN** a volunteer scans a sheet after the discipline's pools were closed
- **THEN** the page states that the pools are closed, and offers no photo

### Requirement: The volunteer sends the photo and is done
The page SHALL let the volunteer take a photo of the sheet or choose one, and send it.

**Language.** To a volunteer without an account the page SHALL be written in the tournament's
communication language, as `localization` states. One who is signed in reads their own.

**Checked at once.** Before accepting the photo, Squire SHALL check that it is an image and that
the code in it is this pool's:
- a photo of another pool's sheet is refused, naming both pools;
- a photo in which no code can be read is refused with what to do: the whole sheet, from above, in
  better light.

**Accepted.** The page SHALL state that the photo was sent and that the paper is to be handed in.
The volunteer SHALL NOT be asked to wait for the reading or to check it.

**Sending again.** A new photo of the same pool replaces a reading that was not confirmed yet.

#### Scenario: On to the next pool
- **WHEN** a volunteer sends a sharp photo of pool 3's sheet
- **THEN** the page states that it was sent and asks for the paper to be handed in, without showing a reading

#### Scenario: A Czech tournament's volunteer
- **WHEN** a volunteer without an account scans a sheet of a tournament whose communication language is Czech
- **THEN** the page is in Czech

#### Scenario: Another pool's sheet
- **WHEN** a volunteer opens pool 3's page and photographs pool 4's sheet
- **THEN** the photo is refused, stating that it shows pool 4 and the page is pool 3's

#### Scenario: A blurred photo
- **WHEN** the code in the photo cannot be read
- **THEN** the photo is refused at once, and the page says how to take a better one

### Requirement: A photo of the sheet is read into the pool's bouts
Squire SHALL read from an accepted photo each bout's scores and note.

**Doubts.** A bout SHALL be marked as doubtful, with the reason, where:
- a score could not be read, or was read without certainty;
- the names in the row are not those of the pool's bout;
- the sheet's score table is filled in and disagrees with the list of bouts;
- a score is higher than the point target.

A score that cannot be read SHALL stay empty, never guessed.

**A failed reading.** Where the bouts cannot be read, or the reading does not finish, the pool
SHALL state so on `pool-results`, and its sheet is entered by hand.

**What is kept.** Squire SHALL NOT keep the photo. It keeps the scores, the notes and the doubts
until the reading is confirmed or discarded, and no names read from the paper. Reopening the draw
discards every reading of it.

#### Scenario: The two tables disagree
- **WHEN** the list of bouts says 5:3 for bout 4 and the score table says 5:2
- **THEN** bout 4 is read as 5:3 and marked as doubtful, stating the 5:2

#### Scenario: The reading fails
- **WHEN** the language model does not answer for pool 3's photo
- **THEN** `pool-results` states at pool 3 that the photo was not read, and its bouts can be typed in

### Requirement: The organizer checks a reading before it is recorded
What was read SHALL be recorded only when the organizer confirms it on `pool-results`.

**Finding it.** A pool with a reading to check SHALL be marked "ke kontrole" in the list of pools.
It SHALL badge `pool-results` and stand on the waiting list of `today`. A pool whose photo is still
being read, or was not read, is told apart from it in words.

**Checking it.** The pool's form SHALL open filled in with the reading, in the order of the paper
sheet, with the doubtful bouts marked and their reason stated. Every score and note can be changed.

**Confirming** records every bout with a complete score and settles the reading. A bout left empty
stays without a result.

**Discarding** a reading records nothing and leaves the results as they were.

**Results already recorded.** Where a bout already has a result that differs from the reading, the
form SHALL show both, and confirming replaces the recorded one.

**All or nothing.** If a bout was changed, or a newer photo was read, since the form was opened,
confirming SHALL record nothing, and the form shows the present state.

**No photo needed.** A pool without a reading, or with one not yet confirmed, can be entered by
hand at any time.

#### Scenario: A misread score is corrected
- **WHEN** the reading gives 1:5 for bout 7, and the organizer sees 7:5 on the paper, changes it and confirms
- **THEN** bout 7 is recorded as 7:5

#### Scenario: A reading waits
- **WHEN** pool 3's photo was read and nobody has confirmed it
- **THEN** no bout of pool 3 is recorded, its standings do not change, and the waiting list of `today` links to `pool-results`

#### Scenario: Two at the console
- **WHEN** one organizer changes bout 2 while another checks pool 3's reading and confirms it
- **THEN** nothing of the reading is recorded, and the form shows bout 2 as it now stands

#### Scenario: A photo of a corrected sheet
- **WHEN** pool 3 is recorded, and a volunteer sends a new photo on which bout 9 was corrected
- **THEN** pool 3 is "ke kontrole" again, and bout 9 shows the recorded result beside the one read

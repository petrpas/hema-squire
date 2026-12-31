## Why

A pool's results are written on paper at the piste and typed into the console by hand, up to
28 bouts a sheet. A photo of the finished sheet holds all of it, and a language model can read
it in one step. What the sheet lacks is a way to say which pool a photo belongs to.

The volunteer at the piste has the next pool to write and no time to check anything. The
organizer at the computer gets the paper anyway, and checks the reading against it (owner,
2026-12-31).

The change belongs to the floor. The privacy page and the organizer data terms change their
wording, because a photo with names goes to a processor they already name. Their requirements
stay as they are.

## What Changes

- Every pool sheet carries a QR code in its top right corner. It opens a page for that one pool,
  without an account.
- On that page a volunteer photographs the filled sheet and sends it. That ends it for them: they
  hand the paper in and go on to the next pool.
- Squire reads the scores in the background. The pool then waits on "Výsledky skupin" to be
  checked, with the form filled in and the uncertain scores marked.
- Nothing is recorded until the organizer confirms. Every score can be corrected first.
- Where a photo cannot be read, or nobody takes one, the sheet is typed in as today.
- The code only takes photos in. It shows no names and no results, and records nothing.
- The code stays the same each time the sheet is printed. It stops working when the draw is
  reopened.
- The photo is not kept. The paper stays the evidence.

## Capabilities

### New Capabilities

- `floor-sheet-photo`: the code on the sheet, what it opens, reading a photo and confirming the
  reading in the console.

### Modified Capabilities

- `floor-pools`: a photo of the sheet can fill the results' form in.
- `localization`: the page a pool sheet's code opens is in the tournament's language, not English.

## Impact

- `backend/app/floor`: a module for the code's key and one for the reading, one public route to
  look the code up and one to send a photo, the sheet's template, the pools view; `poolbouts.record`
  is used as it is. One new table with its migration.
- The shared model reaches the floor through `adapters/office.py`, as the rate limiter does.
- A new dependency, `zxing-cpp`, reads the code in the photo.
- `frontend/src/floor/sheet/` with a public route, `frontend/src/floor/pool-results/`, both
  locales.
- The privacy page, the organizer data terms with a new version, and
  `docs/privacy/records-of-processing.md`. Every tournament owner accepts the terms again.
- Builds on `print-pool-sheets` and `split-pool-results`, which have to land first.

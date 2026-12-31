## Context

`print-pool-sheets` leaves 20 × 20 mm free at the sheet's top right and prints the bouts from the
database, so row 3 on paper is bout 3 in the console. `split-pool-results` gives results a tab
whose form keeps drafts per bout beside a table like the paper's. `poolbouts.record` already
guards each bout with a version and refuses once the pools are closed.

`app.llm.get_model` gives the shared model (`settings.llm_model`, today `claude-sonnet-5`) to
every call through pydantic-ai. Models of that generation take an image up to 2,576 px on the
long edge and 4,784 visual tokens, and scale down what is larger. A 3:4 photo then lands at about
2,230 px, and the lowest bout row (5.9 mm, a pool of 8) at about 40 px. The API reads no EXIF
data, so a photo has to be turned upright before it is sent.

Trial of the code: `https://…/floor/sheet#<key>` in 20 × 20 mm, 33 modules, error correction M.
In simulated photos of the whole sheet (tilted, blurred, shaded, compressed) it was read 80
times of 80, down to 1,200 px on the long edge. It has not been tried on a real print.

Imports crossing the floor boundary: `app.llm` (new), in `app/floor/adapters/office.py` only,
where the rate limiter already comes through. The boundary's rules do not change.

## Goals / Non-Goals

**Goals:**
- The volunteer is done when the photo is sent.
- A misread score is caught by a person holding the paper before it is recorded.
- Typing a sheet in never depends on any of this.

**Non-Goals:**
- The bracket's sheet.
- Recording without confirmation, however sure the reading is.
- Keeping photos.
- Showing results to volunteers.

## Decisions

**D1. The key is derived, not stored.** It is `<pool id>.<MAC>`, the MAC being 22 base64
characters (132 bits) of an HMAC of `settings.secret_key` over the pool's id and the moment its
draw was announced. This follows `app/managekey.py`. The same sheet can be printed again with the
same code, and reopening the draw kills every code of it.
*Alternative:* a random key stored hashed, as the piste screens had. It could be printed only
once, and printing a lost sheet again would kill the codes already on the tables.

**D2. The key stays in the address's fragment** and goes to the API in the header
`X-Floor-Sheet-Key`, so it reaches no server log and no referrer. The link is built on
`settings.public_base_url`.

**D3. The photo is prepared twice.** The browser turns it upright and scales it to 2,576 px on
the long edge as JPEG, since a hall's network is slow. The server does not trust that: it opens
the image with Pillow, applies its orientation, scales it again if needed, and refuses what is
not an image or is over 10 MB.

**D4. The code in the photo is read by `zxing-cpp` within the request.** It is the check that the
photo is the right pool's and sharp enough, and it answers while the volunteer still holds the
sheet. A photo without a readable code is refused. Where the code itself is damaged the sheet is
typed in.
*Alternative:* accept it and let the model read the pool's number from the heading. The answer
would come after the volunteer has left, for a photo that is likely bad altogether.

**D5. The reading runs behind the request.** The request stores a row in state `reading` and
answers. The model's call runs in a thread started from the request, as `app/operations.py` does
it for the office. The photo lives in that thread's memory and nowhere else. A row still `reading` after
3 minutes, such as after a restart, is shown as failed.
`app.llm.get_model` gives each call a client of its own: one shared by threads, each with its own
event loop, handed a call a connection whose loop was gone, and the call failed. The office's
background imports shared that client too.
*Alternative:* the office's `Operation`. It belongs to an account and to the office, and the floor
may not import it.

**D6. The model reads, the program judges.** The model returns, per printed bout row, the number,
both names, both scores or nothing where it cannot read them, whether it is unsure, and the note.
It also returns the score table. The program marks a bout as doubtful where:
- a score is missing or the model is unsure;
- the names do not match the pool's bout of that number;
- the score table is filled in and says otherwise;
- a score is over the format's point target.

A reading whose rows do not cover the pool's bouts fails.

**D7. One reading a pool.** `floor_sheet_readings` holds the pool (unique), a token new with each
photo, the state (`reading`, `ready`, `failed`), when it was sent, and per bout number the scores, the
note and the doubts. Names the model returned are used for the check in D6 and dropped. A new photo
replaces the row. A thread writes only if the token is still its own, so an older reading cannot
overwrite a newer one.

**D8. Confirming is the sheet's save.** The pools view carries the reading. The form takes its
scores as drafts, so a correction is the same act as typing. `PUT …/sheet` takes the reading's
token as an option: it records the bouts as today, all or none, and deletes the row, or refuses
with `stale_reading` where the token is no longer the pool's. The result is attributed to the
organizer who confirmed it. `DELETE …/pools/{discipline}/readings/{token}` discards a reading,
by the token too, so that an organizer looking at an older one does not discard a photo that came
meanwhile.
Drafts typed by hand are kept over a reading that arrives meanwhile.
*Alternative:* hold the confirmation until each doubtful bout is touched. It made sense for a
volunteer in a hurry. The organizer compares the whole sheet, and a held button would only slow
that down.

**D9. Limits.** Sending allows 10 requests a minute per address and 30 a day per pool, counted in
memory as the other limits are. The phones on one hall's Wi-Fi share an address, so the ten are
shared by all its pistes (owner, 2026-12-31). One reading is estimated at 6,000 input tokens and up to 3,000
output tokens, a few cents at the present model's price; task 2.4 measures it.

**D10. No model, no code.** Where no model is configured, sheets print without the code and the
corner stays empty.

**D11. The volunteer's page speaks the tournament's language.** Every other public page is English
for a visitor without an account. This one is opened by the hall's own helpers, so it is written
in the tournament's communication language (owner, 2026-12-31). The look-up of the code carries
the language; until it answers, and for a code that is not valid, the page is English. An account
keeps its own language. Leaving the page returns an anonymous visitor to English.

## Risks / Trade-offs

- [How well handwriting is read is unknown] → Task 2.4 measures it on real sheets before the
  public page and the check are built. Confirmation is always required.
- [The organizer confirms without looking] → Doubtful bouts are marked with their reason, and the
  table of scores stands beside the form as on the paper. What is wrong and not marked is what
  task 2.4 has to count.
- [Readings pile up and hold the bracket] → The pools waiting to be checked are counted in the
  list and on `today`. Checking a sheet is less work than typing it.
- [Whoever holds the sheet can send a photo] → It reaches only the queue, for one pool, within the
  limits, and the organizer has the paper to compare.
- [The volunteer has gone when the reading fails] → The paper has been handed in, and is typed in.
- [Hall without a signal, or the model down] → The same.

## Migration Plan

One migration creates `floor_sheet_readings`; the downgrade drops it. The privacy page and the
organizer data terms change in the same release, and the terms get a new version. The code is
printed from then on.

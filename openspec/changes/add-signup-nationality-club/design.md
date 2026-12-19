## Context

`Fencer` and `PendingSignup` both carry `nationality` and `club` columns, and `SignupIn`
and `GuestIdentityIn` already accept a `club`. The only writer of a nationality on the
self-service path is the HR binding: `auth.signup` and `guests.guest_register` copy the
confirmed profile's nationality (HR's English spelling, "Czech Republic") and fall back
to its club when the request sends none; `accounts.bind_profile` does the same later
from the Profile page. A fencer without an HR profile therefore ends with both empty.

Nationality is read as a country in exactly one way, `hr_index.country_code`, which
turns any spelling — alpha-2, alpha-3, English or official name, Squire's aliases — into
an alpha-2 code. The public roster and results draw flags from that code
(`entrants/flags.ts`, `entrants/NationalityCell.tsx`, flag-icons SVGs served by Squire);
the console and exports state the code (`roster.py`).

The account form is `frontend/src/SignupForm.tsx` (both variants), with its HR step in
`SignupHrStep.tsx` and the narrow-screen layer in `HRSearchStep.tsx`. Setup's recall
lists are `useSuggestions.ts` + `SuggestionList.tsx` + `SuggestionAnchor.tsx`.

## Goals / Non-Goals

**Goals:**
- A fencer with no HR profile can state a nationality and a club at signup, as a guest,
  and later on Profile.
- Nationality is chosen, never typed, so every new value reads as a country and draws a
  flag on the roster.
- Club stays free text but is nudged toward the spelling the HR index uses for the
  country, so one club is not three on the roster.

**Non-Goals:**
- Normalising nationalities already stored as HR spellings. They read correctly
  everywhere through `country_code`; rewriting personal-data rows buys nothing visible.
- Club suggestions drawn from Squire's own records (see D4).
- Changing what the organizer's console, hand entry, Data sheet or team roster editor
  use for nationality; they keep their own fields.
- Updating a reused guest record from a later guest entry (the `guest-registration`
  rule that a reused record's fields stay as they are is kept).

## Decisions

### D1 — Store the alpha-2 code; derive a `country` for readers that need one

Every nationality written by this change's paths is an ISO 3166-1 alpha-2 code: the
picker's value, and the HR profile's nationality passed through `country_code` (falling
back to HR's own spelling when no country is read, as `evidence_fields` already does).
`AccountOut` and the HR search's `HRProfile` gain a derived `country: str | None`
(`country_code(nationality)`), so the frontend never re-implements the alias table: the
picker shows `country`, and where `nationality` is set but `country` is null it shows the
stored text as written.

*Alternative:* keep storing whatever spelling arrives, or migrate old rows to codes.
Mixed storage already exists and is handled; a migration is a write over every account
for no change a reader can see.

### D2 — The country list lives in the frontend, validated against pycountry on the server

`frontend/src/countries.ts` holds the 249 ISO 3166-1 alpha-2 codes as a constant, plus
`LEADING = ["CZ", "SK", "DE", "PL", "AT"]`. Names come from `Intl.DisplayNames` in the
form's language (and in English, for filtering); ordering from `Intl.Collator` in the
form's language; matching folds case and diacritics. The server validates with a
`NationalityCode` field type: `pycountry.countries.get(alpha_2=value)` must exist, else a
field error with the existing closed code `bad_enum` (the value was not one the list
offers), which already has a message on every layer. A vitest asserts every code in the list has a
flag-icons SVG and that the list holds exactly 249 distinct codes.

*Alternative:* serve the list from the backend. It would add a request to an anonymous
form for data that never changes; pycountry and the static list both follow ISO 3166-1.

### D3 — A custom listbox, popup on wide, the existing step layer on narrow

A native `<select>` cannot draw an image in an option, so `NationalityPicker.tsx` is a
button (`aria-haspopup="listbox"`) that opens a filter field and a `role="listbox"` of
options. At ≥768px the list hangs beneath the trigger with `SuggestionList`'s treatment
(`--paper-raised`, 1px `--ink` rule, 2px radius, no shadow, no animation) and a bounded
height that scrolls. Below 768px the same content is rendered inside the step layer
`HRSearchStep` provides — renamed `ScreenStep`, since it now hosts two things; the
profile-page requirement that the HR search use one component is unaffected. The filter
field is focused on open only at ≥768px, following the account forms' keyboard rule.

Escape is handled on the picker's own keydown with `stopPropagation`, as
`useSuggestions` does, so the form's document-level `useEscape` cascade only hears it
when the list is closed. The step layer's back control closes the list without change.

The flag image is extracted from `NationalityCell` into a shared `Flag.tsx` (flag URL,
greyscale for `GREYSCALE_FLAGS`, country name as `alt`/`title`), used by the roster cell,
the results and the picker, so the three places draw one thing.

Closed, the trigger shows flag + alpha-2 code: the nationality and club share one row of
a 22rem card, and a full country name ("Spojené království") would leave the club field
too narrow on a 360px phone.

### D4 — Clubs from the HR index only, per country, filtered on the client

`GET /api/hr/clubs?country=CZ` → `list[str]`. `HRIndex` gains `clubs(country)`: select
`nationality, club, count(*)` from `hr_fighters` grouped by both, map each distinct
nationality spelling through `country_code` (a few hundred spellings at most), keep the
pairs whose code matches, sum counts per trimmed club, order by count desc then name.
The stub index implements the same over its profiles. Anonymous like `/api/hr/search`;
a code pycountry does not know answers 422.

The form fetches the list when the nationality changes (memoised per country for the
life of the page) and filters it locally. `useSuggestions` gains an optional matcher
argument; the club field passes a fold-based one (case and diacritics), Setup keeps its
current substring matcher. The list is capped at eight in the club field.

*Alternative:* also offer clubs from Squire's own fencer records. Those are free text
fencers typed — typos included — and offering one visitor's spelling to every other
visitor spreads it; the HR index is the shared vocabulary rosters are compared against.

### D5 — The form is authoritative; an absent field still falls back

`SignupIn` and `GuestIdentityIn` gain `nationality: NationalityCode | None = None`.
When `hr_id` is set, the server uses the request's `nationality` and `club` where the
request *sets* them (`model_fields_set`, so an explicit `null` empties the field), and
falls back to the profile only where the field is absent. The new form always sends both;
the fallback keeps a browser still holding the previous bundle across a deploy behaving
as it does today. The frontend fills both fields from the profile on confirmation using
the profile's derived `country` (D1).

### D6 — Verification writes what the signup stated

`_take_over` writes `nationality` and `club` whenever the pending signup holds them
(audited each), instead of writing nationality only alongside a new HR binding. A field
the signup left empty leaves the record's value. A new account takes both as today.

### D7 — Profile edits through `AccountUpdate`

`AccountUpdate` gains `nationality: NationalityCode | None` — nullable, so clearing is a
real edit, like `club` (it stays out of `_NOT_NULLABLE`). The account section renders the
picker and the club field; `HRBoundSection` drops its club and nationality lines.
`bind_profile` stores the profile's nationality as its code (D1) and keeps a club already
held, as today.

### D8 — Layout

The form's field order becomes e-mail, password, name, HR step, nationality + club row,
language. The row is a two-column grid (`auto 1fr`) at every width; both labels sit
above their controls as the other fields' do. Narrow-screen focus rules and the reserved
error slot are untouched.

## Risks / Trade-offs

- [A browser without `Intl.DisplayNames` for a region] → the name falls back to the
  code, as `NationalityCell` already does; filtering still matches the code.
- [Two vocabularies in `fencers.nationality`] → every reader already goes through
  `country_code`; the console's Nat. column states codes regardless (`roster.py`).
- [The clubs query scans the index per request] → one grouped query over a table of tens
  of thousands of rows, asked once per country change; memoised client-side. If it shows
  up, cache per index refresh.
- [The HR index spells a club several ways] → each spelling is offered separately and
  the most common first; consolidation is the index's business, not this form's.
- [Flags reach a new screen] → the design-system carve-out and the `CLAUDE.md` copy are
  amended by name, and the picker is the only flag drawer on the account form and Profile.

## Migration Plan

No schema migration and no data migration. Deploy backend and frontend together as
usual; the D5 fallback covers an old bundle posting to the new backend. Rollback is a
redeploy of the previous version; codes written in the meantime remain readable by it.

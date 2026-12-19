## Why

An account, or a guest identity, gets a nationality and a club today only by confirming a
HEMA Ratings profile. A fencer with no HR profile — a beginner, someone from a country
HR covers poorly — has no way to state either, so they enter every roster with an empty
Nat. cell and no club, and the organizer fills the gap by hand or not at all. The record
already has both columns and the signup contract already takes a club; the form just
never asks.

## What Changes

- The account form, in both its variants (account creation and registering without an
  account), gains two optional fields, **Nationality** and **Club**, on one row. The
  fields are reordered: e-mail, password (account variant only), name, the
  "Find my HEMA Ratings profile" step, nationality + club, preferred language.
- **Nationality** is a picker of countries drawn with their flags: Czechia, Slovakia,
  Germany, Poland, Austria first, then a rule, then every other country in alphabetical
  order of its name in the form's language. Russia's flag is in greyscale, as on the
  roster. It can be filtered by typing and left empty. Below 768px it opens as a
  full-screen step, as the HR search does. The value stored is the country's ISO 3166
  alpha-2 code.
- **Club** is free text that, once a nationality is chosen, offers the clubs of that
  country found in the HEMA Ratings fighters index, filtered by what has been typed.
  Choosing one fills the field; anything typed is kept as typed.
- Confirming an HR profile fills both fields from the profile; both stay editable. A
  nationality or club given in the form is what the record holds, including when
  verification takes over a record without credentials.
- The Profile page's account section gains the same two fields, editable through the
  account-update contract, for every account; the bound HR section stops repeating
  them.
- The fighters index answers a new public, read-only question: the clubs of one country.
- The flag carve-out in the design system's Global prohibitions (and its copy in
  `CLAUDE.md`) is extended by name to the nationality picker; the public-entrants
  requirement that keeps flags to two screens names it as a third place.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `fencer-accounts`: account creation asks for nationality and club, in the new field
  order; the guest variant carries them too; verification writes them, also onto a
  record it takes over.
- `profile-page`: the account section states and edits nationality and club; the bound
  HR section no longer repeats them.
- `hr-integration`: the fighters index lists the clubs of a country, ordered by how many
  fighters hold them.
- `design-system`: the flag carve-out names the nationality picker.
- `public-entrants`: the flag requirement's list of places a flag may reach names the
  picker.

## Impact

- Backend: `SignupIn`, `GuestIdentityIn` and `AccountUpdate` gain `nationality` (an ISO
  alpha-2 code, validated); `auth.signup`, `auth._take_over`, `guests.guest_register`
  and `accounts.bind_profile` write it; `AccountOut` gains a derived `country`; new
  `GET /api/hr/clubs?country=XX`. No migration: both columns exist on `fencers` and
  `pending_signups`.
- Frontend: `SignupForm.tsx` (field order, two fields), a new `NationalityPicker`
  component with a country list module, a club field with suggestions, the Profile
  account section, `api.ts` (`GuestIdentity`, signup, account update, clubs),
  `cs.json`/`en.json`.
- Design: `openspec/specs/design-system` carve-out and the `CLAUDE.md` prohibition copy.
- Data: nationalities written from now on are codes; values already stored as HR's
  English spellings stay and keep reading as the same country everywhere
  (`country_code`).

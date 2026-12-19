## 1. Backend: nationality as a code

- [x] 1.1 Add a `NationalityCode` field type in `fieldtypes.py` (two letters, upper-cased, must be a pycountry ISO 3166-1 alpha-2, else field error `bad_enum`)
- [x] 1.2 Add `nationality: NationalityCode | None` to `SignupIn`, `GuestIdentityIn` and `AccountUpdate` (nullable, clearable; not in `_NOT_NULLABLE`)
- [x] 1.3 Add derived `country: str | None` to `AccountOut` and to `HRProfile` as served by `/api/hr/search` (design D1)
- [x] 1.4 `auth.signup` and `guests.guest_register`: take `nationality` and `club` from the request where set (`model_fields_set`, explicit null empties), fall back to the HR profile only where absent, the profile's nationality stored as `country_code(...) or` its spelling (D5)
- [x] 1.5 `auth._take_over`: write `nationality` and `club` whenever the pending signup holds them, each audited (D6)
- [x] 1.6 `accounts.bind_profile`: store the profile's nationality as its code where readable; keep a club already held (D7)
- [x] 1.7 Account update writes and audits `nationality`, and clears it on explicit null
- [x] 1.8 Tests (scoped: `tests/` for auth, guests, accounts): signup without HR stores code + club; HR confirmed with club overridden and with club emptied; absent fields fall back to the profile; takeover writes and audits both, leaves a field the signup left empty; guest first-time record holds them, reused record unchanged; `XX` refused as a field error; profile update sets and clears nationality

## 2. Backend: clubs of a country

- [x] 2.1 Add `clubs(country: str) -> list[str]` to the `HRIndex` protocol, the SQL index (grouped query, spellings mapped through `country_code`, counts summed per trimmed club, count desc then name, empty clubs dropped) and the stub index (D4)
- [x] 2.2 Add anonymous `GET /api/hr/clubs?country=XX` returning names only; unknown code answers 422
- [x] 2.3 Tests: ordering by count; two spellings of one country merged; another country's fighters excluded; unknown code refused; empty country answers `[]`
- [x] 2.4 `uv run ruff check .` and `uv run basedpyright` clean

## 3. Frontend: shared pieces

- [x] 3.1 Extract `Flag.tsx` from `entrants/NationalityCell.tsx` (URL, greyscale for `GREYSCALE_FLAGS`, country name as `alt`/`title`); use it in the roster cell and the public results
- [x] 3.2 Add `countries.ts`: the 249 ISO 3166-1 alpha-2 codes, `LEADING` (CZ, SK, DE, PL, AT), name lookup via `Intl.DisplayNames` with code fallback, ordering via `Intl.Collator`, a fold-based matcher over local name, English name and code; vitest that every code has a flag-icons SVG and the list has 249 distinct codes
- [x] 3.3 Rename `HRSearchStep` to `ScreenStep` (file, component, CSS class prefix if any) and update its callers
- [x] 3.4 `useSuggestions`/`filterSuggestions`: optional matcher argument; Setup keeps its current matcher; add a fold matcher (case + diacritics)
- [x] 3.5 `api.ts`: `nationality` on signup, `GuestIdentity` (+ `club`), `updateAccount`; `country` on `Account` and `HRProfile`; `hrClubs(country)`

## 4. Frontend: the picker and the club field

- [x] 4.1 `NationalityPicker.tsx`: trigger button (flag + code, empty state, stored text where no country is read), listbox with the empty entry, the leading five, a rule, the rest; filter field that collapses to one alphabetical list while typed; arrows/Enter/Escape with `stopPropagation`; popup beneath at ≥768px with `SuggestionList`'s treatment, `ScreenStep` below 768px; filter autofocus only at ≥768px
- [x] 4.2 `ClubField.tsx`: free-text input with `useSuggestions`, clubs fetched per chosen country and memoised, fold matcher, at most eight offered, nothing offered without a country or with an empty list
- [x] 4.3 CSS for the picker list, the rule, the flag in an option, the nationality + club grid row; no shadow, radius via `--radius`, both skins checked
- [x] 4.4 Tests: leading order and rule; Czech collation of the rest; "slo" filter gives Slovakia, Slovenia with no rule; Russia greyscale; choosing then clearing; Escape closes the list without closing the form; narrow opens the step and backing out keeps form values; club offers filtered by folded text, kept as typed, kept across a country change

## 5. Frontend: the account form

- [x] 5.1 `SignupForm.tsx`: reorder to e-mail, password, name, HR step, nationality + club row, language; hold `nationality` and `club` state (guest `initial` included)
- [x] 5.2 On HR confirmation fill both from the profile (`country`, `club`), leave nationality unchanged where the profile has no readable country; clearing the profile leaves both as they stand
- [x] 5.3 Send `nationality` and `club` (explicit null when empty) on signup and in the guest identity; map a `bad_enum` field error to the nationality
- [x] 5.4 Escape cascade still closes candidate, then HR search, then the form, with the picker's list ahead of all three
- [x] 5.5 Tests: field order in both variants; signup body carries code + club; HR confirmation fills and the fields stay editable; emptied club is sent as null; guest identity carries both through to the registration request

## 6. Frontend: Profile

- [x] 6.1 Account section: picker + club field, saved through `updateAccount`, for bound and unbound accounts; legacy spelling shown through `country`
- [x] 6.2 `HRBoundSection`: drop the club and nationality lines
- [x] 6.3 Tests: unbound account saves SK + club; bound account changes club; legacy "Czech Republic" shows the Czech flag; bound section no longer states club/nationality

## 7. Copy, design rules, checks

- [x] 7.1 `cs.json` / `en.json`: labels Národnost / Klub, empty entry, filter placeholder, step title and back label, field error; sentence case, no exclamation marks; locale parity test passes
- [x] 7.2 Amend the flag carve-out in `CLAUDE.md` (design prohibitions copy) to name the nationality picker, matching the design-system delta
- [x] 7.3 `npm run typecheck`, `npm run check`, `npm test` from `frontend/` pass
- [x] 7.4 Browser check at 1024px and 390px, day and night skin: account form and guest form field order, picker popup and step, club offers for Czechia, signup verified onto a new account shows the flag on a public roster, Profile edit (owner walked it through by hand 2026-12-19)

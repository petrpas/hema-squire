## Why

Several organizers have asked to drive Squire from their own tools: an experienced
Claude Code user who would rather say "set up the longsword disciplines like last
year" than click through Setup, or who wants to script the import and the export.
Squire knows only the browser's session JWT, which expires within hours, ends when
the password changes, and opens every endpoint the account can reach, the password
and the address included. A credential that sits for months in someone's
`.mcp.json` or CI secret has to be narrower, longer-lived and individually
revocable. It is the foundation the versioned public API (`add-public-api-v1`) and
the organizer MCP server (`add-organizer-mcp`) stand on. This change has no
standalone user value until one of them admits a token.

## What Changes

- **Personal access tokens.** An account can create a token (`hsq_pat_…`) on its
  Profile page, after re-entering its password. The token is shown once. Squire
  keeps only a SHA-256 of it, plus its last four characters as a hint.
- **Permissions as checkboxes.** Each token carries two areas, **tournament setup**
  and **fencer data** (registrations, import, export, payments), and each is
  *off*, *read* or *read & write*. For now a permission covers every tournament
  the account can open in the console. The stored shape already names a
  tournament, so per-tournament grants come later without a migration.
- **A token never exceeds its account.** Every request is checked against the
  account's console access as well as the token's permission. Losing a seat on a
  tournament's team takes the token's access with it.
- **Mandatory expiry, at most one year.** The organizer chooses 30 days, 90 days or
  1 year. There is no extension: an expired token is replaced by a new one.
- **A token ends** when it is revoked, when it expires, when the account is
  deleted, and whenever the account's sessions are ended: a password change or
  reset, or an address change. It reuses the same `sessions_valid_from`
  watermark, so no existing flow changes.
- **A token is refused everywhere by default.** Every existing endpoint keeps
  accepting only the session JWT and answers a token with `401 token_not_accepted`.
  A token is admitted only by routes that declare which area and level they need.
  No route declares one in this change. `add-public-api-v1` adds the first. The
  password, the address, deletion, the organizer team and the Fio token are
  therefore unreachable by a token by construction, not by a list of exceptions.
- **Notice mail** to the account when a token is created.
- **Per-token rate limit** on the routes that admit tokens.
- **Activity record.** Every write made with a token is recorded (token, tournament,
  method, path, outcome, moment) and shown with the token on the Profile page.
  Entries are kept 90 days. A token is deleted, with its record, 90 days after it
  ended.
- **Organizer data terms, new version.** The terms state that data read through an
  API token, and whatever the organizer's own tools or agents do with it, is the
  organizer's export and the organizer's responsibility. Owners accept again.

## Capabilities

### New Capabilities

- `api-tokens`: personal access tokens. How they are made and shown, their
  permissions and how those combine with console access, where they are admitted,
  how they end, their rate limit and their activity record.

### Modified Capabilities

- `privacy`: the organizer data terms also state that access by API token is the
  organizer's export.
- `profile-page`: the page gains a third tab, API, which lists, creates and
  revokes tokens.
- `data-retention`: token activity entries and ended tokens are deleted after 90
  days.

## Impact

- Backend: `app/auth.py` (prefix dispatch, the token-admitting dependency, refusal
  on every other route), new models and an Alembic migration (`ApiToken`,
  `ApiTokenGrant`, `ApiTokenActivity`), a router for listing, creating and revoking
  tokens, the session watermark applied to tokens, account deletion removing them,
  the retention pass, a token-keyed limiter beside `app/ratelimit.py`, and
  `ORGANIZER_TERMS_VERSION` plus the terms text.
- Frontend: a third Profile tab (`frontend/src/profile/`), a create dialog (`Modal`)
  and the locale strings.
- Mail: a token-created notice through the existing outbox.
- Export format: unchanged. Tokens belong to accounts, not tournaments, and are not
  exported.
